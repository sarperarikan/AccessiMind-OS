"""Linux keyboard access and transactional saves for Linda's Input Gestures dialog."""
from copy import deepcopy

import globalPluginHandler
import gui
import inputCore
import keyboardHandler
import languageHandler
import NVDAState
import ui
import wx
from linuxPlatform import ownGui, sessionLock
from logHandler import log
from scriptHandler import script


def _t(en, tr):
    return tr if (languageHandler.getLanguage() or "").lower().startswith("tr") else en


def _identifier(text):
    # Use the actual Linux keyboard translator. Unmodified keys can leak into
    # applications on Wayland, so only offer reader chords for manual entry.
    parts = [key.strip().lower() for key in text.split("+")]
    aliases = {"insert": "nvda", "ctrl": "control"}
    mods = [aliases.get(key, key) for key in parts[:-1]]
    if ("nvda" not in mods or len(set(mods)) != len(mods)
            or set(mods) - {"nvda", "control", "shift", "alt"}
            or not parts[-1] or parts[-1] in ("nvda", "insert")):
        raise ValueError
    gesture = keyboardHandler.KeyboardInputGesture.fromName("+".join(mods + parts[-1:]))
    if gesture.isModifier:
        raise ValueError
    return next(gid for gid in gesture.normalizedIdentifiers
                if gid.startswith("kb:") and "nvda" in gid[3:].split("+"))


def _commit(model):
    mapping = inputCore.manager.userGestureMap
    if not NVDAState.shouldWriteToDisk():
        return False
    old = deepcopy(mapping._map)
    try:
        if model.commitChanges():
            return True
    except Exception:
        log.exception("Saving input gestures")
    mapping._map = old
    return False


_original = gui.InputGesturesDialog


class ReaderGestures(_original):
    _owned = None

    def makeSettings(self, sizer):
        super().makeSettings(sizer)
        self.filterCtrl.SetName(_t("Filter commands", "Komutları filtrele"))
        self.tree.SetName(_t("Commands and gestures", "Komutlar ve girdi hareketleri"))
        button = wx.Button(self, label=_t("Type reader shortcut… (Ctrl+M)",
                                          "Okuyucu kısayolunu yaz… (Ctrl+M)"))
        button.Bind(wx.EVT_BUTTON, self._manual)
        sizer.Add(button, flag=wx.ALL, border=4)
        self.Bind(wx.EVT_CHAR_HOOK, self._keys)

    def _keys(self, event):
        if event.GetModifiers() == wx.MOD_CONTROL and not inputCore.manager._captureFunc:
            if event.GetKeyCode() == ord("F"):
                self.filterCtrl.SetFocus()
                self.filterCtrl.SelectAll()
                return
            if event.GetKeyCode() == ord("M"):
                self._manual()
                return
        event.Skip()

    def _manual(self, event=None):
        if inputCore.manager._captureFunc or sessionLock.isLocked():
            return
        selection = self.tree.getSelectedItemData()
        if not selection or not getattr(selection[1], "canAdd", False):
            self.tree.SetFocus()
            ui.message(_t("Select a command first.", "Önce bir komut seçin."))
            return
        category, command, _ = selection
        prompt = _t("Enter a shortcut, for example NVDA+Control+F8.",
                    "Bir kısayol yazın. Örneğin NVDA+Control+F8.")
        with wx.TextEntryDialog(self, prompt, command.displayName) as dialog:
            while dialog.ShowModal() == wx.ID_OK:
                try:
                    gid = _identifier(dialog.GetValue())
                except (LookupError, ValueError, StopIteration, NotImplementedError):
                    gui.messageBox(prompt, self.title, wx.OK | wx.ICON_ERROR, parent=self)
                    continue
                for group in self.gesturesVM.allGestures:
                    for other in group.scripts:
                        if any(getattr(g, "normalizedGestureIdentifier", None) == gid
                               for g in other.gestures):
                            gui.messageBox(_t("Already assigned to ", "Bu kısayol zaten atanmış. ")
                                           + other.displayName, self.title, wx.OK, parent=self)
                            return
                command.createPendingGesture()
                self._addChoice(category, command, gid)
                self.tree.SetFocus()
                ui.message(_t("Shortcut added. Press OK to save.",
                              "Kısayol eklendi. Kaydetmek için Tamam düğmesine basın."))
                return

    def _begin(self, action, event):
        if inputCore.manager._captureFunc is None:
            action(event)
            self._owned = inputCore.manager._captureFunc

    def onAdd(self, event):
        self._begin(super().onAdd, event)

    def onChange(self, event):
        self._begin(super().onChange, event)

    def _release(self):
        if self._owned is not None and inputCore.manager._captureFunc is self._owned:
            inputCore.manager._captureFunc = None
        self._owned = None

    def onCancel(self, event):
        if getattr(self, "_resetting", False):
            self._resetFailed = True
            return
        self._release()
        super().onCancel(event)

    def _onDestroyTree(self, event):
        self._release()
        super()._onDestroyTree(event)

    def _pending(self):
        vm = self.gesturesVM
        if vm.isExpectingNewGesture or vm.isExpectingNewEmuGesture:
            ui.message(_t("Finish entering a gesture or cancel the dialog.",
                          "Girdi hareketini tamamlayın veya pencereyi iptal edin."))
            return True
        return False

    def onReset(self, event):
        if self._pending() or not NVDAState.shouldWriteToDisk():
            return
        mapping = inputCore.manager.userGestureMap
        old = deepcopy(mapping._map)
        # The upstream reset handler calls onCancel only on a write failure.
        self._resetFailed = False
        self._resetting = True
        try:
            super().onReset(event)
            if self._resetFailed:
                mapping._map = old
        except Exception:
            mapping._map = old
            raise
        finally:
            self._resetting = False

    def onOk(self, event):
        if self._pending():
            return
        if not _commit(self.gesturesVM):
            gui.messageBox(_t("Cannot save shortcuts. Check profile permissions and try again.",
                              "Kısayollar kaydedilemedi. Profil izinlerini kontrol edip yeniden deneyin."),
                           self.title, wx.OK | wx.ICON_ERROR, parent=self)
            return
        self._release()
        gui.SettingsDialog.onOk(self, event)
        wx.CallAfter(ui.message, _t("Shortcuts saved", "Kısayollar kaydedildi"))


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        gui.InputGesturesDialog = ReaderGestures

    @script(description=_t("Input gestures", "Girdi hareketleri"),
            category="AccessiMind Reader", gesture="kb:NVDA+shift+alt+i")
    def script_readerGestures(self, gesture):
        if not sessionLock.isLocked():
            ownGui.whenNvdaKeysReleased(self._open)

    def _open(self):
        if gui.InputGesturesDialog is ReaderGestures and gui.mainFrame and not sessionLock.isLocked():
            gui.mainFrame.onInputGesturesCommand(None)

    def terminate(self):
        if gui.InputGesturesDialog is ReaderGestures:
            gui.InputGesturesDialog = _original
        super().terminate()
