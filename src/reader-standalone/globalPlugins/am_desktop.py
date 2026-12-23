"""AccessiMind Reader shell navigation. Use only live AT-SPI nodes."""
from collections import deque
from time import monotonic

import globalPluginHandler
import gui
import languageHandler
import ui
import wx
from linuxPlatform import ownGui, sessionLock
from linuxPlatform.atspi import client as atspi
from scriptHandler import script


def _t(en, tr):
    return tr if (languageHandler.getLanguage() or "").lower().startswith("tr") else en


_SHELLS = {
    "accessimind-taskbar",
    "mate-panel", "mate panel", "mate-notification-area-applet", "notification-area-applet",
    "wnck-applet", "clock-applet", "indicator-applet", "mate-indicator-applet",
    "lxpanel", "lxqt-panel", "lxqt panel", "xfce4-panel", "xfce panel", "wrapper-2.0",
    "gnome-shell", "gnome shell", "gnome-panel", "plasmashell", "plasma desktop shell",
    "plasma", "cinnamon", "cinnamon-panel",
}
_MENUS = {"menu", "menu bar", "menu item", "check menu item", "radio menu item", "popup menu", "push button menu"}
_CONTROLS = _MENUS | {"button", "push button", "toggle button", "check box", "radio button", "icon", "slider", "list item"}
_GROUPS = {"panel", "tool bar", "applet", "status bar", "group", "grouping", "section"}
_BRANCHES = _GROUPS | _CONTROLS | {
    "frame", "window", "layered pane", "root pane", "filler", "embedded",
    "desktop frame", "viewport", "scroll pane", "list", "list box", "unknown", "page tab list",
}
_TRAY = ("system tray", "notification", "status notifier", "indicator", "quick settings",
         "volume", "sound", "wi-fi", "ses ", "network", "battery", "bluetooth", "clock",
         "bildirim", "sistem tepsi", "hızlı ayar", "ses düzey", "ses seviyesi", "pil durumu", "saat")
_MENU = ("applications", "launcher", "start menu", "menu", "activities", "menü",
         "uygulamalar", "başlat", "etkinlikler")


def _name(c, node):
    return (c.name(node).strip() or c.description(node).strip())


def _scan(c, mode):
    work = deque()
    for app in c.children(c.desktop(), 128):
        yield None
        try:
            shell = c.name(app).strip()
            if shell.casefold() in _SHELLS:
                work.extend((n, shell, False, 0) for n in c.children(app, 32))
        except atspi.NodeGone:
            continue
    seen = set()
    while work and len(seen) < 640:
        node, context, tray, depth = work.popleft()
        if node in seen:
            continue
        seen.add(node)
        yield None
        try:
            role = c.role(node)
            if role not in _BRANCHES:
                continue
            states = c.states(node)
            if states.intersection({"defunct", "iconified"}):
                continue
            name = _name(c, node)
            key = name.casefold().replace("i\u0307", "i")
            tray = tray or role == "status bar" or (role == "filler" and key in {"bildirim alanı", "notification area"}) or any(token in key for token in _TRAY)
            menu = role in _MENUS or key == "start" or any(token in key for token in _MENU)
            if name and "showing" in states and role in _CONTROLS | _GROUPS:
                if mode == "panel" or (mode == "tray" and tray) or (mode == "menu" and menu):
                    yield (node, role, name, context)
            if depth < 12:
                if role in _GROUPS and name:
                    context = name
                work.extend((n, context, tray, depth+1) for n in c.children(node, 48))
        except atspi.NodeGone:
            continue


def _fallback(mode):
    """Alternatives when a shell has not exposed its own controls."""
    if mode == "panel":
        from globalPlugins.accessimind_panels import _items
        for item in _items(atspi.client, True):
            if not item:
                yield None
            else:
                yield (item, "windowShortcut", item[2], _t("Window", "Pencere"))
        return
    from gi.repository import Gio
    for app in Gio.AppInfo.get_all():
        yield None
        if not app.should_show() or not app.get_id():
            continue
        name = app.get_display_name()
        if mode == "tray":
            ident = app.get_id().lower()
            cats = (getattr(app,"get_categories",lambda: "")() or "").split(";")
            if not ("Settings" in cats or any(key in ident for key in
                    ("control-center","systemsettings","pavucontrol","nm-connection-editor","blueman-manager"))):
                continue
        if name:
            yield (app.get_id(),"appShortcut",name,_t("Application","Uygulama"))


