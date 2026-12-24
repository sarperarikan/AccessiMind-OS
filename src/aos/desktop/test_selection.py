#!/usr/bin/python3
"""Check real Caja selection and pre_speech, without touching a live session.

Run as a standard user on AccessiMind OS. Speech here is pre-synthesis text.
"""
import os
from pathlib import Path
import shutil
import sys
import subprocess as sp
import tempfile
import time

from test_shell import PLUGIN, wait_for


def exercise(home):
    import pyatspi as at
    processes = []
    speech = home / 'speech'
    tr = os.environ['LANG'].startswith('tr')
    failures = []

    def launch(*args):
        processes.append(sp.Popen(args, stdout=sp.DEVNULL))

    def selection():
        return {name for name in ('Ankara', 'Bursa')
                if at.findDescendant(view, lambda n: n.name == name and
                                     n.getRole() == at.ROLE_TABLE_CELL and
                                     n.getState().contains(at.STATE_SELECTED))}

    def step(key, state, *expected):
        start = speech.stat().st_size
        sp.run(['xdotool', 'key', key], check=True)
        time.sleep(1)
        spoken = speech.read_bytes()[start:].decode(errors='replace').strip()
        actual = selection()
        print(key, sorted(actual), repr(spoken), flush=True)
        if actual != set(state) or not all(word in spoken for word in expected):
            failures.append((key, state, expected))

    try:
        launch('pulseaudio', '--daemonize=no', '--exit-idle-time=-1', '-n',
               '-L', 'module-native-protocol-unix', '-L', 'module-null-sink')
        sp.run(['gsettings', 'set', 'org.mate.caja.preferences',
                'default-folder-viewer', 'list-view'], check=True)
        launch('marco', '--no-composite')
        launch('/usr/libexec/mate-settings-daemon')
        time.sleep(1)
        launch('/usr/bin/accessimind-reader', '--minimal')
        wait_for(speech.exists, 20)
        launch('caja', '--no-desktop', str(home/'Documents'))
        time.sleep(3)
        app = next(app for app in at.Registry.getDesktop(0) if app.name == 'caja')
        view = at.findDescendant(app, lambda node: node.getRole() == at.ROLE_TABLE_CELL
                                 and node.name == 'Ankara')
        while view and view.getRole() not in (at.ROLE_TABLE, at.ROLE_TREE_TABLE):
            view = view.parent
        assert view, 'No accessible file table'
        one = ['Ankara']
        both = one + ['Bursa']
        step('Home', [], 'Ankara', 'seçili değil' if tr else 'not selected')
        step('ctrl+space', one, 'Ankara seçildi' if tr else 'Ankara selected')
        step('shift+Down', both, 'Bursa seçildi' if tr else 'Bursa selected',
             '2 öğe seçili' if tr else '2 selected')
        step('shift+Up', one, 'Bursa seçimden çıkarıldı' if tr else 'Bursa deselected')
        step('ctrl+space', [], 'Ankara seçimden çıkarıldı' if tr else 'Ankara deselected')
        step('ctrl+Down', [], 'Bursa', 'seçili değil' if tr else 'not selected')
        step('ctrl+space', ['Bursa'], 'Bursa seçildi' if tr else 'Bursa selected')
        if failures:
            raise AssertionError(failures)
    finally:
        for p in reversed(processes):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except sp.TimeoutExpired:
                    p.kill()
                    p.wait()


def run(lang):
    print(lang, flush=True)
    with tempfile.TemporaryDirectory(prefix='selection-', dir='/tmp') as tmp:
        home = Path(tmp)
        cfg = home/'.config/linda'
        plugins = cfg/'scratchpad/globalPlugins'
        plugins.mkdir(parents=True)
        (plugins/'speechCheck.py').write_text(PLUGIN)
        if '--installed' not in sys.argv:
            shutil.copyfile(Path(__file__).resolve().parents[1]/'reader/am_selection.py',
                            plugins/'am_selection.py')
        ini = Path('/etc/skel/.config/linda/nvda.ini').read_text().replace(
            'showWelcomeDialogAtStartup = True', 'showWelcomeDialogAtStartup = False')
        if lang.startswith('en'):
            ini = ini.replace('language = tr', 'language = en').replace('voice = tr', 'voice = en-us')
        (cfg/'nvda.ini').write_text(ini+'\n[development]\nenableScratchpadDir = True\n')
        (home/'Desktop').mkdir()
        for name in ('Ankara', 'Bursa'):
            (home/'Documents'/name).mkdir(parents=True)
        env = dict(HOME=tmp, XDG_RUNTIME_DIR=tmp, LANG=lang, ACCESSIBILITY_ENABLED='1',
                   XDG_CURRENT_DESKTOP='MATE', DESKTOP_SESSION='mate', NO_AT_BRIDGE='0',
                   PATH='/usr/local/bin:/usr/bin:/bin', PULSE_SERVER='unix:'+tmp+'/pulse/native',
                   SELECTION_TEST_HOME=tmp)
        result = sp.run(['xvfb-run', '-a', 'dbus-run-session', '--', 'python3',
                         str(Path(__file__).resolve())], cwd=home, env=env, stderr=sp.PIPE)
        if result.returncode:
            print(result.stderr.decode(errors='replace')[-1000:])
        return result.returncode


if __name__ == '__main__':
    if os.geteuid() == 0:
        raise SystemExit('Use a standard user')
    if os.getenv('SELECTION_TEST_HOME') == os.getcwd() and Path.cwd().name.startswith('selection-'):
        exercise(Path.cwd())
    else:
        raise SystemExit(any([run(lang) for lang in ('tr_TR.UTF-8', 'en_US.UTF-8')]))
