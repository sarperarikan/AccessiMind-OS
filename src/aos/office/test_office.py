#!/usr/bin/python3
"""Run as a non-root AccessiMind OS user: python3 test_office.py.
Uses a private X server, D-Bus, PulseAudio sink, HOME and Office profile.
Set APPS=writer,calc MENU_PAUSE=17 OFFICE_PLUGIN=/path/to/officeFocus.py
and OFFICE_LANG=tr_TR.UTF-8 or en_US.UTF-8 to exercise candidate menu behavior.
Speech evidence is pre_speech text, not a hardware or audibility check.
"""
import os
from pathlib import Path
import subprocess as sp
import tempfile
import time

PLUGIN = """from pathlib import Path
import globalPluginHandler
from speech.extensions import pre_speech
class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        pre_speech.register(self.capture)
        Path.home().joinpath('speech').touch()
    def capture(self, speechSequence):
        with Path.home().joinpath('speech').open('a') as stream:
            print(' '.join(item for item in speechSequence if isinstance(item,str)),file=stream)
"""

def wait_for(check, timeout=8):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = check()
        if result:
            return result
        time.sleep(.2)
    raise AssertionError(check.__name__)


def exercise(home):
    import gi
    gi.require_version('Atspi', '2.0')
    from gi.repository import Atspi
    Atspi.init()
    processes = []
    def launch(*args):
        processes.append(sp.Popen(args, stdout=sp.DEVNULL))
    speech = home / 'speech'
    from gi.repository import GLib
    import signal

    def focused():
        found=[]
        def descend(node, depth):
            if depth > 15 or not node: return
            states = node.get_state_set()
            role = node.get_role_name()
            if states.contains(Atspi.StateType.FOCUSED):
                found.append((role, node.get_name()))
            if depth > 2 and not states.contains(Atspi.StateType.SHOWING): return
            if role in ('table','tree table','list','table cell'): return
            for i in range(min(80,node.get_child_count())):
                descend(node.get_child_at_index(i),depth+1)
        root = Atspi.get_desktop(0)
        for i in range(root.get_child_count()):
            app = root.get_child_at_index(i)
            if app and 'soffice' in app.get_name().lower():
                descend(app,0)
        return found
    def delay(seconds):
        ctx = GLib.MainContext.default()
        deadline = time.monotonic()+seconds
        while time.monotonic()<deadline:
            for _ in range(32):
                if not ctx.iteration(False): break
            time.sleep(.01)
    def step(*args, pause=.75):

        start = speech.stat().st_size
        sp.run(['xdotool',*args],check=True)
        delay(pause)
        text = speech.read_bytes()[start:].decode(errors='replace').strip()

        print(' '.join(args),repr(text[:380]),flush=True)
        return text
    try:
        launch('pulseaudio', '--daemonize=no', '--exit-idle-time=-1', '-n',
               '-L', 'module-native-protocol-unix', '-L', 'module-null-sink')
        launch('marco', '--no-composite')
        time.sleep(1)
        launch('/usr/bin/accessimind-reader', '--minimal')
        wait_for(speech.exists, 15)
        missed = []
        launcher = os.environ.get('OFFICE','/usr/bin/accessimind-office')
        for app in os.environ['APPS'].split(','):
    
            start = speech.stat().st_size
            proc = sp.Popen([launcher,'-env:UserInstallation='+(home/app).as_uri(),'--'+app,
                             '--nologo','--norestore'],stdout=sp.DEVNULL,start_new_session=True)
            try:
                deadline = time.monotonic()+20
                while speech.stat().st_size==start and time.monotonic()<deadline:
                    delay(.3)
                delay(1.5)
                print(os.environ['LANG'], app,  speech.read_bytes()[start:].decode(errors='replace')[-450:],flush=True)
                if app=='base':
                    step('key','Tab')
                    step('key','shift+Tab')
                    if not step('key','Insert+Tab'):
                        missed.append(app+' focus report')
                    print('Base focus',focused(),flush=True)
                    continue
                for i in range(2):
                    step('key','Escape')
                if app == 'writer':
                    step('type','--delay','140','Ankara', pause=1.2)
                    step('key','Return',pause=1.4)
                    if 'Ankara' not in step('key','Up',pause=1.5) and 'Ankara' not in step('key','Insert+Up'):
                        missed.append('Writer paragraph')
                elif app == 'calc':
                    step('type','--delay','140','123', pause=1.2)
                    step('key','Return',pause=1.4)
                    if '123' not in step('key','Up',pause=1.5) and '123' not in step('key','Insert+Tab'):
                        missed.append('Calc value')
                    if 'B1' not in step('key','Right',pause=1.5):
                        missed.append('Calc B1')
                elif app == 'impress':
                    step('key','Tab')
                    step('key','F2')
                    step('type','--delay','140','Ankara', pause=1.2)
                    step('key','Escape')
                    step('key','Tab')
                    step('key','shift+Tab')
                    if 'Ankara' not in step('key','Insert+Tab'):
                        missed.append('Impress title')
                else:
                    step('key','F6')
                    if not step('key','Insert+Tab'):
                        missed.append(app+' focus report')
                print('AT-SPI focus',focused(),flush=True)
                if not step('key','F10', pause=1.2):
                    missed.append(app+' menu')
                menu = step('key','Down')
                if app in ('writer','calc'):
                    if ('Yeni' if os.environ['LANG'].startswith('tr') else 'New') not in menu:
                        missed.append(app+' localized New submenu')
                    delay(float(os.environ.get('MENU_PAUSE','0')))
                step('key','Escape','Escape',pause=2)
                result = step('key','Insert+Tab')
                expected = {'writer':'Ankara','calc':'B1'}.get(app)
                if expected and (expected not in result or 'ekran dÃ„Â±Ã…Å¸Ã„Â±' in result or 'off screen' in result):
                    missed.append(app+' menu focus recovery')
                if 'ekran dÃ„Â±Ã…Å¸Ã„Â±' in result or 'off screen' in result:
                    step('key','F6')
                    step('key','shift+F6')
                    step('key','Insert+Tab')
            finally:
                try:
                    os.killpg(proc.pid, signal.SIGTERM)
                    proc.wait(timeout=5)
                except ProcessLookupError:
                    pass
                delay(.5)
        assert not missed, missed
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except sp.TimeoutExpired:
                    p.kill()
                    p.wait()


