#!/usr/bin/python3
"""Speak once after ALSA initializes and release the device before LightDM."""
from pathlib import Path
import re
import subprocess
import time


def prompt(cmdline, locale):
    opts = dict(item.split("=", 1) for item in cmdline.split() if "=" in item)
    lang = opts.get("locales") or opts.get("locale") or locale
    install = opts.get("accessimind.mode") == "install"
    if lang.startswith("en"):
        return "en-us", ("Preparing Access Mind installation checks." if install else
                         "Access Mind is starting. Preparing the desktop.")
    return "tr", ("Akses Maynd kurulum denetimleri hazırlanıyor." if install else
                  "Akses Maynd başlatılıyor. Masaüstü hazırlanıyor.")


def devices(pcm):
    choices = []
    for line in pcm.splitlines():
        match = re.match(r"^(\d+)-(\d+):", line)
        if not match or "playback" not in line:
            continue
        card, dev = map(int, match.groups())
        digital = any(x in line.lower() for x in ("hdmi", "digital", "spdif"))
        choices.append((digital, card, dev))
    return [f"plughw:{card},{dev}" for _, card, dev in sorted(choices)]


def read(path):
    try:
        return Path(path).read_text()
    except OSError:
        return ""


def main():
    cmd = read("/proc/cmdline")
    if "accessimind.speech=0" in cmd.split():
        return
    config = read("/etc/locale.conf") or read("/etc/default/locale")
    lang = next((line[5:].strip().strip(chr(34)+chr(39)) for line in config.splitlines()
                 if line.startswith("LANG=")), "tr")
    voice, text = prompt(cmd, lang)
    wave = subprocess.check_output(["/usr/bin/espeak-ng", "-v", voice, "-s", "165",
                                    "-a", "125", "--stdout", text], timeout=2)
    for attempt in range(8):
        for device in devices(read("/proc/asound/pcm")):
            result = subprocess.run(["/usr/bin/aplay", "-q", "-D", device],
                                    input=wave, timeout=6)
            if result.returncode == 0:
                print("Boot speech", voice, device)
                return
        time.sleep(.25)
    print("Boot speech unavailable")


if __name__ == "__main__":
    main()
