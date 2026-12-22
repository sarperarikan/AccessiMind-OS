"""Run under Linux. Isolate socket tests from audio and desktop startup."""
import contextlib
import io
from pathlib import Path
import selectors
import socket
import tempfile
import unittest

panel = Path(__file__).resolve().parent
source = (panel/'session/am-broker').read_text(encoding='utf-8')
compile(source, 'am-broker', 'exec')
exec(source.split('tmp = tempfile.')[0])


@unittest.skipUnless(hasattr(socket, 'SO_PEERCRED'), 'Linux peer credentials required')
class BridgeTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.sel = selectors.DefaultSelector()
        self.addCleanup(self.sel.close)
        self.bridge = HardwareBridge(Path(folder.name), self.sel)
        self.addCleanup(self.bridge.close)
        self.assertEqual(self.bridge.path.stat().st_mode & 0o777, 0o600)

    def poll(self):
        msg = io.StringIO()
        with contextlib.redirect_stdout(msg):
            self.bridge.poll([key.fileobj for key,_ in self.sel.select(.1)])
        return msg.getvalue()

    def connect(self):
        peer = socket.socket(socket.AF_UNIX)
        self.addCleanup(peer.close)
        peer.settimeout(.5)
        peer.connect(str(self.bridge.path))
        self.poll()
        return peer

    def test_pages_and_replies(self):
        windows = (panel/'Desktop.cs').read_text(encoding='utf-8')
        handler = windows.split("async void OpenHardware(", 1)[1].split("async void ApproveStore(", 1)[0]
        self.assertNotIn("MessageBox", handler)
        self.assertIn("ProcessStartInfo(uri)", handler)
        self.assertIn("default: WriteCommand", handler)
        self.assertEqual(handler.count('uri="ms-settings:'),len(self.bridge.pages))
        for page in self.bridge.pages:
            self.assertIn('case "'+page.decode()+'": uri="ms-settings:', windows)
            for reply in ('ok', 'failed', 'denied', 'busy'):
                peer = self.connect()
                peer.sendall(page+b'\n')
                self.assertEqual(self.poll(), f'HARDWARE {self.bridge.token} {page.decode()}\n')
                self.bridge.reply(f'hardware-result {self.bridge.token} {reply}')
                self.assertEqual(peer.recv(20), (reply+'\n').encode())

    def test_reject(self):
        for value in (b'other\n', b'wifi\nnetwork\n', b'\xff\n', b'x'*12):
            peer = self.connect()
            peer.sendall(value)
            self.assertFalse(self.poll())
            self.assertEqual(peer.recv(20), b'failed\n')

    def test_busy_fragmented_stale_expired(self):
        peer = self.connect()
        peer.sendall(b'blu')
        self.assertFalse(self.poll())
        self.assertEqual(self.connect().recv(20), b'busy\n')
        peer.sendall(b'etooth\n')
        self.assertIn(' bluetooth\n', self.poll())
        self.bridge.reply('hardware-result stale ok')
        self.assertIsNotNone(self.bridge.pending)
        self.bridge.deadline = 0
        self.bridge.poll([])
        self.assertEqual(peer.recv(20), b'failed\n')


if __name__ == '__main__':
    unittest.main()
