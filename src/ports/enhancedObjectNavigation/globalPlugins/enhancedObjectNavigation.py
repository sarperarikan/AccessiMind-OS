# SPDX-License-Identifier: GPL-2.0-or-later
# Linux keyboard subset, AccessiMind 2026-12-22, based on Emil-18's commands.
from time import monotonic
import api
import controlTypes
import globalPluginHandler
import gui
import languageHandler
import ui
import wx
from globalCommands import commands, SCRCAT_OBJECTNAVIGATION
from linuxPlatform import ownGui, sessionLock
from scriptHandler import script


def tr(turkish, english):
    return turkish if languageHandler.getLanguage().startswith("tr") else english


# Windows Enhanced Object Navigation keys. Compare enum names so older Reader
# builds without a given AT-SPI role can still use the other commands.
_FIELDS = "BUTTON TOGGLEBUTTON CHECKBOX RADIOBUTTON EDITABLETEXT COMBOBOX TAB TABCONTROL"
ROLES = {
    "b": "BUTTON TOGGLEBUTTON", "k": "LINK", "e": "EDITABLETEXT",
    "p": "STATICTEXT PARAGRAPH", "d": "DOCUMENT", "l": "LIST",
    "i": "LISTITEM", "o": "TOOLBAR", "t": "TABLE", "c": "COMBOBOX",
    "h": "HEADING", "x": "CHECKBOX", "r": "RADIOBUTTON", "g": "GRAPHIC",
    "z": "STATUSBAR", "u": "GROUPING", "q": "TAB TABCONTROL",
    "f": _FIELDS, "m": "MENUITEM MENUBAR MENU MENUBUTTON POPUPMENU CHECKMENUITEM RADIOMENUITEM",
    "v": "TREEVIEW TREEVIEWITEM", "n": "LANDMARK",
}


def matches(obj, key, role):
    name = obj.role.name
    if key == "s":
        return name == role
    if key in ("j", "w", "y"):
        return obj.isFocusable and (key != "y" or name in _FIELDS.split())
    if key in "123456" and key:
        return name == "HEADING" and str(obj.positionInfo.get("level")) == key
    if key:
        return name in ROLES[key].split()
    return obj.presentationType == obj.presType_content


def windowPath(obj, root):
    path = []
    while obj and len(path) < 128:
        path.append(obj)
        if obj == root:
            return path[::-1]
        obj = obj.parent
    return []


def visible(obj):
    states = obj.states
    return controlTypes.State.INVISIBLE not in states and controlTypes.State.PROTECTED not in states


def walk(path, reverse):
    # Preorder in both directions. Never follow the foreground window's siblings.
    while path:
        obj = path[-1]
        if reverse:
            if len(path) == 1:
                return
            path.pop()
            sibling = obj.previous
            if sibling:
                path.append(sibling)
                while visible(path[-1]) and len(path) < 128:
                    child = path[-1].lastChild
                    if not child:
                        break
                    path.append(child)
        else:
            child = obj.firstChild if visible(obj) and len(path) < 128 else None
            if child:
                path.append(child)
            else:
                while len(path) > 1:
                    sibling = path.pop().next
                    if sibling:
                        path.append(sibling)
                        break
                else:
                    return
        yield path[-1]


