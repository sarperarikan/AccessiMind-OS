"""Isolated wx and disk tests for Linux speech preferences."""
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
import sys
import runpy
import tempfile


class Dialog:
    def onOk(self, evt):
        self.dismissed = True


class Data(list):
    def save(self, path):
        Path(path).write_text(str(self[0]), encoding="utf-8")
        if self[0] == "bad":
            raise OSError("test write failure")


class DictionaryTests(TestCase):
    def setUp(self):
        gui = Mock()
        for name in ("DefaultDictionaryDialog", "VoiceDictionaryDialog", "TemporaryDictionaryDialog",
                     "SpeechSymbolsDialog"):
            setattr(gui, name, Dialog)
        mods = {n: Mock() for n in ["characterProcessing", "ui", "globalVars", "languageHandler",
                                   "linuxPlatform", "NVDAState", "wx"]}
        mods["gui"] = gui
        mods["gui.settingsDialogs"] = SimpleNamespace(SettingsDialog=Dialog)
        mods["globalPluginHandler"] = SimpleNamespace(GlobalPlugin=object)
        mods["scriptHandler"] = SimpleNamespace(script=lambda **kw: lambda fn: fn)
        mods["wx"].OK = 1
        mods["wx"].ICON_ERROR = 2
        mods["languageHandler"].getLanguage.return_value = "tr"
        mods["NVDAState"].shouldWriteToDisk.return_value = True
        self.mods = mods
        with patch.dict(sys.modules, mods):
            self.plugin = runpy.run_path(str(Path(__file__).parents[1]/"globalPlugins/am_dictionaries.py"))

    def test_short_and_empty_symbol_filters(self):
        cls = self.plugin["Symbols"]
        obj = object.__new__(cls)
        view = obj.symbolsList = Mock()
        view.GetItemCount.return_value = 0
        obj._refreshVisibleItems()
        view.RefreshItems.assert_not_called()
        view.GetTopItem.return_value = 75
        view.GetCountPerPage.return_value = 23
        view.GetItemCount.return_value = 1
        obj._refreshVisibleItems()
        view.RefreshItems.assert_called_once_with(0, 0)

    def test_failed_save_leaves_original_intact_and_allows_retry(self):
        cls = self.plugin["Default"]
        obj = object.__new__(cls)
        obj.GetTitle = lambda: "Default"
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp)/"default.dic"
            dst.write_text("before")
            obj.speechDict = Data(["before"])
            obj.speechDict.fileName = str(dst)
            obj.tempSpeechDict = Data(["bad"])
            obj.onOk(None)
            self.assertEqual(dst.read_text(), "before")
            self.assertEqual(obj.speechDict, ["before"])
            self.assertFalse(hasattr(obj, "dismissed"))
            obj.tempSpeechDict = Data(["after"])
            obj.onOk(None)
            self.assertTrue(obj.dismissed)
            self.assertEqual(obj.speechDict, ["after"])
            self.assertEqual(dst.read_text(), "after")
            self.assertEqual(list(Path(tmp).iterdir()), [dst])

    def test_session_dictionary_does_not_write(self):
        obj = object.__new__(self.plugin["Temporary"])
        obj.speechDict = Data()
        obj.tempSpeechDict = Data(["bad"])
        obj.onOk(None)
        self.assertTrue(obj.dismissed)
        self.assertTrue(self.mods["globalVars"].speechDictionaryProcessing)
        self.assertEqual(obj.speechDict, ["bad"])
