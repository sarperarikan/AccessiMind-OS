# SPDX-License-Identifier: GPL-2.0-or-later
"""Keyboard object browsing within one foreground window."""
import api
import controlTypes
import globalPluginHandler
import languageHandler
import ui
import wx
from globalCommands import commands, SCRCAT_OBJECTNAVIGATION
from linuxPlatform import sessionLock
from scriptHandler import script
from time import monotonic


def text(en, tr):
    return tr if languageHandler.getLanguage().startswith("tr") else en


roles = {
    "b": "BUTTON TOGGLEBUTTON MENUBUTTON", "k": "LINK", "h": "HEADING",
    "e": "EDITABLETEXT", "x": "CHECKBOX", "r": "RADIOBUTTON", "c": "COMBOBOX",
    "l": "LIST", "i": "LISTITEM", "t": "TABLE", "g": "GRAPHIC", "d": "LANDMARK",
    "p": "PARAGRAPH STATICTEXT", "q": "TAB TABCONTROL", "o": "TOOLBAR",
    "m": "MENUBAR MENUITEM POPUPMENU CHECKMENUITEM RADIOMENUITEM",
    "f": "BUTTON TOGGLEBUTTON CHECKBOX RADIOBUTTON COMBOBOX EDITABLETEXT",
}


def allowed(obj):
    states = obj.states
    return not any(s in states for s in (
        controlTypes.State.INVISIBLE, controlTypes.State.PROTECTED, controlTypes.State.DEFUNCT))


def lineage(obj, root):
    path = []
    while obj is not None and len(path) < 128:
        if not allowed(obj):
            return []
        path.append(obj)
        if obj == root:
            return path[::-1]
        obj = obj.parent
    return []


def traverse(path, reverse):
    # An explicit stack confines traversal to this window, even with broken parent links.
    while path:
        if reverse:
            if len(path) == 1:
                break
            node = path.pop().previous
            while node is not None:
                path.append(node)
                if len(path) == 128 or not allowed(node):
                    break
                node = node.lastChild
        else:
            node = path[-1]
            child = node.firstChild if len(path) < 128 and allowed(node) else None
            while child is None and len(path) > 1:
                child = path.pop().next
            if child is None:
                break
            path.append(child)
        if len(path) > 1:
            yield path[-1]


def matches(obj, key):
    if not allowed(obj):
        return False
    if key in roles:
        return obj.role.name in roles[key].split()
    if key.isdigit():
        return obj.role.name == "HEADING" and str(obj.positionInfo.get("level")) == key
    return obj.presentationType == obj.presType_content or obj.isFocusable


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    scriptCategory = SCRCAT_OBJECTNAVIGATION
    root = pending = None

    def releaseAccessiMindNavigation(self):
        if self.root is not None:
            self.pending = self.root = None
            self.clearGestureBindings()
            self.bindGestures(self.__gestures)

    releaseAccessiMindObjPad = releaseAccessiMindNavigation

    def terminate(self):
        self.releaseAccessiMindNavigation()
        super().terminate()

    def event_gainFocus(self, obj, nextHandler):
        try:
            if self.root is not None:
                self.pending = None
                if not self.valid():
                    self.releaseAccessiMindNavigation()
                elif obj.role.name in ("EDITABLETEXT", "PASSWORDTEXT"):
                    self.releaseAccessiMindNavigation()
                    ui.message(text("Focus mode", "Odak kipi"))
        finally:
            nextHandler()

    def valid(self):
        return (self.root is not None and not sessionLock.isLocked()
                and self.root == api.getForegroundObject())

    @script(gesture="kb:NVDA+alt+space", description=text(
        "Toggle object browse mode", "Nesne tarama kipini aç veya kapat"))
    def script_objectBrowse(self, gesture):
        if self.root is not None:
            self.releaseAccessiMindNavigation()
            ui.message(text("Focus mode", "Odak kipi"))
            return
        if sessionLock.isLocked():
            return
        root = api.getForegroundObject()
        if root is None or not lineage(api.getFocusObject(), root):
            ui.message(text("Window unavailable", "Pencereye erişilemedi"))
            return
        for plugin in tuple(globalPluginHandler.runningPlugins):
            if plugin is self:
                continue
            for method in ("releaseAccessiMindObjPad", "releaseAccessiMindNavigation"):
                release = getattr(plugin, method, None)
                if release:
                    release()
        self.root = root
        self.bindGesture("kb:escape", "objectBrowse")
        for key in (*roles, *"123456"):
            self.bindGesture("kb:" + key, "objectStep")
            self.bindGesture("kb:shift+" + key, "objectStep")
        for key in ("leftArrow", "rightArrow", "upArrow", "downArrow", "enter", "numpadEnter", "space"):
            self.bindGesture("kb:" + key, "objectStep")
        ui.message(text("Object browse mode. Escape exits.", "Nesne tarama kipi. Çıkmak için Escape."))

    def script_objectStep(self, gesture):
        self.pending = None
        if not self.valid():
            self.releaseAccessiMindNavigation()
            return
        key = gesture.mainKeyName.lower()
        try:
            path = lineage(api.getNavigatorObject(), self.root)
            if key in ("enter", "numpadenter", "space"):
                if path:
                    if path[-1].role.name == "EDITABLETEXT":
                        self.releaseAccessiMindNavigation()
                        ui.message(text("Focus mode", "Odak kipi"))
                        path[-1].setFocus()
                        return
                    commands.script_review_activate(gesture)
                    return
            else:
                path = path or lineage(api.getFocusObject(), self.root)
                if path:
                    reverse = key in ("uparrow", "leftarrow") or "shift" in gesture.modifierNames
                    self.pending = traverse(path, reverse)
                    self.scan(self.pending, key, reverse, set())
                    return
        except Exception:
            self.pending = None
        ui.message(text("Object unavailable", "Nesneye erişilemedi"))

    def scan(self, iterator, key, reverse, seen):
        if self.pending is not iterator:
            return
        try:
            if not self.valid():
                self.releaseAccessiMindNavigation()
                return
            until = monotonic() + .012
            for obj in iterator:
                token = getattr(obj, "node", id(obj))
                if token in seen or len(seen) >= 2048:
                    ui.message(text("Scan limit reached", "Tarama sınırına ulaşıldı"))
                    break
                seen.add(token)
                if matches(obj, key) and api.setNavigatorObject(obj):
                    commands.script_navigatorObject_current(None)
                    break
                if monotonic() >= until:
                    wx.CallLater(10, self.scan, iterator, key, reverse, seen)
                    return
            else:
                ui.message(text("No previous item", "Önceki öğe yok") if reverse else
                           text("No next item", "Sonraki öğe yok"))
        except Exception:
            ui.message(text("Object unavailable", "Nesneye erişilemedi"))
        self.pending = None
