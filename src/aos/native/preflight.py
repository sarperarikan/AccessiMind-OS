#!/usr/bin/python3
"""AccessiMind OS live installer preflight. No probing of filesystem contents."""
import argparse
import json
import os
from pathlib import Path
import platform
import subprocess
import sys


def t(tr, en):
    for key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        language = os.getenv(key, "").lower()[:2]
        if language in ("tr", "en"):
            return en if language == "en" else tr
    return tr


def probe(*command):
    try:
        return subprocess.run(command, capture_output=True, text=True, errors="replace",
                              check=True, timeout=4).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def hardware():
    model = t("bilinmiyor", "unknown")
    memory = 0
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                model = line.partition(":")[2].strip()
                break
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                memory = int(line.split()[1]) // 1024
                break
    except (OSError, ValueError, IndexError):
        pass
    return model, os.cpu_count() or 1, memory


def lightweight(cores, mib):
    return cores <= 2 or (0 < mib <= 4096)


def tune():
    # Apply the initial low-resource defaults once. Respect subsequent user changes.
    from gi.repository import Gio
    _, cores, memory = hardware()
    if not lightweight(cores, memory):
        return
    stamp = Path.home() / ".config/accessimind-os/native-tuned"
    if stamp.exists():
        return
    schemas = Gio.SettingsSchemaSource.get_default()
    for name, key, value in (
        ("org.mate.interface", "enable-animations", False),
        ("org.mate.interface", "gtk-enable-animations", False),
        ("org.mate.Marco.general", "reduced-resources", True),
    ):
        schema = schemas.lookup(name, True)
        if schema and schema.has_key(key):
            settings = Gio.Settings.new(name)
            if settings.is_writable(key) and settings.get_user_value(key) is None:
                settings.set_boolean(key, value)
    Gio.Settings.sync()
    stamp.parent.mkdir(parents=True, exist_ok=True)
    stamp.touch()


def disks(raw):
    try:
        entries = json.loads(raw)["blockdevices"]
    except (KeyError, ValueError, TypeError):
        return [], False
    found = []
    hint = False
    stack = list(entries)
    while stack:
        item = stack.pop()
        stack.extend(item.get("children") or [])
        if item.get("fstype") in ("ntfs", "ntfs3", "BitLocker", "bitlocker"):
            hint = True
        if item["type"] == "disk":
            if item["name"].startswith(("zram", "ram", "fd")) or not item.get("size"):
                continue
            mode = t("salt okunur", "read only") if item.get("ro") else t("yazılabilir", "writable")
            if item.get("rm"):
                mode += t(", çıkarılabilir", ", removable")
            found.append(f"{item['name']}  {int(item['size']) / 2**30:.1f} GiB, {mode}")
    return sorted(found), hint


