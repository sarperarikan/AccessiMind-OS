#!/usr/bin/python3
"""Run beside test_shell.py as a standard AccessiMind OS user. No network or app launch."""
from pathlib import Path
import os
import subprocess as sp
import tempfile
import time
from test_shell import PLUGIN, wait_for


def exercise(home):
    processes = []
    speech = home / 'speech'
    turkish = os.environ['LANG'].startswith('tr')
    category = 'Yapay Zeka' if turkish else 'Artificial Intelligence'

    def launch(*args):
        processes.append(sp.Popen(args, stdout=sp.DEVNULL))

    def key(name):
        start = speech.stat().st_size
        sp.run(['xdotool', 'key', name], check=True)
        time.sleep(.35)
        msg = speech.read_bytes()[start:].decode(errors='replace').strip()
        print(name, repr(msg[-180:]), flush=True)
        return msg

    try:
        launch('pulseaudio', '--daemonize=no', '--exit-idle-time=-1', '-n',
               '-L', 'module-native-protocol-unix', '-L', 'module-null-sink')
        launch('marco', '--no-composite')
        launch('/usr/libexec/mate-settings-daemon')
        time.sleep(1)
        launch('/usr/bin/accessimind-reader', '--minimal')
        wait_for(speech.exists, 20)
        launch('mate-panel')
        launch('caja', '--no-default-window', '--force-desktop')
        time.sleep(7)
        key('Insert+Tab')
        msg = key('alt+F1')
        assert ('Uygulamalar' if turkish else 'Applications') in msg
        for _ in range(22):
            if msg.splitlines() and category in msg.splitlines()[-1]:
                break
            msg = key('Down')
        assert category in msg
        assert 'ChatGPT' in key('Right')
        assert 'Gemini' in key('Down')
        assert 'ChatGPT' in key('Up')
        key('Escape')
        key('Escape')
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except sp.TimeoutExpired:
                    p.kill()
                    p.wait()


def main(lang):
    if os.geteuid()==0: raise SystemExit('Use a standard user')
    print(lang,flush=True)
    with tempfile.TemporaryDirectory(prefix='ai-menu-') as tmp:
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
        env=dict(HOME=tmp,XDG_RUNTIME_DIR=tmp,LANG=lang,ACCESSIBILITY_ENABLED='1',XDG_CURRENT_DESKTOP='MATE',DESKTOP_SESSION='mate',NO_AT_BRIDGE='0',PATH='/usr/local/bin:/usr/bin:/bin',PULSE_SERVER='unix:'+tmp+'/pulse/native',AI_MENU_PRIVATE_TEST=tmp)
        result=sp.run(['xvfb-run','-a','dbus-run-session','--','python3',str(Path(__file__).resolve())],cwd=home,env=env,stderr=sp.PIPE)
        if result.returncode: print(result.stderr.decode(errors='replace')[-600:])
        return result.returncode


if __name__=='__main__':
    if os.getenv('AI_MENU_PRIVATE_TEST')==os.getcwd() and Path.cwd().name.startswith('ai-menu-'):
        exercise(Path.cwd())
    else:
        raise SystemExit(any([main(locale) for locale in ('tr_TR.UTF-8','en_US.UTF-8')]))

