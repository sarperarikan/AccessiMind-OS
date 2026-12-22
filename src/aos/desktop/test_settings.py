#!/usr/bin/python3
"""Run as a non-root AccessiMind OS user: python3 test_settings.py.
Uses a private X server, D-Bus, PulseAudio sink, HOME and settings.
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
            if app and app.get_name() not in ('accessimind-reader','linda'):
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
        app = os.environ['APP']
        pos = speech.stat().st_size
        launch(app)
        delay(2)
        print(os.environ["LANG"], app, "open",speech.read_bytes()[pos:].decode(errors="replace")[-300:], flush=True)
        reports = []
        keys = ['Insert+Tab','Down','Tab','Tab','shift+Tab','Insert+Tab']
        if app == 'mate-volume-control':
            keys[2:2] = ['Home','End']
        for key in keys:
            reports.append(step('key',key,pause=.6))
            print("AT-SPI",focused(),flush=True)
        if app == 'accessimind-language':
            step('key','Escape')
            assert not (home/'.config/accessimind-os/language').exists()
        if app == 'mate-volume-control':
            for actual, pct in zip(reports[2:4], (0, 153)):
                expected = f"yüzde {pct}" if os.environ['LANG'].startswith('tr') else f"{pct} percent"
                assert expected in actual, (actual, expected)
        assert any(reports), app+" silent"
        assert any(reports[i] for i in (0,-1)), app+" no focus report"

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
    with tempfile.TemporaryDirectory(prefix='settings-a11y-') as tmp:
        home = Path(tmp)
        cfg = home/'.config/linda'
        plugins = cfg/'scratchpad/globalPlugins'
        plugins.mkdir(parents=True)
        if os.environ.get("TEST_VOLUME_PLUGIN"):
            (plugins/'volumeAccess.py').write_bytes(Path(os.environ["TEST_VOLUME_PLUGIN"]).read_bytes())
        (plugins/'speechCheck.py').write_text(PLUGIN)
        ini = Path('/etc/skel/.config/linda/nvda.ini').read_text()
        (cfg/'nvda.ini').write_text(ini.replace('showWelcomeDialogAtStartup = True',
            'showWelcomeDialogAtStartup = False')+'\n[development]\nenableScratchpadDir = True\n')

        lang = os.environ.get('SETTINGS_LANG','tr_TR.UTF-8')
        if lang.startswith('en'):
            path=cfg/'nvda.ini'
            path.write_text(path.read_text().replace('language = tr','language = en').replace('voice = tr','voice = en'))
        env = dict(APP=app,HOME=tmp, XDG_RUNTIME_DIR=tmp, LANG=lang,

                   ACCESSIBILITY_ENABLED='1', PATH='/usr/local/bin:/usr/bin:/bin',
                   PULSE_SERVER='unix:'+tmp+'/pulse/native')
        result = sp.run(['xvfb-run','-a','dbus-run-session','--','python3',str(Path(__file__).resolve())],
                        cwd=home, env={**env,'SETTINGS_PRIVATE_TEST':tmp},stderr=sp.PIPE)
        if result.returncode:
            print(result.stderr.decode(errors='replace')[-1400:])
            raise SystemExit(str(result.returncode))


if __name__ == '__main__':
    if os.getenv('SETTINGS_PRIVATE_TEST') == os.getcwd() and Path.cwd().name.startswith('settings-a11y-'):
        exercise(Path.cwd())
    else:
        for module in os.environ.get('APPS','accessimind-language,mate-keyboard-properties,mate-volume-control,mate-at-properties,mate-notification-properties').split(','):
            main(module)
