"""Calamares job for UEFI/GPT. Never resize, erase, or reformat existing entries."""
import json
from pathlib import Path
import sys
import uuid
import subprocess

sys.path.insert(0, "/usr/lib/accessimind-desktop")
from dual_guard import inspect, read, require, LINUX

CONFIRM = Path("/run/accessimind-dual/approved")


def append_script(p, guid):
    return (f"start={p['start']}, size={p['sectors']}, type={LINUX}, "
            f"uuid={guid}, name=\"AccessiMind OS\"\n")


def verify_added(before, after, p, guid):
    new = [a for a in after["partitions"] if a["uuid"].lower() == guid.lower()]
    require(len(new) == 1)
    target = new[0]
    require([a for a in after["partitions"] if a != target] == before["partitions"])
    require(all(before[k] == after[k] for k in ("id", "device", "firstlba", "lastlba", "sectorsize")))
    require(target["start"] == p["start"] and target["size"] == p["sectors"]
            and target["type"].upper() == LINUX)
    return target["node"]


def allocate(p):
    disk = p["disk"]
    guid = str(uuid.uuid4())
    before = json.loads(read("sfdisk", "--json", disk))["partitiontable"]
    require(inspect() == p)
    subprocess.run(["sfdisk", "--lock=yes", "--append", "--wipe", "never",
                    "--wipe-partitions", "never", disk], input=append_script(p, guid),
                   text=True, check=True, timeout=45)
    read("udevadm", "settle", "--timeout=10")
    after = json.loads(read("sfdisk", "--json", disk))["partitiontable"]
    node = verify_added(before, after, p, guid)
    require(Path(node).is_block_device() and Path("/dev/disk/by-partuuid", guid).resolve() == Path(node))
    require(read("lsblk", "-ndo", "PARTUUID", node).strip().lower() == guid)
    require(not read("lsblk", "-ndo", "MOUNTPOINTS", node).strip())
    require(not read("wipefs", "-n", "--noheadings", "-o", "TYPE", node).strip())
    subprocess.run(["mkfs.btrfs", "-L", "AccessiMind", node], check=True, timeout=180)
    read("udevadm", "settle", "--timeout=10")
    return node


def pretty_name():
    return "AccessiMind OS • Btrfs + EFI"


def run():
    import libcalamares as cal
    try:
        p = json.loads(CONFIRM.read_text())
        CONFIRM.unlink()
        require(inspect() == p)
        cal.globalstorage.insert("firmwareType", "efi")
        cal.globalstorage.insert("amSecureBoot", p["secure"])
        root = allocate(p)
        parts = []
        for dev, mount, fs in [(root, "/", "btrfs"), (p["esp"], "/boot/efi", "vfat")]:
            ident = read("blkid", "-s", "UUID", "-o", "value", dev).strip()
            require(ident)
            parts.append(dict(device=dev, fs=fs, fsName=fs, uuid=ident, mountPoint=mount,
                              claimed=True))
        cal.globalstorage.insert("partitions", parts)
        cal.globalstorage.insert("efiSystemPartition", "/boot/efi")
        return None
    except Exception as exc:
        cal.utils.debug("AccessiMind: " + str(exc))
        return ("AccessiMind OS", "Disk işlemi durdu. Yeniden denemeden önce bölümleri kontrol edin."
                if "tr" in cal.utils.gettext_languages() else
                "Disk operation stopped. Inspect the partitions before retrying.")
