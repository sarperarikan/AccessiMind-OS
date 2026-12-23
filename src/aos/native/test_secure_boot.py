import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import secure_boot as sb


class SecureTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.efi = self.base/"efi"
        self.vars = self.efi/"efivars"
        self.vars.mkdir(parents=True)
        (self.efi/"fw_platform_size").write_text("64\n")
        self.lock = self.base/"lockdown"
        self.lock.write_text("none [integrity] confidentiality")
        self.secure = self.vars/("SecureBoot-"+sb.GUID)
        self.secure.write_bytes(bytes(4)+b"\x01")
        (self.vars/("SetupMode-"+sb.GUID)).write_bytes(bytes(5))

    def state(self):
        return sb.state(self.efi, self.lock)

    def test_state(self):
        self.assertTrue(self.state())
        self.secure.write_bytes(bytes(5))
        self.assertFalse(self.state())
        self.secure.write_bytes(bytes(4)+b"\x02")
        with self.assertRaises(ValueError):
            self.state()
        self.secure.unlink()
        with self.assertRaises(ValueError):
            self.state()

    def test_unsupported_or_unverified(self):
        for file, data in [(self.efi/"fw_platform_size", b"32"),
                           (self.lock, b"[none] integrity confidentiality"),
                           (self.vars/("SetupMode-"+sb.GUID), bytes(4)+b"\x01")]:
            old = file.read_bytes()
            file.write_bytes(data)
            with self.assertRaises(ValueError):
                self.state()
            file.write_bytes(old)

    def test_pins_reject_modified(self):
        with self.assertRaises(ValueError):
            sb.verified("shimx64.efi", b"invalid")

    def test_esp_publish(self):
        microsoft = self.efi/"EFI/Microsoft/Boot"
        microsoft.mkdir(parents=True)
        marker = microsoft/"bootmgfw.efi"
        marker.write_bytes(b"windows")
        payload = {"shimx64.efi": b"shim", "grub.cfg": b"cfg"}
        sb.publish(self.efi, payload)
        self.assertEqual(marker.read_bytes(), b"windows")
        self.assertFalse((self.efi/"EFI/BOOT").exists())
        with self.assertRaises(FileExistsError):
            sb.publish(self.efi, payload)
        self.assertEqual(marker.read_bytes(), b"windows")

    def test_precheck_stops_on_conflict_or_low_space(self):
        with patch.object(sb, "payload", return_value={}), patch.object(sb, "verified"), \
             patch.object(Path, "read_bytes", return_value=b"test"):
            with patch.object(sb.subprocess, "check_output", return_value="  2 000 000 bytes free"):
                with self.assertRaisesRegex(ValueError, "esp_space"):
                    sb.precheck("/test")
            with patch.object(sb.subprocess, "check_output", return_value="  20 000 000 bytes free"), \
                 patch.object(sb, "probe", return_value="::/EFI/ACCESSIMINDOS/"):
                with self.assertRaisesRegex(ValueError, "conflict"):
                    sb.precheck("/test")

    def test_install_registers_only_shim(self):
        root = self.base/"target"
        esp = root/"boot/efi"
        windows = esp/"EFI/Microsoft/Boot/bootmgfw.efi"
        windows.parent.mkdir(parents=True)
        windows.write_bytes(b"windows")
        (root/"etc/default/grub.d").mkdir(parents=True)
        (root/"boot"/sb.KERNEL).write_bytes(b"test")
        (root/"boot"/sb.KERNEL.replace("vmlinuz-", "initrd.img-")).touch()
        ident = "12345678-abcd-4234-9567-123456789abc"
        parts = [dict(mountPoint="/", uuid=ident), dict(mountPoint="/boot/efi", device="/dev/vda1")]
        def update(cmd):
            self.assertEqual(cmd, ["/usr/sbin/update-grub"])
            (root/"boot/grub/grub.cfg").write_text("linux /@/boot/"+sb.KERNEL)
        responses = ["/dev/vda1", ident, "", "/@/boot/grub", "vda", "1", "", r"File(\EFI\AccessiMindOS\shimx64.efi)"]
        with patch.object(sb, "probe", side_effect=responses) as call, \
             patch.object(sb, "state", return_value=True), patch.object(sb, "verified"), \
             patch.object(sb, "payload", return_value={"shimx64.efi": b"shim"}):
            with self.assertRaisesRegex(ValueError, "mount"):
                sb.install(root, parts, False, update)
            call.assert_not_called()
            sb.install(root, parts, True, update)
            self.assertEqual(call.call_args_list[-2].args,
                 ("efibootmgr", "--create", "--disk", "/dev/vda", "--part", "1", "--label",
                  "AccessiMind OS", "--loader", r"\EFI\AccessiMindOS\shimx64.efi"))
        self.assertEqual(windows.read_bytes(), b"windows")
        self.assertIn(ident, (esp/"EFI/AccessiMindOS/grub.cfg").read_text())

    def test_redirect(self):
        ident = "12345678-abcd-4234-9567-123456789abc"
        cfg = sb.redirect(ident, "/@/boot/grub").decode()
        self.assertIn(ident, cfg)
        self.assertIn("/@/boot/grub", cfg)
        self.assertIn("configfile", cfg)
        with self.assertRaises(ValueError):
            sb.redirect(ident, "/@/boot/grub\nreboot")
        with self.assertRaises(ValueError):
            sb.redirect("", "/boot/grub")


if __name__ == "__main__":
    unittest.main()
