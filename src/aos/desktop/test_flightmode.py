"""Radio fixtures only. No system radio or settings operations."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import flightmode as flight


class SessionTests(unittest.TestCase):
    def test_native_session_ignores_stale_panel_socket(self):
        with patch.dict(flight.os.environ, {}, clear=True), patch.object(flight, 'BRIDGE') as bridge:
            bridge.is_socket.return_value = True
            self.assertFalse(flight._windows())
            flight.os.environ['AM_READER_PULSE'] = 'unix:/tmp/example'
            self.assertTrue(flight._windows())
            bridge.is_socket.return_value = False
            self.assertFalse(flight._windows())


class FlightTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        patches = patch.multiple(flight, RADIOS=self.root,
                                 SAVED=self.root / 'saved.json')
        patches.start()
        self.addCleanup(patches.stop)
        host = patch.object(flight, '_windows', return_value=False)
        self.host = host.start()
        self.addCleanup(host.stop)
        command = patch.object(flight.subprocess, 'run', side_effect=self.execute)
        self.run = command.start()
        self.addCleanup(command.stop)

    def radio(self, number, kind, soft=False, hard=False):
        folder = self.root / ('rfkill' + str(number))
        folder.mkdir()
        for key, value in dict(type=kind, name=kind + str(number),
                               soft=int(soft), hard=int(hard)).items():
            (folder / key).write_text(str(value))
        return folder / 'soft'

    def execute(self, args, **kwargs):
        action, number = args[-2:]
        self.assertIn(action, ('block', 'unblock'))
        (self.root / ('rfkill' + number) / 'soft').write_text(str(int(action == 'block')))

    def test_round_trip(self):
        wifi = self.radio(0, 'wlan')
        bluetooth = self.radio(1, 'bluetooth', soft=True)
        mobile = self.radio(2, 'wwan', hard=True)
        self.assertEqual(flight.state(), 'off')
        self.assertEqual(flight.toggle(), 'on')
        self.assertEqual(wifi.read_text(), '1')
        self.assertEqual(flight.toggle(), 'off')
        self.assertEqual(wifi.read_text(), '0')
        self.assertEqual(bluetooth.read_text(), '1')
        self.assertEqual(mobile.read_text(), '0')
        self.assertEqual(self.run.call_count, 2)

    def test_unavailable_and_hardware_switch(self):
        self.assertEqual(flight.state(), 'unavailable')
        self.radio(4, 'wlan', hard=True)
        self.assertEqual(flight.toggle(), 'unavailable')
        self.run.assert_not_called()

    def test_failure_rolls_back_and_does_not_leave_history(self):
        wifi = self.radio(0, 'wlan')
        self.radio(1, 'bluetooth')
        def deny_second(args, **kwargs):
            if args[-1] == '1':
                raise PermissionError()
            self.execute(args, **kwargs)
        self.run.side_effect = deny_second
        with self.assertRaises(RuntimeError):
            flight.toggle()
        self.assertEqual(wifi.read_text(), '0')
        self.assertFalse(flight.SAVED.exists())

    def test_command_success_without_effect_is_not_success(self):
        self.radio(0, 'wlan')
        self.run.side_effect = None
        with self.assertRaises(RuntimeError):
            flight.toggle()
        self.assertEqual(flight.state(), 'off')

    def test_restore_only_matching_radios(self):
        self.radio(0, 'wlan')
        self.assertEqual(flight.toggle(), 'on')
        (self.root / 'rfkill0' / 'name').write_text('replacement')
        with self.assertRaises(RuntimeError):
            flight.toggle()
        self.assertEqual(self.run.call_count, 1)

    def test_windows_settings_are_not_a_local_toggle(self):
        self.host.return_value = True
        tray = Mock()
        with patch.dict('sys.modules', {'shelltray': tray}):
            self.assertEqual(flight.state(), 'windows')
            tray.request.assert_not_called()
            self.assertEqual(flight.toggle(), 'windows')
            tray.request.assert_called_once_with(flight.BRIDGE, 'airplane')
            tray.request.side_effect = OSError('denied')
            with self.assertRaises(RuntimeError):
                flight.toggle()
        self.run.assert_not_called()


if __name__ == '__main__':
    unittest.main()
