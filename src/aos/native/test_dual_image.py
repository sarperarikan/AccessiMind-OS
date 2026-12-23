"""Exercise the Linux planner on temporary sparse GPT images without loop devices.

Run under Linux with python3 -B test_dual_image.py -v. No elevated rights needed.
The append is a test-only simulation, not an installer or filesystem test.
"""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import dual_guard

from dual_guard import free_regions, plan


SFDISK = shutil.which("sfdisk", path="/usr/sbin:/sbin:/usr/bin:/bin")
MIB = 2048  # 512-byte logical sectors
GIB = 1024 * MIB
ESP = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
MSR = "E3C9E316-0B5C-4DB8-817D-F92DF00215AE"
DATA = "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7"
RECOVERY = "DE94BBA4-06D1-4D40-A16A-BFD50179D6AC"
LINUX = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"


@unittest.skipUnless(SFDISK, "Requires util-linux sfdisk")
class DualImage(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.image = Path(temp.name) / "synthetic.img"
        with self.image.open("xb") as stream:
            stream.truncate(128 * GIB * 512)

    def disk(self, *flags, script=None):
        self.assertTrue(self.image.is_file() and not self.image.is_symlink())
        return subprocess.run([SFDISK, *flags, str(self.image)], check=True,
                              text=True, input=script, capture_output=True, timeout=15).stdout

    def snapshot(self):
        return json.loads(self.disk("--json"))

    def windows(self, gap):
        self.disk(script=f"""label: gpt
start={MIB}, size={260*MIB}, type={ESP}
start={261*MIB}, size={16*MIB}, type={MSR}
start={277*MIB}, size={125*GIB-277*MIB-gap}, type={DATA}
start={125*GIB}, size={GIB}, type={RECOVERY}
start={126*GIB}, size={GIB}, type={RECOVERY}
""")
        return self.snapshot()

    def test_no_usable_space(self):
        self.assertEqual(free_regions(self.windows(0)), [])

    def test_multiple_internal_disks_block_before_sfdisk(self):
        inventory = {"blockdevices": [
            {"name": name, "type": "disk", "ro": False, "rm": False, "tran": "nvme"}
            for name in ("/dev/nvme0n1", "/dev/nvme1n1")]}
        with patch.object(Path, "is_file", return_value=True), \
                patch.object(dual_guard.secure_boot, "state", return_value=True), \
                patch.object(dual_guard, "read", return_value=json.dumps(inventory)) as probe:
            with self.assertRaisesRegex(ValueError, "disk"):
                dual_guard.inspect()
            self.assertEqual(probe.call_count, 1)
            self.assertEqual(probe.call_args.args[0], "lsblk")

    def test_windows_identity_and_rejections(self):
        image = self.windows(48 * GIB)
        table = image["partitiontable"]
        esp, _, windows = table["partitions"][:3]
        fs = {esp["node"]: "vfat", windows["node"]: "ntfs"}
        boot = (f'Boot000A* Windows Boot Manager\tHD(1,GPT,{esp["uuid"].lower()},'
                r'0x800,0x82000)/File(\EFI\Microsoft\Boot\bootmgfw.efi)WINDOWS...')
        result = plan(image, boot, fs)
        self.assertEqual(result["disk"], table["device"])
        self.assertEqual(result["esp"], esp["node"])
        self.assertEqual((result["start"], result["mib"]), (77 * GIB, 49152))
        for kind in ("BitLocker", "bitlocker", None, "ext4"):
            with self.subTest(fstype=kind), self.assertRaises(ValueError):
                plan(image, boot, {**fs, windows["node"]: kind})
        for bad in ("", boot + "\n" + boot, boot.replace("A*", "A "),
                    boot.replace("bootmgfw", "other"), boot.replace(".efi)", ".efi.bak)"),
                    boot.replace(esp["uuid"].lower(), windows["uuid"].lower())):
            with self.subTest(entry=bad), self.assertRaises(ValueError):
                plan(image, bad, fs)
        with self.assertRaises(ValueError):
            plan(image, boot, {**fs, esp["node"]: "ntfs"})
        split = copy.deepcopy(image)
        split["partitiontable"]["partitions"].pop(0)
        with self.assertRaises(ValueError):
            plan(split, boot, fs)
        self.assertEqual(image, self.snapshot())

    def test_below_threshold(self):
        self.assertEqual(free_regions(self.windows(32 * GIB - MIB)), [])

    def test_threshold(self):
        self.assertEqual(free_regions(self.windows(32 * GIB)), [(93 * GIB, 32 * GIB)])

    def test_fragmented_space(self):
        self.windows(48 * GIB)
        self.disk("--append", script=f"start={100*GIB}, size={2*GIB}, type={DATA}\n")
        self.assertEqual(free_regions(self.snapshot()), [])

    def test_unaligned_windows_end(self):
        image = self.windows(48 * GIB)
        image["partitiontable"]["partitions"][2]["size"] += 1
        self.assertEqual(free_regions(image), [(77 * GIB + MIB, 48 * GIB - MIB)])

    def test_4k_snapshot(self):
        image = self.windows(48 * GIB)
        table = image["partitiontable"]
        table["sectorsize"] = 4096
        table["firstlba"] //= 8
        table["lastlba"] //= 8
        for part in table["partitions"]:
            part["start"] //= 8
            part["size"] //= 8
        self.assertEqual(free_regions(image), [(77 * GIB // 8, 48 * GIB // 8)])

    def test_reject_overlap(self):
        image = self.windows(48 * GIB)
        image["partitiontable"]["partitions"][3]["start"] = 32 * GIB
        with self.assertRaises(ValueError):
            free_regions(image)

    def test_preserve_windows_partitions(self):
        before = self.windows(48 * GIB)
        parts = copy.deepcopy(before["partitiontable"]["partitions"])
        sentinels = {}
        with self.image.open("r+b") as stream:
            for part in parts:
                for lba in (part["start"], part["start"] + part["size"] - 1):
                    sentinels[lba] = part["uuid"].encode("ascii")
                    stream.seek(lba * 512)
                    stream.write(sentinels[lba])
        regions = free_regions(before)
        self.assertEqual(regions, [(77 * GIB, 48 * GIB)])
        self.assertEqual(self.snapshot(), before)
        start, size = regions[0]
        from dual_job import append_script, verify_added
        import uuid
        guid = str(uuid.uuid4())
        chosen = dict(start=start, sectors=size)
        self.disk("--append", "--wipe", "never", "--wipe-partitions", "never", script=append_script(chosen, guid))
        verify_added(before["partitiontable"], self.snapshot()["partitiontable"], chosen, guid)
        with self.assertRaises(ValueError):
            verify_added(before["partitiontable"], self.snapshot()["partitiontable"], dict(start=0, sectors=size), guid)
        after = self.snapshot()
        self.assertEqual(after["partitiontable"]["id"], before["partitiontable"]["id"])
        self.assertEqual(after["partitiontable"]["partitions"][:5], parts)
        self.assertEqual(free_regions(after), [])
        with self.image.open("rb") as stream:
            for lba, marker in sentinels.items():
                stream.seek(lba * 512)
                self.assertEqual(stream.read(len(marker)), marker)


if __name__ == "__main__":
    unittest.main()
