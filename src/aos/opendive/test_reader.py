#!/usr/bin/python3
"""Run as ordinary user in a private X11 session with no provider keys."""
from pathlib import Path
import os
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
        time.sleep(5)
        key('alt+F1')
        for _ in range(18):
            if category in key('Down'): break
        assert 'ChatGPT' in key('Right')
        assert 'Gemini' in key('Down')
        assert 'opendive' in key('Down').lower()
        key('Return')
        time.sleep(6)
        print(speech.read_text()[-550:],flush=True)
        print(sp.run(['xdotool','search','--onlyvisible','--name','.*','getwindowname','%@'],capture_output=True,text=True).stdout[-300:],flush=True)
        key('Insert+Tab')
        key('Down')
        key('Tab')
        key('Shift+Tab')
        key('Right')
        key('Right')
        key('Tab')
        assert 'Gemini' in speech.read_text()
        assert 'OpenAI' in speech.read_text()
        assert 'Ollama' in speech.read_text()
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
        if result.returncode: print(result.stderr.decode(errors='replace')[-1600:])
        return result.returncode


if __name__=='__main__':
    if os.getenv('AI_MENU_PRIVATE_TEST')==os.getcwd() and Path.cwd().name.startswith('ai-menu-'):
        exercise(Path.cwd())
    else:
        raise SystemExit(any([main(locale) for locale in ('tr_TR.UTF-8','en_US.UTF-8')]))

