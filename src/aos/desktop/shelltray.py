'''Keyboard-accessible MATE notification area for Linux and the WSL panel.'''
import datetime
import os
from pathlib import Path
import re
import socket
import subprocess
import threading

import gi
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk, Gdk


def request(path, page):
    if page not in ("wifi", "bluetooth", "sound", "microphone", "network", "airplane"):
        raise ValueError(page)
    with socket.socket(socket.AF_UNIX) as peer:
        peer.settimeout(5)
        peer.connect(str(path))
        peer.sendall((page + "\n").encode("ascii"))
        with peer.makefile("rb") as response:
            if response.readline(16) != b"ok\n":
                raise OSError("Panel unavailable")


def volume(text):
    channels = re.findall(r"(\d+)%", text)
    return max(map(int, channels), default=None)


def pulse(*args):
    return subprocess.run(["pactl", *args], check=True, text=True,
                          capture_output=True, timeout=2, env=dict(os.environ, LC_ALL="C")).stdout


def status():
    level = muted = battery = None
    try:
        level = volume(pulse("get-sink-volume", "@DEFAULT_SINK@"))
        muted = pulse("get-sink-mute", "@DEFAULT_SINK@").strip().endswith("yes")
    except (OSError, subprocess.SubprocessError):
        level = None
    for path in Path("/sys/class/power_supply").glob("*/capacity"):
        try:
            if path.with_name("type").read_text().strip() == "Battery":
                battery = int(path.read_text())
                break
        except (ValueError, OSError):
            continue
    return level, muted, battery


def launch(command):
    # Reap without waiting for a long-lived desktop window to close.
    proc = subprocess.Popen([command], stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            start_new_session=True)
    threading.Thread(target=proc.wait, daemon=True).start()


