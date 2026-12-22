"""No package or network operations. Exercise the panel handshake in a temporary home."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
import socket
import os
import store_backend as backend
from store_bridge import StoreBridge

class StoreTests(TestCase):
    def test_restricted_catalog(self):
        self.assertEqual(len(backend.ROWS), len(backend.PACKAGES))
        for name in backend.PACKAGES:
            self.assertRegex(name, '^[a-z0-9][a-z0-9-]{0,58}$')
        for pkg in ('apt', 'mate-desktop', 'orca', 'firefox-esr', 'libreoffice', 'accessimind-reader'):
            self.assertFalse(backend.valid('remove', pkg))
        self.assertFalse(backend.valid('upgrade', 'index'))

    def test_transactions(self):
        with TemporaryDirectory() as path, patch.dict(os.environ, HOME=path, LC_ALL='en_US.UTF-8'):
            bridge=StoreBridge(Path.home()/'.cache/accessimind-os')
            bridge.listener.settimeout(3)
            self.addCleanup(bridge.close)
            with patch.object(Path,'exists',return_value=True), ThreadPoolExecutor(max_workers=1) as pool:
                for action, pkg, status, word in [('refresh','index','ok','refreshed'),
                                                   ('install','mate-calc','ok','installed'),
                                                   ('remove','mate-calc','cancel','cancelled')]:
                    task=pool.submit(backend.transact, pkg, action)
                    peer=bridge.accept()
                    peer.settimeout(3)
                    request=bridge.request()
                    prefix,token,op,package=request.split()
                    self.assertEqual((prefix,op,package), ('STORE', action,pkg))
                    self.assertRegex(token,'^[a-f0-9]{24}$')
                    bridge.reply('store-result stale ok')
                    self.assertIsNotNone(bridge.pending)
                    with socket.socket(socket.AF_UNIX) as other:
                        other.settimeout(2)
                        other.connect(str(bridge.path))
                        self.assertIsNone(bridge.accept())
                        self.assertEqual(other.recv(64), b'busy')
                    bridge.reply('store-result '+token+' '+status)
                    self.assertIn(word,task.result(2))

if __name__=='__main__':
    main()
