#!/usr/bin/python3
"""Installed Linux console chooser. Leave firmware order and GRUB untouched."""
from pathlib import Path
import re
import select
import subprocess as sp
import sys
import time

EFI = "/usr/bin/efibootmgr"
ESP = Path("/boot/efi")
LAST = Path("/var/lib/accessimind-dual-boot/last-request")
NAMES = ("AccessiMind OS", "Windows")
GUIDE = {
    "tr": "Bir, AccessiMind OS. İki, Windows için yeniden başlat. Oklar ve Enter. Dört, İngilizce. R, tekrar. S, ses çıkışı.",
    "en": "One, AccessiMind OS. Two, restart into Windows. Use arrows and Enter. Four, Turkish. R repeats. S changes audio output.",
}


def settings(text, locale):
    opts = dict(line.strip().split("=", 1) for line in text.splitlines() if "=" in line)
    language = opts.get("language")
    if language not in GUIDE:
        language = "en" if re.search(r'^LANG=["\x27]?en', locale, re.M) else "tr"
    value = opts.get("timeout", "")
    timeout = int(value) if re.fullmatch("[0-9]{1,3}", value) else 30
    return language, int(opts.get("default") == "windows"), max(15, min(120, timeout)), opts.get("enabled", "yes") == "yes"


def windows_entry(output, guid):
    """Reject disabled, ambiguous, stale and foreign-partition entries."""
    if not re.fullmatch(r"[\da-f]{8}(?:-[\da-f]{4}){3}-[\da-f]{12}", guid, re.I):
        return None
    if re.search("^BootNext:", output, re.M):
        return None
    entries = re.findall(r"^Boot([0-9A-F]{4})\*[ \t]+Windows Boot Manager[ \t]+HD\(\d+,GPT,"
                         + re.escape(guid) + r",[^)\n]+\)/File\(\\EFI\\Microsoft\\Boot\\bootmgfw\.efi\)",
                         output, re.I | re.M)
    if len(entries) == 1:
        return entries[0]


def run(*args):
    return sp.check_output(args, timeout=5, encoding="utf8", errors="replace").strip()


def detect():
    if not (ESP / "EFI/Microsoft/Boot/bootmgfw.efi").is_file():
        return None
    device = run("/usr/bin/findmnt", "-nro", "SOURCE", "--mountpoint", str(ESP))
    guid = run("/usr/bin/lsblk", "-ndo", "PARTUUID", device)
    return windows_entry(run(EFI, "-v"), guid)


def choose(speech, read, language, selected, timeout):
    deadline = time.monotonic() + timeout
    default = selected
    while True:
        tr = language == "tr"
        note = (f"{timeout} saniye sonra" if tr else f"In {timeout} seconds") + " " + NAMES[default]
        if deadline is None:
            note = "Süre durduruldu." if tr else "Timer paused."
        print("\033[2J\033[H" + GUIDE[language] + "\r\n" + note + "\r\n> " + NAMES[selected], flush=True)
        speech.say(GUIDE[language]+" "+note if deadline else NAMES[selected]+". "+note, language)
        while True:
            k = read(None if deadline is None else max(0, deadline - time.monotonic()))
            if k is None:
                return default, language
            if k in ("1", "2", "\r", "\n"):
                return (int(k)-1 if k in ("1","2") else selected), language
            if k in ("prev", "next", "\t", "4", "r", "s"):
                deadline = None
                if k in ("prev", "next", "\t"):
                    selected = 1-selected
                    break
                if k == "4":
                    language = "en" if language == "tr" else "tr"
                if k == "s":
                    speech.cycle()
                print("\033[2J\033[H" + GUIDE[language] + "\r\n> " + NAMES[selected], flush=True)
                speech.say(GUIDE[language]+" "+NAMES[selected], language)


def request(entry):
    if not entry or detect() != entry:
        raise RuntimeError("UEFI selection changed")
    LAST.write_text(str(time.time()))
    run(EFI, "--bootnext", entry)
    if not re.search(r"^BootNext:\s*" + entry + r"\s*$", run(EFI), re.M | re.I):
        raise RuntimeError("BootNext was not verified")
    run("/usr/bin/systemctl", "--no-block", "reboot")


def main():
    import termios
    import tty
    from voice_audio import Speech
    from voice_keys import key
    locale = Path("/etc/default/locale")
    language, default, timeout, enabled = settings(Path("/etc/accessimind-dual-boot.conf").read_text(),
                                                 locale.read_text() if locale.exists() else "")
    if not enabled or "boot=live" in Path("/proc/cmdline").read_text().split():
        return
    entry = detect()
    if not entry:
        return
    # If firmware ignored a recent request, do not automatically reboot again.
    if LAST.exists() and time.time() - LAST.stat().st_mtime < 600:
        default = 0
    try:
        run("/usr/bin/plymouth", "quit")
    except (OSError, sp.SubprocessError):
        pass
    run("/usr/bin/chvt", "1")
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    speech = Speech()
    try:
        tty.setraw(fd)
        def read(wait):
            if select.select([fd], [], [], wait)[0]:
                return key(fd)
        choice, language = choose(speech, read, language, default, timeout)
        if choice:
            try:
                request(entry)
            except (RuntimeError, OSError, sp.SubprocessError) as exc:
                print(exc, file=sys.stderr)
                msg = ("Windows başlatılamadı. Sonraki açılış Windows olabilir. Linux devam ediyor."
                       if language == "tr" else "Windows restart failed. Next boot may start Windows. Continuing Linux.")
                print(msg, flush=True)
                speech.say(msg, language)
                time.sleep(7)
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, old)
        speech.close()


if __name__ == "__main__":
    main()
