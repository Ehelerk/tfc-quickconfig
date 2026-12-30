// Read only text entries. No filesystem extraction, command execution or network requests.
async function configSources(selection){
 const sources=[],limit=4*1024*1024;
 let remaining=limit;
 if(selection.reduce((n,f)=>n+f.size,0)>16*1024*1024)throw Error('Select up to 16 MB at a time.');
 function add(name,data){
  remaining-=data.length;
  if(remaining<0||sources.length>=128)throw Error('Limit exceeded. Choose up to 128 files and 4 MB of config text.');
  if(data.includes(0))throw Error('Expected plain text in '+name);
  sources.push({name,text:new TextDecoder().decode(data)});
 }
 for(const file of selection){
  const bytes=new Uint8Array(await file.arrayBuffer());
  if(/\.(cfg|txt)$/i.test(file.name)){add(file.name,bytes);continue}
  if(!/\.zip$/i.test(file.name))throw Error('Choose .cfg, .txt or .zip files.');
  const view=new DataView(bytes.buffer),u=i=>view.getUint16(i,true),v=i=>view.getUint32(i,true);
  let end=bytes.length-22;
  while(end>=0&&(v(end)!==0x06054b50||end+22+u(end+20)!==bytes.length))end--;
  if(end<0||u(end+4)||u(end+6)||u(end+10)>2048)throw Error('Invalid or unsupported ZIP. Try individual CFG files.');
  let pos=v(end+16);
  for(let j=0;j<u(end+10);j++){
   const p=pos;
   if(v(p)!==0x02014b50)throw Error('Invalid ZIP directory.');
   pos+=46+u(p+28)+u(p+30)+u(p+32);
   const name=new TextDecoder().decode(bytes.subarray(p+46,p+46+u(p+28)));
   if(!/\.cfg$/i.test(name)||name.startsWith('__MACOSX/'))continue;
   const offset=v(p+42),size=v(p+24),method=u(p+10);
   if(v(offset)!==0x04034b50||u(p+8)&1||![0,8].includes(method)||size>remaining)throw Error('Oversized, encrypted or unsupported entry: '+name);
   const start=offset+30+u(offset+26)+u(offset+28);
   let data=bytes.subarray(start,start+v(p+20));
   if(method===8){
    const reader=new Blob([data]).stream().pipeThrough(new DecompressionStream('deflate-raw')).getReader();
    data=new Uint8Array(size);
    let n=0;
    while(true){
     const {value,done}=await reader.read();
     if(done)break;
     if(n+value.length>size){await reader.cancel();throw Error('ZIP size mismatch.')}
     data.set(value,n);n+=value.length;
    }
    if(n!==size)throw Error('Incomplete ZIP entry.');
   }
   let crc=-1;
   for(const b of data){crc^=b;for(let i=0;i<8;i++)crc=crc>>>1^(crc&1?0xedb88320:0)}
   if(data.length!==size||(~crc>>>0)!==v(p+16))throw Error('Damaged entry: '+name);
   add(name,data);
  }
 }
 if(!sources.length)throw Error('No CFG files found.');
 return sources;
}
function parseConfigs(sources){
 const bindings=new Map(),values=new Map(),skipped=[],aliases=new Map();
 const types=new Map(fields.map(([id,,,type])=>[id,type]));
 let total=0;
 for(const {name,text} of sources){
  const stem=name.split(/[\\/]/).pop().replace(/\.\w+$/,'').toLowerCase();
  const scope=groups.Classes.find(c=>c.toLowerCase()===stem)||(stem==='hwguy'?'Heavy':'');
  function parse(raw){
   const line=raw.trim();
   if(!line)return;
   if(++total>15000)throw Error('Too many commands. Choose fewer files.');
   if(line.length>2048){skipped.push('Oversized command');return}
   const parts=line.match(/"[^"]*"|[^"\s]+/g)?.map(s=>s.replace(/^"|"$/g,''))||[];
   const [op,key,...args]=parts,id=op?.toLowerCase();
   if(!id){skipped.push('Invalid or oversized command');return}
   if(id==='bind'&&key&&args.length){
    const k=key.toUpperCase(),ref=scope+':'+k;
    bindings.delete(ref);bindings.set(ref,{scope,k,cmd:args.join(' ')});return;
   }
   if(id==='unbind'&&key){bindings.delete(scope+':'+key.toUpperCase());skipped.push('unbind '+key+' (existing editor keys retained)');return}
   if(id==='unbindall'){for(const [ref,b] of bindings)if(b.scope===scope)bindings.delete(ref);skipped.push('unbindall (existing editor keys retained)');return}
   if(id==='alias'&&key&&args.length){
    const zoom=key.toLowerCase()==='z1'&&args.join(' ').match(/^alias\s+zv\s+z2;\s*fov\s+(\d+)$/i);
    if(zoom)values.set('zoom_fov',zoom[1]);
    aliases.set(key.toLowerCase(),args.join(' '));return}
   if(!scope&&types.has(id)&&!['preset','text'].includes(types.get(id))&&key&&!args.length){values.set(id,key);return}
   if(scope&&types.has(id)){skipped.push(scope+' only · '+id);return}
   // Avoid printing passwords or unrelated private settings.
   skipped.push(id==='exec'?'exec '+(key||'')+' (not followed)':id);
  }
  for(const line of text.split(/\r\n?|\n/)){
   let quote=false,start=0;
   for(let i=0;i<=line.length;i++){
    if(line[i]==='"')quote=!quote;
    if(quote)continue;
    const comment=line.startsWith('//',i);
    if(comment||i===line.length||line[i]===';'){
     parse(line.slice(start,i));start=i+1;if(comment)break;
    }
   }
   if(quote)skipped.push('Unclosed quote in '+name);
  }
 }
 return {bindings,values,skipped,aliases,types};
}

