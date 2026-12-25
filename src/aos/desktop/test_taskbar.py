#!/usr/bin/python3
"""Reader speech test in a private Xvfb desktop. Run as an ordinary OS user."""
from pathlib import Path
import argparse
import os
import subprocess as sp
import tempfile
import time
from test_shell import PLUGIN, wait_for

HERE = Path(__file__).resolve().parent


def exercise(home):
    processes = []
    missing = []
    speech = home / "speech"
    tr = os.environ["LANG"].startswith("tr")
    desktop = "Masaüstü" if tr else "Desktop"
    submenu = "alt menü" if tr else "subMenu"
    category = "Yapay Zeka" if tr else "Artificial Intelligence"

    def launch(*args):
        processes.append(sp.Popen(args, stdout=sp.DEVNULL))
        return processes[-1]

    def key(chord, delay=.45):
        offset = speech.stat().st_size
        sp.run(["xdotool", "key", chord], check=True, timeout=4)
        time.sleep(delay)
        msg = speech.read_bytes()[offset:].decode(errors="replace").strip()
        print(chord, repr(msg[-165:]), flush=True)
        return msg

    def expect(msg, label):
        if label.casefold() not in msg.casefold():
            missing.append((label, msg[-90:]))

    def cycle(label, shortcut="F6"):
        msg = key(shortcut)
        focus = key("Insert+Tab")
        expect(msg + "\n" + focus, label)

    try:
        launch("pulseaudio","--daemonize=no","--exit-idle-time=-1","-n",
               "-L","module-native-protocol-unix","-L","module-null-sink")
        sp.run(["gsettings","set","org.mate.Marco.global-keybindings","show-desktop","<Mod4>d"],check=True)
        if os.getenv("TEST_NOTIFICATIONS"):
            sp.run(["gsettings","set","org.mate.Marco.global-keybindings","run-command-4","<Mod4>t"],check=True)
        launch("marco","--no-composite")
        launch("/usr/libexec/mate-settings-daemon")
        time.sleep(1)
        sp.run(["setxkbmap", "tr" if tr else "us"], check=True)
        launch("/usr/bin/accessimind-reader", "--minimal")
        wait_for(speech.exists, 20)
        launch("mate-panel")
        launch("caja", "--no-default-window", "--force-desktop")
        time.sleep(2)
        dock = None
        if not os.getenv("BASELINE"):
            dock = launch("python3", str(HERE / "accessimind-taskbar"))
        time.sleep(5)
        if dock:
            assert dock.poll() is None, "Dock exited during startup"
            for name in ("AccessimindTaskbar","mate-panel"):
                data = sp.run(["xdotool","search","--onlyvisible","--class",name,
                               "getwindowgeometry","%@"], text=True, capture_output=True)
                print(name, data.stdout[:400], flush=True)
        expect(key("Insert+Tab"), desktop)
        if dock and os.getenv("TEST_NOTIFICATIONS"):
            cycle("Görev çubuğu" if tr else "Taskbar", "Super_L+t")
            cycle("Ses" if tr else "Sound", "Super_L+b")
            key("Super_L+Escape", .8)
            expect(key("Down"), submenu)
            key("Escape")
            key("Escape")
            def notify(summary):
                sp.run(["gdbus", "call", "--session", "--dest", "org.freedesktop.Notifications",
                        "--object-path", "/org/freedesktop/Notifications", "--method",
                        "org.freedesktop.Notifications.Notify", "Calendar", "0", "",
                        summary, "Meeting", "[]", "{}", "0"], check=True)
                time.sleep(.5)
            notify("Ankara")
            cycle("Ankara", "Super_L+n")
            key("shift+F10")
            expect(key("Down"), "Sessize al" if tr else "Mute")
            key("Escape")
            key("Delete")
            expect(key("Insert+Tab"), "Odak modu" if tr else "Focus mode")
            key("space")
            key("Escape")
            notify("Bursa")
            cycle("Bursa", "Super_L+n")
            key("Return")
            key("Escape")
            assert dock.poll() is None and not missing, missing
            return
        cycle("Başlat" if tr else "Start")
        cycle("Görev çubuğu" if tr else "Taskbar")
        cycle("Ses" if tr else "Sound")
        cycle("Wi-Fi", "Right")
        cycle("Bluetooth", "Right")
        cycle(desktop)
        cycle("Ses" if tr else "Sound", "shift+F6")
        cycle(desktop)
        super_label = key("Super_L", .85)
        first = key("Down")
        expect(first, submenu)
        key("Escape")
        key("Escape")
        menu = key("alt+F1", .85)
        if not super_label or not menu:
            missing.append(("Menu announcement", (super_label, menu)))
        msg = key("Down")
        expect(msg, submenu)
        if first.splitlines()[-1:] != msg.splitlines()[-1:]:
            missing.append(("Different first submenu", (first, msg)))
        for _ in range(25):
            if category in msg:
                break
            msg = key("Down", .32)
        expect(msg, category)
        if category in msg:
            expect(key("Right"), "ChatGPT")
            expect(key("Down"), "Gemini")
        key("Escape")
        key("Escape")
        msg = key("Super_L+i", 2)
        if menu and menu in msg:
            missing.append(("Super+i opened the menu",msg))
        expect(key("Insert+Tab"), "Ara" if tr else "Search")
        key("F6")
        title = sp.check_output(["xdotool","getwindowfocus","getwindowname"], text=True)
        expect(title, "Kontrol Merkezi" if tr else "Control Center")
        key("alt+F4")
        if Path("/usr/bin/google-chrome").exists():
            launch("google-chrome", "--no-first-run", "--no-default-browser-check",
                   "--user-data-dir=" + str(home/"browser"), "--disable-background-networking",
                   "--disable-component-update", "--disable-sync", "--disable-extensions",
                   "--host-resolver-rules=MAP * ~NOTFOUND", "about:blank")
            def focused_browser():
                return "Chrome" in sp.run(["xdotool","getwindowfocus","getwindowname"],
                                          capture_output=True,text=True).stdout
            wait_for(focused_browser, 18)
            time.sleep(1)
            key("F6")
            assert focused_browser(), "Browser F6 was intercepted"
            key("Super_L+d", .8)
            cycle("Başlat" if tr else "Start")
            cycle("Chrome")
            cycle("Ses" if tr else "Sound")
            cycle(desktop)
        if dock:
            assert dock.poll() is None, "Dock exited"
        assert not missing, missing
    finally:
        for proc in reversed(processes):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(3)
                except sp.TimeoutExpired:
                    proc.kill()
                    proc.wait()


