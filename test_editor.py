from pathlib import Path
from playwright.sync_api import sync_playwright
import zipfile
r=Path(__file__).resolve().parent
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page(viewport={'width':1220,'height':840});p.set_default_timeout(3000)
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto((r/'index.html').as_uri())


 def export():
  with p.expect_download() as d:p.click('#save')
  with zipfile.ZipFile(d.value.path()) as z:
   assert len(z.namelist())==34 and z.testzip()==None
   return {n:z.read(n) for n in z.namelist()}
 assert p.inner_text('#reset')=='Errorist Default' and p.inner_text('#count')=='Preset active'
 base=export()
 assert all(v==(r/'template'/n).read_bytes() for n,v in base.items())
 def change(group,key,code):
  p.click('nav [data-g="'+group+'"]')
  p.locator("#list").get_by_text(key,exact=True).first.click()
  p.keyboard.press(code);p.click('#accept')
 change('Movement','W','a')
 print(p.locator('#count').inner_text())
 p.reload();assert p.locator('#count').inner_text()=='2 changed'
 change('Slots','1','b')
 change('Soldier','G','j')
 new=export()
 print([n for n in new if new[n]!=base[n]])
 assert b'bind B e1;' in new['tfc/Configurations/Classes/Spy.cfg']
 assert b'bind B spy1;' in new['tfc/Configurations/Scripts/Scripts.cfg']
 assert b'bind    J' in new['tfc/Configurations/Classes/Soldier.cfg']
 p.click('#reset');p.click('#accept');assert export()==base
 assert p.inner_text('#reset')=='Errorist Default' and p.inner_text('#count')=='Preset active'
 p.set_viewport_size({'width':375,'height':760})
 assert p.evaluate('document.documentElement.scrollWidth')<=375
 p.set_viewport_size({'width':1220,'height':840})
 p.click('nav [data-g="Movement"]')
 for action,k in zip(['Move forward','Strafe left','Move backward','Strafe right'],'esdf'):
  p.locator('.row').filter(has_text=action).locator('button').first.click()
  p.keyboard.press(k)
  if k=='e':assert 'Engineer' in p.inner_text('#promptText')
  p.click('#accept')
 esdf=export()
 import re
 def mapping(data):
  return {k.upper():cmd for k,cmd in re.findall(r'(?im)^bind[ \t]+"?([^"\s]+)"?[ \t]+"?([^"\r\n]+)',data.decode())}
 shared=mapping(esdf['tfc/Configurations/Binds/Binds.cfg'])
 assert shared['W']=='+e' and shared['A']=='zv'
 classes=[n for n in esdf if n.startswith('tfc/Configurations/Classes/') and n.count('/')==3]
 assert len(classes)==9
 for n in classes:
  effective=shared|mapping(esdf[n])
  for k,old in zip('ESDF','WASD'):
   assert effective[k]=='+'+old.lower()+'_move_reload',(n,k,effective[k])
  if n.endswith('Engineer.cfg'):assert effective['W']=='+use'
 assert esdf['tfc/Configurations/Scripts/Scripts.cfg']==base['tfc/Configurations/Scripts/Scripts.cfg']
 change('Engineer','W','e')
 assert p.is_disabled('#save') and 'Move forward' in p.inner_text('#alerts')
 p.click('#alerts button:text-is("Move to W")')
 assert export()==esdf
 p.reload();assert export()==esdf
 p.click('#reset');p.click('#accept')
 change('Movement','W','g')
 moved=export()
 assert mapping(moved['tfc/Configurations/Classes/Soldier.cfg'])['W']=='+HighRocketJump'
 assert mapping(moved['tfc/Configurations/Classes/Demoman.cfg'])['W']=='+pipe_trap'
 p.click('#undo')
 change('Combat','Mouse 1','b')
 assert b'bind B shoot' in export()['tfc/Configurations/Classes/Sniper.cfg']
 p.click('#undo')
 assert export()==base
 def secondary(group,action,key=None):
  p.click('nav [data-g="'+group+'"]')
  p.locator('.row').filter(has_text=action).first.locator('button').last.click()
  if key is None:p.click('#clearKey')
  else:
   p.keyboard.press(key)
   p.click('#accept')
 secondary('Movement','Jump')
 clear=export()['tfc/Configurations/Binds/Binds.cfg']
 assert b'MWHEELDOWN' not in clear and b'Space' in clear
 p.click('#undo');assert export()==base
 secondary('Movement','Move forward','b')
 p.reload()
 assert p.locator('.row').first.locator('button').all_text_contents()==['W','B']
 bound=export()['tfc/Configurations/Binds/Binds.cfg']
 assert mapping(bound)['B']==mapping(bound)['W']=='+w_move_reload'
 secondary('Movement','Move forward')
 assert export()==base
 secondary('Soldier','Vertical rocket jump','j')
 secondary('Combat','Fire','b')
 secondary('Slots','Slot 1','Period')
 alt=export()
 assert mapping(alt['tfc/Configurations/Classes/Soldier.cfg'])['J']=='+HighRocketJump'
 assert b'bind B shoot' in alt['tfc/Configurations/Classes/Sniper.cfg']
 assert b'bind . e1;' in alt['tfc/Configurations/Classes/Spy.cfg']
 assert b'bind . spy1;' in alt['tfc/Configurations/Scripts/Scripts.cfg']
 secondary('Movement','Move backward','g')
 assert p.is_disabled('#save')
 p.click('#undo')
 assert export()==alt
 p.click('#reset');p.click('#accept');assert export()==base
 p.locator('.row').first.locator('button').last.click()
 p.keyboard.press('w')
 assert p.is_hidden('#accept')
 p.click('#cancel')
 assert not errors,errors
 print('OK: secondary assignments, class conflicts, clear, nested actions, saved layout')

 p.click('nav [data-g="Combat"]')
 p.click('.fovEdit')
 p.fill('#normal','105');p.fill('#zoom','105')
 p.click('#fovs .primary')
 assert p.is_visible('#fovError')
 p.fill('#zoom','60');p.click('#fovs .primary')
 change('Combat','F','b')
 zoomed=export()
 assert b'fov 60"' in zoomed['tfc/Configurations/Scripts/Scripts.cfg']
 assert b'fov 105"' in zoomed['tfc/Configurations/Scripts/Scripts.cfg']
 assert b'default_fov             "105"' in zoomed['tfc/Configurations/Autoexec.cfg']
 assert mapping(zoomed['tfc/Configurations/Binds/Binds.cfg'])['B']=='zv'
 p.click('#undo');p.click('#undo');assert export()==base
 p.click('.fovEdit');p.fill('#zoom','55');p.click('#fovs .primary')
 p.reload();assert b'fov 55"' in export()['tfc/Configurations/Scripts/Scripts.cfg']
 p.click('#reset');p.click('#accept');assert export()==base
 assert not errors,errors
 print('OK: FOV export, remap, validation, undo, persistence, reset')

 p.click('nav [data-g="Combat"]')
 assert p.inner_text('h1')=='Combat'
 fire=p.locator('.row').filter(has_text='Spy uses a custom fire script')
 assert fire.count()==1 and 'Also used by Spy' not in fire.inner_text()


 assert 'Class special' not in p.inner_text('#list') and 'Secondary class action' not in p.inner_text('#list')
 for cls in 'Scout Sniper Soldier Demoman Medic Heavy Pyro Spy Engineer'.split():
  p.click('nav [data-g="'+cls+'"]')
  assert p.locator('[data-section=class]').count()==1
  assert p.locator('[data-section=shared]').count()==1
  assert p.evaluate("rows.filter(r=>r.scope===group).every(r=>r.description)")
 for cls,key,dest in [('Scout','Mouse 2','b'),('Engineer','H','b'),('Spy','C','b'),('Soldier','C','j')]:
  change(cls,key,dest)
  out=export()
  assert [n for n in out if out[n]!=base[n]]==['tfc/Configurations/Classes/'+cls+'.cfg']
  p.click('#undo')
 secondary('Scout','Flag information','b')
 out=export()
 assert mapping(out['tfc/Configurations/Classes/Scout.cfg'])['B']=='class_special'
 p.click('#undo')
 assert export()==base and not errors
 print('Class-only edits, secondary binds, descriptions and undo verified')

 change('Combat','R','b')
 for cls in 'Scout Sniper Soldier Demoman Medic Heavy Pyro Spy Engineer'.split():
  p.click('nav [data-g="'+cls+'"]')
  panel=p.locator('.sharedPanel')
  reload=panel.get_by_role('button',name='Reload — Primary — B',exact=True)
  assert not panel.evaluate('e=>e.open')
  panel.locator('summary').click()
  assert reload.is_visible()
 reload.click();p.keyboard.press('r');p.click('#accept')
 assert p.locator('.sharedPanel').evaluate('e=>e.open')
 assert export()==base and not errors
 print('Shared control sync and collapse verified')

 assert p.locator('nav button').evaluate_all('bs=>bs.slice(0,5).map(b=>b.firstChild.textContent)')==['Movement','Combat','Comms','Other','Number Slots']
 p.click('nav [data-g=Comms]')
 assert p.inner_text('h1')=='Comms' and p.locator('#list .row').count()==32
 assert 'Team chat' in p.inner_text('#list') and 'Incoming Enemy' in p.inner_text('#list')
 assert export()==base and not errors

 p.click('nav [data-g="Heavy"]')
 assert 'Conc 7' not in p.inner_text('#list') and 'FPS toggle' in p.inner_text('#list')
 assert b'conc 7' not in base['tfc/Configurations/Classes/Heavy.cfg']
 p.evaluate("""()=>{const old=keys.slice();old[0]='B';old.splice(60,0,'PGUP');old.splice(161,0,'');localStorage.removeItem(storageKey);localStorage.setItem('tfc.keys.layout.v2',JSON.stringify(old))}""")
 p.reload()
 assert p.evaluate("keys[0]==='B' && keys.slice(1).every((k,i)=>k===rows[i+1].key)")

 p.click('#reset');p.click('#accept')
 p.click('nav [data-g="Autoexec"]')
 path='tfc/Configurations/Autoexec.cfg'
 assert export()==base
 p.fill('#cfg-rate','-1')
 assert p.is_disabled('#save')
 for k,v in {'rate':'80000','cl_cmdrate':'120','cl_updaterate':'90','ex_interp':'0.015','sensitivity':'1.6','fps_max':'165.5','default_fov':'109','zoom_fov':'54'}.items():
  p.fill('#cfg-'+k,v)
 p.click('#cfg-gl_vsync')
 p.click('#cfg-cl_bob')
 p.click('#auto summary:text-is("Tracers")')
 p.click('#cfg-green')
 p.fill('#cfg-tracerred','0.75')
 p.click('#auto summary:text-is("Audio")')
 p.fill('#cfg-s_distance','55')
 p.click('#auto summary:text-is("Custom commands")')
 p.fill('#cfg-custom','echo Settings loaded\nvolume "0.5"')
 updated=export()
 auto=updated[path].decode()
 assert auto==p.text_content('#cfgPreview')
 assert 'fov 54"' in updated['tfc/Configurations/Scripts/Scripts.cfg'].decode()
 for k,v in {'rate':'80000','cl_cmdrate':'120','cl_updaterate':'90','ex_interp':'0.015','sensitivity':'1.6','fps_max':'165.5','default_fov':'109','gl_vsync':'0','cl_bob':'0.01','tracerred':'0.75','s_distance':'55'}.items():
  assert re.search('^'+k+r'\s+"'+re.escape(v)+'"',auto,re.M),k
 assert auto.endswith('volume "0.5"\r\n')
 p.reload()
 assert export()==updated
 p.click('nav [data-g="Combat"]')
 assert '109°' in p.inner_text('.fovEdit') and '54°' in p.inner_text('.fovEdit')
 p.click('.fovEdit');p.fill('#normal','111');p.click('#fovs .primary')
 p.click('nav [data-g="Autoexec"]')
 assert p.input_value('#cfg-default_fov')=='111'
 p.click('[aria-label="Reset Bandwidth rate"]');assert p.input_value('#cfg-rate')=='100000'
 p.click('#undo');assert p.input_value('#cfg-rate')=='80000'
 p.set_viewport_size({'width':375,'height':760})
 assert p.evaluate('document.documentElement.scrollWidth')<=375
 p.click('#reset');p.click('#accept')
 assert export()==base and not errors
 print('Autoexec, validation, rates, FOV sync, preview, persistence and reset verified')

 p.set_viewport_size({'width':1220,'height':840})
 change('Movement','W','b')
 p.click('nav [data-g="Autoexec"]')
 p.fill('#cfg-rate','45000')
 p.fill('#cfg-sensitivity','3')
 p.fill('#cfg-default_fov','95')
 p.click('#auto summary:text-is("Custom commands")')
 p.fill('#cfg-custom','echo test')
 edited=export()
 p.click('#reset');p.click('#cancel');assert export()==edited
 p.click('#reset');p.click('#accept');assert export()==base
 p.click('#undo');assert export()==edited
 p.click('#reset');p.click('#accept');p.reload()
 assert export()==base and not errors
 print('Errorist preset, cancel, undo and persistence verified')
