#!/usr/bin/python3
"""Check ordinary keyboard and repeated shortcut access to the Turkish task field."""
from pathlib import Path
import os
import subprocess as sp
import tempfile
import time
from test_offline import PLUGIN, wait_for

def exercise(home):
    processes = []
    speech = home / 'speech'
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
        cfg=home/'.config/opendive'
        cfg.mkdir(exist_ok=True)
        (cfg/'settings.json').write_text('{"firstRunCompleted":true,"offlineDemo":true,"alwaysListen":false,"liveProvider":"none"}')
        launch('/usr/bin/accessimind-opendive')
        time.sleep(4)
        startup=key('Insert+Tab')
        launch('pluma')
        time.sleep(2)
        def task(msg):
            return 'Görev' in msg and 'yazı alanı' in msg

        def app():
            return sp.check_output(['xdotool','getwindowfocus','getwindowname'],text=True).strip()

        def type_check(sample):
            sp.run(['xdotool','type','--delay','80',sample],check=True)
            key('ctrl+a')
            key('ctrl+c')
            result=sp.run(['xclip','-selection','clipboard','-o'],text=True,capture_output=True,timeout=4)
            key('BackSpace')
            return result.stdout==sample

        checks={'startup':task(startup)}
        sp.run(['xdotool','search','--onlyvisible','--class','pluma','windowactivate','--sync'],check=True,timeout=4)
        time.sleep(.6)
        print('Before Alt+Tab',app(),flush=True)
        assert 'Pluma' in app()
        key('alt+Tab')
        time.sleep(.6)
        print('Alt+Tab window',app(),flush=True)
        checks['Alt+Tab']=False
        if 'opendive' in app().lower():
            checks['Alt+Tab']=task(key('Insert+Tab')) and type_check('Deneme')
            key('Tab')
            key('F6')
            checks['F6']=task(key('Insert+Tab'))
            if 'Ayarlar' in key('Tab'):
                key('Return')
                time.sleep(2)
                key('Escape')
                time.sleep(.9)
                checks['settings return']=task(key('Insert+Tab'))
            else:
                checks['settings return']=False
        sp.run(['xdotool','search','--onlyvisible','--class','pluma','windowactivate','--sync'],check=True,timeout=4)
        launch('/usr/bin/accessimind-opendive')
        time.sleep(2)
        checks['second launch']=task(key('Insert+Tab')) and type_check('Metin')
        for attempt in range(2):
            sp.run(['xdotool','search','--onlyvisible','--class','pluma','windowactivate','--sync'],check=True,timeout=4)
            time.sleep(.5)
            key('ctrl+shift+space')
            time.sleep(.7)
            checks['shortcut'+str(attempt)]=task(key('Insert+Tab')) and type_check(['Kalem','Kitap'][attempt])
        print(checks,flush=True)
        assert all(checks.values()), checks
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
    sp.run(['dpkg-query','-W','accessimind-opendive'],check=True)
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
        if result.returncode: print(result.stderr.decode(errors='replace')[-2600:])
        return result.returncode


if __name__=='__main__':
    if os.getenv('AI_MENU_PRIVATE_TEST')==os.getcwd() and Path.cwd().name.startswith('ai-menu-'):
        exercise(Path.cwd())
    else:
        raise SystemExit(main('tr_TR.UTF-8'))

