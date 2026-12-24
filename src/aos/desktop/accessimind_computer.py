"""This PC launcher and Caja extension for AccessiMind OS."""
import os
import json
import stat
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
import platform
import shutil
import socket
import subprocess
import sys
from pathlib import Path

import gi
gi.require_version("Caja", "2.0")
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Caja, Gdk, Gio, GLib, GObject, Gtk

LAUNCHER = "/usr/local/bin/accessimind-computer"
BRIDGE = Path.home() / ".cache/accessimind-os/hardware.sock"
NATIVE = "/usr/bin/accessimind-disks"


def t(tr, en):
    return tr if GLib.get_language_names()[0].startswith("tr") else en


def actions():
    yield "open", t("Aç", "Open"), ["caja", "computer:///"]
    yield "new", t("Yeni pencerede aç", "Open in new window"), ["caja", "--browser", "computer:///"]
    if os.access("/usr/bin/accessimind-disks", os.X_OK):
        yield "disks", t("Tüm diskler ve bölümler", "All disks and partitions"), ["/usr/bin/accessimind-disks"]
    for folder, label in (("Shared", t("Ortak klasör", "Shared folder")),
                          ("Windows", t("Windows paylaşımı", "Windows share"))):
        path = "/mnt/" + folder
        if os.path.ismount(path):
            yield folder, label, ["caja", path]
    yield "manage", t("Yönet", "Manage"), [shutil.which("gnome-disks") or "mate-control-center"]
    yield "usage", t("Disk kullanımını incele", "Analyze disk usage"), ["mate-disk-usage-analyzer"]
    yield "network", t("Ağ sürücüsüne bağlan…", "Connect to network drive…"), ["caja-connect-server"]
    yield "properties", t("Sistem özellikleri", "System properties"), [LAUNCHER, "--properties"]


def message(body, error=False):
    dialog = Gtk.MessageDialog(buttons=Gtk.ButtonsType.CLOSE, text=t("Bu Bilgisayar", "This PC"),
                               message_type=Gtk.MessageType.ERROR if error else Gtk.MessageType.INFO)
    dialog.format_secondary_text(body)
    dialog.run()
    dialog.destroy()


def launch(argv):
    try:
        subprocess.Popen(argv)
    except OSError as exc:
        message(str(exc), True)


def request(command):
    with socket.socket(socket.AF_UNIX) as peer:
        peer.settimeout(8 if command == "drives" else 62)
        peer.connect(str(BRIDGE))
        peer.sendall(command.encode("ascii") + b"\n")
        with peer.makefile("rb") as response:
            return response.readline(65536)


def drive_path(letter):
    return Path("/mnt/AccessiMindDrives") / str(os.getuid()) / letter


def open_drive(letter, detach=False):
    target = drive_path(letter)
    try:
        if request(("eject" if detach else "mount") + letter) == b"ok\n":
            if detach:
                message(t("Sürücünün Linux bağlantısı kesildi.", "Drive disconnected from Linux."))
                return
            if target.is_mount() and os.access(target, os.R_OK | os.X_OK):
                os.execlp("caja", "caja", str(target))
    except OSError:
        pass
    if detach:
        message(t("Açık dosya ve klasörleri kapatıp tekrar deneyin.",
                  "Close open files and folders and try again."), True)
    else:
        message(t("{}: Linux’a bağlanamadı. Sürücüyü kontrol edip F5 ile yenileyin.",
                  "{}: could not be mounted in Linux. Check the drive and press F5.").format(letter), True)


def main(option):
    if option.startswith(("--drive=", "--eject=")) and len(option) == 9 and "A" <= option[-1] <= "Z":
        open_drive(option[-1], option.startswith("--eject="))
    elif option == "--properties":
        disk = shutil.disk_usage("/")
        memory = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
        message("\n".join([platform.node(), platform.freedesktop_os_release()["PRETTY_NAME"],
                           platform.release() + " " + platform.machine(),
                           t("Bellek", "Memory") + ": " + GLib.format_size(memory),
                           t("Dosya sistemi", "File system") + ": " + GLib.format_size(disk.total),
                           t("Boş alan", "Free space") + ": " + GLib.format_size(disk.free)]))
    elif option == "--menu":
        menu = Gtk.Menu()
        for _, title, argv in actions():
            item = Gtk.MenuItem.new_with_label(title)
            item.connect("activate", lambda _, cmd=argv: launch(cmd))
            menu.append(item)
        menu.connect("selection-done", lambda *_: Gtk.main_quit())
        menu.show_all()
        menu.popup(None, None, None, None, 0, Gtk.get_current_event_time())
        menu.select_first(True)
        Gtk.main()
    else:
        os.execlp("caja", "caja", "computer:///")


