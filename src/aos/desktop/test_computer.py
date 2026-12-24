"""Run test_computer.sh in a Debian desktop test environment."""
import os
from pathlib import Path
import subprocess as sp
import time
import socket
import threading
import pyatspi as at
import gi
gi.require_version("MateMenu", "2.0")
from gi.repository import GLib, MateMenu

def key(*args):
    sp.run(["xdotool", "key", *args], check=True)
    time.sleep(.35)


def visible():
    def visit(node):
        if node.getState().contains(at.STATE_SHOWING):
            if node.name:
                yield node.name, node.getRoleName(), node.getState().contains(at.STATE_SELECTED)
        for child in node:
            yield from visit(child)
    return [item for app in desktop if app.name == "caja" for item in visit(app)]


def check(name, selected=False, *, roles=(), partial=False):
    for _ in range(24):
        items = visible()
        for label, role, active in items:
            if (roles and role not in roles) or (selected and not active):
                continue
            if (name in label if partial else name == label):
                print("OK", role, label, flush=True)
                return
        time.sleep(.15)
    raise AssertionError((name, roles, [item for item in items if not roles or item[1] in roles][:70]))


def exercise():
    global desktop
    if not str(Path.home()).startswith("/tmp/") or os.getuid() == 0:
        raise RuntimeError("Use a private test session as a standard user")
    desktop = at.Registry.getDesktop(0)
    tr = os.environ["LANG"].startswith("tr")
    tree = MateMenu.Tree.new("mate-applications.menu", MateMenu.TreeFlags.NONE)
    tree.load_sync()
    it = tree.get_root_directory().iter()
    while (kind := it.next()) != MateMenu.TreeItemType.INVALID:
        if kind == MateMenu.TreeItemType.ENTRY and it.get_entry().get_desktop_file_id() == "accessimind-computer.desktop":
            print("OK Start", flush=True)
            break
    else:
        raise AssertionError("This PC missing from Start")
    procs = []
    def launch(cmd):
        procs.append(sp.Popen(cmd))
    try:
        bridge = Path.home() / ".cache/accessimind-os/hardware.sock"
        bridge.parent.mkdir(parents=True, exist_ok=True)
        listener = socket.socket(socket.AF_UNIX)
        listener.bind(str(bridge))
        listener.listen()
        def serve():
            with listener:
                for _ in range(2):
                    with listener.accept()[0] as client:
                        assert client.recv(32) == b"drives\n"
                        client.sendall(b'[{"letter":"D","label":"Sample Disk","total":4096,"free":2048}]\n')
        threading.Thread(target=serve, daemon=True).start()
        launch(["marco", "--no-composite"])
        title = "Bu Bilgisayar" if tr else "This PC"
        launch(["python3", str(Path(__file__).with_name("accessimind-taskbar"))])
        launch(["caja", "--force-desktop", "--no-default-window"])
        time.sleep(2)
        check(title)
        app = next(app for app in desktop if app.name == "caja")
        icon = at.findDescendant(app, lambda node: node.name == title)
        x, y, w, h = icon.queryComponent().getExtents(at.DESKTOP_COORDS)
        sp.run(["xdotool", "mousemove", str(x+w//2), str(y+h//2), "click", "1"], check=True)
        key("Shift+F10")
        check("Sistem özellikleri" if tr else "System properties")
        key("Escape", "Return")
        time.sleep(1)
        check("Yönet" if tr else "Manage")
        check("AccessiMind OS", roles=("table cell",), partial=True)
        check("Sample Disk (D:)", roles=("table cell",), partial=True)
        key("Down")
        check("Sample Disk (D:)", True, roles=("table cell",), partial=True)
        key("F5")
        check("Sample Disk (D:)", True, roles=("table cell",), partial=True)
        key("Shift+F10")
        check("Sistem özellikleri" if tr else "System properties", roles=("menu item",))
        key("Escape")
        key("Alt_L")
        check("Dosya" if tr else "File", True)
        key("Right")
        check("Düzen" if tr else "Edit", True)
        key("Right")
        check("Görünüm" if tr else "View", True)
        key("Down", "Escape", "Escape")
        key("ctrl+l")
        key("Escape")
        (Path.home() / "Navigation-test.txt").write_bytes(b"x" * 37)
        folder = Path.home() / "Sample-folder"
        nested = folder / "Nested"
        nested.mkdir(parents=True)
        (folder / "first.txt").write_bytes(b"a" * 100)
        (nested / "second.txt").write_bytes(b"b" * 23)
        key("alt+Home")
        time.sleep(.5)
        headers = ("table column header", "column header")
        check("Boyut" if tr else "Size", roles=headers)
        check("Değiştirilme Tarihi" if tr else "Date Modified", roles=headers)
        check("Navigation-test.txt", roles=("table cell",))
        check("Sample-folder", roles=("table cell",))
        check("123 bayt" if tr else GLib.format_size(123), roles=("table cell",), partial=True)
        assert not any(active and role == "menu" for _, role, active in visible())
        key("Alt_L")
        check("Dosya" if tr else "File", True)
        key("Escape")
        menu = sp.Popen(["python3", "-I", str(Path(__file__).with_name("accessimind_computer.py")), "--menu"])
        procs.append(menu)
        time.sleep(1)
        key("Escape")
        assert menu.wait(timeout=3) == 0
        print("OK popup", flush=True)
    finally:
        for proc in reversed(procs):
            proc.terminate()
            proc.wait(timeout=3)


if __name__ == "__main__":
    exercise()
