"""Speak focus and selection changes in AT-SPI file views and lists."""
# SPDX-License-Identifier: GPL-2.0-or-later
from time import monotonic
from typing import NamedTuple

import api
import globalPluginHandler
import inputCore
import languageHandler
import ui
import wx
from linuxPlatform import sessionLock
from linuxPlatform.atspi import handler
from logHandler import log
from speech.extensions import pre_speech


class Snapshot(NamedTuple):
    parent: object
    node: object
    name: str
    selected: bool
    count: int | None
    items: dict


def snapshot(c, node, fallback=""):
    role = c.role(node)
    if role not in {"icon", "list item", "tree item", "table row", "table cell", "layered pane", "list"}:
        return
    container = role in {"layered pane", "list"}
    parent = node if container else c.parent(node)
    if not parent:
        return
    interfaces = c.interfaces(parent)
    items = {}
    count = None
    if "Table" in interfaces:
        rows = c.selectedRows(parent)
        count = len(rows)
        # GTK may return the Size column first. Linda's focused row carries
        # the accessible file name, including when columns have been reordered.
        if rows and c.cellPosition(node)[0] in rows:
            items[node] = c.name(node) or fallback.split("; ", 1)[0]
    elif "Selection" in interfaces:
        count = c.selectedCount(parent)
        if count <= 8:
            for index in range(count):
                child = c.selectedChild(parent, index)
                if child:
                    items[child] = c.name(child)
    if container:
        if not items:
            return
        node = next(reversed(items))
    states = c.states(node)
    if "defunct" in states or not ({"selectable", "selected"} & states or node in items):
        return
    return Snapshot(parent, node, c.name(node) or fallback.split("; ", 1)[0], "selected" in states or node in items, count, items)


def announcement(old, new, tr, gesture):
    same = old and old.parent == new.parent
    if same and old == new:
        return
    count = new.count
    if same and (gesture or old.node == new.node):
        added = new.items.keys() - old.items.keys()
        removed = old.items.keys() - new.items.keys()
        less = count is not None and old.count is not None and count < old.count
        if less or (old.node == new.node and old.selected and not new.selected):
            name = old.items[next(iter(removed))] if len(removed) == 1 else old.name
            message = name + (" seçimden çıkarıldı" if tr else " deselected")
        elif added or (new.selected and (not old.selected or count != old.count)):
            name = new.items[next(iter(added))] if len(added) == 1 else new.name
            message = name + (" seçildi" if tr else " selected")
        else:
            message = None
        if message:
            if count is not None:
                message += f", {count}" + (" öğe seçili" if tr else " selected")
            return message
    if new.selected:
        return "seçili" if tr else "selected"
    return "seçili değil" if tr else "not selected"


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.timer = self.previous = None
        self.closed = self.selectionKey = False
        self.spoken = None
        pre_speech.register(self.capture)
        inputCore.decide_executeGesture.register(self.observe)

    def capture(self, speechSequence):
        # Keep only the selection state already spoken by Linda, never file names.
        for part in speechSequence:
            if not isinstance(part, str):
                continue
            words = " " + part.strip().lower() + " "
            for state in ("seçili değil", "not selected", "seçili", "selected"):
                if f" {state} " in words:
                    self.spoken = (state, monotonic())
                    return

    def observe(self, gesture):
        key = (getattr(gesture, "mainKeyName", "") or "").lower()
        if key in {"uparrow", "downarrow", "leftarrow", "rightarrow", "space", "home", "end"}:
            mods = {m.lower() for m in getattr(gesture, "modifierNames", ())}
            wx.CallAfter(self.schedule, "shift" in mods or key == "space")
        return True

    def event_gainFocus(self, obj, nextHandler):
        nextHandler()
        self.schedule()

    def event_stateChange(self, obj, nextHandler):
        nextHandler()
        if obj == api.getFocusObject():
            self.schedule()

    def schedule(self, key=None):
        if self.closed:
            return
        if key is not None:
            self.selectionKey = key
        if self.timer:
            self.timer.Stop()
        self.timer = wx.CallLater(90, self.refresh)

    def refresh(self):
        self.timer = None
        old, gesture = self.previous, self.selectionKey
        self.previous = self.selectionKey = None
        if self.closed or sessionLock.isLocked():
            return
        try:
            focus = api.getFocusObject()
            node = getattr(focus, "node", None)
            if not node:
                return
            self.previous = snapshot(handler.client(), node, focus.name)
            if self.previous:
                message = announcement(old, self.previous, languageHandler.getLanguage().startswith("tr"), gesture)
                if message and not (self.spoken and self.spoken[0] == message and monotonic() - self.spoken[1] < .3):
                    ui.message(message)
                self.spoken = None
        except Exception:
            log.debugWarning("Selection unavailable", exc_info=True)

    def terminate(self):
        self.closed = True
        pre_speech.unregister(self.capture)
        inputCore.decide_executeGesture.unregister(self.observe)
        if self.timer:
            self.timer.Stop()
        super().terminate()
