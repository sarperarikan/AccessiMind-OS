#!/usr/bin/python3
"""Read-only hardware report for live and installed MATE sessions."""
import os
import re
import subprocess
import sys
import threading


def t(tr, en):
    for key in ("LC_ALL", "LC_MESSAGES", "LANG"):
        language = os.getenv(key, "").lower()[:2]
        if language in ("tr", "en"):
            return en if language == "en" else tr
    return tr


def probe(*args):
    try:
        return subprocess.run(args, capture_output=True, text=True, errors="replace",
                              env=dict(os.environ, LC_ALL="C"), timeout=4, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return None


def report(run=probe):
    unknown = t("Bilgi okunamadı.", "Information unavailable.")
    lines = [t("PCI ağ, ekran ve ses aygıtları", "PCI network, graphics and audio devices")]
    pci = run("lspci", "-Dnnk")
    missing = False
    for block in re.split(r"\n(?=\S)", pci or ""):
        title = block.partition("\n")[0]
        if not re.search(r"\[(?:02..|03..|0401|0403)\]:", title):
            continue
        driver = re.search(r"Kernel driver in use:\s*(\S+)", block)
        if driver:
            status = t("Sürücü ", "Driver ") + driver[1]
        else:
            missing = True
            status = t("Sürücü bağlı değil", "No driver bound")
        if t(True, False):
            # lspci class names are always English under LC_ALL=C.
            device = re.search(r"\[([0-9a-f]{4})\]:\s*(.*)", title)
            kind = {"02": "Ağ", "03": "Ekran", "04": "Ses"}[device[1][:2]]
            title = f"{kind} aygıtı {title.split()[0]} {device[2]}"
        lines.append(title + ". " + status)
    if len(lines) == 1:
        lines.append(unknown if pci is None else t("İlgili PCI aygıtı bulunamadı.", "No matching PCI devices found."))
    if missing:
        lines.append(t("Kurulumdan önce aygıtı canlı oturumda sınayın. PCI kimliğiyle uyumlu çekirdek sürücüsünü ve donanım yazılımını kontrol edin.",
                       "Test the device in the live session before installing. Check the kernel driver and firmware for its PCI ID."))
    lines.extend(["", t("Ses çıkışı", "Audio output")])
    sink = run("pactl", "get-default-sink")
    if not sink or not sink.strip():
        lines.append(unknown if sink is None else t("Çıkış bulunamadı.", "No output found."))
    elif sink.strip() == "auto_null":
        lines.append(t("Sanal çıkış. Ses ayarlarından fiziksel bir çıkış seçin.",
                       "Dummy output. Select a physical output in Sound settings."))
    else:
        lines.append(sink.strip())
    lines.append(t("Ses ayarlarından hoparlör ve kulaklığı ayrı ayrı sınayın.",
                   "Test speakers and headphones separately in Sound settings."))
    lines.extend(["", t("Kurulu donanım yazılımı ve mikro kod paketleri", "Installed firmware and microcode packages")])
    packages = run("dpkg-query", "-W", r"-f=${db:Status-Abbrev}\t${Package}\t${Version}\n")
    installed = []
    for row in (packages or "").splitlines():
        fields = row.split("\t")
        if len(fields) == 3 and fields[0][1:2] == "i" and fields[1].startswith(("firmware-", "amd64-microcode", "intel-microcode")):
            installed.append(fields[1] + " " + fields[2])
    lines.extend(installed or [unknown if packages is None else t("Paket bulunamadı.", "No packages found.")])
    lines.extend(["", t("Bu liste donanım uyumluluğunu garanti etmez. USB aygıtlarını ayrıca sınayın.",
                        "This list does not guarantee compatibility. Test USB devices separately.")])
    return "\n".join(lines)


def main():
    import gi
    gi.require_version("Gtk", "3.0")
    from gi.repository import Gdk, GLib, Gtk

    window = Gtk.Window(title=t("Donanım ve sürücüler", "Hardware and drivers"))
    window.set_default_size(650, 450)
    window.set_border_width(12)
    window.connect("destroy", Gtk.main_quit)
    layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    window.add(layout)
    scroll = Gtk.ScrolledWindow()
    text = Gtk.TextView(editable=False, cursor_visible=True, accepts_tab=False,
                        wrap_mode=Gtk.WrapMode.WORD_CHAR)
    text.get_accessible().set_name(t("Donanım raporu", "Hardware report"))
    scroll.add(text)
    layout.pack_start(scroll, True, True, 0)
    buttons = Gtk.Box(spacing=8)
    refresh = Gtk.Button.new_with_mnemonic(t("_Yenile", "_Refresh"))
    close = Gtk.Button.new_with_mnemonic(t("_Kapat", "_Close"))
    buttons.add(refresh)
    buttons.add(close)
    layout.pack_start(buttons, False, False, 0)

    def show(result):
        buf = text.get_buffer()
        buf.set_text(result)
        buf.place_cursor(buf.get_start_iter())
        text.scroll_to_mark(buf.get_insert(), 0, True, 0, 0)
        refresh.set_sensitive(True)
        text.grab_focus()
        return False

    def scan(_):
        refresh.set_sensitive(False)
        text.get_buffer().set_text(t("Aygıtlar taranıyor…", "Scanning devices…"))
        threading.Thread(target=lambda: GLib.idle_add(show, report()), daemon=True).start()

    close.connect("clicked", lambda _: window.close())
    window.connect("key-press-event", lambda _, e: e.keyval == Gdk.KEY_Escape and window.close())
    refresh.connect("clicked", scan)
    window.show_all()
    scan(None)
    Gtk.main()


if __name__ == "__main__":
    if "--report" in sys.argv:
        print(report())
    else:
        main()
