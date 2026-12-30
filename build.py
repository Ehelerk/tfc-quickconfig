import re,json,pathlib,zipfile
P=pathlib.Path
root=P(__file__).resolve().parent
files={p.relative_to(root/'template').as_posix():p.read_bytes().decode('ascii') for p in sorted((root/'template/tfc').rglob('*.cfg'))}
assert len(files)==34
rows={}
names=dict(zip('W A S D SPACE MWHEELDOWN SHIFT CTRL MOUSE1 MOUSE5 MOUSE4 Q R E X Z F C MOUSE2 H MWHEELUP TAB ESCAPE CAPSLOCK END I K ` ~ P O U Y T V N M - = ALT F12'.split()+['\\'], 'Move forward|Strafe left|Move backward|Strafe right|Jump|Jump|Walk|Crouch|Fire|Primary grenade|Secondary grenade|Last weapon|Reload|Use + discard + reload|Discard ammo|Call for medic|Toggle zoom|Class special 1|Class special 2|Class special 3|Toss flag|Scoreboard|Cancel selection|Toggle network graph|Class information|Flag information|Stop sounds|Console|Console|Share health and armor|Say gg|Team chat|Public chat|Spray logo|Command menu|Change class|Change team|Defense mode|Offense mode|Hold for spy callouts|Reload class config|Class team chat'.split('|')))
names.update({'W':'Move forward','S':'Move backward','E':'Use, discard and reload','K':'Stop sounds and hide weapon','P':'Share health and armor in public chat','MOUSE2':'Secondary class action','O':'Say gg in public chat','F12':'Reload class and announce to team'})
actions={
'flaginfo':('Flag information','Check the current flag status.'),
'tossflag':('Toss flag','Drop the flag and notify your team with health and armor.'),
'chargetoggle':('Rifle charge toggle','Switch between normal fire and click-to-charge sniper controls.'),
'+attack2':('Secondary attack','Use the equipped weapon’s secondary attack.'),
'+rktdkjmp':('Arc rocket jump','Look down, jump and fire. Hold to stay crouched. Equip the launcher first.'),
'+HighRocketJump':('Vertical rocket jump','Jump, fire and crouch together, then center your view. Equip the launcher first.'),
'+skip':('Skip rocket jump','Fire during a short crouch jump and quickly recenter. Equip the launcher first.'),
'+qfire':('Quick shotgun','Hold to fire the super shotgun. Release to return to the previous weapon.'),
'pipedown':('Pipe down','Look down, fire once and recenter. Equip the pipe launcher first.'),
'detpipe':('Detonate pipes','Detonate deployed pipes without switching weapons.'),
'+pipe_trap':('Automatic pipe trap','Hold to turn and fire downward. Release to recenter. Equip the pipe launcher first.'),
'fpstoggle':('FPS toggle','Switch the frame rate cap between 200 and 239.5 FPS.'),
'+flameon':('Quick flamethrower','Hold to use the flamethrower. Release to switch back.'),
'discard;sfeign':('Feign death','Discard spare ammunition and trigger silent feign.'),
'zoom':('Zoom','Use the class zoom command, separate from the shared FOV toggle.'),
'+spyattack':('Spy attack','Fire and attempt to restore your last disguise on release.'),
'+enemy_disguise':('Enemy disguise','Hold and press a weapon slot key from 1 to 9 to choose an enemy class.'),
'+friendly_disguise':('Friendly disguise','Hold and press a weapon slot key from 1 to 9 to choose a friendly class.'),
'detdispenser':('Detonate dispenser','Destroy your deployed dispenser.'),
'+use':('Use','Interact without the shared discard and reload script.'),
'+dispenser':('Build dispenser','Dismantle or detonate the existing dispenser and start building a replacement.'),
'+telent':('Teleporter entrance','Remove the current entrance and start building another.'),
'+telexit':('Teleporter exit','Remove the current exit and start building another.'),
'+sentry':('Build sentry','Remove the current sentry and start building another.'),
}
for seconds in (5,20,50):
 actions['+det'+str(seconds)]=(f'Detpack · {seconds} seconds',f'Hold to set a detpack with a {seconds}-second timer.')
for path,data in files.items():
 cls=P(path).stem if '/Classes/' in path else ''
 for line in re.finditer(r'(?im)^[ \t]*(bind|alias)[ \t]+[^\r\n]+',data):
  nested=line[1].lower()=='alias'
  for m in re.finditer(r'(?i)\bbind\s+("?)([^"\s]+)\1\s+(?:"([^"]+)"|([^;"\s]+))',line[0]):
   k=m[2].upper()
   cmd=m[3] or m[4]
   scope=cls if not nested and k not in ('F12',chr(92)) else ''
   row=rows.setdefault((scope,k),dict(scope=scope,key=k,refs=[],commands=[]))
   row['refs'].append([path,line.start()+m.start(2),len(k)])
   if nested:continue
   if scope:
    group=scope
    action=cmd
    if cmd.startswith('class_special'):
     action=re.search(r'(?im)^alias\s+'+cmd+r'\s+"([^"]+)"',data)[1]
    label,row['description']=actions[action]
   elif cmd.startswith(('say_team ','say ')) and '/Comms/' in path:
    group='Callouts'
    label=('All chat / ' if cmd.startswith('say ') else '')+cmd.split(' ',1)[1]
   else:
    group=next((g for g,keys in [('Movement','W A S D SPACE MWHEELDOWN SHIFT CTRL'),('Combat','MOUSE1 MOUSE5 MOUSE4 Q R E X Z F C MOUSE2 H MWHEELUP'),('Chat','P O U Y ALT')] if k in keys.split()),'Slots' if k.isdigit() else 'General')
    label=names.get(k,'Slot '+k if k.isdigit() else cmd)
   row.update(group=group,label=label)
   row['commands'].append(cmd)
assert all(r['commands'] for r in rows.values())
assert sum(len(r['refs']) for r in rows.values())==sum(len(re.findall(r'(?i)\bbind\s+',s)) for s in files.values())
for s in files.values():
 for ref in re.findall(r'(?i)\bexec ([^"\r\n;]+)',s):
  assert 'tfc/'+ref in files,ref
payload=json.dumps([files,list(rows.values())]).replace('<',r'\u003c')
(root/'index.html').write_text((root/'editor.html.in').read_text(encoding='utf8').replace('/*DATA*/',payload).replace('/*IMPORT*/',(root/'import.js').read_text(encoding='utf8')),encoding='utf8')
print(len(rows),'actions,',len(files),'files')
