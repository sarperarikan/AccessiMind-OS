"""Recover PCManFM-Qt keyboard focus when its focused filler wraps an unfocused list."""
# SPDX-License-Identifier: GPL-2.0-or-later
import api
import eventHandler
import globalPluginHandler
import inputCore
import wx
from linuxPlatform import sessionLock
from linuxPlatform.atspi import handler
from logHandler import log

_KEYS = {"home","end","downarrow","uparrow","leftarrow","rightarrow","pageup","pagedown","tab","space"}
_ITEMS = {"list item","table cell","tree item","icon"}

def focusedFile(c, window, cache=None):
    if not window or "active" not in c.states(window):
        return
    # Qt may expose no Collection. Its first focused descendant is a tab,
    # followed by the actual focused view in the layered pane.
    stack = [window]
    for _ in range(60):
        if not stack:
            return
        node = stack.pop()
        role = c.role(node)
        states = c.states(node)
        if "showing" not in states or "defunct" in states:
            continue
        if role in {"list","table","tree","tree table"}:
            wrapper = c.parent(node)
            if not wrapper or "focused" not in c.states(wrapper):
                continue
            item = None
            if "Selection" in c.interfaces(node) and c.selectedCount(node):
                item = c.selectedChild(node)
            if not item or "focused" not in c.states(item):
                # The view manages its descendants. Client.children intentionally
                # skips it, so probe a bounded number of rows directly.
                item = None
                size = c.childCount(node)
                last = cache.get(node,0) if cache is not None else 0
                # Qt often exposes several columns per file. Check nearby
                # rows first, then both ends without scanning a large folder.
                probes = [last+k for k in (0,1,-1,8,-8,16,-16)]
                probes.extend(range(min(32,size)))
                probes.extend(range(size-1,max(-1,size-25),-1))
                for index in dict.fromkeys(probes):
                    if not 0 <= index < size:
                        continue
                    candidate = c.childAt(node,index)
                    if candidate and "focused" in c.states(candidate):
                        if cache is not None:
                            cache.clear()
                            cache[node] = index
                        item = candidate
                        break
            if (item and c.role(item) in _ITEMS and
                    {"showing","selected","focused"} <= c.states(item) and c.name(item)):
                return item
        elif role in {"frame","filler","split pane","layered pane","panel","scroll pane","root pane","page tab"}:
            stack.extend(reversed(c.children(node,16)))

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.timer = None
        self.closed = False
        self.cache = {}
        self.tracking = False
        inputCore.decide_executeGesture.register(self.observe)

    def event_gainFocus(self,obj,nextHandler):
        self.tracking = getattr(getattr(obj,"appModule",None),"appName","") == "pcmanfm-qt"
        if not self.tracking:
            self.cache.clear()
        nextHandler()

    def observe(self, gesture):
        if self.tracking and (getattr(gesture,"mainKeyName","") or "").lower() in _KEYS:
            wx.CallAfter(self.schedule)
        return True

    def schedule(self):
        if self.closed or not self.tracking:
            return
        if self.timer:
            self.timer.Stop()
        self.timer = wx.CallLater(100,self.refresh,getattr(api.getFocusObject(),"node",None))

    def refresh(self, old):
        self.timer = None
        if self.closed or not self.tracking or old is None or sessionLock.isLocked():
            return
        try:
            focus = api.getFocusObject()
            if getattr(focus,"node",None) != old:
                return
            c = handler.client()
            node = focusedFile(c,c.topLevel(old),self.cache)
            if node and node != old:
                eventHandler.executeEvent("gainFocus",handler.eventObject(node))
        except Exception:
            log.debugWarning("PCManFM-Qt selection expired",exc_info=True)

    def terminate(self):
        self.closed = True
        inputCore.decide_executeGesture.unregister(self.observe)
        if self.timer:
            self.timer.Stop()
        super().terminate()