def test_desktop(lang, baseline):
    print(lang, "baseline" if baseline else "candidate", flush=True)
    with tempfile.TemporaryDirectory(prefix="dock-reader-") as folder:
        home = Path(folder)
        cfg = home / ".config/linda"
        plugins = cfg / "scratchpad/globalPlugins"
        plugins.mkdir(parents=True)
        (plugins/"speechCheck.py").write_text(PLUGIN)
        ini = Path("/etc/skel/.config/linda/nvda.ini").read_text().replace(
            "showWelcomeDialogAtStartup = True", "showWelcomeDialogAtStartup = False")
        if lang.startswith("en"):
            ini = ini.replace("language = tr","language = en").replace("voice = tr","voice = en-us")
        (cfg/"nvda.ini").write_text(ini+"\n[development]\nenableScratchpadDir = True\n")
        (home/"Desktop").mkdir()
        env = dict(HOME=folder, XDG_RUNTIME_DIR=folder, LANG=lang, ACCESSIBILITY_ENABLED="1",
                   XDG_CURRENT_DESKTOP="MATE", DESKTOP_SESSION="mate", NO_AT_BRIDGE="0",
                   PATH="/usr/local/bin:/usr/bin:/bin", PULSE_SERVER="unix:"+folder+"/pulse/native",
                   TEST_NOTIFICATIONS=os.getenv("TEST_NOTIFICATIONS",""),
                   PRIVATE_DOCK=folder, BASELINE="1" if baseline else "")
        result = sp.run(["xvfb-run","-a","dbus-run-session","--","python3",str(Path(__file__).resolve())],
                        cwd=folder, env=env, stderr=sp.PIPE, timeout=100)
        if result.returncode:
            print(result.stderr.decode(errors="replace")[-2000:])
            raise SystemExit(result.returncode)


if __name__ == "__main__":
    if os.geteuid() == 0:
        raise SystemExit("Use an ordinary user")
    if os.getenv("PRIVATE_DOCK") == os.getcwd() and Path.cwd().name.startswith("dock-reader-"):
        exercise(Path.cwd())
    else:
        parser = argparse.ArgumentParser()
        parser.add_argument("locale", nargs="?", choices=["tr_TR.UTF-8","en_US.UTF-8"])
        parser.add_argument("--baseline", action="store_true")
        args = parser.parse_args()
        for locale in [args.locale] if args.locale else ["tr_TR.UTF-8","en_US.UTF-8"]:
            test_desktop(locale, args.baseline)
