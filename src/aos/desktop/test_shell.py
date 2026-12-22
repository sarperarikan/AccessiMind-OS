#!/usr/bin/python3
"""Run as a non-root AccessiMind OS user: python3 test_shell.py.
Uses a private X server, D-Bus, PulseAudio sink, HOME and MATE profile.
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
    processes = []
    def launch(*args):
        processes.append(sp.Popen(args, stdout=sp.DEVNULL))
    speech = home / 'speech'
    missing = []
    lang = 0 if os.environ['LANG'].startswith('tr') else 1
    expected = {
        'desktop': ('Masaüstü', 'Desktop'),
        'apps': ('Uygulamalar', 'Applications'),
        'apps arrow': ('alt menü', 'subMenu'),
        'run': ('yazı alanı', 'edit'),
        'run tab': ('onay kutusu', 'check box'),
        'files': ('liste', 'list'),
        'file first': ('Ankara', 'Ankara'),
        'file next': ('Bursa', 'Bursa'),
        'location': ('Konum', 'Location'),
        'cancel': ('Bursa', 'Bursa'),
        'settings': ('Ara', 'Search'),
        'settings tab': ('düğmesi', 'button'),
        'settings focus': ('odaklandı', 'focused'),
        'terminal focus': ('uçbirim odaklandı', 'terminal focused'),
        'panels': ('Paneller ve menüler', 'Panels and menus'),
        'panel next': ('Yerler', 'Places'),
        'panels close': ('Masaüstü', 'Desktop'),
    }
    def step(label, *keys, app=None):
        start = speech.stat().st_size
        if app: launch(*app)
        if keys: sp.run(['xdotool', 'key', *keys], check=True)
        time.sleep(2 if app else .85)
        window=sp.run(['xdotool','getwindowfocus','getwindowname'],capture_output=True,text=True).stdout.strip()
        msg=speech.read_bytes()[start:].decode(errors='replace').strip()
        print(label, window[:50], repr(msg.split(' reader@')[0][-220:]), flush=True)
        if label in expected and expected[label][lang] not in msg:
            missing.append((label, expected[label][lang]))
    try:
        launch('pulseaudio','--daemonize=no','--exit-idle-time=-1','-n','-L','module-native-protocol-unix','-L','module-null-sink')
        sp.run(['gsettings','set','org.mate.Marco.global-keybindings','panel-run-dialog','<Mod4>r'],check=True)
        launch('marco','--no-composite')
        launch('/usr/libexec/mate-settings-daemon')
        time.sleep(1)
        launch('/usr/bin/accessimind-reader','--minimal')
        wait_for(speech.exists, 20)
        launch('mate-panel')
        launch('caja','--no-default-window','--force-desktop')
        time.sleep(4)
        step('desktop','Insert+Tab')
        step('apps','alt+F1')
        step('apps arrow','Down')
        step('apps close','Escape','Escape')
        step('run','Super_L+r')
        step('run tab','Tab')
        step('run close','Escape')
        step('files',app=['caja',str(home/'Documents')])
        step('file first','Home')
        step('file next','Right')
        step('location','ctrl+l')
        step('cancel','Escape')
        step('close','alt+F4')
        step('settings',app=['mate-control-center'])
        step('settings tab','Tab')
        step('settings focus','Insert+Tab')
        step('close','alt+F4')
        step('terminal','ctrl+alt+t')
        time.sleep(1.5)
        step('terminal focus','Insert+Tab')
        step('close','alt+F4')
        step('panels','Insert+alt+p')
        step('panel next','Down')
        step('panels close','Escape')
        print('Missing speech:',missing,flush=True)
        if missing: raise SystemExit(1)
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
                try: p.wait(timeout=3)
                except sp.TimeoutExpired: p.kill()


def main(lang):
    if os.geteuid()==0: raise SystemExit('Use a standard user')
    print(lang,flush=True)
    with tempfile.TemporaryDirectory(prefix='shell-a11y-') as tmp:
        home=Path(tmp)
        cfg=home/'.config/linda'
        plugins=cfg/'scratchpad/globalPlugins'
        plugins.mkdir(parents=True)
        (plugins/'speechCheck.py').write_text(PLUGIN)
        ini=Path('/etc/skel/.config/linda/nvda.ini').read_text().replace('showWelcomeDialogAtStartup = True','showWelcomeDialogAtStartup = False')
        if lang.startswith('en'):
            ini=ini.replace('language = tr','language = en').replace('voice = tr','voice = en-us')
        (cfg/'nvda.ini').write_text(ini+'\n[development]\nenableScratchpadDir = True\n')
        (home/'Desktop').mkdir()
        (home/'Documents').mkdir()
        for name in ['Ankara','Bursa']:
            (home/'Documents'/name).mkdir()
        env=dict(HOME=tmp,XDG_RUNTIME_DIR=tmp,LANG=lang,ACCESSIBILITY_ENABLED='1',XDG_CURRENT_DESKTOP='MATE',DESKTOP_SESSION='mate',NO_AT_BRIDGE='0',PATH='/usr/local/bin:/usr/bin:/bin',PULSE_SERVER='unix:'+tmp+'/pulse/native',SHELL_PRIVATE_TEST=tmp)
        result=sp.run(['xvfb-run','-a','dbus-run-session','--','python3',str(Path(__file__).resolve())],cwd=home,env=env,stderr=sp.PIPE)
        if result.returncode: print(result.stderr.decode(errors='replace')[-600:])
        return result.returncode


if __name__=='__main__':
    if os.getenv('SHELL_PRIVATE_TEST')==os.getcwd() and Path.cwd().name.startswith('shell-a11y-'):
        exercise(Path.cwd())
    else:
        raise SystemExit(any([main(locale) for locale in ('tr_TR.UTF-8','en_US.UTF-8')]))
