# Copyright (C) 2026 AccessiMind Contributors
# SPDX-License-Identifier: GPL-2.0-or-later
"""TouchWiz Access for the Linux AT-SPI desktop."""
from pathlib import Path
from time import monotonic
import subprocess

import api
import controlTypes
import baseObject
import config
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
from .navigation import lineage, traverse, matches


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
    ("r","Radio button","Radyo düğmesi"), ("c","Combo box","Açılır kutu"),
    ("tree","Tree view","Ağaç görünümü"), ("treeItem","Tree item","Ağaç öğesi"),
    ("row","Table row","Tablo satırı"), ("cell","Table cell","Tablo hücresi"),
    ("frame","Frame","Çerçeve"), ("separator","Separator","Ayırıcı"),
    ("quote","Block quote","Blok alıntı"), ("embedded","Embedded object","Gömülü nesne"),
    ("visited","Visited link","Ziyaret edilmiş bağlantı"),
    ("unvisited","Unvisited link","Ziyaret edilmemiş bağlantı"),
    *((str(i),f"Level {i} heading",f"{i}. düzey başlık") for i in range(1,10)),
    ("focus","Keyboard focus","Klavye odağı"), ("arrows","Arrow keys","Ok tuşları"),
    ("tabs","Application tabs","Uygulama sekmeleri"),
]
KEYS = {"next": "downArrow", "previous": "upArrow", "activate": "enter",
        "tab": "tab", "backTab": "shift+tab", "window": "alt+tab",
        "backWindow": "alt+shift+tab", "copy": "control+c", "paste": "control+v",
        "home": "control+home", "end": "control+end", "run": "alt+f2"}


