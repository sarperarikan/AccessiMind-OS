"""Read-only GPT planner. Refuse ambiguity, never resize an existing partition."""
import hashlib
import json
import re
import subprocess
import sys
sys.path.insert(0, "/usr/lib/accessimind-desktop")
import secure_boot
from pathlib import Path

ESP = "C12A7328-F81F-11D2-BA4B-00A0C93EC93B"
MSR = "E3C9E316-0B5C-4DB8-817D-F92DF00215AE"
DATA = "EBD0A0A2-B9E5-4433-87C0-68B6B72699C7"
RECOVERY = "DE94BBA4-06D1-4D40-A16A-BFD50179D6AC"
LINUX = "0FC63DAF-8483-4772-8E79-3D69D8477DE4"


def require(ok, reason="layout"):
    if not ok:
        raise ValueError(reason)


def free_regions(snapshot):
    t = snapshot["partitiontable"]
    b = t["sectorsize"]
    require(t["label"] == "gpt" and t["unit"] == "sectors" and b in (512, 4096))
    align = 2**20 // b
    cursor, end = t["firstlba"], t["lastlba"] + 1
    require(0 < cursor < end)
    gaps = []
    for p in sorted(t["partitions"], key=lambda x: x["start"]) + [None]:
        stop = end if p is None else p["start"]
        require(cursor <= stop <= end)
        start = ((cursor + align - 1) // align) * align
        length = stop // align * align - start
        if length * b >= 32 * 2**30:
            gaps.append((start, length))
        if p is not None:
            require(p["size"] > 0)
            cursor = stop + p["size"]
    return gaps


def read(*cmd):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=15).stdout


def plan(snapshot, boot, filesystems):
    t = snapshot["partitiontable"]
    parts = t["partitions"]
    kinds = [p["type"].upper() for p in parts]
    require(kinds[:3] == [ESP, MSR, DATA] and all(k == RECOVERY for k in kinds[3:]))
    require([p["start"] for p in parts] == sorted(p["start"] for p in parts))
    esp = parts[0]
    require(filesystems[esp["node"]] == "vfat")
    require(filesystems[parts[2]["node"]] == "ntfs", "encrypted")
    records = [line for line in boot.lower().splitlines()
               if re.match(r"boot[0-9a-f]{4}\*\s+windows boot manager\s", line)]
    match = r"\bhd\(1,gpt," + re.escape(esp["uuid"].lower()) + r",[^)]+\)/file\(\\efi\\microsoft\\boot\\bootmgfw\.efi\)"
    require(len(records) == 1 and re.search(match, records[0]), "boot")
    gaps = free_regions(snapshot)
    require(len(gaps) == 1, "space")
    start, size = gaps[0]
    require(start >= parts[2]["start"] + parts[2]["size"])
    if len(parts) > 3:
        require(start + size <= parts[3]["start"])
    return dict(disk=t["device"], esp=esp["node"], start=start, sectors=size,
                mib=size * t["sectorsize"] // 2**20,
                digest=hashlib.sha256(json.dumps(snapshot, sort_keys=True).encode()).hexdigest())


def inspect():
    require(Path("/run/live/medium/live/filesystem.squashfs").is_file(), "live")
    secure = secure_boot.state()
    devices = json.loads(read("lsblk", "-Jbp", "-o",
        "NAME,TYPE,RO,RM,TRAN,SIZE,FSTYPE,MOUNTPOINTS"))["blockdevices"]
    disks = [d for d in devices if d["type"] == "disk" and not d["rm"]
             and d["tran"] != "usb" and not d["ro"]]
    require(len(disks) == 1, "disk")
    disk = disks[0]
    name = disk["name"]
    require(re.fullmatch(r"/dev/(sd[a-z]+|nvme\d+n\d+|vd[a-z]+)", name))
    kids = disk["children"]
    require(all(c["type"] == "part" and not c.get("children") and not any(c["mountpoints"])
                and not c["ro"] for c in kids), "busy")
    snapshot = json.loads(read("sfdisk", "--json", name))
    table = snapshot["partitiontable"]
    require(table["device"] == name and (table["lastlba"] + 1) * table["sectorsize"] < disk["size"])
    require({p["node"] for p in table["partitions"]} == {c["name"] for c in kids})
    read("sfdisk", "--verify", name)
    result = plan(snapshot, read("efibootmgr", "-v"), {c["name"]: c["fstype"] for c in kids})
    secure_boot.precheck(result["esp"])
    result["secure"] = secure
    result["digest"] = hashlib.sha256((result["digest"] + str(secure)).encode()).hexdigest()
    return result


if __name__ == "__main__":
    try:
        print(json.dumps(inspect()))
    except Exception as exc:
        print(json.dumps({"error": str(exc) if type(exc) is ValueError else "layout"}))
