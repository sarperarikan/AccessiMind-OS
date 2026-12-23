"""UEFI x64 Debian chain for the protected Windows-alongside installer."""
from pathlib import Path
import hashlib
import os
import re
import subprocess
import uuid

GUID = "8be4df61-93ca-11d2-aa0d-00e098032b8c"
VENDOR = "AccessiMindOS"
PAYLOAD = Path("/usr/lib/accessimind-desktop/signed")
PINS = {
    "shimx64.efi": "e103c5d02657879f141b086ed703584d28bb9e2721b423333be085ee1b4d397b",
    "grubx64.efi": "970bccf30d50a10b6f8559474a8de0f61218431c0f969a22231f8c8542573565",
    "mmx64.efi": "30ea13138310f0819c1d875fcf3a6cdce8a1607cfd7578053a2df894a41630ae",
}
KERNEL = "vmlinuz-6.12.122+deb13-amd64"
KERNEL_DIGEST = "13ded5fca1b02fa7d147024193ada49840330bbd75383be2559ad0d68a49a04b"


def state(efi=Path("/sys/firmware/efi"), lockdown=Path("/sys/kernel/security/lockdown")):
    try:
        if (efi/"fw_platform_size").read_text().strip() != "64":
            raise ValueError("uefi")
        variables = efi/"efivars"
        secure = (variables/("SecureBoot-"+GUID)).read_bytes()[4:]
        if secure == b"\0":
            return False
        if secure != b"\x01" or (variables/("SetupMode-"+GUID)).read_bytes()[4:] != b"\0":
            raise ValueError("uefi")
        if not re.search(r"\[(integrity|confidentiality)\]", lockdown.read_text()):
            raise ValueError("lockdown")
        return True
    except OSError as exc:
        raise ValueError("uefi") from exc


def verified(name, data):
    digest = KERNEL_DIGEST if name == KERNEL else PINS[name]
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError("signed")
    return data


def payload(folder=PAYLOAD):
    return {name: verified(name, (folder/name).read_bytes()) for name in PINS}


def redirect(ident, prefix):
    if str(uuid.UUID(ident)) != ident or not re.fullmatch(r"(?:/[@A-Za-z0-9_-]+)*/boot/grub", prefix):
        raise ValueError("root")
    return (f"search --no-floppy --fs-uuid --set=root {ident}\n"
            f"set prefix=($root){prefix}\n"
            "configfile $prefix/grub.cfg\n").encode("ascii")


def publish(esp, files):
    target = esp/"EFI"/VENDOR
    target.mkdir()
    for name, data in files.items():
        p = target/name
        with p.open("xb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        if p.read_bytes() != data:
            raise OSError("EFI write verification failed")


def probe(*cmd):
    return subprocess.check_output(cmd, timeout=15, text=True, stderr=subprocess.PIPE).strip()


def precheck(esp):
    try:
        payload()
        verified(KERNEL, (Path("/boot")/KERNEL).read_bytes())
    except OSError as exc:
        raise ValueError("signed") from exc
    try:
        listing = subprocess.check_output(["mdir", "-i", esp, "::/EFI"], text=True,
                                          env={**os.environ, "LC_ALL": "C"}, timeout=15)
        free = re.search(r"([\d ]+) bytes free", listing)
        if not free or int(free[1].replace(" ", "")) < 8 * 1024**2:
            raise ValueError("esp_space")
        entries = probe("mdir", "-b", "-i", esp, "::/EFI")
        if any(line.rstrip("/").split("/")[-1].lower() == VENDOR.lower() for line in entries.splitlines()):
            raise ValueError("conflict")
        probe("mdir", "-b", "-i", esp, "::/EFI/Microsoft/Boot/bootmgfw.efi")
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError("boot") from exc


def install(root, parts, secure, update):
    linux, = (p for p in parts if p["mountPoint"] == "/")
    esp, = (p for p in parts if p["mountPoint"] == "/boot/efi")
    mount = root/"boot/efi"
    if state() != secure or probe("findmnt", "-nro", "SOURCE", "--mountpoint", str(mount)) != esp["device"]:
        raise ValueError("mount")
    if probe("findmnt", "-nro", "UUID", "--mountpoint", str(root)) != linux["uuid"]:
        raise ValueError("root")
    if not (mount/"EFI/Microsoft/Boot/bootmgfw.efi").is_file() or (mount/"EFI"/VENDOR).exists():
        raise ValueError("conflict")
    files = payload()
    verified(KERNEL, (root/"boot"/KERNEL).read_bytes())
    if not (root/"boot"/KERNEL.replace("vmlinuz-", "initrd.img-")).is_file():
        raise ValueError("initrd")
    grub = root/"boot/grub"
    grub.mkdir(exist_ok=True)
    # Do not mount or scan Windows filesystems to build the Linux boot menu.
    options = root/"etc/default/grub.d/zz-accessimind.cfg"
    options.write_text("GRUB_DISABLE_OS_PROBER=true\n")
    update(["/usr/sbin/update-grub"])
    probe("grub-script-check", str(grub/"grub.cfg"))
    if KERNEL not in (grub/"grub.cfg").read_text():
        raise ValueError("grub")
    prefix = probe("grub-mkrelpath", str(grub))
    files["grub.cfg"] = redirect(linux["uuid"], prefix)
    parent = probe("lsblk", "-ndo", "PKNAME", esp["device"])
    number = probe("lsblk", "-ndo", "PARTN", esp["device"])
    if not re.fullmatch(r"(sd[a-z]+|nvme\d+n\d+|vd[a-z]+)", parent) or number != "1":
        raise ValueError("esp")
    publish(mount, files)
    loader = "\\EFI\\" + VENDOR + "\\shimx64.efi"
    probe("efibootmgr", "--create", "--disk", "/dev/"+parent, "--part", number,
          "--label", "AccessiMind OS", "--loader", loader)
    if loader.lower() not in probe("efibootmgr", "-v").lower():
        raise ValueError("nvram")
