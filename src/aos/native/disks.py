#!/usr/bin/python3
"""Expose internal filesystems omitted by GVfs without bypassing UDisks policy."""
import os
import sys
import json
import shutil
import subprocess
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gio, GLib, Gtk

SERVICE = "org.freedesktop.UDisks2"
ROOT = "/org/freedesktop/UDisks2"
FS = SERVICE + ".Filesystem"


def t(tr, en):
    return tr if GLib.get_language_names()[0].startswith("tr") else en


def path(value):
    return os.fsdecode(bytes(value).rstrip(b"\0"))


def volumes(objects):
    for key, obj in sorted(objects.items()):
        block = obj.get(SERVICE + ".Block")
        if not block or not block["Size"] or block["HintIgnore"]:
            continue
        device = path(block["Device"])
        if device.startswith(("/dev/loop", "/dev/ram", "/dev/zram")):
            continue
        mounts = [path(p) for p in obj.get(FS, {}).get("MountPoints", [])]
        mount = mounts[0] if mounts else ""
        state = mount or (t("Bağlı değil", "Unmounted") if FS in obj else
                          t("Diskler ile yönet", "Manage in Disks"))
        readonly = block["ReadOnly"]
        if mount:
            try:
                usage = shutil.disk_usage(mount)
                state += t(" · {} boş / {}", " · {} free of {}").format(
                    GLib.format_size(usage.free), GLib.format_size(usage.total))
                readonly |= bool(os.statvfs(mount).f_flag & os.ST_RDONLY)
            except OSError:
                pass
        if readonly:
            state += t(" (salt okunur)", " (read-only)")
        fs_type = block["IdType"]
        name = block["IdLabel"] or obj.get(SERVICE + ".Partition", {}).get("Name")
        if not name:
            drive = objects.get(block.get("Drive"), {}).get(SERVICE + ".Drive", {})
            name = drive.get("Model") or t("Yerel Disk", "Local Disk")
        label = " · ".join(filter(None, (name, device, fs_type.upper(),
                                          GLib.format_size(block["Size"]) if not mount else "", state)))
        yield label, key, device, mount, FS in obj


def read_volumes(bus):
    reply = bus.call_sync(SERVICE, ROOT, "org.freedesktop.DBus.ObjectManager",
                          "GetManagedObjects", None, None, Gio.DBusCallFlags.NONE, 5000)
    return list(volumes(reply.unpack()[0]))