class Tray(Gtk.Box):
    def __init__(self, tr):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=1)
        self.tr = tr
        self._alive = True
        self._reading = False
        self._acting = False
        self._battery_present = False
        self.path = Path.home() / ".cache/accessimind-os/hardware.sock"
        self._host = bool(os.environ.get("AM_READER_PULSE") and self.path.is_socket())
        self.get_accessible().set_name(self.t("Bildirim alanı", "Notification area"))
        self.sound = self._button("audio-volume-high", "—", self.t("Ses", "Sound"), self._audio)
        self.wifi = self._button("network-wireless", "Wi-Fi", self.t("Wi-Fi ayarları", "Wi-Fi settings"),
                                 lambda b: self._open("nm-connection-editor", "wifi"))
        self.bluetooth = self._button("bluetooth", "", self.t("Bluetooth ayarları", "Bluetooth settings"),
                                      lambda b: self._open("blueman-manager", "bluetooth"))
        self.battery = self._button("battery", "", self.t("Pil", "Battery"),
                                    lambda b: self._open("mate-power-preferences"))
        self.battery.set_no_show_all(True)
        self.battery.hide()
        self.clock = self._button(None, "", self.t("Saat", "Clock"), self._time_menu)
        self._tick()
        self._refresh()
        self._sources = (GLib.timeout_add_seconds(5, self._refresh),
                         GLib.timeout_add_seconds(1, self._tick))
        self.connect("destroy", self._cleanup)

    @property
    def buttons(self):
        return [self.sound, self.wifi, self.bluetooth] + (
            [self.battery] if self._battery_present else []) + [self.clock] + getattr(self, "extra", [])

    def t(self, tr, en):
        return tr if self.tr else en

    def _cleanup(self, *_):
        self._alive = False
        for source in self._sources:
            GLib.source_remove(source)

    def _button(self, icon, short, name, action):
        button = Gtk.Button.new_with_label(short)
        button.set_can_focus(True)
        button.set_relief(Gtk.ReliefStyle.NONE)
        if icon:
            button.set_image(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.MENU))
            button.set_always_show_image(True)
        self._label(button, short, name)
        button.connect("clicked", action)
        self.pack_start(button, False, False, 0)
        return button

    @staticmethod
    def _label(button, short, name):
        if button.get_label() != short:
            button.set_label(short)
        if button.get_accessible().get_name() != name:
            button.get_accessible().set_name(name)
            button.set_tooltip_text(name)

    def _tick(self):
        now = datetime.datetime.now()
        short = now.strftime("%H:%M")
        self._label(self.clock, short, self.t("Saat ", "Clock ") + short + now.strftime(self.t(", %d.%m.%Y", ", %m/%d/%Y")))
        return True

    def _update(self, data):
        self._reading = False
        if not self._alive:
            return
        level, muted, battery = data
        short = "—" if level is None else f"{level}%"
        name = self.t("Ses", "Sound") + " " + (short if level is not None else self.t("bilinmiyor", "unknown"))
        if muted:
            name += self.t(", Sessiz", ", Muted")
        icon = "audio-volume-" + ("muted" if muted or level == 0 else "high")
        if self.sound.get_image().get_icon_name()[0] != icon:
            self.sound.get_image().set_from_icon_name(icon, Gtk.IconSize.MENU)
        self._label(self.sound, short, name)
        self._battery_present = battery is not None
        if self._battery_present:
            short = f"{battery}%"
            self._label(self.battery, short, self.t("Pil ", "Battery ") + short)
        self.battery.set_visible(self._battery_present)

    def _refresh(self):
        if self._alive and not self._reading:
            self._reading = True
            def worker():
                GLib.idle_add(self._update, status())
            threading.Thread(target=worker, daemon=True).start()
        return True

    def _done(self, failed):
        self._acting = False
        if not self._alive:
            return
        if failed:
            dialog = Gtk.MessageDialog(transient_for=self.get_toplevel(), modal=True,
                                       message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.CLOSE,
                                       text=self.t("İşlem yapılamadı. Aygıtı ve sistem ayarlarını kontrol edin.",
                                                   "Operation failed. Check the device and system settings."))
            dialog.connect("response", lambda d, _: d.destroy())
            dialog.show_all()
        else:
            self._refresh()

    def _action(self, callback):
        if self._acting:
            return
        self._acting = True
        def worker():
            try:
                callback()
            except (subprocess.SubprocessError, OSError):
                GLib.idle_add(self._done, True)
            else:
                GLib.idle_add(self._done, False)
        threading.Thread(target=worker, daemon=True).start()

    def _open(self, command, page=None):
        def worker():
            if page and self._host:
                request(self.path, page)
            else:
                launch(command)
        self._action(worker)

    def _menu(self, button, entries):
        menu = Gtk.Menu()
        menu.attach_to_widget(button, None)
        for label, callback in entries:
            item = Gtk.MenuItem.new_with_label(label)
            item.connect("activate", lambda _, fn=callback: fn())
            menu.append(item)
        menu.connect("selection-done", lambda m: m.destroy())
        menu.show_all()
        menu.popup_at_widget(button, Gdk.Gravity.NORTH_EAST, Gdk.Gravity.SOUTH_EAST, Gtk.get_current_event())
        menu.select_first(True)

    def _audio(self, button):
        def adjust(delta):
            current = volume(pulse("get-sink-volume", "@DEFAULT_SINK@"))
            if current is None:
                raise OSError()
            pulse("set-sink-volume", "@DEFAULT_SINK@", f"{max(0,min(100,current+delta))}%")
        entries = [
            (self.t("Sesi artır, yüzde 5", "Volume up, 5 percent"), lambda: self._action(lambda: adjust(5))),
            (self.t("Sesi azalt, yüzde 5", "Volume down, 5 percent"), lambda: self._action(lambda: adjust(-5))),
            (self.t("Sessize al veya sesi aç", "Toggle mute"),
             lambda: self._action(lambda: pulse("set-sink-mute", "@DEFAULT_SINK@", "toggle"))),
            (self.t("Ses ve mikrofon ayarları", "Sound and microphone settings"), lambda: self._open("mate-volume-control")),
        ]
        if self._host:
            entries += [("Windows " + self.t("ses ayarları", "sound settings"), lambda: self._open(None, "sound")),
                        ("Windows " + self.t("mikrofon izinleri", "microphone permissions"), lambda: self._open(None, "microphone"))]
        self._menu(button, entries)

    def _time_menu(self, button):
        entries = [(self.t("Sistem ayarları", "System settings"), lambda: self._open("mate-control-center"))]
        if not self._host:
            entries.append((self.t("Tarih ve saat", "Date and time"), lambda: self._open("mate-time-admin")))
        self._menu(button, entries)
