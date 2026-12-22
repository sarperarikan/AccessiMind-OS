import runpy
import unittest
from pathlib import Path
from unittest.mock import patch

mod = runpy.run_path(str(Path(__file__).with_name("boot-speech.py")))

class SpeechTest(unittest.TestCase):
    def test_locale(self):
        prompt = mod["prompt"]
        self.assertEqual(prompt("locales=en_US.UTF-8", "tr")[0], "en-us")
        self.assertIn("kurulum", prompt("accessimind.mode=install locales=tr_TR.UTF-8", "en")[1])
        self.assertIn("installation", prompt("accessimind.mode=install", "en_US.UTF-8")[1])
        self.assertIn("Masaüstü", prompt("", "tr_TR.UTF-8")[1])

    def test_devices(self):
        pcm = "00-03: HDMI : playback 1\n01-00: Mic : capture 1\n02-00: Analog : playback 1"
        self.assertEqual(mod["devices"](pcm),["plughw:2,0","plughw:0,3"])

    def test_silent(self):
        main=mod["main"]
        with patch.dict(main.__globals__,read=lambda path: "accessimind.speech=0"),patch("subprocess.check_output") as speak:
            main()
            speak.assert_not_called()

    def test_no_hardware(self):
        main=mod["main"]
        with patch.dict(main.__globals__,read=lambda path: ""),patch("subprocess.check_output"),patch("time.sleep") as sleep,patch("subprocess.run") as play:
            main()
            play.assert_not_called()
            self.assertLessEqual(sleep.call_count,8)

if __name__=="__main__":
    unittest.main()
