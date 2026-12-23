import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"core"))
from touchwiz.guide import chapters
from touchwiz.profiles import GESTURES, ACTIONS
sys.path.pop(0)


class GuideTests(unittest.TestCase):
    def test_bilingual(self):
        for i in (0,1):
            parts = chapters(bool(i))
            self.assertEqual(len(parts),5)
            body = "\n".join(a+" "+b for a,b in parts)
            for chord in ("Insert+Shift+Alt+J","Insert+Shift+Alt+W","Alt+Shift+G","Shift+G"):
                self.assertIn(chord,body)
            for key,value in GESTURES.items():
                self.assertIn(value[i]+" — "+ACTIONS[key][i],body)
            self.assertNotIn(("dokunmatik","touchpad")[i],body.lower())
