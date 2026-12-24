#!/usr/bin/python3
"""First interactive screen on the live image, before live-config."""
from pathlib import Path
import os
import select
import subprocess
import sys
import termios
import tty

LABELS = {
    "tr": ("Canlı masaüstünü aç", "Kurulum öncesi denetimleri aç"),
    "en": ("Try the live desktop", "Open installation checks"),
}
GUIDE = {
    "tr": "Akses Maynd. Canlı masaüstü için bir. Kurulum denetimleri için iki. İngilizce için dört. Oklarla gezinip Enter ile seçin. Tekrar için R. Ses çıkışı için S.",
    "en": "Access Mind. Press one for the live desktop. Two for installation checks. Four for Turkish. Use arrows and Enter to select. R repeats. S changes audio output.",
}


def command_line(original, lang, choice):
    keep = [x for x in original.split() if x.partition("=")[0] not in
            ("locales", "keyboard-layouts", "timezone", "accessimind.mode")]
    settings = ("locales=tr_TR.UTF-8 keyboard-layouts=tr timezone=Europe/Istanbul" if lang=="tr"
                else "locales=en_US.UTF-8 keyboard-layouts=us timezone=Etc/UTC")
    return " ".join(keep+[settings,"accessimind.mode="+("install" if choice else "live")])


def display(lang, selected, note=""):
    tr = lang == "tr"
    lines = [
        "\033[1;96mAccessiMind OS   /   1.7.5\033[0m", "",
        "Nasıl başlamak istersiniz?" if tr else "How would you like to start?", ""
    ]
    for i, label in enumerate(LABELS[lang]):
        item = f" {i+1}   {label} "
        lines.append("\033[0;30;106m>"+item+"\033[0m" if i == selected else " "+item)
    lines += ["", "  4   English" if tr else "  4   Türkçe",
              "  R   Tekrar dinle" if tr else "  R   Repeat instructions",
              "  S   Ses çıkışını değiştir" if tr else "  S   Change audio output", "",
              "Yukarı ve aşağı oklarla gezinin." if tr else "Use Up and Down to move.",
              "Enter ile seçin." if tr else "Press Enter to select.", "",
              "Bu ekranda diske yazılmaz." if tr else "This screen does not write to disk.", note]
    print("\033%G\033[2J\033[H\033[?25l"+"\r\n".join(lines), end="",flush=True)


def key(fd):
    code = os.read(fd,1)
    if code==b"\x1b":
        if select.select([fd],[],[],.5)[0] and os.read(fd,1) in (b"[",b"O"):
            if select.select([fd],[],[],.5)[0]:
                return {b"A":"prev",b"B":"next"}.get(os.read(fd,1),"")
        return ""
    return code.decode("ascii","ignore").lower()


def choose(speech, read):
    lang, selected, note = "tr", 0, ""
    display(lang, selected)
    speech.say(GUIDE[lang],lang)
    while True:
        k=read()
        if k in ("1","2","\r","\n"):
            if k in ("1","2"):
                selected=int(k)-1
            return lang,selected
        if k in ("next","prev","\t"):
            selected=1-selected
            text=LABELS[lang][selected]
        elif k in ("r","4","s"):
            if k=="4":
                lang="en" if lang=="tr" else "tr"
                note=""
            if k=="s":
                n=speech.cycle()
                note=(f"Ses çıkışı {n}" if lang=="tr" else f"Audio output {n}") if n else (
                    "Ses aygıtı bekleniyor" if lang=="tr" else "Waiting for an audio device")
            text=(note+". " if note else "")+GUIDE[lang]+" "+LABELS[lang][selected]
        else:
            continue
        display(lang,selected,note)
        speech.say(text,lang)


def main():
    from voice_audio import Speech
    for cmd in (["/usr/bin/chvt","3"],["/usr/bin/setfont","-C","/dev/tty3","Uni2-TerminusBold20x10"]):
        try:
            subprocess.run(cmd,timeout=2,check=False,stderr=subprocess.DEVNULL)
        except (OSError,subprocess.TimeoutExpired):
            pass
    speech=Speech()
    fd=sys.stdin.fileno()
    old=termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        lang,selected=choose(speech,lambda:key(fd))
        speech.stop()
        msg=LABELS[lang][selected]
        display(lang,selected,msg+"…")
        cmd=command_line(Path("/proc/cmdline").read_text(),lang,selected)
        Path("/run/accessimind-boot.cmdline").write_text(cmd+"\n")
    finally:
        termios.tcsetattr(fd,termios.TCSANOW,old)
        print("\033[?25h",flush=True)
        speech.close()
        subprocess.run(["/usr/bin/chvt","1"],check=False)


if __name__=="__main__":
    main()