def find_bar(widget):
    if isinstance(widget, Gtk.MenuBar):
        return widget
    if isinstance(widget, Gtk.Container):
        for child in widget.get_children():
            bar = find_bar(child)
            if bar:
                return bar


def bind_alt(window):
    if getattr(window, "_am_alt_bound", False):
        return
    bar = find_bar(window)
    if not bar:
        return
    window._am_alt_bound = True
    for item in bar.get_children():
        label = item.get_label() or ""
        if label.replace("_", "") == "Düzenle":
            item.set_label(label[:-2] if "_" in label[:-2] else "Dü_zen")
    pending = False

    def cancel(*_):
        nonlocal pending
        pending = False
        return False

    def press(_, event):
        nonlocal pending
        modifiers = event.state & Gtk.accelerator_get_default_mod_mask()
        pending = event.keyval == Gdk.KEY_Alt_L and not modifiers
        return False

    def release(_, event):
        activate = pending and event.keyval == Gdk.KEY_Alt_L
        cancel()
        if activate and bar.get_mapped() and bar.get_children():
            bar.select_first(True)
            return True
        return False

    window.connect("key-press-event", press)
    window.connect("key-release-event", release)
    window.connect("focus-out-event", cancel)
    window.connect("button-press-event", cancel)


def capacity(name, free, total):
    return t("{} · {} boş / {}", "{} · {} free of {}").format(
        name, GLib.format_size(free), GLib.format_size(total))


def root_name():
    device = os.stat("/").st_dev
    link = Path("/sys/dev/block") / f"{os.major(device)}:{os.minor(device)}"
    name = "/dev/" + link.resolve().name if link.exists() else "/"
    return "AccessiMind OS (" + name + ")"


def drive_list():
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    title = t("Sürücüler", "Drives")
    model = Gtk.ListStore(str, object)
    view = Gtk.TreeView(model=model)
    view.get_accessible().set_name(title)
    view.append_column(Gtk.TreeViewColumn(title, Gtk.CellRendererText(), text=0))
    view.connect("row-activated", lambda _, path, col: launch(model[path][1]))
    scroll = Gtk.ScrolledWindow()
    scroll.set_min_content_height(92)
    scroll.set_max_content_height(180)
    scroll.set_propagate_natural_height(True)
    scroll.add(view)
    box.add(scroll)
    disk = shutil.disk_usage("/")
    model.append([capacity(root_name(), disk.free, disk.total), ["caja", "/"]])
    view.set_cursor(0)
    def focus():
        if view.get_mapped():
            view.grab_focus()
        return False
    view.connect("map", lambda *_: GLib.idle_add(focus))
    native = os.access(NATIVE, os.X_OK)

    refresh = Gtk.Button.new_with_label(t("Sürücüleri yenile", "Refresh drives"))
    box.pack_end(refresh, False, False, 0)
    def render(drives):
        if not refresh.get_parent():
            return
        selection, it = view.get_selection().get_selected()
        old = selection[it][1] if it else None
        while len(model) > 1:
            del model[1]
        for name, command in drives:
            model.append([name, command])
            if command == old:
                view.set_cursor(len(model)-1)
        if not view.get_selection().count_selected_rows():
            view.set_cursor(0)
        refresh.set_sensitive(True)
        box.show_all()

    def fetch():
        drives = []
        try:
            if native:
                rows = json.loads(subprocess.check_output([NATIVE, "--list"], timeout=8))
                for name, key in rows:
                    drives.append((name, [NATIVE, "--open", key]))
                GLib.idle_add(render, drives)
                return
            for item in json.loads(request("drives")):
                letter = item["letter"]
                if len(letter) != 1 or not "A" <= letter <= "Z":
                    continue
                name = item["label"].strip() or t("Yerel Disk", "Local Disk")
                drives.append((capacity(f"{name} ({letter}:)", item["free"], item["total"]),
                               [LAUNCHER, "--drive=" + letter]))
        except (OSError, ValueError, TypeError, KeyError, OverflowError, subprocess.SubprocessError):
            pass
        GLib.idle_add(render, drives)

    def reload(*_):
        if not refresh.get_sensitive():
            return
        refresh.set_sensitive(False)
        threading.Thread(target=fetch, daemon=True).start()
    refresh.connect("clicked", reload)
    def key(_, event):
        if event.keyval == Gdk.KEY_F5:
            reload()
            return True
        return False
    view.connect("key-press-event", key)
    def popup(event=None):
        _, it = view.get_selection().get_selected()
        if it is None:
            return False
        cmd = model[it][1]
        menu = Gtk.Menu()
        commands = [(t("Aç", "Open"), cmd)]
        if cmd[0] == LAUNCHER and cmd[1].startswith("--drive="):
            letter = cmd[1][-1]
            if drive_path(letter).is_mount():
                commands.append((t("Linux bağlantısını kes", "Disconnect from Linux"),
                                 [LAUNCHER, "--eject=" + letter]))
        else:
            commands.append((t("Yönet", "Manage"), [NATIVE] if native else ["mate-control-center"]))
        commands.append((t("Sistem özellikleri", "System properties"), [LAUNCHER, "--properties"]))
        for label, argv in commands:
            item = Gtk.MenuItem.new_with_label(label)
            item.connect("activate", lambda _, args=argv: launch(args))
            menu.append(item)
        menu.show_all()
        if event:
            menu.popup_at_pointer(event)
        else:
            menu.popup_at_widget(view, Gdk.Gravity.NORTH_WEST, Gdk.Gravity.NORTH_WEST, Gtk.get_current_event())
            menu.select_first(True)
        return True
    def clicked(_, event):
        if event.triggers_context_menu():
            hit = view.get_path_at_pos(int(event.x), int(event.y))
            if hit:
                view.set_cursor(hit[0])
                return popup(event)
        return False
    view.connect("popup-menu", lambda *_: popup())
    view.connect("button-press-event", clicked)
    if native:
        monitor = Gio.VolumeMonitor.get()
        hooks = [monitor.connect(signal, reload) for signal in
                 ("mount-added", "mount-removed", "volume-added", "volume-removed")]
        view.connect("destroy", lambda *_: [monitor.disconnect(h) for h in hooks])
    reload()
    return box


