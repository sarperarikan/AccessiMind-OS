#!/usr/bin/python3
"""Run python3 test_notification_service.py to start a private session bus."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

if __name__ == '__main__' and not os.getenv('AM_NOTIFICATION_PRIVATE'):
    with tempfile.TemporaryDirectory() as home:
        sys.exit(subprocess.call(['dbus-run-session', '--', sys.executable, __file__],
                                 env=dict(PATH='/usr/bin:/bin', HOME=home,
                                          AM_NOTIFICATION_PRIVATE=home,
                                          XDG_CONFIG_HOME=home, XDG_RUNTIME_DIR=home)))

from notification_service import Gio, GLib, NAME, PATH, NotificationService


@unittest.skipUnless(os.getenv('AM_NOTIFICATION_PRIVATE') == os.getenv('HOME') and
                     os.getenv('AM_NOTIFICATION_PRIVATE'), 'Run this file directly')
class TestService(unittest.TestCase):
    def setUp(self):
        self.events = []
        self.popups = []
        self.changes = []
        self.service = NotificationService(lambda: self.changes.append(True), self.popups.append)
        self.service.set_focus(False)
        self.service.set_muted('Test', False)
        self.service.start()
        self.addCleanup(self.service.stop)
        self.wait(lambda: self.service.available)
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        sub = self.bus.signal_subscribe(None, NAME, None, PATH, None, Gio.DBusSignalFlags.NONE,
                                        lambda b, s, p, i, n, a: self.events.append((n, a.unpack())))
        self.addCleanup(self.bus.signal_unsubscribe, sub)

    def wait(self, check):
        import time
        end = time.monotonic() + 3
        while not check():
            self.assertLess(time.monotonic(), end, self.events)
            GLib.MainContext.default().iteration(False)
            time.sleep(.001)

    def call(self, method, args=None):
        results = []
        self.bus.call(NAME, PATH, NAME, method, args, None, Gio.DBusCallFlags.NONE, 2000,
                      None, lambda conn, result: results.append(result))
        self.wait(lambda: results)
        return self.bus.call_finish(results[0]).unpack()

    def notify(self, replace=0, timeout=0, **hints):
        return self.call('Notify', GLib.Variant('(susssasa{sv}i)', (
            'Test', replace, '', 'Secret', '<b>Hi</b><br/>A &amp; B',
            ['default', 'Open', 'reply', 'Reply'], hints, timeout)))[0]

    def test_protocol(self):
        self.assertIn('actions', self.call('GetCapabilities')[0])
        self.assertEqual(self.call('GetServerInformation')[-1], '1.2')
        first = self.notify(timeout=100)
        self.assertEqual(self.popups[0].body, 'Hi\nA & B')
        self.assertEqual(first, self.notify(first, resident=GLib.Variant('b', True)))
        self.assertFalse(self.popups[0].active)
        self.assertEqual(len(self.service.history), 1)
        self.assertFalse(self.service.invoke(first, 'bogus'))
        self.assertTrue(self.service.invoke(first, 'reply'))
        self.assertTrue(self.service.history[0].active)
        self.call('CloseNotification', GLib.Variant('(u)', (first,)))
        self.wait(lambda: len(self.events) >= 2)
        self.assertEqual(self.events, [('ActionInvoked', (first, 'reply')),
                                       ('NotificationClosed', (first, 3))])
        with self.assertRaises(GLib.Error):
            self.call('CloseNotification', GLib.Variant('(u)', (first,)))
        second = self.notify(first, transient=GLib.Variant('b', True))
        self.assertNotEqual(first, second)
        self.assertTrue(self.service.invoke(second))
        self.wait(lambda: len(self.events) >= 4)
        self.assertEqual(self.events[2:], [('ActionInvoked', (second, 'default')),
                                           ('NotificationClosed', (second, 2))])
        self.assertEqual(len(self.service.history), 1)

    def test_timeout_and_history(self):
        first = self.notify(timeout=30)
        self.wait(lambda: self.events)
        self.assertEqual(self.events, [('NotificationClosed', (first, 1))])
        self.assertFalse(self.service.history[0].active)
        self.assertFalse(self.service.invoke(first))
        second = self.notify()
        self.service.mark_read(second)
        self.assertFalse(self.service.history[1].read)
        self.service.mark_read()
        self.assertTrue(all(item.read for item in self.service.history))
        self.service.dismiss(second)
        self.service.remove(first)
        self.assertEqual(len(self.service.history), 1)
        for i in range(101):
            self.service._notify('Test', 0, '', str(i), '', [], {}, -1)
        self.assertEqual(len(self.service.history), 100)
        self.assertEqual(self.service.history[-1].summary, '1')
        self.service.clear()
        self.assertFalse(self.service.history)

    def test_settings(self):
        self.service.set_muted('Test', True)
        self.notify()
        self.service.set_muted('Test', False)
        self.service.set_focus(True)
        self.notify()
        self.assertEqual(self.popups, [])
        self.assertEqual(len(self.service.history), 2)
        self.service.set_muted('Test', True)
        fresh = NotificationService(lambda: None, lambda item: None)
        self.assertTrue(fresh.focus)
        self.assertEqual(fresh.muted, {'Test'})
        self.assertFalse(fresh.history)
        self.assertNotIn('Secret', Path(fresh._settings).read_text())
        self.assertTrue(self.changes)


if __name__ == '__main__':
    unittest.main()
