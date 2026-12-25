"""Run in an isolated Xvfb with python3 -B test_shellkeys.py."""
import os
import subprocess
import time
import unittest
from shellkeys import ShellKeys, SuperTap, GLib, xi, X


class KeyTests(unittest.TestCase):
    def test_chords(self):
        for code in (133, 134):
            for events, expected in [
                    ([code, -code], True), ([code, 50, 42, -42, -50, -code], False),
                    ([50, code, -50, -code], False), ([code, 31, -code, -31], False),
                    ([code, 1, -1, -code], False)]:
                tap = SuperTap({133, 134})
                def feed(value):
                    if abs(value) == 1:
                        kind = xi.RawButtonPress if value > 0 else xi.RawButtonRelease
                    else:
                        kind = xi.RawKeyPress if value > 0 else xi.RawKeyRelease
                    return tap.update(kind, abs(value), 0)
                self.assertEqual(any(feed(v) for v in events), expected)

    @unittest.skipUnless(os.getenv('SHELLKEYS_PRIVATE') == '1', 'private Xvfb only')
    def test_x11(self):
        changes = []
        keys = ShellKeys(changes.append, lambda: changes.append('tap'), changes.append)
        self.addCleanup(keys.close)
        def drain():
            end = time.monotonic() + .15
            while time.monotonic() < end:
                GLib.MainContext.default().iteration(False)
                time.sleep(.002)
        def send(*args):
            subprocess.run(['xdotool', *args], check=True)
            drain()
        desktop, app = [keys.root.create_window(0, 0, 80, 100, 0, X.CopyFromParent)
                        for _ in range(2)]
        for window in (desktop, app):
            window.map()
        keys.watch_dock(desktop.id)
        desktop.set_input_focus(X.RevertToParent, X.CurrentTime)
        keys.d.sync()
        send('key', 'F6', 'shift+F6', 'Super_L+i', 'Super_R+shift+g')
        send('keydown', 'Super_L', 'click', '1', 'keyup', 'Super_L')
        self.assertEqual(changes, [1, -1])
        app.set_input_focus(X.RevertToParent, X.CurrentTime)
        keys.d.sync()
        # xdotool implicitly adds Super_L when Super_R is specified by name.
        send('key', 'F6', 'shift+F6', '133', '134')
        self.assertEqual(changes, [1, -1, 'tap', 'tap'])
        changes.clear()
        send('key', 'Super_L+t', 'Super_L+b', 'Super_L+Escape', 'Super_L+n',
             'Super_L+Shift+t', 'Super_L+Control+n', '133')
        self.assertEqual(changes, ['tasks', 'tray', 'start', 'notifications', 'tap'])
        changes.clear()
        send('key', 'Caps_Lock', 'Num_Lock', 'Super_L+t', 'Super_L+b', 'Num_Lock', 'Caps_Lock')
        self.assertEqual(changes, ['tasks', 'tray'])
        changes.clear()
        subprocess.run(['setxkbmap', '-layout', 'tr', '-variant', 'f'], check=True)
        drain()
        send('key', 'Super_L+t', 'Super_L+b', 'Super_L+n', 'Super_L+Escape')
        self.assertEqual(changes, ['tasks', 'tray', 'notifications', 'start'])


if __name__ == '__main__':
    unittest.main()
