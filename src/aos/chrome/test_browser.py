#!/usr/bin/python3
"""Run as a non-root AccessiMind OS user: python3 test_browser.py.
Uses a private X server, D-Bus, PulseAudio sink, HOME and Chrome profile.
Speech evidence is pre_speech text, not a hardware or audibility check.
"""
import os
from pathlib import Path
import subprocess as sp
import tempfile
import time

PAGE = """<!doctype html><html lang="tr"><meta charset="utf-8">
<title>Tarayıcı denemesi</title>
<h1>Kitaplık</h1><h2>Öneriler</h2><a href="#kitap">Katalog</a>
<label for="kitap">Kitap adı</label><input id="kitap">
<button>Ara</button></html>"""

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
    def key(keys):
        sp.run(['xdotool', 'key', '--clearmodifiers', keys], check=True)
        time.sleep(1)
    def walk(node):
        yield node
        for i in range(node.get_child_count()):
            child = node.get_child_at_index(i)
            if child:
                yield from walk(child)
    def tree():
        return list(walk(Atspi.get_desktop(0)))
    def focused():
        return [(n.get_role_name(), n.get_name()) for n in tree()
                if n.get_state_set().contains(Atspi.StateType.FOCUSED)]
    def heading():
        return any(n.get_role() == Atspi.Role.HEADING and n.get_name() == 'Kitaplık' for n in tree())
    try:
        launch('pulseaudio', '--daemonize=no', '--exit-idle-time=-1', '-n',
               '-L', 'module-native-protocol-unix', '-L', 'module-null-sink')
        launch('marco', '--no-composite')
        time.sleep(1)
        launch('/usr/bin/accessimind-reader', '--minimal')
        wait_for(speech.exists, 15)
        launch('/usr/bin/accessimind-chrome','--user-data-dir='+str(home/'profile'),
               '--no-first-run', '--no-default-browser-check', '--disable-background-networking',
               (home/'test.html').as_uri())
        wait_for(heading, 20)
        time.sleep(2)
        print('AT-SPI heading Kitaplık; speech', speech.read_text()[-300:],flush=True)
        missed = []
        start = speech.stat().st_size
        key('h')
        spoken = speech.read_bytes()[start:].decode(errors='replace')
        print('h', spoken, flush=True)
        if 'Öneriler' not in spoken:
            missed.append('h heading')
        key('ctrl+Home')
        for keys, name in [('Tab','Katalog'), ('Tab','Kitap adı'), ('Tab','Ara'),
                           ('shift+Tab','Kitap adı'), ('ctrl+l', None)]:
            start = speech.stat().st_size
            key(keys)
            focus = focused()
            spoken = speech.read_bytes()[start:].decode(errors='replace')
            print(keys,focus,spoken[:300],flush=True)
            if name:
                passed = any(n == name for _, n in focus) and name in spoken
            else:
                passed = ('entry','Adres ve arama çubuğu') in focus and 'Adres ve arama çubuğu' in spoken
            if not passed:
                missed.append(keys + ' ' + str(name))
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


def main():
    if os.geteuid() == 0:
        raise SystemExit('Use a standard user')
    with tempfile.TemporaryDirectory(prefix='chrome-a11y-') as tmp:
        home = Path(tmp)
        cfg = home/'.config/linda'
        plugins = cfg/'scratchpad/globalPlugins'
        plugins.mkdir(parents=True)
        (plugins/'speechCheck.py').write_text(PLUGIN)
        ini = Path('/etc/skel/.config/linda/nvda.ini').read_text()
        (cfg/'nvda.ini').write_text(ini.replace('showWelcomeDialogAtStartup = True',
            'showWelcomeDialogAtStartup = False')+'\n[development]\nenableScratchpadDir = True\n')
        (home/'test.html').write_text(PAGE)
        env = dict(HOME=tmp, XDG_RUNTIME_DIR=tmp, LANG='tr_TR.UTF-8',
                   ACCESSIBILITY_ENABLED='1', PATH='/usr/local/bin:/usr/bin:/bin',
                   PULSE_SERVER='unix:'+tmp+'/pulse/native')
        result = sp.run(['xvfb-run','-a','dbus-run-session','--','python3',str(Path(__file__).resolve())],
                        cwd=home, env={**env,'CHROME_PRIVATE_TEST':tmp},stderr=sp.PIPE)
        if result.returncode:
            print(result.stderr.decode(errors='replace')[-1400:])
            raise SystemExit(result.returncode)


if __name__ == '__main__':
    if os.getenv('CHROME_PRIVATE_TEST') == os.getcwd() and Path.cwd().name.startswith('chrome-a11y-'):
        exercise(Path.cwd())
    else:
        main()
