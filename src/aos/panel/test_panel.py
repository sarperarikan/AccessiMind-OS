"""Host-only checks. Never launches Linux or receives real keyboard input."""
import ast
import runpy
import tempfile
import zipfile
from pathlib import Path
from unittest import TestCase, main

ROOT = Path(__file__).resolve().parent

class PanelTests(TestCase):
    def test_source(self):
        for script in ('am-desktop','am-broker'):
            ast.parse((ROOT/'session'/script).read_text(encoding='utf8'))
        for path in [*ROOT.glob('*.cs'),*ROOT.glob('*.ps1'),*(ROOT/'session').glob('*')]:
            text = path.read_text(encoding='utf8')
            for old in ('AccessiMind-R4','coconut-',':74','accessimind-linux-r4'):
                self.assertNotIn(old,text)

    def test_broker_disarmed(self):
        # Exercise the actual broker parser with synthetic chunks and a mock XTEST endpoint.
        tree = ast.parse((ROOT/'session/am-broker').read_text(encoding='utf8'))
        parser = next(n for n in ast.walk(tree) if isinstance(n,ast.For) and
                      isinstance(n.target,ast.Name) and n.target.id=='raw')
        fragment=compile(ast.Module(body=[parser],type_ignores=[]),'am-broker','exec')
        events=[]
        ctx=dict(captured=False,direct=False,set_mouse=lambda on: events.append(('mouse',on)) or True,emit=lambda *a: events.append(a),release=lambda: events.append('release'))
        for lines in ([b'd133',b'capture'],[b'd133',b'u133',b'release',b'd42'],[b'u42']):
            ctx['lines']=lines
            exec(fragment,ctx)
        self.assertEqual(events, [('mouse',True),(133,True),(133,False),'release'])
        self.assertFalse(ctx['captured'])
        events.clear()
        ctx.update(set_mouse=lambda on: False, lines=[b'capture',b'd42'],print=events.append)
        exec(fragment,ctx)
        self.assertFalse(ctx['captured'])
        self.assertEqual(events, ['POINTER_ERROR'])
        events.clear()
        ctx.update(set_mouse=lambda on: events.append(('mouse',on)) or True,pointer_event=events.append,
                   lines=[b'p 1 1 9 9',b'capture-pointer',b'p 7 8 20 20',b'm 1 1',b'release',b'm 2 1'])
        exec(fragment,ctx)
        self.assertEqual(events, [('mouse',False),'p 7 8 20 20','m 1 1','release',('mouse',True)])
        events.clear()
        ctx.update(lines=[b'capture-pointer',b'release',b'release',b'd42',b'm 1 1'])
        exec(fragment,ctx)
        self.assertEqual(events, [('mouse',False),'release',('mouse',True),'release'])

        events.clear()
        ctx.update(lines=[b'pointer-only', b'd42', b'p 5 5 10 10', b'm 1 1', b'pointer-off', b'm 1 0', b'd42'])
        exec(fragment,ctx)
        self.assertEqual(events, [('mouse',False),'p 5 5 10 10','m 1 1','release',('mouse',True)])
        events.clear()
        ctx.update(lines=[b'pointer-only',b'pointer-only',b'capture-pointer',b'pointer-off',b'd42',b'm 2 1',b'release'])
        exec(fragment,ctx)
        self.assertEqual(events, [('mouse',False),(42,True),'m 2 1','release',('mouse',True)])
        events.clear()
        ctx.update(set_mouse=lambda on: False, lines=[b'pointer-only',b'd42',b'm 2 1'])
        exec(fragment,ctx)
        self.assertEqual(events, ['POINTER_ERROR'])

    def test_packaging(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/'aos/panel/package.py'
            source.parent.mkdir(parents=True)
            source.write_bytes((ROOT/'package.py').read_bytes())
            folder=root/'AccessiMind OS'
            files=['AccessiMindOS.exe','OllamaBridge.exe','Probe.ps1','Start.ps1','Kullanim.txt',
                   'System.tar.gz','System.tar.gz.sha256','Legal/NOTICE.txt']
            for name in files+['Personal.tar','IbmHost.exe','Startup.txt','Settings/Startup.txt','Settings/Support-reader.txt','Settings/Audio.txt','Shared/user.txt','System/ext4.vhdx','DesktopCpus.txt']:
                path=folder/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(b'test')
            for name in ("Chrome.ps1", "install.sh", "README.md"):
                path=root/"aos"/"chrome"/name
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(b"test")
                files.append("Chrome/"+name)
            from unittest.mock import patch
            with patch('sys.argv',[str(source)]):
                runpy.run_path(str(source))
            with zipfile.ZipFile(root/'AccessiMind-OS-1-Windows-x64.zip') as archive:
                self.assertEqual(sorted(archive.namelist()),sorted('AccessiMind OS/'+name for name in files))

            import hashlib
            pin=hashlib.sha256(b'test').hexdigest()
            (source.parent/'Personal.cs').write_text(f'Digest = "{pin}"')
            with patch('sys.argv',[str(source),'--personal']):
                runpy.run_path(str(source))
            with zipfile.ZipFile(root/'AccessiMind-OS-1-Personal-Windows-x64.zip') as archive:
                self.assertEqual(sorted(archive.namelist()),sorted('AccessiMind OS/'+name for name in files+['Personal.tar','IbmHost.exe']))
            (folder/'Personal.tar').write_bytes(b'bad archive')
            with patch('sys.argv',[str(source),'--personal']), self.assertRaises(ValueError):
                runpy.run_path(str(source))

if __name__ == '__main__':
    main()
