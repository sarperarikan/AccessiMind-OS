"""Isolated GTK workflow, without network or installation access."""
import os, tempfile, shutil, time
from pathlib import Path
import subprocess as sp

HOOK = """from pathlib import Path
import globalPluginHandler
from speech.extensions import pre_speech
class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        pre_speech.register(self.capture)
        Path.home().joinpath('spoken').touch()
    def capture(self,speechSequence):
        with Path.home().joinpath('spoken').open('a') as out:
            print(' '.join(x for x in speechSequence if isinstance(x,str)),file=out)
"""
def run():
    processes=[]
    def launch(*args):
        processes.append(sp.Popen(args,stdout=sp.DEVNULL))
    try:
        launch('pulseaudio','--daemonize=no','--exit-idle-time=-1','-n','-L','module-native-protocol-unix','-L','module-null-sink')
        launch('marco','--no-composite')
        time.sleep(.9)
        launch('/usr/bin/accessimind-reader','--minimal')
        spoken=Path('spoken')
        for _ in range(120):
            if spoken.exists():break
            time.sleep(.2)
        assert spoken.exists()
        time.sleep(1)
        launch('python3','./accessimind-store',str(Path('fixture.deb').resolve()))
        expected='Vazgeç' if os.getenv('LANG').startswith('tr') else 'Cancel'
        for _ in range(90):
            if expected in spoken.read_text():break
            time.sleep(.2)
        time.sleep(.5)
        out=spoken.read_text()
        print(os.environ['LANG'],out[-1200:],flush=True)
        assert expected in out and 'screen-reader-test' in out
    finally:
        for p in reversed(processes):
            p.terminate()
            try:p.wait(timeout=3)
            except sp.TimeoutExpired:p.kill()

def test(locale):
    with tempfile.TemporaryDirectory(prefix='store-check-') as d:
        root=Path(d)
        for name in ('accessimind-store','store_backend.py','repositories.py','local_deb.py','catalog.txt'):
            shutil.copy(Path('/usr/lib/accessimind-store')/name,root/name)
        with (root/'store_backend.py').open('a') as out:
            out.write("\ndef disabled(*a):raise RuntimeError('No transactions during test')\ntransact=install_deb=refresh=disabled\n")
        cfg=root/'.config/linda'
        folder=cfg/'scratchpad/globalPlugins'
        folder.mkdir(parents=True)
        (folder/'testSpeech.py').write_text(HOOK)
        ini=Path('/etc/skel/.config/linda/nvda.ini').read_text().replace('showWelcomeDialogAtStartup = True','showWelcomeDialogAtStartup = False')
        if locale.startswith('en'):
            ini=ini.replace('language = tr','language = en').replace('voice = tr','voice = en-us')
        (cfg/'nvda.ini').write_text(ini+'\n[development]\nenableScratchpadDir = True\n')
        control=root/'fixture/DEBIAN/control'
        control.parent.mkdir(parents=True)
        control.write_text('Package: screen-reader-test\nVersion: 1.0\nArchitecture: all\nMaintainer: Test <test@example.invalid>\nDescription: Test\n')
        sp.run(['dpkg-deb','--build','fixture','fixture.deb'],cwd=d,check=True)
        env=dict(HOME=d,LANG=locale,XDG_RUNTIME_DIR=d,PATH='/usr/bin:/bin',ACCESSIBILITY_ENABLED='1',PULSE_SERVER='unix:'+d+'/pulse/native',TEST_DEB_HOME=d)
        r=sp.run(['xvfb-run','-a','dbus-run-session','--','python3',str(Path(__file__).resolve())],cwd=d,env=env,stderr=sp.PIPE)
        if r.returncode:
            print(r.stderr.decode(errors='replace')[-500:])
            raise SystemExit(1)

if __name__=='__main__':
    if not os.getuid():raise SystemExit(1)
    if os.getenv('TEST_DEB_HOME')==os.getcwd() and Path.cwd().name.startswith('store-check-'):
        run()
    else:
        for lang in ('tr_TR.UTF-8','en_US.UTF-8'):test(lang)
