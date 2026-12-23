# Copyright (C) 2026 AccessiMind Contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""TouchWiz Access for the Linux AT-SPI desktop."""
from pathlib import Path
from time import monotonic
import subprocess

import api
import controlTypes
import globalPluginHandler
from globalCommands import commands
import globalVars
import gui
from keyboardHandler import KeyboardInputGesture
import languageHandler
from linuxPlatform import ownGui, sessionLock
from scriptHandler import script
import ui
import wx
from .device import Touchpad
from .recognizer import Recognizer
from ..am_browse import lineage, traverse, matches


def t(en, tr):
    return tr if languageHandler.getLanguage().startswith("tr") else en


TYPES = [
    ("", "Default", "Varsayılan"), ("b", "Button", "Düğme"),
    ("k", "Link", "Bağlantı"), ("e", "Edit field", "Yazı alanı"),
    ("h", "Heading", "Başlık"), ("x", "Checkbox", "Onay kutusu"),
    ("f", "Form control", "Form denetimi"), ("l", "List", "Liste"),
    ("i", "List item", "Liste öğesi"), ("t", "Table", "Tablo"),
    ("d", "Landmark", "Yer imi bölgesi"), ("g", "Graphic", "Grafik"),
    ("m", "Menu", "Menü"), ("q", "Tab", "Sekme"),
    ("p", "Text", "Metin"), ("o", "Toolbar", "Araç çubuğu"),
]
KEYS = {"next": "downArrow", "previous": "upArrow", "activate": "enter",
        "tab": "tab", "backTab": "shift+tab", "window": "alt+tab",
        "backWindow": "alt+shift+tab", "copy": "control+c", "paste": "control+v",
        "home": "control+home", "end": "control+end", "run": "alt+f2"}


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    scriptCategory = "TouchWiz Access"
    device = timer = item = target = None
    index = 0
    closed = False

    def __init__(self):
        super().__init__()
        if not globalVars.appArgs.secure:
            wx.CallAfter(self._install)

    def _install(self):
        if self.closed or not gui.mainFrame:
            return
        tray = gui.mainFrame.sysTrayIcon
        self.item = tray.toolsMenu.AppendCheckItem(wx.ID_ANY,
            t("TouchWiz Access touchpad (Insert+Shift+Alt+W)",
              "TouchWiz Access dokunmatik yüzey (Insert+Shift+Alt+W)"))
        tray.Bind(wx.EVT_MENU, self.toggle, self.item)

    def stop(self):
        if self.timer:
            self.timer.Stop()
            self.timer = None
        if self.device:
            self.device.close()
            self.device = None
        self.target = None
        if self.item:
            self.item.Check(False)

    def terminate(self):
        self.closed = True
        self.stop()
        if self.item and gui.mainFrame:
            tray = gui.mainFrame.sysTrayIcon
            tray.Unbind(wx.EVT_MENU, source=self.item, handler=self.toggle)
            tray.toolsMenu.DestroyItem(self.item)
            self.item = None
        super().terminate()

    def toggle(self, evt=None):
        if self.closed or globalVars.appArgs.secure or sessionLock.isLocked():
            self.stop()
            return
        if self.device:
            self.stop()
            ui.message(t("Touchpad commands off", "Dokunmatik yüzey komutları kapalı"))
            return
        try:
            self.device = Touchpad()
        except OSError:
            self.stop()
            ui.message(t("No accessible touchpad. Use Insert+Shift+Alt with arrow keys.",
                         "Erişilebilir dokunmatik yüzey yok. Insert+Shift+Alt ve ok tuşlarını kullanın."))
            return
        self.engine = Recognizer()
        self.window = api.getForegroundObject()
        if self.item:
            self.item.Check(True)
        self.timer = wx.CallLater(20, self.poll)
        ui.message(t("Touchpad commands on. System gestures remain active.",
                     "Dokunmatik yüzey komutları açık. Sistem hareketleri de etkin."))

    def poll(self):
        if not self.device or self.closed:
            return
        if sessionLock.isLocked():
            self.stop()
            return
        try:
            frames = self.device.read()
            window = api.getForegroundObject()
            if window != self.window:
                self.engine = Recognizer()
                self.target = None
                self.window = window
            else:
                now = monotonic()
                self.action(self.engine.expire(now))
                for frame in frames:
                    self.action(self.engine.feed(frame, self.device.aspect, now))
        except Exception:
            self.stop()
            ui.message(t("Touchpad commands stopped", "Dokunmatik yüzey komutları durduruldu"))
            return
        self.timer = wx.CallLater(20, self.poll)

    def action(self, name):
        if not name or self.closed or globalVars.appArgs.secure or sessionLock.isLocked():
            return
        if name in ("nextType", "previousType"):
            self.index = (self.index + (1 if name == "nextType" else -1)) % len(TYPES)
            self.target = None
            ui.message(t(*TYPES[self.index][1:]))
            return
        focus = api.getFocusObject()
        if not focus or controlTypes.State.PROTECTED in focus.states:
            return
        if name == "assistant":
            if Path("/usr/bin/accessimind-opendive").is_file():
                subprocess.Popen(["/usr/bin/accessimind-opendive"], start_new_session=True)
            else:
                ui.message(t("OpenDive is not installed", "OpenDive yüklü değil"))
            return
        if self.index and name in ("next", "previous", "activate"):
            self.navigate(name, focus)
        elif name in KEYS:
            self.target = None
            KeyboardInputGesture.fromName(KEYS[name]).send()

    def navigate(self, name, focus):
        root = api.getForegroundObject()
        obj = api.getNavigatorObject()
        path = lineage(obj, root) if obj and obj == self.target else []
        if name == "activate":
            if not path:
                ui.message(t("Select an item first", "Önce bir öğe seçin"))
            elif obj.role.name == "EDITABLETEXT":
                obj.setFocus()
            else:
                commands.script_review_activate(KeyboardInputGesture.fromName("enter"))
            return
        path = path or lineage(focus, root)
        if path:
            start = monotonic()
            for node in traverse(path, name == "previous"):
                if monotonic() - start > .35:
                    ui.message(t("Search limit reached", "Arama sınırına ulaşıldı"))
                    return
                if matches(node, TYPES[self.index][0]) and api.setNavigatorObject(node):
                    self.target = node
                    commands.script_navigatorObject_current(None)
                    return
        ui.message(t("No matching item", "Eşleşen öğe yok"))

    @script(description=t("Toggle TouchWiz touchpad", "TouchWiz dokunmatik yüzeyi aç veya kapat"),
            gesture="kb:NVDA+shift+alt+w")
    def script_touchToggle(self, gesture):
        ownGui.whenNvdaKeysReleased(self.toggle)

    @script(description=t("Next rotor type", "Sonraki rotor türü"), gesture="kb:NVDA+shift+alt+downArrow")
    def script_nextType(self, gesture):
        self.action("nextType")

    @script(description=t("Previous rotor type", "Önceki rotor türü"), gesture="kb:NVDA+shift+alt+upArrow")
    def script_previousType(self, gesture):
        self.action("previousType")

    @script(description=t("Next rotor item", "Sonraki rotor öğesi"), gesture="kb:NVDA+shift+alt+rightArrow")
    def script_nextItem(self, gesture):
        ownGui.whenNvdaKeysReleased(lambda: self.action("next"))

    @script(description=t("Previous rotor item", "Önceki rotor öğesi"), gesture="kb:NVDA+shift+alt+leftArrow")
    def script_previousItem(self, gesture):
        ownGui.whenNvdaKeysReleased(lambda: self.action("previous"))

    @script(description=t("Activate rotor item", "Rotor öğesini etkinleştir"), gesture="kb:NVDA+shift+alt+enter")
    def script_activateRotor(self, gesture):
        ownGui.whenNvdaKeysReleased(lambda: self.action("activate"))
