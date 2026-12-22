#!/usr/bin/python3
"""Pointer-following GTK magnifier. Pixels stay in this X11 session."""
import os
import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk


def t(tr, en):
    language = os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG", "")
    return tr if language.startswith("tr") else en


def crop(px, py, width, height, w, h, avoid):
    """Largest available rectangle around the pointer outside the lens."""
    left, top, aw, ah = avoid
    regions = ((0, 0, width, top), (0, top+ah, width, height),
               (0, 0, left, height), (left+aw, 0, width, height))
    best = None
    for x0, y0, x1, y1 in regions:
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(width, x1), min(height, y1)
        if x0 <= px < x1 and y0 <= py < y1:
            cw, ch = min(x1-x0, w), min(y1-y0, h)
            if best is None or cw*ch > best[2]*best[3]:
                x = min(x1-cw, max(x0, px-cw//2))
                y = min(y1-ch, max(y0, py-ch//2))
                best = (x, y, cw, ch)
    return best


class Lens(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app)
        self.set_keep_above(True)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_border_width(5)
        self.stick()
        self.factor = 2
        self.bottom = False
        self.root = self.get_screen().get_root_window()
        self.pointer = self.get_display().get_default_seat().get_pointer()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.add(box)
        bar = Gtk.Box(spacing=4)
        box.pack_start(bar, False, False, 0)
        self.level = Gtk.Label()
        bar.pack_start(self.level, True, True, 4)
        self.zoom(0)
        for label, name, action in [
                ("−", t("Uzaklaştır", "Zoom out"), lambda: self.zoom(-1)),
                ("+", t("Yakınlaştır", "Zoom in"), lambda: self.zoom(1)),
                (t("Taşı", "Move") + " (F8)", t("Üste veya alta taşı", "Move to top or bottom"), self.flip),
                (t("Kapat", "Close"), t("Kapat", "Close"), self.close)]:
            b = Gtk.Button.new_with_label(label)
            b.get_accessible().set_name(name)
            b.set_tooltip_text(name)
            b.connect("clicked", lambda _, f=action: f())
            bar.pack_start(b, False, False, 0)
        self.image = Gtk.Image()
        self.image.get_accessible().set_name(t("İşaretçinin çevresi", "Area around the pointer"))
        box.pack_start(self.image, True, True, 0)
        self.connect("key-press-event", self.key)
        self.connect("map-event", lambda *_: self.place())
        self.monitors = self.get_screen().connect("monitors-changed", lambda *_: self.place())
        self.timer = GLib.timeout_add(50, self.refresh)
        self.connect("destroy", self.cleanup)
        self.place()

    def cleanup(self, *_):
        GLib.source_remove(self.timer)
        self.get_screen().disconnect(self.monitors)

    def place(self):
        monitor = self.get_display().get_primary_monitor() or self.get_display().get_monitor(0)
        area = monitor.get_workarea()
        self.width, self.height = min(780, area.width-24), min(210, max(56, area.height//4))
        self.image.clear()
        self.image.set_size_request(self.width, self.height)
        req = self.get_preferred_size()[1]
        width, height = req.width, req.height
        self.move(area.x + max(0, (area.width-width)//2),
                  area.y + (max(0, area.height-height) if self.bottom else 0))

    def flip(self):
        self.bottom = not self.bottom
        self.place()

    def zoom(self, delta):
        self.factor = max(2, min(12, self.factor+delta))
        text = t("Büyüteç", "Magnifier") + " " + str(self.factor) + "×"
        self.set_title(text)
        self.level.set_text(text)

    def key(self, window, event):
        if event.keyval in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add):
            self.zoom(1)
        elif event.keyval in (Gdk.KEY_minus, Gdk.KEY_KP_Subtract):
            self.zoom(-1)
        elif event.keyval == Gdk.KEY_F8:
            self.flip()
        elif event.keyval == Gdk.KEY_Escape:
            self.close()
        else:
            return False
        return True

    def refresh(self):
        if not self.get_mapped() or self.get_window().get_state() & Gdk.WindowState.ICONIFIED:
            return True
        _, px, py = self.pointer.get_position()
        frame = self.get_window().get_frame_extents()
        z = self.factor
        rect = crop(px, py, self.root.get_width(), self.root.get_height(),
                    self.width//z, self.height//z, (frame.x, frame.y, frame.width, frame.height))
        if not rect:
            # Keep controls clickable. F8 uncovers the obscured area.
            return True
        x, y, w, h = rect
        pixels = Gdk.pixbuf_get_from_window(self.root, x, y, w, h)
        if pixels:
            image = pixels.scale_simple(w*z, h*z, GdkPixbuf.InterpType.NEAREST)
            # X11 root captures omit the mouse. Mark its tip with a contrasting cross.
            cx, cy = (px-x)*z, (py-y)*z
            for size, color in ((3, 0x000000ff), (1, 0xffff00ff)):
                for dx, dy in ((10, size), (size, 10)):
                    x0, y0 = max(cx-dx, 0), max(cy-dy, 0)
                    image.new_subpixbuf(x0, y0, min(w*z, cx+dx+1)-x0,
                                        min(h*z, cy+dy+1)-y0).fill(color)
            self.image.set_from_pixbuf(image)
        return True


def activate(app):
    window = app.get_active_window() or Lens(app)
    window.show_all()
    window.present()


if __name__ == "__main__":
    app = Gtk.Application(application_id="org.accessimind.Magnifier")
    app.connect("activate", activate)
    raise SystemExit(app.run())
