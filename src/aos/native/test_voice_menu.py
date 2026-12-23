"""Keyboard, locale and non-destructive routing checks for the voice menu."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import Mock

menu = runpy.run_path(str(Path(__file__).with_name("voice-menu.py")))

class TestBoot(unittest.TestCase):
    def choose(self, keys):
        speech = Mock()
        speech.cycle.return_value = 2
        with contextlib.redirect_stdout(io.StringIO()):
            result = menu["choose"](speech, iter(keys).__next__)
        return result, speech

    def test_no_implicit_selection(self):
        for keys in ([], ["4", "s", "r", "", " ", "x", "next"]):
            with self.assertRaises(StopIteration):
                self.choose(keys)

    def test_english_and_output(self):
        result,speech = self.choose(["4","next","r","s","\r"])
        self.assertEqual(result, ("en",1))
        speech.cycle.assert_called_once()
        self.assertEqual([x.args[1] for x in speech.say.call_args_list],
                         ["tr","en","en","en","en"])

    def test_keys(self):
        for key,expected in [(b"\x1b[A","prev"),(b"\x1bOB","next"),(b"R","r"),(b"S","s")]:
            r,w=os.pipe()
            try:
                os.write(w,key)
                self.assertEqual(menu["key"](r),expected)
            finally:
                os.close(w)
                os.close(r)
        self.assertEqual(self.choose(["next","prev","\r"])[0],("tr",0))
        self.assertEqual(self.choose(["next","1"])[0],("tr",0))
        self.assertEqual(self.choose(["2"])[0],("tr",1))

    def test_parameters(self):
        cmd=Path(__file__).with_name("boot-voice.cfg").read_text()
        cmd=next(x for x in cmd.splitlines() if x.startswith("linux ")).split(" ",2)[2]
        for language,locale,layout,mode in [("en","en_US","us","install"),("tr","tr_TR","tr","live")]:
            out=menu["command_line"](cmd+" nomodeset",language,mode=="install")
            self.assertEqual(out.count("locales="),1)
            for option in ["locales="+locale+".UTF-8","keyboard-layouts="+layout,"boot=live",
                           "nomodeset","accessimind.mode="+mode,"username=liveuser"]:
                self.assertIn(option,out.split())

if __name__=="__main__":
    unittest.main()
