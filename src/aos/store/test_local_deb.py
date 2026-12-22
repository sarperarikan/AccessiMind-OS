"""Test package details and the no-install Windows dialog path as an ordinary user."""
import os
from pathlib import Path
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from unittest import TestCase, main
from unittest.mock import patch

import store_backend as backend
from store_bridge import StoreBridge
from local_deb import inspect_deb, stage, staging_path

class LocalTests(TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        control = self.root / "pkg/DEBIAN/control"
        control.parent.mkdir(parents=True)
        control.write_text("Package: screen.test+reader\nVersion: 1.1\nArchitecture: all\n"
                           "Maintainer: Local <test@example.invalid>\nDescription: Fixture\n")
        self.path = self.root / "Örnek dosya.deb"
        subprocess.run(["dpkg-deb", "--build", self.root / "pkg", self.path], check=True,
                       stdout=subprocess.DEVNULL)
        self.digest = inspect_deb(self.path)["sha256"]

    def test_cancellation_and_cleanup(self):
        with patch.dict(os.environ, HOME=str(self.root), LC_ALL='en_US.UTF-8'):
            bridge = StoreBridge(self.root/'.cache/accessimind-os')
            self.addCleanup(bridge.close)
            bridge.listener.settimeout(4)
            with patch.object(Path, 'exists', return_value=True), ThreadPoolExecutor(1) as pool:
                task = pool.submit(backend.install_deb, self.path, self.digest)
                peer = bridge.accept()
                peer.settimeout(4)
                _, request, action, param = bridge.request().split()
                pkg, digest, token = param.split(':')
                self.assertEqual((pkg, digest, action), ('screen.test+reader', self.digest, 'local'))
                self.assertTrue(backend.valid('local', param))
                copy = staging_path(token)
                self.assertEqual(copy.stat().st_mode & 0o777, 0o600)
                bridge.reply('store-result '+request+' cancel')
                self.assertIn('cancelled', task.result(4))
                self.assertFalse(copy.is_file())

    def test_changes_and_invalid_file(self):
        self.path.write_bytes(self.path.read_bytes()+b'!')
        with self.assertRaises(RuntimeError), stage(self.path,self.digest):
            self.fail('changed file forwarded')
        self.path.write_text("not a deb")
        with self.assertRaises(RuntimeError):
            inspect_deb(self.path)

    def test_incompatible_arch(self):
        control = self.root / "pkg/DEBIAN/control"
        control.write_text(control.read_text().replace('Architecture: all','Architecture: arm64'))
        subprocess.run(['dpkg-deb','--build',self.root/'pkg',self.path],check=True,stdout=subprocess.DEVNULL)
        with self.assertRaises(RuntimeError):
            inspect_deb(self.path)

if __name__=='__main__':
    main()