class Disks(Gtk.Window):
    def __init__(self):
        super().__init__(title=t("Tüm diskler ve bölümler", "All disks and partitions"))
        self.set_default_size(760, 390)
        self.set_border_width(12)
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        self.add(layout)
        self.model = Gtk.ListStore(str, str, str, str, bool)
        self.view = Gtk.TreeView(model=self.model)
        self.view.get_accessible().set_name(self.get_title())
        self.view.append_column(Gtk.TreeViewColumn(self.get_title(), Gtk.CellRendererText(), text=0))
        self.view.connect("row-activated", lambda *_: self.run_action("open"))
        self.view.connect("popup-menu", lambda *_: self.popup())
        self.view.connect("button-press-event", self.clicked)
        scroll = Gtk.ScrolledWindow()
        scroll.add(self.view)
        layout.pack_start(scroll, True, True, 0)
        self.commands = {"open": t("Aç veya bağla", "Open or mount"),
                         "unmount": t("Bağlantıyı kes", "Unmount"),
                         "manage": t("Yönet", "Manage"),
                         "reload": t("Yenile", "Refresh")}
        buttons = Gtk.Box(spacing=8)
        self.buttons = {}
        for action, name in self.commands.items():
            btn = Gtk.Button.new_with_label(name)
            btn.connect("clicked", lambda _, a=action: self.run_action(a))
            self.buttons[action] = btn
            buttons.add(btn)
        layout.pack_end(buttons, False, False, 0)
        self.view.get_selection().connect("changed", self.update)
        self.connect("key-press-event", self.key)
        self.connect("destroy", Gtk.main_quit)
        self.pending = None
        self.bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        for interface, signal in (("ObjectManager", "InterfacesAdded"),
                                  ("ObjectManager", "InterfacesRemoved"),
                                  ("Properties", "PropertiesChanged")):
            self.bus.signal_subscribe(SERVICE, "org.freedesktop.DBus." + interface, signal,
                                      None, None, Gio.DBusSignalFlags.NONE, self.changed)
        self.show_all()
        self.refresh()
        self.view.grab_focus()

    def changed(self, *_):
        if not self.pending:
            self.pending = GLib.timeout_add(350, self.refresh)

    def selected(self):
        model, it = self.view.get_selection().get_selected()
        return model[it] if it is not None else None

    def update(self, *_):
        row = self.selected()
        self.buttons["open"].set_sensitive(bool(row and row[4]))
        self.buttons["manage"].set_sensitive(row is not None)
        self.buttons["unmount"].set_sensitive(bool(row and row[3].startswith(("/media/", "/run/media/", "/mnt/"))))

    def error(self, exc):
        dialog = Gtk.MessageDialog(transient_for=self, modal=True, buttons=Gtk.ButtonsType.CLOSE,
                                   message_type=Gtk.MessageType.ERROR, text=self.get_title())
        dialog.format_secondary_text(exc.message)
        dialog.run()
        dialog.destroy()

    def refresh(self):
        self.pending = None
        row = self.selected()
        old = row[1] if row else None
        try:
            entries = read_volumes(self.bus)
        except GLib.Error as exc:
            self.error(exc)
            return False
        self.model.clear()
        index = 0
        for i, entry in enumerate(entries):
            self.model.append(entry)
            if entry[1] == old:
                index = i
        if len(self.model):
            self.view.set_cursor(index)
        self.update()
        return False

    def run_action(self, action):
        if action == "reload":
            return self.refresh()
        row = self.selected()
        if not row:
            return
        _, key, device, mount, filesystem = row
        if action == "manage" or not filesystem:
            subprocess.Popen(["gnome-disks", "--block-device", device])
        elif action == "open" and mount:
            subprocess.Popen(["caja", mount])
        elif self.buttons[action].get_sensitive():
            method = "Mount" if action == "open" else "Unmount"
            self.get_child().set_sensitive(False)
            self.bus.call(SERVICE, key, FS, method, GLib.Variant("(a{sv})", ({},)), None,
                          Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION, 120000,
                          None, self.finished, method)

    def finished(self, bus, result, method):
        self.get_child().set_sensitive(True)
        try:
            reply = bus.call_finish(result).unpack()
            if method == "Mount":
                subprocess.Popen(["caja", reply[0]])
        except GLib.Error as exc:
            self.error(exc)
        self.refresh()
        self.view.grab_focus()

    def key(self, _, event):
        if event.keyval == Gdk.KEY_F5:
            self.refresh()
            return True
        return False

    def clicked(self, view, event):
        if not event.triggers_context_menu():
            return False
        hit = view.get_path_at_pos(int(event.x), int(event.y))
        if not hit:
            return False
        view.set_cursor(hit[0])
        return self.popup(event)

    def popup(self, event=None):
        menu = Gtk.Menu()
        for action, label in self.commands.items():
            if self.buttons[action].get_sensitive():
                item = Gtk.MenuItem.new_with_label(label)
                item.connect("activate", lambda _, a=action: self.run_action(a))
                menu.append(item)
        menu.show_all()
        if event:
            menu.popup_at_pointer(event)
        else:
            menu.popup_at_widget(self.view, Gdk.Gravity.NORTH_WEST, Gdk.Gravity.NORTH_WEST, Gtk.get_current_event())
            menu.select_first(True)
        return True


if __name__ == "__main__":
    if sys.argv[1:] == ["--list"]:
        rows = read_volumes(Gio.bus_get_sync(Gio.BusType.SYSTEM))
        print(json.dumps([(label, key) for label, key, _, mount, fs in rows
                          if fs and mount not in ("/", "/run/live/medium", "/boot/efi")]))
        sys.exit(0)
    window = Disks()
    if len(sys.argv) == 3 and sys.argv[1] == "--open":
        for i, row in enumerate(window.model):
            if row[1] == sys.argv[2] and row[4]:
                window.view.set_cursor(i)
                window.run_action("open")
                break
    Gtk.main()
