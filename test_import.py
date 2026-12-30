from pathlib import Path
from playwright.sync_api import sync_playwright
import zipfile,sys,io
sys.stdout.reconfigure(encoding="utf-8")
r=Path(__file__).resolve().parent
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page();p.set_default_timeout(4000)
 errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto((r/'index.html').as_uri())
 def load(data,name='autoexec.cfg'):
  p.click('#openImport')
  p.set_input_files('#sourceFiles',dict(name=name,mimeType='application/octet-stream',buffer=data))
  p.wait_for_function("!document.querySelector('#importStatus').textContent.match(/Reading|Choose a file/)")
  print(p.inner_text('#importStatus'))
 def cancel():p.click('#cancelImport')
 def export():
  with p.expect_download() as d:p.click('#save')
  return d.value.path().read_bytes()
 base=export()
 load(base,'quick.zip')
 print(p.inner_text('#importReview')[:300])
 assert p.is_disabled('#applyImport')
 cancel()
 cfg=b'// Example\nbind "r" "+forward"; bind d +moveleft\nbind f +back\nbind g +moveright\nsensitivity "2.5"\ndefault_fov 105\nrate 50000\n_snd_mixahead 0.05\nalias x "say foo;quit"\nbind J x\nexec unknown.cfg\n'
 load(cfg)
 assert p.evaluate('keys[0]')=='W'
 p.click('#applyImport')
 assert p.evaluate('keys.slice(0,4)')==list('RDFG')
 assert p.evaluate('current("sensitivity")')=='2.5'
 out=export()
 with zipfile.ZipFile(io.BytesIO(out)) as z:
  assert not z.testzip()
  assert b'say foo' not in b''.join(z.read(n) for n in z.namelist())
  assert b'"R"' in z.read('tfc/Configurations/Binds/Binds.cfg')
 p.click('#undo')
 assert export()==base
 load(out,'edited.zip')
 p.click('#applyImport')
 assert export()==out
 p.click('#undo')
 load(b'bad','bad.zip')
 assert p.is_disabled('#applyImport')
 cancel()
 load(b'bind h +voicerecord\nbind F1 "say GG"\nbind K "say hi;quit"\npassword secret\nrate -9\nalias run +forward\nbind R run')
 p.check('input[value=Extras]')
 p.check('input[value=Aliases]')
 assert 'secret' not in p.inner_text('#importReview')
 p.click('#applyImport')
 assert p.evaluate("keys[0]")=='R'
 data=export()
 with zipfile.ZipFile(io.BytesIO(data)) as z:
  auto=z.read('tfc/Configurations/Autoexec.cfg')
  assert b'+voicerecord' in auto and b'say GG' in auto and b'quit' not in auto and b'secret' not in auto
 p.click('#undo')
 p.reload()
 load(b'bind r +forward\nsensitivity 3')
 p.uncheck('input[value=Keys]')
 p.click('#applyImport')
 assert p.evaluate("keys[0]")=='W'
 p.reload()
 assert p.evaluate("current('sensitivity')")=='3'
 p.click('#reset');p.click('#accept')
 for src in sys.argv[1:]:
  path=Path(src);load(path.read_bytes(),path.name)
  print(p.inner_text('#importReview')[:300])
  if path.suffix==".cfg":
   p.check('input[value=Extras]')
   print(p.inner_text("#importStatus"))
  p.click('#applyImport')
  print(p.evaluate('keys.slice(0,4)'))
  if not p.is_disabled('#save'):export()
  p.click('#undo')
 assert not errors,errors
 b.close()

