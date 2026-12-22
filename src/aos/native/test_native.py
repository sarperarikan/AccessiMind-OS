from unittest import TestCase, mock
import preflight as p


class Tests(TestCase):
    def test_resource_profiles(self):
        self.assertTrue(p.lightweight(2, 8192))
        self.assertTrue(p.lightweight(8, 4096))
        self.assertFalse(p.lightweight(8, 16384))
        self.assertFalse(p.lightweight(4, 0))

    def test_disks(self):
        self.assertEqual(p.disks('{"blockdevices":[{"type":"disk","name":"zram0","size":512},{"type":"disk","name":"fd0","size":0}]}'), ([], False))
        self.assertEqual(p.disks(""), ([], False))
        data = '{"blockdevices":[{"name":"nvme0n1","type":"disk","size":536870912000,"children":[{"type":"part","fstype":"BitLocker"}]}]}'
        devices, hint = p.disks(data)
        self.assertTrue(hint)
        self.assertEqual(devices, ["nvme0n1  500.0 GiB, yazılabilir"])

    @mock.patch("preflight.Path.is_dir", return_value=True)
    @mock.patch("preflight.probe", side_effect=["", "Boot0007* Windows Boot Manager"])
    def test_windows(self, probe, efi):
        self.assertIn("Windows önyükleme kaydı bulundu", p.report())

    @mock.patch("preflight.probe", return_value="")
    def test_unknown(self, probe):
        self.assertIn("Windows varlığı doğrulanamadı", p.report())
