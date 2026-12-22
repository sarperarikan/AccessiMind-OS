"""Run under xvfb-run with GTK3, without a real desktop session."""
import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
import socket
import threading

import shelltray as tray


class Tests(unittest.TestCase):
    def test_volume(self):
        self.assertEqual(tray.volume("Volume: left: 1234 / 72% / -3 dB, right: 567 / 62%"), 72)
        self.assertIsNone(tray.volume(""))
        self.assertEqual(tray.volume("front-left: 75000 / 114%"), 114)

    def test_bridge(self):
        with tempfile.TemporaryDirectory() as folder, socket.socket(socket.AF_UNIX) as server:
            path = Path(folder) / "hardware.sock"
            server.bind(str(path))
            server.listen()
            received = []

            def respond():
                with server.accept()[0] as peer:
                    received.append(peer.recv(32))
                    peer.sendall(b"ok\n")

            thread = threading.Thread(target=respond, daemon=True)
            thread.start()
            tray.request(path, "wifi")
            thread.join(1)
            self.assertEqual(received, [b"wifi\n"])
            with self.assertRaises(ValueError):
                tray.request(path, "wifi\nnetwork")

    @patch.object(tray.Tray, "_refresh", return_value=True)
    def test_labels(self, refresh):
        for tr in (True, False):
            area = tray.Tray(tr)
            area.show_all()
            area._update((65, False, 48))
            labels = [b.get_accessible().get_name() for b in area.buttons]
            self.assertEqual(len(labels), 5)
            self.assertIn("65", labels[0])
            self.assertIn("Wi-Fi", labels[1])
            self.assertIn("Bluetooth", labels[2])
            self.assertIn("48", labels[3])
            self.assertIn("Saat" if tr else "Clock", labels[4])
            self.assertTrue(all(b.get_can_focus() for b in area.buttons))
            area._update((65, True, None))
            self.assertEqual(len(area.buttons), 4)
            self.assertIn("Sessiz" if tr else "Muted", area.buttons[0].get_accessible().get_name())
            area.destroy()


if __name__ == "__main__":
    unittest.main()