def folder_size(path):
    """Bound work per row. Never follow links or add mounted subtrees."""
    try:
        start = os.lstat(path)
        if not stat.S_ISDIR(start.st_mode) or path.split("/")[1] in ("sys", "proc", "dev", "run"):
            return "—"
        pending = [path]
        deadline = time.monotonic() + 2
        size = count = 0
        while pending:
            with os.scandir(pending.pop()) as entries:
                for entry in entries:
                    count += 1
                    if count > 30000 or time.monotonic() > deadline:
                        return t("Özelliklere bakın", "See properties")
                    info = entry.stat(follow_symlinks=False)
                    if info.st_dev != start.st_dev:
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        pending.append(entry.path)
                    elif stat.S_ISREG(info.st_mode):
                        size += info.st_size
        return GLib.format_size(size)
    except OSError:
        return "—"


class FolderSizes(GObject.GObject, Caja.ColumnProvider, Caja.InfoProvider):
    def __init__(self):
        super().__init__()
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.cache = OrderedDict()
        self.busy = set()

    def get_columns(self):
        return [Caja.Column(name="am_folder_size", attribute="am_folder_size",
                            label=t("Klasör boyutu", "Folder size"),
                            description=t("Alt klasörler dahil", "Including subfolders"))]

    def update_file_info(self, file):
        if file.get_uri_scheme() != "file" or not file.is_directory():
            return
        path = file.get_location().get_path()
        if not path or path == "/" or file.get_parent_uri() == "file:///":
            return
        stamp = file.get_string_attribute("date_modified")
        key = (path, stamp)
        cached = self.cache.get(key)
        if cached and time.monotonic() < cached[0]:
            file.add_string_attribute("am_folder_size", cached[1])
            return
        file.add_string_attribute("am_folder_size", "…")
        if key not in self.busy:
            self.busy.add(key)
            work = self.pool.submit(folder_size, path)
            work.add_done_callback(lambda result: GLib.idle_add(self.complete, file, key, result.result()))

    def complete(self, file, key, size):
        self.busy.discard(key)
        self.cache[key] = (time.monotonic() + 15, size)
        if len(self.cache) > 1024:
            self.cache.popitem(last=False)
        if not file.is_gone():
            file.invalidate_extension_info()
        return False


class ComputerExtension(GObject.GObject, Caja.MenuProvider, Caja.LocationWidgetProvider):
    def get_widget(self, uri, window):
        bind_alt(window)
        if uri.rstrip("/") != "computer:":
            return
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        content.add(drive_list())
        row = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, min_children_per_line=1)
        content.add(row)
        for key, label, argv in actions():
            if key in ("open", "new", "usage"):
                continue
            button = Gtk.Button.new_with_label(label)
            button.connect("clicked", lambda _, cmd=argv: launch(cmd))
            row.add(button)
        content.show_all()
        return content

    def items(self):
        result = []
        for key, label, argv in actions():
            if key == "open":
                continue
            item = Caja.MenuItem(name="AccessiMind::" + key, label=label, tip=label)
            item.connect("activate", lambda _, cmd=argv: launch(cmd))
            result.append(item)
        return result

    def get_file_items(self, window, files):
        if len(files) == 1 and files[0].get_uri() == "x-caja-desktop:///computer":
            return self.items()

    def get_background_items(self, window, folder):
        if folder.get_uri_scheme() == "computer":
            return self.items()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
