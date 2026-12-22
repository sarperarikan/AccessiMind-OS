#!/usr/bin/python3
"""Run as a standard user with Xvfb, MATE and AccessiMind Reader installed."""
from pathlib import Path
import os
import subprocess as sp
import tempfile
import time
from test_shell import PLUGIN, wait_for

here = Path(__file__).resolve().parent

def exercise():
    processes = []
    def start(*args):
        processes.append(sp.Popen(args, stdout=sp.DEVNULL))
    def keys(*args):
        sp.run(['xdotool', 'key', *args], check=True)
    tr = os.environ['LANG'].startswith('tr')
    speech = Path('speech')
    try:
        start('pulseaudio','--daemonize=no','--exit-idle-time=-1','-n',
              '-L','module-native-protocol-unix','-L','module-null-sink')
        start('marco','--no-composite')
        start('/usr/libexec/mate-settings-daemon')
        time.sleep(1)
        start('/usr/bin/accessimind-reader','--minimal')
        wait_for(speech.exists,20)
        time.sleep(1)
        sp.run(['setxkbmap', 'tr' if tr else 'us'],check=True)
        for method in ('Super+i','desktop'):
            offset = speech.stat().st_size
            if method == 'desktop':
                sp.run(['gio','launch',str(here/'settings.desktop')],check=True)
            else:
                keys('Super_L+i')
            def spoken():
                return speech.read_bytes()[offset:].decode(errors='replace')
            wait_for(lambda: ('Ara' if tr else 'Search') in spoken())
            keys('Tab')
            wait_for(lambda: ('düğmesi' if tr else 'button') in spoken())
            keys('Insert+Tab')
            wait_for(lambda: ('odaklandı' if tr else 'focused') in spoken())
            print(os.environ['LANG'],method,repr(spoken()[-220:]),flush=True)
            keys('alt+F4')
            time.sleep(1)
    finally:
        for proc in reversed(processes):
            if proc.poll() is None:
                proc.terminate()
                try: proc.wait(timeout=3)
                except sp.TimeoutExpired: proc.kill()

def run(lang):
    with tempfile.TemporaryDirectory(prefix='settings-test-') as tmp:
        cfg=Path(tmp)/'.config/linda'
        plugins=cfg/'scratchpad/globalPlugins'
        plugins.mkdir(parents=True)
        (plugins/'speechCheck.py').write_text(PLUGIN)
        ini=Path('/etc/skel/.config/linda/nvda.ini').read_text().replace('showWelcomeDialogAtStartup = True','showWelcomeDialogAtStartup = False')
        if lang.startswith('en'):
            ini=ini.replace('language = tr','language = en').replace('voice = tr','voice = en-us')
        (cfg/'nvda.ini').write_text(ini+'\n[development]\nenableScratchpadDir = True\n')
        env=dict(HOME=tmp,XDG_RUNTIME_DIR=tmp,LANG=lang,ACCESSIBILITY_ENABLED='1',XDG_CURRENT_DESKTOP='MATE',DESKTOP_SESSION='mate',NO_AT_BRIDGE='0',PATH='/usr/local/bin:/usr/bin:/bin',PULSE_SERVER='unix:'+tmp+'/pulse/native',SETTINGS_TEST=tmp)
        result=sp.run(['xvfb-run','-a','dbus-run-session','--','python3',str(Path(__file__).resolve())],cwd=tmp,env=env,stderr=sp.PIPE)
        if result.returncode:
            print(result.stderr.decode(errors='replace')[-1100:])
            raise SystemExit(result.returncode)

if __name__=='__main__':
    if os.geteuid()==0: raise SystemExit('Standard user required')
    if os.getenv('SETTINGS_TEST')==os.getcwd() and Path.cwd().name.startswith('settings-test-'):
        exercise()
    else:
        for lang in ('tr_TR.UTF-8','en_US.UTF-8'): run(lang)
