"""X11 shell shortcuts. F6 grabs belong to the shell windows, never the root."""
import struct
from gi.repository import GLib
from Xlib import X, XK, Xatom, display, error
from Xlib.ext import ge, xinput as xi


class SuperTap:
    """Transient key-down bitmap to deduplicate auto-repeat. No event history."""
    def __init__(self, supers):
        self.supers = supers
        self.held = 0
        self.pending = None

    def update(self, kind, code, timestamp):
        down = kind in (xi.RawKeyPress, xi.RawButtonPress)
        is_super = kind in (xi.RawKeyPress, xi.RawKeyRelease) and code in self.supers
        if code > 255:
            self.pending = None
            return False
        bit = 1 << (code + (256 if kind in (xi.RawButtonPress, xi.RawButtonRelease) else 0))
        pending = self.pending
        self.pending = None
        if down:
            if is_super and self.held == 0:
                self.pending = code, timestamp
            self.held |= bit
        else:
            self.held &= ~bit
            if is_super and pending and code == pending[0] and self.held == 0:
                return (timestamp - pending[1]) % (2 ** 32) < 1200
        return False


class ShellKeys:
    shortcuts = {XK.XK_t: 'tasks', XK.XK_b: 'tray', XK.XK_Escape: 'start',
                 XK.XK_n: 'notifications'}

    def __init__(self, cycle, start, shortcut=None):
        self.cycle = cycle
        self.start = start
        self.shortcut = shortcut
        self.grabs = {}
        self.d = display.Display()
        self.root = self.d.screen().root
        self.windows = set()
        self.f6 = self.d.keysym_to_keycode(XK.XK_F6)
        self.tap = SuperTap({self.d.keysym_to_keycode(sym) for sym in
                             (XK.XK_Super_L, XK.XK_Super_R)})
        self.active = self.d.intern_atom('_NET_ACTIVE_WINDOW')
        self.wm = self.d.intern_atom('_NET_SUPPORTING_WM_CHECK')
        self.clients = self.d.intern_atom('_NET_CLIENT_LIST')
        self.wtype = self.d.intern_atom('_NET_WM_WINDOW_TYPE')
        self.desktop = self.d.intern_atom('_NET_WM_WINDOW_TYPE_DESKTOP')
        self.root.change_attributes(event_mask=X.PropertyChangeMask)
        self.opcode = self.d.query_extension(xi.extname).major_opcode
        # XI 2.1 delivers releases even while Marco owns a shortcut grab.
        xi.XIQueryVersion(display=self.d.display, opcode=self.opcode,
                          major_version=2, minor_version=1)
        mask = (xi.RawKeyPressMask | xi.RawKeyReleaseMask |
                xi.RawButtonPressMask | xi.RawButtonReleaseMask)
        self.root.xinput_select_events([(xi.AllMasterDevices, mask)])
        self._bind_shortcuts()
        self._refresh()
        self.watch_proxy()
        self.source = GLib.io_add_watch(self.d.fileno(), GLib.PRIORITY_DEFAULT,
                                        GLib.IO_IN, self._events)
        GLib.idle_add(self._drain)

    def _bind_shortcuts(self):
        if self.shortcut is None:
            return
        modifiers = self.d.get_modifier_mapping()
        locks = {0, X.LockMask}
        for index, codes in enumerate(modifiers):
            if any(code and self.d.keycode_to_keysym(code, 0) in
                   (XK.XK_Num_Lock, XK.XK_Scroll_Lock) for code in codes):
                locks |= {mask | (1 << index) for mask in locks}
        # Resolve letters in the active keymap (including Turkish F), never
        # physical US key positions. Leave other modifiers to applications.
        wanted = {}
        for sym, action in self.shortcuts.items():
            code = self.d.keysym_to_keycode(sym)
            if code:
                for mask in locks:
                    wanted[code, X.Mod4Mask | mask] = action
        for code, mask in self.grabs.keys() - wanted.keys():
            self.root.ungrab_key(code, mask)
        for code, mask in wanted.keys() - self.grabs.keys():
            self.root.grab_key(code, mask, False, X.GrabModeAsync, X.GrabModeAsync,
                               onerror=error.CatchError(error.BadAccess))
        self.grabs = wanted
        self.d.flush()

    def watch_dock(self, xid):
        if xid and xid != self.root.id and xid not in self.windows:
            window = self.d.create_resource_object('window', xid)
            window.change_attributes(event_mask=X.StructureNotifyMask,
                                     onerror=error.CatchError(error.BadWindow))
            for locks in (0, X.LockMask, X.Mod2Mask, X.LockMask | X.Mod2Mask):
                for shift in (0, X.ShiftMask):
                    window.grab_key(self.f6, locks | shift, False, X.GrabModeAsync,
                                    X.GrabModeAsync, onerror=error.CatchError())
            self.windows.add(xid)
            self.d.flush()

    def watch_proxy(self):
        # With no active application Marco parks keyboard focus on its own
        # unnamed input window. Bind F6 there as well, never on the root.
        if not self.d: return False
        wm = self.root.get_full_property(self.wm, Xatom.WINDOW)
        active = self.root.get_full_property(self.active, Xatom.WINDOW)
        if not wm or not len(wm.value) or (active and len(active.value) and active.value[0]):
            return False
        focus = self.d.get_input_focus().focus
        if hasattr(focus, 'id'):
            mask = self.d.display.info.resource_id_mask
            if (focus.id & ~mask) == (int(wm.value[0]) & ~mask):
                self.watch_dock(focus.id)
        return False

    def _refresh(self):
        clients = self.root.get_full_property(self.clients, X.AnyPropertyType)
        for xid in clients.value if clients else ():
            if xid in self.windows:
                continue
            window = self.d.create_resource_object('window', xid)
            try:
                kinds = window.get_full_property(self.wtype, X.AnyPropertyType)
                if kinds and self.desktop in kinds.value:
                    self.watch_dock(xid)
                elif 'AccessimindTaskbar' in (window.get_wm_class() or ()):
                    self.watch_dock(xid)
            except error.BadWindow:
                continue

    def _events(self, fd, condition):
        self._drain()
        return True

    def _drain(self):
        while self.d and self.d.pending_events():
            event = self.d.next_event()
            if event.type == X.MappingNotify and event.request in (X.MappingKeyboard, X.MappingModifier):
                self.d.refresh_keyboard_mapping(event)
                self.tap.supers = {self.d.keysym_to_keycode(sym) for sym in
                                   (XK.XK_Super_L, XK.XK_Super_R)}
                self._bind_shortcuts()
            elif event.type == X.PropertyNotify and event.atom == self.clients:
                self._refresh()
            elif event.type == X.PropertyNotify and event.atom == self.active:
                GLib.timeout_add(60, self.watch_proxy)
            elif event.type == X.DestroyNotify:
                self.windows.discard(event.window.id)
            elif event.type == X.KeyRelease:
                # Our own passive grabs can suppress XI raw releases. Keep
                # SuperTap's held bitmap accurate in either release order.
                self.tap.update(xi.RawKeyRelease, event.detail, event.time)
            elif event.type == X.KeyPress and event.detail == self.f6:
                self.cycle(-1 if event.state & X.ShiftMask else 1)
            elif event.type == X.KeyPress:
                action = self.grabs.get((event.detail, event.state & 0xff))
                if action:
                    self.tap.pending = None
                    self.shortcut(action)
            elif event.type == ge.GenericEventCode and event.extension == self.opcode:
                # XI_RawEvent after the generic event header, native byte order.
                timestamp, code = struct.unpack_from('=II', event.data, 2)
                if self.tap.update(event.evtype, code, timestamp):
                    self.start()
        return False

    def close(self):
        if self.d:
            GLib.source_remove(self.source)
            self.d.close()
            self.d = None
