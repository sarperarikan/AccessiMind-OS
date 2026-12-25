"""Session-only notification history and org.freedesktop.Notifications service."""
from dataclasses import dataclass, field
from html.parser import HTMLParser
import json
import logging
import os
from pathlib import Path
import tempfile
import time

from gi.repository import Gio, GLib

NAME = "org.freedesktop.Notifications"
PATH = "/org/freedesktop/Notifications"
INFO = Gio.DBusNodeInfo.new_for_xml("""
<node><interface name="org.freedesktop.Notifications">
 <method name="GetCapabilities"><arg direction="out" type="as"/></method>
 <method name="GetServerInformation">
  <arg direction="out" type="s"/><arg direction="out" type="s"/>
  <arg direction="out" type="s"/><arg direction="out" type="s"/>
 </method>
 <method name="Notify">
  <arg type="s"/><arg type="u"/><arg type="s"/><arg type="s"/>
  <arg type="s"/><arg type="as"/><arg type="a{sv}"/><arg type="i"/>
  <arg direction="out" type="u"/>
 </method>
 <method name="CloseNotification"><arg type="u"/></method>
 <signal name="NotificationClosed"><arg type="u"/><arg type="u"/></signal>
 <signal name="ActionInvoked"><arg type="u"/><arg type="s"/></signal>
</interface></node>""")


class _Text(HTMLParser):
    """Extract text only. No images, external loads or executable links."""
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def handle_starttag(self, tag, attrs):
        if tag in ('br', 'p', 'div'):
            self.parts.append('\n')
        elif tag == 'img':
            self.parts.append(dict(attrs).get('alt') or '')


def _plain(value):
    parser = _Text()
    try:
        parser.feed(value[:8192])
        parser.close()
        return ''.join(parser.parts).strip()
    except (AssertionError, ValueError):
        return value[:8192]


@dataclass
class Notification:
    id: int
    app: str
    summary: str
    body: str
    actions: tuple
    urgency: int
    resident: bool
    transient: bool
    timestamp: float = field(default_factory=time.time)
    read: bool = False
    active: bool = True
    timer: int = 0


