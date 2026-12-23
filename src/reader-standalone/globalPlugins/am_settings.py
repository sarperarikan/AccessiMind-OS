"""Keyboard access to the Linux port's live settings panels."""
import config
import globalPluginHandler
import gui
import languageHandler
import NVDAState
import ui
import wx
from linuxPlatform import ownGui, sessionLock, menuWindow
from logHandler import log
from scriptHandler import script


def _t(en, tr):
    return tr if (languageHandler.getLanguage() or "").lower().startswith("tr") else en


_original = gui.NVDASettingsDialog


def _localize(categories):
    # Preserve panel identity for native direct-category commands.
    translations = {
        "SoundThemesPanel": ("Sound Themes", "Ses temaları"),
        "ResourceMonitorPanel": ("Resource Monitor", "Kaynak izleyicisi"),
    }
    originals = {}
    for cls in categories:
        if cls.__name__ in translations:
            originals[cls] = cls.title
            cls.title = _t(*translations[cls.__name__])
    return originals


class ReaderSettings(_original):
    # Inherit the Linux feature-filtered categories and native driver controls.
    title = _t("AccessiMind Reader settings", "AccessiMind Okuyucu ayarları")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.catListCtrl.SetName(_t("Settings categories", "Ayar kategorileri"))
        for button, en, tr in (
            (wx.ID_OK, "OK", "Tamam"),
            (wx.ID_APPLY, "Apply", "Uygula"),
            (wx.ID_CANCEL, "Cancel", "İptal"),
        ):
            control = self.FindWindowById(button, self)
            if control:
                control.SetLabel(_t(en, tr))
        self.Layout()

    def postInit(self):
        super().postInit()
        if not self.initialCategory and not getattr(self, "_introduced", False):
            self._introduced = True
            wx.CallAfter(self._announce, True)

    def _announce(self, hint=False):
        if not self or not self.IsActive() or not self.currentCategory or sessionLock.isLocked():
            return
        title = self.currentCategory.title.replace("&", "")
        if hint:
            title += _t(". Use arrows for categories, Tab for options, Control+L to return.",
                        ". Kategoriler için oklar, seçenekler için Tab, geri dönmek için Kontrol+L.")
        ui.message(title)

    def onCategoryChange(self, evt):
        if not self:
            return
        previous = self.currentCategory
        super().onCategoryChange(evt)
        if self and self.currentCategory is not previous:
            self._announce()

    def onCharHook(self, evt):
        if evt.GetModifiers() == wx.MOD_CONTROL and evt.GetKeyCode() == ord("L"):
            self.catListCtrl.SetFocus()
            self._announce()
            return
        super().onCharHook(evt)

    def _doSave(self):
        # Native validation, synthesis parameters and post-save hooks come first.
        super()._doSave()
        if not NVDAState.shouldWriteToDisk():
            ui.message(_t("Settings applied for this session only.",
                          "Ayarlar yalnızca bu oturum için uygulandı."))
            return
        try:
            config.conf.save()
        except Exception as error:
            log.exception("Could not persist AccessiMind Reader settings")
            gui.messageBox(_t("Settings applied but not saved. Check write permissions and retry.",
                              "Ayarlar uygulandı ancak kaydedilemedi. Yazma izinlerini denetleyip yeniden deneyin."),
                           self.title, wx.OK | wx.ICON_ERROR, parent=self)
            # The native OK and Apply handlers keep the dialog open on ValueError.
            raise ValueError("Settings write failed") from error
        wx.CallAfter(ui.message, _t("Settings saved", "Ayarlar kaydedildi"))