class Browse:
    def label(self, key):
        return controlTypes.Role[ROLES[key].split()[0]].displayString

    def cancel(self):
        self.pending = None

    def move(self, key, reverse):
        self.cancel()
        if sessionLock.isLocked():
            return
        root = api.getForegroundObject()
        self.pending = self._find(root, key, reverse)
        self._step(self.pending, root)

    def _find(self, root, key, reverse):
        path = windowPath(api.getNavigatorObject(), root) or windowPath(api.getFocusObject(), root)
        if not path:
            ui.message(tr("Pencereye erişilemedi", "Window unavailable"))
            return
        role = path[-1].role.name
        seen = set()
        for obj in walk(path, reverse):
            token = getattr(obj, "node", id(obj))
            if token in seen or len(seen) >= 2048:
                ui.message(tr("Tarama sınırına ulaşıldı", "Scan limit reached"))
                return
            seen.add(token)
            if visible(obj) and matches(obj, key, role) and api.setNavigatorObject(obj):
                commands.script_navigatorObject_current(None)
                return
            yield
        ui.message(tr("Önceki öğe yok", "No previous item") if reverse
                   else tr("Sonraki öğe yok", "No next item"))

    def _step(self, pending, root):
        if self.pending is not pending:
            return
        try:
            if sessionLock.isLocked() or api.getForegroundObject() != root:
                self.cancel()
                return
            limit = monotonic() + .012
            for _ in pending:
                if monotonic() >= limit:
                    wx.CallLater(10, self._step, pending, root)
                    return
        except Exception:
            ui.message(tr("Nesneye erişilemedi", "Object unavailable"))
        self.cancel()


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    createAccessiMindObjectBrowser = Browse
    scriptCategory = SCRCAT_OBJECTNAVIGATION
    active = busy = closed = False

    def releaseAccessiMindNavigation(self):
        if self.active:
            self.browse.cancel()
            self.active = False
            self.clearGestureBindings()
            self.bindGestures(self.__gestures)

    @script(gesture="kb:NVDA+shift+control+space",
            description=tr("Nesne gezinimini aç veya kapat", "Toggle object navigation"))
    def script_navigationMode(self, gesture):
        if sessionLock.isLocked():
            return
        if self.active:
            self.browse.cancel()
        else:
            for plugin in globalPluginHandler.runningPlugins:
                release = getattr(plugin, "releaseAccessiMindObjPad", None)
                if release:
                    release()
            self.browse = Browse()
        self.active = not self.active
        self.clearGestureBindings()
        self.bindGestures(self.__gestures)
        if self.active:
            for key in ("leftArrow", "rightArrow", "upArrow", "downArrow", "space"):
                self.bindGesture("kb:" + key, "move")
            self.bindGesture("kb:escape", "navigationMode")
            for key in ("enter", "numpadEnter"):
                self.bindGesture("kb:" + key, "move")
            for key in (*ROLES, *"sjwy123456"):
                self.bindGesture("kb:" + key, "browse")
                self.bindGesture("kb:shift+" + key, "browse")
            ui.message(tr("Nesne gezinimi açık. Çıkış için Escape.", "Object navigation on. Escape exits."))
        else:
            ui.message(tr("Nesne gezinimi kapalı", "Object navigation off"))

    def script_browse(self, gesture):
        if self.active:
            self.browse.move(gesture.mainKeyName.lower(), "shift" in gesture.modifierNames)

    def script_move(self, gesture):
        self.browse.cancel()
        if sessionLock.isLocked():
            return
        actions = {"leftarrow": commands.script_navigatorObject_previous,
                   "rightarrow": commands.script_navigatorObject_next,
                   "uparrow": commands.script_navigatorObject_parent,
                   "downarrow": commands.script_navigatorObject_firstChild,
                   "enter": commands.script_review_activate,
                   "numpadenter": commands.script_review_activate,
                   "space": commands.script_review_activate}
        actions[gesture.mainKeyName.lower()](gesture)

    @script(gesture="kb:NVDA+control+enter",
            description=tr("Penceredeki nesneleri listele", "List objects in the window"))
    def script_search(self, gesture):
        if self.busy or self.closed or sessionLock.isLocked():
            return
        self.busy = True
        ui.message(tr("Nesneler aranıyor", "Finding objects"))
        ownGui.whenNvdaKeysReleased(lambda: self._step([api.getForegroundObject()], [], [], 0))

    def _step(self, todo, labels, objects, count):
        if self.closed or sessionLock.isLocked():
            self.busy = False
            return
        limit = monotonic() + .015
        try:
            while todo and count < 256:
                obj = todo.pop()
                count += 1
                if obj is None:
                    continue
                if count > 1 and obj.next:
                    todo.append(obj.next)
                states = obj.states
                if controlTypes.State.INVISIBLE in states or controlTypes.State.PROTECTED in states:
                    continue
                if obj.firstChild:
                    todo.append(obj.firstChild)
                if obj.name:
                    labels.append(f"{obj.name[:140]} — {obj.role.displayString}")
                    objects.append(obj)
                if monotonic() > limit:
                    wx.CallLater(10, self._step, todo, labels, objects, count)
                    return
            if labels:
                self._choose(labels, objects)
            else:
                ui.message(tr("Nesne bulunamadı", "No objects found"))
        except Exception:
            ui.message(tr("Nesneye erişilemedi", "Object unavailable"))
        self.busy = False

    def _choose(self, labels, objects):
        gui.mainFrame.prePopup()
        try:
            with wx.SingleChoiceDialog(gui.mainFrame, tr("Nesne seçin", "Choose an object"),
                                       tr("Nesneler", "Objects"), labels) as dialog:
                dialog.SetSelection(0)
                if dialog.ShowModal() == wx.ID_OK:
                    wx.CallLater(150, self._navigate, objects[dialog.GetSelection()])
        finally:
            gui.mainFrame.postPopup()

    def _navigate(self, obj):
        if not self.closed and not sessionLock.isLocked() and api.setNavigatorObject(obj):
            commands.script_navigatorObject_current(None)

    def terminate(self):
        if self.active:
            self.browse.cancel()
        self.closed = True
        super().terminate()