class TouchWiz(baseObject.ScriptableObject):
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
        self.settingsItem = tray.preferencesMenu.Append(wx.ID_ANY,
            t("TouchWiz gestures…","TouchWiz hareketleri…"))
        tray.Bind(wx.EVT_MENU, self.settings, self.settingsItem)
        from .settings import category
        self.category = category(self,t)
        self.categories = gui.NVDASettingsDialog.categoryClasses
        self.categories.insert(-1,self.category)
        self.helpItem = tray.helpMenu.Append(wx.ID_ANY,t("TouchWiz user guide…","TouchWiz kullanım kılavuzu…"))
        tray.Bind(wx.EVT_MENU,self.guide,self.helpItem)
        self.resume()

    def resume(self):
        self.timer = None
        if self.closed or self.device or not config.conf["mouse"]["touchWizEnabled"]:
            return
        if sessionLock.isLocked():
            self.timer = wx.CallLater(1000, self.resume)
            return
        self.start(False)

    def bindings(self):
        if not hasattr(self, "profiles"):
            from .profiles import Profiles
            self.profiles = Profiles(globalVars.appArgs.configPath or Path.home() / ".config/linda")
        return self.profiles

    def application(self):
        obj = api.getFocusObject()
        return (getattr(getattr(obj, "appModule", None), "appName", "") or "").casefold()

    def settings(self, event=None):
        if not self.closed and not globalVars.appArgs.secure and not sessionLock.isLocked():
            gui.mainFrame.popupSettingsDialog(gui.NVDASettingsDialog,self.category)

    def guide(self, event=None):
        if self.closed or globalVars.appArgs.secure or sessionLock.isLocked():
            return
        from .settings import showGuide
        gui.mainFrame.prePopup()
        try:
            showGuide(gui.mainFrame,t)
        finally:
            gui.mainFrame.postPopup()

    @script(description=t("Edit TouchWiz gestures","TouchWiz hareketlerini düzenle"),
            gesture="kb:NVDA+shift+alt+j")
    def script_touchSettings(self, gesture):
        ownGui.whenNvdaKeysReleased(self.settings)

    def dispatch(self, name):
        if name:
            self.action(self.bindings().resolve(self.application(),name))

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
            tray.Unbind(wx.EVT_MENU, source=self.settingsItem, handler=self.settings)
            tray.preferencesMenu.DestroyItem(self.settingsItem)
            tray.Unbind(wx.EVT_MENU,source=self.helpItem,handler=self.guide)
            tray.helpMenu.DestroyItem(self.helpItem)
            if self.category in self.categories:
                self.categories.remove(self.category)
            tray.toolsMenu.DestroyItem(self.item)
            self.item = None

    def toggle(self, evt=None):
        if self.closed or globalVars.appArgs.secure or sessionLock.isLocked():
            self.stop()
            return
        if self.device:
            config.conf["mouse"]["touchWizEnabled"] = False
            self.stop()
            ui.message(t("Touchpad commands off", "Dokunmatik yüzey komutları kapalı"))
            return
        self.stop()
        self.start(True)

    def start(self, announce):
        try:
            from .bridge import Bridge, private_session
            self.device = Bridge() if private_session() else Touchpad()
        except OSError:
            self.stop()
            if not announce:
                return
            ui.message(t("No accessible touchpad. Use Insert+Shift+Alt with arrow keys.",
                         "Erişilebilir dokunmatik yüzey yok. Insert+Shift+Alt ve ok tuşlarını kullanın."))
            return
        self.engine = Recognizer()
        self.window = api.getForegroundObject()
        if self.item:
            self.item.Check(True)
        self.timer = wx.CallLater(20, self.poll)
        if not announce:
            return
        config.conf["mouse"]["touchWizEnabled"] = True
        if isinstance(self.device, Bridge):
            ui.message(t("TouchWiz on. Transfer control to Linux to use the touchpad.",
                         "TouchWiz açık. Dokunmatik yüzeyi kullanmak için denetimi Linux’a geçirin."))
            return
        ui.message(t("Touchpad commands on. System gestures remain active.",
                     "Dokunmatik yüzey komutları açık. Sistem hareketleri de etkin."))

    def poll(self):
        if not self.device or self.closed:
            return
        if sessionLock.isLocked():
            self.stop()
            self.timer = wx.CallLater(1000, self.resume)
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
                if None in frames:
                    self.engine = Recognizer()
                    self.target = None
                    frames = frames[len(frames)-frames[::-1].index(None):]
                self.dispatch(self.engine.expire(now))
                for frame in frames:
                    self.dispatch(self.engine.feed(frame, self.device.aspect, now))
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
        if name == "disabled":
            return
        if name in ("readFocus","title"):
            command = commands.script_title if name == "title" else commands.script_reportCurrentFocus
            command(KeyboardInputGesture.fromName("NVDA+t" if name=="title" else "NVDA+tab"))
            return
        if name == "assistant":
            if Path("/usr/bin/accessimind-opendive").is_file():
                subprocess.Popen(["/usr/bin/accessimind-opendive"], start_new_session=True)
            else:
                ui.message(t("OpenDive is not installed", "OpenDive yüklü değil"))
            return
        mode = TYPES[self.index][0]
        if mode in ("focus","arrows","tabs") and name in ("next","previous","tab","backTab"):
            pair = {"focus":("tab","shift+tab"),"arrows":("rightArrow","leftArrow"),
                    "tabs":("control+tab","control+shift+tab")}[mode]
            key = pair[name=="previous"] if name in ("next","previous") else ("downArrow" if name=="tab" else "upArrow")
            KeyboardInputGesture.fromName(key).send()
        elif self.index and mode not in ("focus","arrows","tabs") and name in ("next", "previous", "activate"):
            self.navigate(name, focus)
        elif name in KEYS:
            self.target = None
            import inputCore
            inputCore.manager.emulateGesture(KeyboardInputGesture.fromName(KEYS[name]))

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
                    if node.isFocusable and not getattr(focus, "treeInterceptor", None):
                        try:
                            node.setFocus()
                        except (NotImplementedError, RuntimeError):
                            pass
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
