"""Object navigation checks, including state isolation and keyboard release."""
import importlib.util
from pathlib import Path
from types import SimpleNamespace as S
from unittest import TestCase
from unittest.mock import MagicMock, patch
import sys


class Node:
    def __init__(self, role, *children):
        self.role = S(name=role)
        self.states = set()
        self.parent = self.next = self.previous = None
        self.firstChild = children[0] if children else None
        self.lastChild = children[-1] if children else None
        self.presentationType = self.presType_content = "content"
        for i, child in enumerate(children):
            child.parent = self
            if i:
                child.previous = children[i-1]
                children[i-1].next = child


class Plugin:
    _GlobalPlugin__gestures = {"kb:NVDA+alt+space": "objectBrowse"}

    def __init__(self):
        self.keys = dict(self._GlobalPlugin__gestures)

    def bindGestures(self, keys):
        self.keys.update(keys)

    def bindGesture(self, key, action):
        self.keys[key] = action

    def clearGestureBindings(self):
        self.keys.clear()


class BrowseTests(TestCase):
    def setUp(self):
        path = Path(__file__).resolve().parents[1] / "globalPlugins" / "am_browse.py"
        spec = importlib.util.spec_from_file_location("am_browse", path)
        self.mod = m = importlib.util.module_from_spec(spec)
        api = MagicMock()
        self.focus, self.a, self.b = Node("EDITABLETEXT"), Node("BUTTON"), Node("BUTTON")
        self.hidden = Node("GROUPING", Node("BUTTON"))
        self.hidden.states.add("protected")
        self.root = Node("WINDOW", self.focus, self.hidden, Node("PANEL", self.a), self.b)
        self.root.next = Node("BUTTON")
        api.getForegroundObject.return_value = self.root
        api.getFocusObject.return_value = self.focus
        api.getNavigatorObject.return_value = self.focus
        def move(obj):
            api.getNavigatorObject.return_value = obj
            return True
        api.setNavigatorObject.side_effect = move
        with patch.dict(sys.modules, {
            "api": api, "ui": MagicMock(), "wx": MagicMock(),
            "controlTypes": S(State=S(INVISIBLE="hidden", PROTECTED="protected", DEFUNCT="dead")),
            "globalPluginHandler": S(GlobalPlugin=Plugin, runningPlugins=[]),
            "globalCommands": S(commands=MagicMock(), SCRCAT_OBJECTNAVIGATION="nav"),
            "languageHandler": S(getLanguage=lambda: "en"),
            "linuxPlatform": S(sessionLock=S(isLocked=lambda: False)),
            "scriptHandler": S(script=lambda **kw: lambda f: f),
        }):
            spec.loader.exec_module(m)
        self.plugin = m.GlobalPlugin()
        self.plugin.script_objectBrowse(None)

    def press(self, key, reverse=False):
        self.plugin.script_objectStep(S(mainKeyName=key, modifierNames=["shift"] if reverse else []))
        return self.mod.api.getNavigatorObject()

    def test_bidirectional_navigation(self):
        self.assertIs(self.press("b"), self.a)
        self.assertIs(self.press("b"), self.b)
        self.assertIs(self.press("b"), self.b)
        self.mod.ui.message.assert_called_with("No next item")
        self.assertIs(self.press("b", True), self.a)
        self.assertIs(self.press("e", True), self.focus)
        self.assertIs(self.mod.api.getFocusObject(), self.focus)

    def test_activate_and_escape(self):
        self.press("b")
        self.press("enter")
        self.mod.commands.script_review_activate.assert_called_once()
        self.assertIn("kb:escape", self.plugin.keys)
        self.mod.languageHandler.getLanguage = lambda: "tr_TR"
        self.plugin.script_objectBrowse(None)
        self.mod.ui.message.assert_called_with("Odak kipi")
        self.assertEqual(self.plugin.keys, Plugin._GlobalPlugin__gestures)

    def test_cancel_delayed_scan_on_window_change(self):
        self.mod.monotonic = MagicMock(side_effect=[0, 1])
        self.press("h")
        _, callback, *args = self.mod.wx.CallLater.call_args.args
        self.mod.api.getForegroundObject.return_value = Node("WINDOW")
        callback(*args)
        self.assertIsNone(self.plugin.root)
        self.mod.api.setNavigatorObject.assert_not_called()

    def test_broken_tree_is_bounded(self):
        self.b.next = self.b
        self.press("k")
        self.mod.ui.message.assert_called_with("Scan limit reached")

    def test_arrows_and_protected_subtree(self):
        self.assertIs(self.press("downArrow"), self.a.parent)
        self.assertIs(self.press("rightArrow"), self.a)
        self.assertIs(self.press("upArrow"), self.a.parent)
        self.assertIs(self.press("leftArrow"), self.focus)

    def test_edit_returns_keyboard_to_application(self):
        self.focus.setFocus = MagicMock()
        self.press("enter")
        self.focus.setFocus.assert_called_once()
        self.assertIsNone(self.plugin.root)
        self.assertNotIn("kb:b", self.plugin.keys)