def report():
    model, cores, memory = hardware()
    mode = t("düşük kaynak", "low resource") if lightweight(cores, memory) else t("dengeli", "balanced")
    efi = Path("/sys/firmware/efi").is_dir()
    boot = "UEFI" if efi else t("BIOS veya bilinmeyen", "BIOS or unknown")
    devices, hint = disks(probe("lsblk", "-Jb", "-o", "NAME,TYPE,SIZE,RO,RM,FSTYPE"))
    if efi and "windows boot manager" in probe("efibootmgr").lower():
        windows = t("Windows önyükleme kaydı bulundu. Kurulu sistem ayrıca doğrulanmalı.", "Found a Windows boot entry. Verify the installed operating system separately.")
    elif hint:
        windows = t("NTFS veya BitLocker işareti bulundu. Windows kurulumu kesinleşmedi.", "Found NTFS or BitLocker. A Windows installation has not been confirmed.")
    else:
        windows = t("Windows varlığı doğrulanamadı. Bu, diskin boş olduğu anlamına gelmez.", "Could not verify Windows. The disk may still contain data.")
    lines = [
        f"{platform.machine()}, {model}, {cores} " + t("mantıksal işlemci", "logical processors"),
        t(f"RAM {memory} MiB. Önerilen profil {mode}. Açılış türü {boot}.",
          f"RAM {memory} MiB. Recommended profile {mode}. Boot mode {boot}."),
        t("Bu görüntü imzasızdır. Secure Boot desteklenmez.", "This image is unsigned. Secure Boot is unsupported."),
        t("Kurulumdan önce Sistem menüsünden donanım raporunu inceleyin. Ses, ağ, klavye ve ekranı canlı oturumda sınayın.", "Review the hardware report and test audio, networking, keyboard and display in the live session before installing."),
        t("Disk kapasiteleri (boş alan değildir)", "Disk capacities (total size, not free space)"),
        *(devices or [t("Disk bilgisi alınamadı.", "Disk information unavailable.")]), windows,
        "",
        t("Windows yanında kurulum için önce dosyalarınızı ve varsa BitLocker kurtarma anahtarınızı yedekleyin.", "Before installing alongside Windows, back up your files and your BitLocker recovery key if applicable."),
        t("Kurulum ortamını Windows ile aynı önyükleme modunda açın.", "Boot the installation media in the same mode as Windows."),
        t("Sihirbazda Windows yanında kurulum seçeneği sunulursa onu seçin.", "Select Install alongside Windows if offered by the wizard."),
        t("Bu seçenek yoksa veya doğru diski doğrulayamıyorsanız geri dönün.", "Go back if this option is missing or you cannot verify the target disk."),
        t("Diski sil seçeneği verileri yok eder. Yazmayı onaylamadan önce değişiklikleri inceleyin.", "Erase disk destroys data. Review all changes before confirming writes."),
    ]
    diagnostic = Path("/usr/bin/accessimind-hardware")
    if diagnostic.is_file():
        details = probe(str(diagnostic), "--report")
        if details:
            lines.extend(["", t("Donanım ve sürücüler", "Hardware and drivers"), details.strip()])
    return "\n".join(lines)


def launch(info):
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gtk
    dialog = Gtk.Dialog(title=t("AccessiMind OS kurulum öncesi denetimi", "AccessiMind OS installation checks"))
    dialog.set_default_size(650, 480)
    dialog.set_border_width(12)
    from gi.repository import GdkPixbuf, GLib
    try:
        icon = GdkPixbuf.Pixbuf.new_from_file_at_scale("/usr/share/pixmaps/accessimind-os.png", 156, 76, True)
        image = Gtk.Image.new_from_pixbuf(icon)
        image.get_accessible().set_name("AccessiMind OS")
        dialog.get_content_area().pack_start(image, False, False, 0)
    except GLib.Error:
        pass
    dialog.add_button(t("_Vazgeç", "_Cancel"), Gtk.ResponseType.CANCEL)
    dialog.add_button(t("_Kurulum sihirbazını aç", "_Open installation wizard"), Gtk.ResponseType.OK)
    dialog.set_default_response(Gtk.ResponseType.CANCEL)
    text = Gtk.TextView(editable=False, accepts_tab=False, wrap_mode=Gtk.WrapMode.WORD_CHAR)
    text.get_accessible().set_name(t("Sistem bilgileri ve Windows yanında kurulum yönergeleri", "System details and instructions for installing alongside Windows"))
    text.get_buffer().set_text(info)
    text.get_buffer().place_cursor(text.get_buffer().get_start_iter())
    pane = Gtk.ScrolledWindow()
    pane.add(text)
    dialog.get_content_area().pack_start(pane, True, True, 6)
    dialog.show_all()
    text.grab_focus()
    answer = dialog.run()
    dialog.destroy()
    if answer == Gtk.ResponseType.OK:
        if not Path("/run/live/medium/live/filesystem.squashfs").is_file():
            return 1
        try:
            subprocess.run(["/usr/bin/calamares-install-debian"], check=True)
        except (OSError, subprocess.CalledProcessError):
            error = Gtk.MessageDialog(message_type=Gtk.MessageType.ERROR,
                                      buttons=Gtk.ButtonsType.CLOSE,
                                      text=t("Kurulum sihirbazı başlatılamadı. Canlı ISO ile açtığınızı kontrol edin.", "Could not start the installer. Check that you booted the live ISO."))
            error.run()
            error.destroy()
            return 1
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    opts = parser.add_mutually_exclusive_group()
    opts.add_argument("--report", action="store_true")
    opts.add_argument("--tune", action="store_true")
    args = parser.parse_args()
    if args.tune:
        tune()
    elif args.report:
        print(report())
    else:
        sys.exit(launch(report()))