def _desktopPanel():
    """Use the session's settings service, not a private copy in nvda.ini."""
    import os
    import subprocess
    import globalVars
    from gui.settingsDialogs import SettingsPanel
    if globalVars.appArgs.secure or not os.path.isfile("/usr/bin/gsettings"):
        return None
    desktop = os.getenv("XDG_CURRENT_DESKTOP", "").upper().split(":")
    if "MATE" in desktop:
        schema = "org.mate.interface"
    elif "GNOME" in desktop or "UNITY" in desktop:
        schema = "org.gnome.desktop.interface"
    else:
        return None

    def setting(action, key, *values):
        env = os.environ.copy()
        for name in ("LD_LIBRARY_PATH", "GIO_MODULE_DIR", "GSETTINGS_SCHEMA_DIR"):
            env.pop(name, None)
        return subprocess.run(["/usr/bin/gsettings", action, schema, key, *values],
                              env=env, capture_output=True, text=True, check=True,
                              timeout=1.5).stdout.strip()

    class DesktopSettings(SettingsPanel):
        title = _t("Linux desktop", "Linux masaüstü")
        helpId = "VisionSettings"

        def makeSettings(self, sizer):
            self.options = {}
            options = [
                ("cursor-blink", _t("Blink the text cursor", "Metin imlecini yanıp söndür")),
                ("enable-animations", _t("Enable desktop animations", "Masaüstü animasyonlarını etkinleştir")),
            ]
            if schema == "org.mate.interface":
                options.append(("gtk-enable-animations", _t("Enable GTK animations", "GTK animasyonlarını etkinleştir")))
            for key, label in options:
                try:
                    value = setting("get", key)
                    if value not in ("true", "false") or setting("writable", key) != "true":
                        continue
                except (OSError, subprocess.SubprocessError):
                    continue
                box = wx.CheckBox(self, label=label)
                box.SetValue(value == "true")
                self.options[key] = (box, value)
                sizer.Add(box, flag=wx.ALL, border=6)
            note = (_t("Changes apply to this desktop account across reader profiles.",
                       "Değişiklikler bu masaüstü hesabındaki tüm okuyucu profillerini etkiler.")
                    if self.options else _t("No writable desktop options available.",
                                            "Değiştirilebilir masaüstü seçeneği yok."))
            sizer.Add(wx.StaticText(self, label=note), flag=wx.ALL, border=6)

        def onSave(self):
            for key, (box, previous) in self.options.items():
                value = "true" if box.IsChecked() else "false"
                if value == previous:
                    continue
                try:
                    setting("set", key, value)
                    if setting("get", key) != value:
                        raise OSError("desktop setting did not persist")
                except (OSError, subprocess.SubprocessError) as error:
                    gui.messageBox(_t("Could not apply desktop setting", "Masaüstü ayarı uygulanamadı")
                                   + " — " + box.GetLabel(), self.title, wx.OK | wx.ICON_ERROR, parent=self)
                    raise ValueError(key) from error
                self.options[key] = (box, value)
    return DesktopSettings


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    _closed = False
    _oldPopup = None

    def __init__(self):
        super().__init__()
        self._desktop = _desktopPanel()
        if self._desktop:
            ReaderSettings.categoryClasses.insert(-1, self._desktop)
        self._titles = _localize(ReaderSettings.categoryClasses)
        # All existing category shortcuts and Preferences use this same class.
        gui.NVDASettingsDialog = ReaderSettings
        wx.CallAfter(self._install)

    def _install(self):
        if self._closed or not gui.mainFrame:
            return
        tray = gui.mainFrame.sysTrayIcon
        if tray and tray.menu:
            # A tray icon can exist without a mapped GTK parent. In that case
            # PopupMenu can silently lose the keyboard to the previous app.
            self._oldPopup = tray.PopupMenu
            tray.PopupMenu = lambda menu: menuWindow.popUp(tray, menu, _t("AccessiMind Reader", "AccessiMind Okuyucu"))

    def _open(self, event=None):
        if not self._closed and not sessionLock.isLocked() and gui.mainFrame:
            gui.mainFrame.onNVDASettingsCommand(None)

    @script(description=_t("Open Reader settings", "Okuyucu ayarlarını aç"),
            category="AccessiMind Reader", gesture="kb:NVDA+shift+alt+s")
    def script_readerSettings(self, gesture):
        if not sessionLock.isLocked():
            ownGui.whenNvdaKeysReleased(self._open)

    def terminate(self):
        self._closed = True
        if self._desktop and self._desktop in ReaderSettings.categoryClasses:
            ReaderSettings.categoryClasses.remove(self._desktop)
        if gui.NVDASettingsDialog is ReaderSettings:
            gui.NVDASettingsDialog = _original
            for cls, title in self._titles.items():
                cls.title = title
        if self._oldPopup is not None and gui.mainFrame:
            tray = gui.mainFrame.sysTrayIcon
            if tray and tray.menu:
                tray.PopupMenu = self._oldPopup
                self._oldPopup = None
        super().terminate()
