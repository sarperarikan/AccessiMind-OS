# SPDX-License-Identifier: GPL-2.0-or-later
import json
from pathlib import Path
import socket
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "core"))
from touchwiz.bridge import Bridge
from touchwiz.recognizer import Recognizer
sys.path.pop(0)


@unittest.skipUnless(sys.platform.startswith('linux'), 'Linux socket test')
class RelayTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "touchwiz.sock"
        self.pad = Bridge(self.path)
        self.addCleanup(self.pad.close)
        self.sender = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        self.addCleanup(self.sender.close)

    def send(self, seq, contacts):
        data = json.dumps(dict(contacts=contacts, seq=seq, time=1000+40*seq, aspect=.6))
        self.sender.sendto(data.encode(), str(self.path))

    def test_rotor(self):
        self.send(0, [[0,.3,.5],[1,.6,.5]])
        self.send(1, [[0,.3,.5],[1,.6,.9]])
        self.send(2, [])
        rec = Recognizer()
        self.assertEqual([rec.feed(f,self.pad.aspect,f.timestamp) for f in self.pad.read()],
                         [None,None,"nextType"])
        self.pad.close()
        self.assertFalse(self.path.exists())

    def test_broken_sequence(self):
        self.send(1, [[1,.1,.2]])
        self.send(3, [[1,.5,.2]])
        self.send(4, [])
        self.assertIn(None, self.pad.read())
        self.send(5, [[1,1.1,.1]])
        self.assertIn(None, self.pad.read())
        self.sender.sendto(b'{"cancel":true}',str(self.path))
        self.assertIn(None, self.pad.read())
