"""Exercise the Linux gesture dialog bridge without touching a user's keyboard or profile."""
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import Mock, patch


class GestureTests(unittest.TestCase):
    def setUp(self):
        self.m = {k: Mock() for k in ("globalPluginHandler", "gui", "inputCore", "keyboardHandler",
                                      "languageHandler", "NVDAState", "ui", "wx", "linuxPlatform",
                                      "logHandler", "scriptHandler")}
        self.m["globalPluginHandler"].GlobalPlugin = object
        self.m["gui"].InputGesturesDialog = object
        self.m["scriptHandler"].script = lambda **kwargs: lambda fn: fn
        self.m["languageHandler"].getLanguage.return_value = "tr_TR"
        self.manager = self.m["inputCore"].manager
        self.mapping = self.manager.userGestureMap
        self.mapping._map = {"kb:f8+nvda": ["old"]}
        self.model = Mock()
        with patch.dict(sys.modules, self.m):
            self.plugin = runpy.run_path(str(Path(__file__).parents[1] / "globalPlugins/am_gestures.py"))
        self.dialog = self.plugin["ReaderGestures"]()

    def test_identifier(self):
        factory = self.m["keyboardHandler"].KeyboardInputGesture.fromName
        factory.return_value.isModifier = False
        factory.return_value.normalizedIdentifiers = ["kb(desktop):control+f8+nvda", "kb:control+f8+nvda"]
        self.assertEqual(self.plugin["_identifier"](" Insert + CTRL + F8 "), "kb:control+f8+nvda")
        factory.assert_called_once_with("nvda+control+f8")

    def test_reject_non_reader_keys(self):
        for key in ("A", "Ctrl+F8", "insert+nvda+f1", "NVDA+", "NVDA+unknown+f1"):
            with self.assertRaises(ValueError):
                self.plugin["_identifier"](key)

    def test_restore_after_failed_write(self):
        def fail():
            self.mapping._map["kb:f8+nvda"].append("new")
            return False
        self.model.commitChanges.side_effect = fail
        self.assertFalse(self.plugin["_commit"](self.model))
        self.assertEqual(self.mapping._map, {"kb:f8+nvda": ["old"]})

    def test_success(self):
        self.model.commitChanges.return_value = True
        self.assertTrue(self.plugin["_commit"](self.model))
        self.model.commitChanges.assert_called_once()

    def test_read_only_profile(self):
        self.m["NVDAState"].shouldWriteToDisk.return_value = False
        self.assertFalse(self.plugin["_commit"](self.model))
        self.model.commitChanges.assert_not_called()

    def test_capture_ownership(self):
        self.manager._captureFunc = self.dialog._owned = object()
        self.dialog._release()
        self.assertIsNone(self.manager._captureFunc)
        self.dialog._owned = object()
        self.manager._captureFunc = other = object()
        self.dialog._release()
        self.assertIs(self.manager._captureFunc, other)

    def test_pending_change_cannot_erase_binding_on_ok(self):
        self.dialog.gesturesVM = self.model
        self.model.isExpectingNewGesture = object()
        self.dialog.onOk(None)
        self.model.commitChanges.assert_not_called()
        self.m["ui"].message.assert_called_once()
