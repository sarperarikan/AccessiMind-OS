"""Accessible session notifications, with a non-activating preview."""
import threading
import time
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Atk", "1.0")
from gi.repository import Atk, Gdk, GdkX11, GLib, Gtk, Pango
import flightmode
from notification_service import NotificationService


class NotificationCenter:
    def __init__(self, tray, t):
        self.t, self.tray = t, tray
        self.service = NotificationService(self.changed, self.popup)
        self.title = t("Bildirim merkezi", "Notification center")
        self.bell = tray._button("preferences-system-notifications-symbolic", "0",
                                 self.title, lambda *_: self.toggle())
        tray.extra = [self.bell]
        self.preview = None
        self.timeout = 0
        self.refreshing = False
        self.busy = False
        self.window = w = Gtk.Window(title=self.title)
        w.set_default_size(580, 440)
        w.set_position(Gtk.WindowPosition.CENTER)
        w.set_skip_taskbar_hint(True)
        w.set_border_width(14)
        w.connect("delete-event", lambda *_: self.hide())
        w.connect("key-press-event", self.key)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        w.add(box)
        self.status = Gtk.Label(xalign=0)
        self.status.get_accessible().set_role(Atk.Role.STATUSBAR)
        box.pack_start(self.status, False, False, 0)
        modes = Gtk.Box(spacing=8)
        box.pack_start(modes, False, False, 0)
        self.focus = Gtk.CheckButton.new_with_label(t("Odak modu", "Focus mode"))
        self.focus.set_active(self.service.focus)
        self.focus.get_accessible().set_description(t(
            "Yeni bildirimler sessizce listede birikir.",
            "Keep new notifications in the list without interruptions."))
        self.focus.connect("toggled", lambda b: self.service.set_focus(b.get_active()))
        modes.pack_start(self.focus, False, False, 0)
        self.flight = self.button(modes, t("Uçak modu", "Airplane mode"), self.fly)
        self.apps = self.button(modes, t("Uygulamalar", "Applications"), self.app_menu)
        self.model = Gtk.ListStore(str, str)
        self.view = Gtk.TreeView(model=self.model, headers_visible=False)
        self.view.get_accessible().set_name(t("Bildirimler", "Notifications"))
        self.view.get_accessible().set_description(t(
            "Enter ile oku veya aç. Delete ile sil.", "Enter to read or open. Delete to remove."))
        cell = Gtk.CellRendererText(ellipsize=Pango.EllipsizeMode.END, ypad=7)
        self.view.append_column(Gtk.TreeViewColumn(self.title, cell, text=1))
        self.view.connect("row-activated", lambda *_: self.activate())
        self.view.get_selection().connect("changed", self.selection)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(self.view)
        box.pack_start(scroll, True, True, 0)
        self.detail = Gtk.TextView(editable=False, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.detail.get_accessible().set_name(t("Bildirim ayrıntısı", "Notification details"))
        details = Gtk.ScrolledWindow()
        details.set_size_request(-1, 82)
        details.add(self.detail)
        box.pack_start(details, False, True, 0)
        row = Gtk.Box(spacing=6)
        box.pack_start(row, False, False, 0)
        self.actions = self.button(row, t("İşlemler", "Actions"), self.action_menu)
        self.delete = self.button(row, t("Sil", "Remove"), self.remove)
        self.mark = self.button(row, t("Tümünü okundu işaretle", "Mark all read"),
                                lambda *_: self.service.mark_read())
        self.clear = self.button(row, t("Tümünü temizle", "Clear all"), self.clear_all)
        self.button(row, t("Kapat", "Close"), lambda *_: self.hide())
        self.service.start()
        self.changed()

    def button(self, parent, text, callback):
        b = Gtk.Button.new_with_label(text)
        b.connect("clicked", callback)
        parent.pack_start(b, False, False, 0)
        return b

    def current(self):
        model, it = self.view.get_selection().get_selected()
        if it is not None:
            return next((n for n in self.service.history if str(n.id) == model[it][0]), None)

    def selection(self, *_):
        if self.refreshing:
            return
        item = self.current()
        self.detail.get_buffer().set_text(
            "\n".join((item.app, item.summary, item.body)) if item else "")
        for widget in (self.actions, self.delete, self.detail):
            widget.set_sensitive(bool(item))

    def changed(self):
        s, t = self.service, self.t
        count = sum(not n.read for n in s.history)
        status = t(f"{count} okunmamış bildirim", f"{count} unread notifications")
        if not s.available:
            status = t("Bildirim hizmeti kullanılamıyor", "Notification service unavailable")
        elif not s.history:
            status = t("Bildirim yok", "No notifications")
        if s.focus:
            status += t(" · Odak modu açık", " · Focus mode on")
        self.tray._label(self.bell, str(count), self.title + ", " + status + ", Windows+N")
        self.status.set_text(status)
        if self.preview and (s.focus or self.preview.app in s.muted or
                             not self.preview.active or self.preview not in s.history):
            self.close_popup()
        if not self.window.get_visible():
            return
        old = self.view.get_cursor()[0]
        old_id = self.model[old][0] if old is not None else None
        target = old.get_indices()[0] if old is not None else 0
        self.refreshing = True
        self.model.clear()
        for i, n in enumerate(s.history):
            state = t("Okundu", "Read") if n.read else t("Okunmadı", "Unread")
            stamp = time.strftime("%H:%M", time.localtime(n.timestamp))
            self.model.append([str(n.id), f"{state} · {n.app} · {stamp} · {n.summary}"])
            if str(n.id) == old_id:
                target = i
        if s.history:
            self.view.set_cursor(min(target, len(s.history)-1))
        self.refreshing = False
        self.selection()
        self.mark.set_sensitive(bool(count))
        self.clear.set_sensitive(bool(s.history))
        self.apps.set_sensitive(bool(s.history or s.muted))

    def hide(self):
        self.window.hide()
        return True

    def toggle(self):
        if self.window.get_visible() and self.window.is_active():
            return self.hide()
        self.close_popup()
        self.window.show_all()
        self.changed()
        if not self.busy:
            self.flight_state(flightmode.state())
        stamp = GdkX11.x11_get_server_time(self.window.get_window())
        self.window.present_with_time(stamp)
        self.window.get_window().focus(stamp)
        if self.service.history:
            self.view.set_cursor(0)
            self.view.grab_focus()
        else:
            self.focus.grab_focus()

    def key(self, _widget, event):
        if event.keyval == Gdk.KEY_Escape:
            return self.hide()
        if self.view.has_focus():
            if event.keyval == Gdk.KEY_Delete:
                self.remove()
                return True
            if event.keyval == Gdk.KEY_Menu or (event.keyval == Gdk.KEY_F10 and event.state & Gdk.ModifierType.SHIFT_MASK):
                self.action_menu(self.view)
                return True
        return False

    def activate(self):
        n = self.current()
        if n and self.service.invoke(n.id):
            self.hide()
        elif n:
            self.service.mark_read(n.id)
            self.detail.grab_focus()

    def remove(self, *_):
        item = self.current()
        if item:
            self.service.remove(item.id)
            (self.view if self.service.history else self.focus).grab_focus()

    def clear_all(self, *_):
        self.service.clear()
        self.focus.grab_focus()

    def menu(self, anchor, choices):
        menu = Gtk.Menu()
        for title, action in choices:
            entry = Gtk.MenuItem.new_with_label(title)
            entry.connect("activate", lambda _, fn=action: fn())
            menu.append(entry)
        menu.show_all()
        menu.popup_at_widget(anchor, Gdk.Gravity.SOUTH_WEST, Gdk.Gravity.NORTH_WEST,
                             Gtk.get_current_event())
        menu.select_first(True)

    def mute_action(self, app):
        muted = app in self.service.muted
        label = self.t("Sesi aç", "Unmute") if muted else self.t("Sessize al", "Mute")
        return (app + " · " + label, lambda: self.service.set_muted(app, not muted))

    def app_menu(self, button):
        apps = {n.app for n in self.service.history} | self.service.muted
        self.menu(button, [self.mute_action(app) for app in sorted(apps, key=str.casefold)])

    def action_menu(self, anchor):
        n = self.current()
        if not n:
            return
        choices = []
        if n.active:
            for key, label in n.actions:
                choices.append((label or self.t("Aç", "Open"),
                                lambda k=key: self.service.invoke(n.id, k)))
        if not n.read:
            choices.append((self.t("Okundu işaretle", "Mark read"),
                            lambda: self.service.mark_read(n.id)))
        choices.append(self.mute_action(n.app))
        self.menu(anchor, choices)

    def flight_state(self, mode):
        t = self.t
        self.busy = False
        self.flight.set_sensitive(mode != "unavailable")
        labels = {"windows": t("Uçak modu · Windows ayarları", "Airplane mode · Windows settings"),
                  "on": t("Uçak modu açık · Kapat", "Airplane mode on · Turn off"),
                  "off": t("Uçak modu kapalı · Aç", "Airplane mode off · Turn on"),
                  "unavailable": t("Uçak modu kullanılamıyor", "Airplane mode unavailable")}
        self.flight.set_label(labels.get(mode, t("Uçak modu · Yeniden dene", "Airplane mode · Retry")))
        if mode == "error":
            self.status.set_text(t("Uçak modu değiştirilemedi", "Could not change airplane mode"))
        return False

    def fly(self, button):
        if self.busy:
            return
        self.busy = True
        button.set_label(self.t("Uçak modu denetleniyor…", "Checking airplane mode…"))

        def run():
            try:
                result = flightmode.toggle()
            except RuntimeError:
                result = "error"
            GLib.idle_add(self.flight_state, result)
        threading.Thread(target=run, daemon=True).start()

    def close_popup(self):
        if self.timeout:
            GLib.source_remove(self.timeout)
            self.timeout = 0
        if self.preview:
            self.toast.destroy()
            self.preview = None
        return False

    def popup(self, item):
        self.close_popup()
        if self.window.get_visible() and self.window.is_active():
            return
        self.preview = item
        win = self.toast = Gtk.Window(type=Gtk.WindowType.POPUP)
        win.set_accept_focus(False)
        win.set_type_hint(Gdk.WindowTypeHint.NOTIFICATION)
        win.set_border_width(12)
        text = "\n".join(filter(None, (item.app, item.summary, item.body)))
        win.get_accessible().set_role(Atk.Role.NOTIFICATION)
        win.get_accessible().set_name(text[:500])
        b = Gtk.Button()
        label = Gtk.Label(label=text[:500], xalign=0, wrap=True, max_width_chars=38,
                          lines=5, ellipsize=Pango.EllipsizeMode.END)
        b.add(label)
        b.connect("clicked", lambda *_: self.toggle())
        win.add(b)
        win.show_all()
        display = win.get_display()
        rect = (display.get_primary_monitor() or display.get_monitor(0)).get_workarea()
        width, height = win.get_size()
        win.move(rect.x + rect.width - width - 10, rect.y + rect.height - height - 12)
        self.timeout = GLib.timeout_add_seconds(7, self.close_popup)

    def stop(self):
        self.close_popup()
        self.service.stop()
        self.window.destroy()
