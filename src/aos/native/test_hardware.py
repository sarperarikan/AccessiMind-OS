import os
import unittest
from unittest.mock import patch

from hardware import report


class HardwareTests(unittest.TestCase):
    @patch.dict(os.environ, LANG="en_US.UTF-8")
    def test_unbound_candidate_and_virtual_output(self):
        output = {
            "lspci": "0000:00:02.0 VGA [0300]: GPU\n\tKernel driver in use: i915\n"
                     "0000:03:00.0 Network [0280]: Wi-Fi\n\tKernel modules: iwlwifi\n"
                     "0000:04:00.0 Audio [0403]: DAC\n\tKernel driver in use: snd_hda_intel\n"
                     "0000:00:00.0 Bridge [0600]: PCI\n",
            "dpkg-query": "ii \tfirmware-iwlwifi\t1.0\nrc \tfirmware-old\t2\n",
            "pactl": "auto_null\n",
        }
        text = report(lambda tool, *args: output[tool])
        for item in ("i915", "snd_hda_intel", "Wi-Fi", "No driver bound", "firmware-iwlwifi", "Dummy"):
            self.assertIn(item, text)
        self.assertNotIn("Bridge", text)
        self.assertNotIn("firmware-old", text)

    @patch.dict(os.environ, LANG="tr_TR.UTF-8")
    def test_unavailable(self):
        text = report(lambda *args: None)
        self.assertIn("okunamadı", text)
        self.assertNotIn("Sürücü bağlı değil", text)
        self.assertIn("Ses", text)

    @patch.dict(os.environ, LANG="tr_TR.UTF-8")
    def test_empty(self):
        text = report(lambda *args: "")
        self.assertIn("bulunamadı", text)
        self.assertNotIn("None", text)


if __name__ == "__main__":
    unittest.main()
