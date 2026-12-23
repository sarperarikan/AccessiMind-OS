import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

spec = importlib.util.spec_from_file_location("dual", Path(__file__).with_name("dual-boot.py"))
dual = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dual)
GUID = "12345678-aaaa-bbbb-cccc-123456789012"
BOOT = f"Boot000A* Windows Boot Manager\tHD(1,GPT,{GUID},0x800,0x1000)/File(\\EFI\\Microsoft\\Boot\\bootmgfw.efi)WINDOWS\n"


class Boot(unittest.TestCase):
    def test_detection(self):
        self.assertEqual(dual.windows_entry(BOOT, GUID.upper()), "000A")
        for case in [BOOT*2, BOOT.replace("*"," "), BOOT.replace(GUID,"bad"), BOOT.replace("bootmgfw","x"),
                     "BootNext: 0002\n"+BOOT, BOOT.replace("HD(", "CD("), ""]:
            self.assertIsNone(dual.windows_entry(case, GUID))

    def test_settings(self):
        self.assertEqual(dual.settings("", "LANG=en_US.UTF-8"), ("en",0,30,True))
        self.assertEqual(dual.settings("language=tr\ndefault=windows\nenabled=no\ntimeout=1", ""), ("tr",1,15,False))

    def test_menu(self):
        for keys, expected in [([None],(1,"tr")), (["next","\r"],(0,"tr")), (["4","s","r","2"],(1,"en")), (["1"],(0,"tr"))]:
            speech = Mock()
            with patch("builtins.print"):
                self.assertEqual(dual.choose(speech, lambda wait: keys.pop(0), "tr", 1, 30), expected)
            speech.say.assert_called()

    @patch.object(dual,"LAST")
    @patch.object(dual,"run")
    @patch.object(dual,"detect")
    def test_request(self, detect, run, last):
        detect.return_value = None
        with self.assertRaises(RuntimeError):
            dual.request("000A")
        run.assert_not_called()
        detect.return_value = "000A"
        run.return_value = "BootNext: 000B"
        with self.assertRaises(RuntimeError):
            dual.request("000A")
        self.assertEqual(run.call_count, 2)
        run.return_value = "BootNext: 000A\nBootOrder: 0001,000A"
        dual.request("000A")
        run.assert_any_call(dual.EFI, "--bootnext", "000A")
        run.assert_called_with("/usr/bin/systemctl","--no-block","reboot")


if __name__ == "__main__":
    unittest.main()