class NotificationService:
    def __init__(self, on_change, on_popup):
        self._change = on_change
        self._popup = on_popup
        self.history = []
        self.available = False
        self._bus = None
        self._owner = self._registration = self._last = 0
        self.focus = False
        self.muted = set()
        self._settings = Path(GLib.get_user_config_dir())/'accessimind-os'/'notifications.json'
        try:
            saved = json.loads(self._settings.read_text(encoding='utf-8'))
            if isinstance(saved, dict):
                self.focus = saved.get('focus') is True
                if isinstance(saved.get('muted'), list):
                    self.muted = {s for s in saved['muted'] if isinstance(s, str)}
        except (OSError, ValueError, RecursionError):
            pass

    def _save(self):
        tmp = None
        try:
            self._settings.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            with tempfile.NamedTemporaryFile('w', dir=self._settings.parent, delete=False) as f:
                tmp = Path(f.name)
                json.dump(dict(focus=self.focus, muted=sorted(self.muted)), f)
            os.replace(tmp, self._settings)
        except OSError:
            logging.warning("Unable to persist notification preferences")
            if tmp:
                tmp.unlink(missing_ok=True)
        self._change()

    def set_focus(self, enabled):
        self.focus = bool(enabled)
        self._save()

    def set_muted(self, app, enabled):
        (self.muted.add if enabled else self.muted.discard)(app)
        self._save()

    def start(self):
        if not self._owner:
            self._owner = Gio.bus_own_name(
                Gio.BusType.SESSION, NAME, Gio.BusNameOwnerFlags.REPLACE,
                self._connect, self._acquired, self._lost)

    def _connect(self, bus, name):
        self._bus = bus
        self._registration = bus.register_object(PATH, INFO.interfaces[0], self._call)

    def _acquired(self, bus, name):
        self.available = True
        self._change()

    def _lost(self, bus, name):
        self.available = False
        self._change()

    def stop(self):
        self.clear()
        if self._registration:
            self._bus.unregister_object(self._registration)
        if self._owner:
            Gio.bus_unown_name(self._owner)
        self._registration = self._owner = 0
        self._bus = None
        self.available = False

    def _call(self, bus, sender, path, interface, method, params, invocation):
        if method == 'GetCapabilities':
            result = GLib.Variant('(as)', (['actions', 'body', 'persistence'],))
        elif method == 'GetServerInformation':
            result = GLib.Variant('(ssss)', ('AccessiMind OS', 'AccessiMind', '1.0', '1.2'))
        elif method == 'Notify':
            result = GLib.Variant('(u)', (self._notify(*params.unpack()),))
        elif method == 'CloseNotification':
            if not self._close(params.unpack()[0], 3):
                invocation.return_dbus_error('org.freedesktop.DBus.Error.InvalidArgs',
                                             'No active notification for this ID')
                return
            result = None
        else:
            invocation.return_dbus_error('org.freedesktop.DBus.Error.UnknownMethod', method)
            return
        invocation.return_value(result)

    def _find(self, id):
        return next((item for item in self.history if item.id == id), None)

    def _notify(self, app, replace, icon, summary, body, actions, hints, timeout):
        old = self._find(replace)
        if old and old.active:
            self._cancel(old)
            self.history.remove(old)
            old.active = False
            id = replace
        else:
            self._last = self._last % 0xffffffff + 1
            while self._find(self._last):
                self._last = self._last % 0xffffffff + 1
            id = self._last
        urgency = hints.get('urgency', 1)
        if type(urgency) is not int or urgency not in (0, 1, 2):
            urgency = 1
        pairs = tuple((key, label[:256]) for key, label in
                      zip(actions[:32:2], actions[1:32:2]) if key and len(key) <= 256)
        desktop = hints.get('desktop-entry')
        if not app and isinstance(desktop, str):
            app = desktop
        item = Notification(id, app[:256], summary[:1024], _plain(body), pairs, urgency,
                            hints.get('resident') is True, hints.get('transient') is True)
        self.history.insert(0, item)
        if len(self.history) > 100:
            self._finish(self.history.pop(), 4)
        if timeout < 0:
            timeout = 0 if urgency == 2 else 8000
        if timeout:
            item.timer = GLib.timeout_add(timeout, self._expire, item)
        self._change()
        if not self.focus and item.app not in self.muted and item.active:
            self._popup(item)
        return id

    def _emit(self, name, args):
        if self.available and not self._bus.is_closed():
            self._bus.emit_signal(None, PATH, NAME, name, args)

    def _cancel(self, item):
        if item.timer:
            GLib.source_remove(item.timer)
            item.timer = 0

    def _expire(self, item):
        item.timer = 0
        self._close(item.id, 1)
        return GLib.SOURCE_REMOVE

    def _finish(self, item, reason):
        if item.active:
            self._cancel(item)
            item.active = False
            self._emit('NotificationClosed', GLib.Variant('(uu)', (item.id, reason)))

    def _close(self, id, reason):
        item = self._find(id)
        if not item or not item.active:
            return False
        self._finish(item, reason)
        if item.transient:
            self.history.remove(item)
        self._change()
        return True

    def dismiss(self, id):
        return self._close(id, 2)

    def remove(self, id):
        item = self._find(id)
        if item:
            self._finish(item, 2)
            self.history.remove(item)
            self._change()

    def clear(self):
        for item in self.history:
            self._finish(item, 2)
        self.history.clear()
        self._change()

    def mark_read(self, id=None):
        changed = False
        for item in self.history:
            if (id is None or item.id == id) and not item.read:
                item.read = changed = True
        if changed:
            self._change()

    def invoke(self, id, key='default'):
        item = self._find(id)
        if not item or not item.active or not any(k == key for k, _ in item.actions):
            return False
        self._emit('ActionInvoked', GLib.Variant('(us)', (id, key)))
        item.read = True
        if item.resident:
            self._change()
        else:
            self.dismiss(id)
        return True
