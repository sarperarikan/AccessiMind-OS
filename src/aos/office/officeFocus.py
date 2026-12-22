"""Reconcile Reader focus with LibreOffice after a dismissed GTK submenu."""
import api
import core
import eventHandler
import globalPluginHandler
import languageHandler
from controlTypes import Role
from NVDAObjects import NVDAObject
from linuxPlatform.atspi import handler
from linuxPlatform.atspi.client import AppHung, NodeGone

MENU = {'menu', 'menu item', 'check menu item', 'radio menu item', 'popup menu'}

class OfficeMenu(NVDAObject):
    def _get_name(self):
        name = super()._get_name()
        if name == 'New' and languageHandler.getLanguage().startswith('tr'):
            return 'Yeni'
        return name


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    watch = None

    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        if (getattr(obj, 'node', None) is not None
                and obj.role in (Role.MENUITEM, Role.MENU, Role.POPUPMENU)
                and obj.appModule.appName in ('soffice', 'soffice.bin')):
            clsList.insert(0, OfficeMenu)

    def event_gainFocus(self, obj, nextHandler):
        nextHandler()
        self.watch = None
        node = getattr(obj, 'node', None)
        if node is None or getattr(obj.appModule, 'appName', '') not in ('soffice', 'soffice.bin'):
            return
        try:
            if obj.role == Role.TABLE:
                self.watch = node
                core.callLater(240, self.restore_cell, node)
            elif handler.client().role(node) in MENU:
                self.watch = node
                core.callLater(280, self.check, node, 20)
        except (AppHung, NodeGone):
            pass

    def restore_cell(self, node):
        # Calc may focus only its table after opening or dismissing a menu.
        # Resolve one selected cell via Selection. Never walk a large grid.
        if self.watch is not node or getattr(api.getFocusObject(), 'node', None) != node:
            return
        if eventHandler.isPendingEvents('gainFocus') or not handler.isForegroundActive():
            return
        c = handler.client()
        try:
            if ('focused' not in c.states(node) or 'Selection' not in c.interfaces(node)
                    or c.selectedCount(node) != 1):
                return
            cell = c.selectedChild(node)
            if cell and c.role(cell) == 'table cell':
                handler._processFocus(('object:active-descendant-changed', node, 0, 0, cell))
        except NodeGone:
            pass

    def terminate(self):
        self.watch = None
        super().terminate()

    def check(self, node, retries):
        if self.watch is not node or getattr(api.getFocusObject(), 'node', None) != node:
            return
        if eventHandler.isPendingEvents('gainFocus'):
            return
        c = handler.client()
        try:
            window = handler.activeWindow()
            if not window or window.busName != node.busName or not handler.isForegroundActive():
                return
            try:
                showing = 'showing' in c.states(node)
            except AppHung:
                return
            except NodeGone:
                showing = False
            if not showing:
                target = handler._focusIn(window)
                if target and target != node and c.role(target) not in MENU:
                    if handler._processFocus(('object:state-changed:focused', target, 1, 0, None)):
                        return
        except (AppHung, NodeGone):
            return
        # Keep tracking while that exact menu owns Reader focus, including
        # a long pause to listen. Stop at a real focus change or app switch.
        core.callLater(430 if retries else 700, self.check, node, max(0, retries - 1))
