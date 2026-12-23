import unittest
import tempfile
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'core'))
from touchwiz.profiles import Profiles
sys.path.pop(0)

class Assignments(unittest.TestCase):
    def test_override_and_restore(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Profiles(folder)
            p.assign("", "tab", "readFocus")
            p.assign("Firefox", "tab", "disabled")
            self.assertEqual(Profiles(folder).resolve("firefox","tab"), "disabled")
            self.assertEqual(p.resolve("writer","tab"), "readFocus")
            p.assign("firefox","tab","")
            self.assertEqual(Profiles(folder).resolve("Firefox","tab"),"readFocus")
            with self.assertRaises(ValueError):
                p.assign("","tab","unknown")