def main(app):
    if os.geteuid() == 0:
        raise SystemExit('Use a standard user')
    with tempfile.TemporaryDirectory(prefix='office-a11y-') as tmp:
        home = Path(tmp)
        cfg = home/'.config/linda'
        plugins = cfg/'scratchpad/globalPlugins'
        plugins.mkdir(parents=True)
        (plugins/'speechCheck.py').write_text(PLUGIN)
        if candidate := os.getenv('OFFICE_PLUGIN'):
            (plugins/'officeFocus.py').write_bytes(Path(candidate).read_bytes())
        ini = Path('/etc/skel/.config/linda/nvda.ini').read_text()
        (cfg/'nvda.ini').write_text(ini.replace('showWelcomeDialogAtStartup = True',
            'showWelcomeDialogAtStartup = False')+'\n[development]\nenableScratchpadDir = True\n')

        lang = os.environ.get('OFFICE_LANG','tr_TR.UTF-8')
        if lang.startswith('en'):
            path=cfg/'nvda.ini'
            path.write_text(path.read_text().replace('language = tr','language = en').replace('voice = tr','voice = en'))
        env = dict(APPS=app, MENU_PAUSE=os.getenv("MENU_PAUSE","0"),HOME=tmp, XDG_RUNTIME_DIR=tmp, LANG=lang,
                   OFFICE=os.environ.get('OFFICE','/usr/bin/accessimind-office'),SAL_USE_VCLPLUGIN='gtk3',
                   ACCESSIBILITY_ENABLED='1', PATH='/usr/local/bin:/usr/bin:/bin',
                   PULSE_SERVER='unix:'+tmp+'/pulse/native')
        result = sp.run(['xvfb-run','-a','dbus-run-session','--','python3',str(Path(__file__).resolve())],
                        cwd=home, env={**env,'OFFICE_PRIVATE_TEST':tmp},stderr=sp.PIPE)
        if result.returncode:
            print(result.stderr.decode(errors='replace')[-1400:])
            raise SystemExit(str(result.returncode))


if __name__ == '__main__':
    if os.getenv('OFFICE_PRIVATE_TEST') == os.getcwd() and Path.cwd().name.startswith('office-a11y-'):
        exercise(Path.cwd())
    else:
        for module in os.environ.get('APPS','writer,calc,impress,draw,math,base').split(','):
            main(module)