const enhancements=new Map(Object.entries({
 '+forward':'+w_move_reload','+back':'+s_move_reload','+moveleft':'+a_move_reload','+moveright':'+d_move_reload',
 '+attack':'+fire','+jump':'+hop','+gren1':'+grenade1','+gren2':'+grenade2','+showscores':'+scores',
 '+use':'+e','dropitems':'tossflag',...Object.fromEntries(Array.from({length:10},(_,i)=>['slot'+i,String(i)]))
}));
function planImport(parsed,enabled){
 const {bindings,values,skipped,aliases,types}=parsed;
 let next=keys.slice(),config={...settings},view=fov.slice();
 const extras=new Map(),extraReview=[];
 const ignored=skipped.slice(),matched=[],requested=new Map(),updates=[],warnings=[];
 const norm=s=>s.trim().replace(/\s+/g,' ').toLowerCase();
 const find=(scope,cmd)=>rows.findIndex(r=>!r.secondary&&r.scope===scope&&r.commands.some(c=>norm(c)===cmd));
 if(enabled.has('Keys'))for(const {scope,k,cmd} of bindings.values()){
  const label=(scope?scope+' · ':'')+k+' → '+cmd;
  if(!options.includes(k)){ignored.push(label+' (unsupported key)');continue}
  let action=norm(cmd),index=find(scope,action);
  if(index<0&&enabled.has('Aliases')&&aliases.has(action)){
   const simple=norm(aliases.get(action));
   if(!simple.includes(';')){action=simple;index=find(scope,action)}
  }
  if(index<0&&enabled.has('Enhanced')&&enhancements.has(action))index=find(scope,enhancements.get(action));
  if(index<0){
   // Only allow simple native commands, never arbitrary executable input.
   const native=/^(?:[+](?:forward|back|moveleft|moveright|attack2?|jump|gren[12]|showscores|use|voicerecord|strafe|klook|mlook|left|right|lookup|lookdown|det5|det20|det50)|slot[0-9]|dropitems|timeleft|invnext|invprev|snapshot|pause|sfeign|detdispenser|disguise [12] -?[0-9]|sizeup|sizedown|say(?:_team)? [\x20-\x7e]+)$/i;
   if(enabled.has('Extras')&&!scope&&native.test(cmd)&&!/[;"\\]/.test(cmd)&&!cmd.includes('//')&&!/[;"]/.test(k)){
    extras.set(k,cmd);continue
   }
   ignored.push(label);continue
  }
  const pair=requested.get(index)||[];
  if(pair.length===2){ignored.push(label+' (two keys already selected)');continue}
  pair.push({k,label,cmd});requested.set(index,pair);
 }
 // Assign shared keys first. Move linked class keys through the same swaps as the editor.
 for(const [index,pair] of [...requested].sort(([a],[b])=>Number(!!rows[a].scope)-Number(!!rows[b].scope))){
  const r=rows[index];
  if(pair.length===2&&/^\+(forward|back|moveleft|moveright)$/i.test(pair[0].cmd)&&!/^[A-Z]$/.test(pair[0].k)&&/^[A-Z]$/.test(pair[1].k))pair.reverse();
  if(pair.length===2&&pair[1].k===next[index]&&!/^\+(forward|back|moveleft|moveright)$/i.test(pair[0].cmd))pair.reverse();
  for(const [n,{k,label}] of pair.entries()){
   const i=n?r.alt:index;
   if(!next[i]&&rows.some((x,j)=>x.scope===r.scope&&next[j]===k)){
    ignored.push(label+' (secondary key occupied)');continue
   }
   next=move(next,i,k);
   matched.push(label+'  /  '+r.label+(n?' (secondary)':''));
  }
 }
 if(extras.size){
  let text=config.custom||'';
  for(const [k,cmd] of extras){
   const line='bind "'+k+'" "'+cmd+'"';
   const owner=rows.find((r,i)=>!r.scope&&next[i]===k);
   if(text.split('\n').includes(line))continue;
   const proposed=text+(text?'\n':'')+line;
   if(!checkValue('custom',proposed,'text')){ignored.push(line+' (custom limit)');continue}
   text=proposed;
   extraReview.push(line+(owner?'   • replaces '+owner.label:''));
  }
  if(extraReview.length){config.custom=text;updates.push(extraReview.length+' extra binds in Autoexec → Additional commands')}
 }
 for(const [id,raw] of values){
  const category=id==='sensitivity'?'Mouse':types.get(id)==='fov'?'FOV':sections.find(s=>s[2].some(f=>f[0]===id))?.[0];
  if(!enabled.has(category))continue;
  const type=types.get(id);
  if(type==='fov'){
   if(!/^\d{1,3}$/.test(raw)||+raw<1||+raw>179){ignored.push(id+' (invalid value)');continue}
   view[Number(id==='zoom_fov')]=+raw;continue;
  }
  let v=raw;
  if(/^\d+\.0+$/.test(v))v=String(+v);
  if(!checkValue(id,v,type)){ignored.push(id+' (invalid value)');continue}
  if(+current(id)===+v)continue;
  updates.push(id+' · '+current(id)+' → '+v);
  if(v===defaults[id])delete config[id];else config[id]=v;
 }
 if(!validFov(view)){ignored.push('Normal and zoom FOV must differ. Both retained.');view=fov.slice()}
 view.forEach((v,i)=>{if(v!==fov[i])updates.push((i?'Zoom':'Normal')+' FOV · '+fov[i]+' → '+v)});
 for(const {scope,k,cmd} of bindings.values()){
  if(!enabled.has('Keys')||scope)continue;
  const overrides=rows.flatMap((r,i)=>r.scope&&next[i]===k?[r.scope+' / '+r.label]:[]);
  if(overrides.length)warnings.push(k+' · '+cmd+'  →  '+overrides.join(', '));
 }
 return {next,config,view,extraReview,matched,ignored,warnings,edits:changes(keys,next).concat(updates)};
}
const importer=$('#importer'),sourceFiles=$('#sourceFiles'),applyImport=$('#applyImport'),importStatus=$('#importStatus'),importReview=$('#importReview'),importOptions=$('#importOptions');
let importTicket=0,parsedImport=null;
function previewImport(){
 if(!parsedImport)return;
 const enabled=new Set([...importOptions.querySelectorAll(':checked')].map(c=>c.value));
 const plan=planImport(parsedImport,enabled),issues=conflicts(plan.next);
 const {matched,edits,ignored,warnings}=plan;
 importReview.replaceChildren();
 importStatus.textContent=(matched.length+plan.extraReview.length)+' binds matched · '+edits.length+' changes · '+issues.length+' export blockers · '+warnings.length+' class overrides';
 function panel(title,lines,open=false){
  if(!lines.length)return;
  const box=el(importReview,'details','');box.open=open;
  el(box,'summary',title+' ('+lines.length+')');
  el(box,'pre',lines.slice(0,500).join('\n')+(lines.length>500?'\nShowing first 500.':''));
 }
 panel('Resolve in the editor before exporting',issues.map(x=>x.text),true);
 panel('Extra binds override shared keys. Edit under Autoexec → Additional commands',plan.extraReview,true);
 panel('Class overrides',warnings);
 panel('All changes, including swaps',edits,true);
 panel('Matched actions',matched);
 panel('Skipped commands and settings',[...new Set(ignored)],!edits.length);
 panel('Alias definitions excluded',[...parsedImport.aliases.keys()]);
 panel('Files in read order',parsedImport.names);
 applyImport.disabled=!edits.length;
 applyImport.onclick=()=>{commit(plan.next,plan.view,plan.config);importer.close()};
}
for(const [id,label] of Object.entries({Keys:'Keybinds',Enhanced:'Map standard binds to enhanced scripts',Aliases:'Match simple alias names',Extras:'Include extra native binds and chat in Autoexec',Mouse:'Sensitivity',FOV:'FOV','Network rates':'Network','Mouse and view':'Weapon bob','Frame rate and display':'Display',Tracers:'Tracers',Audio:'Audio'})){
 const l=el(importOptions,'label',''),c=el(l,'input','');
 c.type='checkbox';c.checked=!['Aliases','Extras'].includes(id);c.value=id;l.append(label);
}
el(importOptions,'p','Enhanced mappings include auto-reload, hop, grenade, use and flag scripts. Unmatched actions keep their template behavior. Review swaps before applying. Custom scripts are never copied.');
importOptions.onchange=previewImport;
function clearImport(){
 importTicket++;parsedImport=null;importOptions.hidden=true;importReview.replaceChildren();applyImport.disabled=true;applyImport.onclick=null;
}
$('#openImport').onclick=()=>{clearImport();sourceFiles.value='';importStatus.textContent='Choose a file to preview changes.';importer.showModal()};
$('#cancelImport').onclick=()=>importer.close();
importer.onclose=()=>{clearImport();sourceFiles.value=''};
sourceFiles.onchange=async()=>{
 clearImport();const ticket=importTicket;
 importStatus.textContent='Reading files…';
 try{
  const sources=await configSources([...sourceFiles.files]);
  if(ticket!==importTicket)return;
  parsedImport={...parseConfigs(sources),names:sources.map(s=>s.name)};
  importOptions.hidden=false;previewImport();
 }catch(e){if(ticket===importTicket){clearImport();importStatus.textContent='Could not import. '+e.message}}
};