def _activate(c, item):
    if sessionLock.isLocked():
        return
    node, role, name, _ = item
    if role == "windowShortcut":
        from globalPlugins.accessimind_panels import _activate as activateWindow
        return activateWindow(node)
    if role == "appShortcut":
        from gi.repository import Gio, GLib
        app = Gio.DesktopAppInfo.new(node)
        try:
            if app and app.should_show() and app.get_display_name() == name and app.launch([], None):
                return
        except GLib.Error:
            pass
        ui.message(_t("Application unavailable.", "Uygulama açılamadı."))
        return
    try:
        states = c.states(node)
        if "showing" in states and "defunct" not in states and c.role(node) == role and _name(c, node) == name:
            interfaces = c.interfaces(node)
            if role in _CONTROLS and "Action" in interfaces and c.doAction(node, 0):
                return
            if "Component" in interfaces and c.grabFocus(node):
                return
    except atspi.NodeGone:
        pass
    ui.message(_t("Item unavailable. Reopen the list.", "Öğeye erişilemedi. Listeyi yeniden açın."))


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    _busy = False
    _closed = False
    _dialog = None

    @script(description=_t("Desktop panel controls", "Masaüstü panel denetimleri"),
            category="AccessiMind Reader", gesture="kb:NVDA+shift+alt+p")
    def script_shellPanel(self, gesture):
        self._open("panel")

    @script(description=_t("Notification area", "Bildirim alanı"),
            category="AccessiMind Reader", gesture="kb:NVDA+shift+alt+t")
    def script_shellTray(self, gesture):
        self._open("tray")

    @script(description=_t("Desktop menus", "Masaüstü menüleri"),
            category="AccessiMind Reader", gesture="kb:NVDA+shift+alt+m")
    def script_shellMenus(self, gesture):
        self._open("menu")

    def _open(self, mode):
        if self._closed or self._busy or sessionLock.isLocked():
            return
        self._busy = True
        ui.message(_t("Preparing list", "Liste hazırlanıyor"))
        ownGui.whenNvdaKeysReleased(lambda: self._step(mode, _scan(atspi.client, mode), []))

    def _step(self, mode, iterator, items):
        if self._closed or sessionLock.isLocked():
            self._busy = False
            return
        finish = monotonic() + 0.014
        try:
            for item in iterator:
                if item:
                    items.append(item)
                if monotonic() >= finish:
                    wx.CallLater(5, self._step, mode, iterator, items)
                    return
            if items:
                self._choose(mode, sorted(items, key=lambda i: i[1] not in _CONTROLS))
            elif mode in ("panel","tray","menu"):
                self._step(mode+"Fallback",_fallback(mode),[])
                return
            else:
                ui.message(_t("No accessible items found.", "Erişilebilir öğe bulunamadı."))
        except Exception:
            from logHandler import log
            log.exception("AccessiMind desktop navigation")
            ui.message(_t("Unable to open list.", "Liste açılamadı."))
        self._busy = False

    def _choose(self, mode, items):
        if mode.endswith("Fallback"):
            items.sort(key=lambda item:item[2].casefold())
        title = {"panelFallback": _t("Panel unavailable. Open windows", "Panel erişilemedi. Açık pencereler"),
                 "menuFallback": _t("Menu unavailable. Applications", "Menü erişilemedi. Uygulamalar"),
                 "trayFallback": _t("Tray unavailable. Settings", "Bildirim alanına erişilemedi. Ayarlar"),
                 "panel": _t("Desktop panel", "Masaüstü paneli"),
                 "tray": _t("Notification area", "Bildirim alanı"),
                 "menu": _t("Desktop menus", "Masaüstü menüleri")}[mode]
        labels = [f"{i}. {' '.join(name.split())[:140]} — {context[:64]}"
                  for i, (_, role, name, context) in enumerate(items, 1)]
        gui.mainFrame.prePopup()
        try:
            self._dialog = wx.SingleChoiceDialog(
                gui.mainFrame, _t("Select with arrows. Enter to activate. Escape to cancel.",
                                  "Oklarla seçin. Enter ile etkinleştirin. Escape ile iptal edin."),
                title, labels)
            self._dialog.SetSelection(0)
            wx.CallAfter(self._focus)
            if self._dialog.ShowModal() == wx.ID_OK and self._dialog.GetSelection() >= 0:
                item = items[self._dialog.GetSelection()]
                wx.CallLater(120, lambda: not self._closed and _activate(atspi.client, item))
        finally:
            if self._dialog:
                self._dialog.Destroy()
                self._dialog = None
            gui.mainFrame.postPopup()

    def _focus(self):
        if self._dialog and self._dialog.IsShown():
            self._dialog.Raise()
            for child in self._dialog.GetChildren():
                if isinstance(child, wx.ListBox):
                    child.SetFocus()
                    break

    def terminate(self):
        self._closed = True
        if self._dialog and self._dialog.IsModal():
            self._dialog.EndModal(wx.ID_CANCEL)
        super().terminate()
