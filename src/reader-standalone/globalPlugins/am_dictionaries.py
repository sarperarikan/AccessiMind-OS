"""Linux keyboard and storage fixes for the native NVDA dictionary editors."""
import copy
import os
import tempfile
from pathlib import Path

import characterProcessing
import globalPluginHandler
import globalVars
import gui
from gui.settingsDialogs import SettingsDialog
import languageHandler
from linuxPlatform import ownGui, sessionLock
import NVDAState
from scriptHandler import script
import ui
import wx


def t(en, tr):
    return tr if languageHandler.getLanguage().startswith("tr") else en


def commit(data, target):
    path = Path(target)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        tmp = Path(file.name)
    try:
        copy.copy(data).save(str(tmp))
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def failed(dialog):
    gui.messageBox(t("Could not save. Check the profile folder permissions.",
                     "Kaydedilemedi. Profil klasörü izinlerini denetleyin."),
                   dialog.GetTitle(), wx.OK | wx.ICON_ERROR, parent=dialog)


class Keys:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.Bind(wx.EVT_CHAR_HOOK, self._keys)

    def _keys(self, event):
        key = event.GetKeyCode()
        mods = event.GetModifiers()
        if mods == wx.MOD_CONTROL:
            if key == ord("N"):
                (self.onAddClick if hasattr(self, "dictList") else self.OnAddClick)(None)
                return
            if key == ord("F") and hasattr(self, "filterEdit"):
                self.filterEdit.SetFocus()
                self.filterEdit.SelectAll()
                return
            if key == ord("S"):
                self.onOk(event)
                return
        if not mods and key in (wx.WXK_RETURN, wx.WXK_NUMPAD_ENTER):
            button = ownGui._focusedWindow([self])
            if isinstance(button, wx.Button) and button.IsEnabled():
                click = wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId())
                click.SetEventObject(button)
                button.GetEventHandler().ProcessEvent(click)
                return
        event.Skip()


class Dictionary(Keys):
    def onOk(self, evt):
        changed = self.tempSpeechDict != self.speechDict
        if changed:
            target = getattr(self.speechDict, "fileName", None)
            persistent = bool(target and NVDAState.shouldWriteToDisk())
            if persistent:
                try:
                    commit(self.tempSpeechDict, target)
                except (OSError, ValueError):
                    failed(self)
                    return
            self.speechDict[:] = self.tempSpeechDict
            wx.CallAfter(ui.message, t("Dictionary saved", "Sözlük kaydedildi") if persistent else
                         t("Dictionary applied for this session", "Sözlük bu oturuma uygulandı"))
        globalVars.speechDictionaryProcessing = True
        SettingsDialog.onOk(self, evt)


class Default(Dictionary, gui.DefaultDictionaryDialog):
    pass


class Voice(Dictionary, gui.VoiceDictionaryDialog):
    pass


class Temporary(Dictionary, gui.TemporaryDictionaryDialog):
    pass


_TURKISH = {
    ". sentence ending": "Cümle sonu noktası",
    "! sentence ending": "Cümle sonu ünlemi",
    "? sentence ending": "Cümle sonu soru işareti",
    "; phrase ending": "İfade sonu noktalı virgül",
    ": phrase ending": "İfade sonu iki nokta",
    "multiple .": "Birden fazla nokta",
    "decimal point": "Ondalık noktası",
    "in-word '": "Sözcük içi kesme işareti",
    "negative number": "Negatif sayı",
}


class Symbols(Keys, gui.SpeechSymbolsDialog):
    def _refreshVisibleItems(self):
        # wxGTK validates both inclusive endpoints, even on an empty filter.
        view = self.symbolsList
        total = view.GetItemCount()
        if total:
            first = max(0, min(total - 1, view.GetTopItem()))
            view.RefreshItems(first, min(total - 1, first + max(1, view.GetCountPerPage()) - 1))

    def makeSettings(self, sizer):
        super().makeSettings(sizer)
        lang = self.symbolProcessor.locale
        name = {"tr": t("Turkish", "Türkçe"), "en": t("English", "İngilizce")}.get(lang, lang)
        self.SetTitle(t("Punctuation and symbol pronunciation", "Noktalama ve imla sözlüğü") + " (" + name + ")")
        self._names = {}
        if languageHandler.getLanguage().startswith("tr"):
            for item in self.symbols:
                if item.displayName in _TURKISH:
                    self._names[item.identifier] = item.displayName
                    item.displayName = _TURKISH[item.displayName]

    def onOk(self, evt):
        self.onSymbolEdited()
        processor = self.symbolProcessor
        # Stage changes separately so a failed write can be retried or cancelled.
        staged = copy.copy(processor)
        staged.userSymbols = copy.deepcopy(processor.userSymbols)
        for item in self.pendingRemovals.values():
            staged.deleteSymbol(item)
        for item in self.symbols:
            if item.replacement:
                updated = copy.copy(item)
                updated.displayName = self._names.get(item.identifier, item.displayName)
                staged.updateSymbol(updated)
        if not NVDAState.shouldWriteToDisk():
            failed(self)
            return
        try:
            commit(staged.userSymbols, staged.userSymbols.fileName)
        except (OSError, ValueError):
            failed(self)
            return
        processor.userSymbols.symbols = staged.userSymbols.symbols
        characterProcessing._localeSpeechSymbolProcessors.invalidateLocaleData(processor.locale)
        SettingsDialog.onOk(self, evt)
        wx.CallAfter(ui.message, t("Symbol pronunciation saved", "İmla sözlüğü kaydedildi"))


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.previous = {}
        if not globalVars.appArgs.secure:
            for name, cls in (("DefaultDictionaryDialog", Default), ("VoiceDictionaryDialog", Voice),
                              ("TemporaryDictionaryDialog", Temporary), ("SpeechSymbolsDialog", Symbols)):
                self.previous[name] = (getattr(gui, name), cls)
                setattr(gui, name, cls)

    def terminate(self):
        for name, (orig, cls) in self.previous.items():
            if getattr(gui, name) is cls:
                setattr(gui, name, orig)
        super().terminate()

    def _open(self, callback):
        if not sessionLock.isLocked() and not globalVars.appArgs.secure:
            ownGui.whenNvdaKeysReleased(lambda: callback(None))

    @script(description=t("Default speech dictionary", "Varsayılan konuşma sözlüğü"),
            category="AccessiMind Reader", gesture="kb:NVDA+alt+shift+d")
    def script_defaultDictionary(self, gesture):
        self._open(gui.mainFrame.onDefaultDictionaryCommand)

    @script(description=t("Punctuation and symbol pronunciation", "Noktalama ve imla sözlüğü"),
            category="AccessiMind Reader", gesture="kb:NVDA+alt+shift+y")
    def script_symbols(self, gesture):
        self._open(gui.mainFrame.onSpeechSymbolsCommand)
