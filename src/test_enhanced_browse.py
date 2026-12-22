import unittest
import runpy
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

SOURCE = Path(__file__).parent / "ports/enhancedObjectNavigation/globalPlugins/enhancedObjectNavigation.py"

class Node:
    def __init__(self, role, *children, states=()):
        self.node = id(self)
        self.states = states
        self.role = NS(name=role)
        self.parent = self.next = self.previous = None
        self.firstChild = self.lastChild = None
        if children:
            self.firstChild, self.lastChild = children[0], children[-1]
            for i, child in enumerate(children):
                child.parent = self
                if i:
                    children[i-1].next, child.previous = child, children[i-1]


class BrowseTests(unittest.TestCase):
    def setUp(self):
        self.entry = Node("EDITABLETEXT")
        self.a, self.b = Node("BUTTON"), Node("BUTTON")
        self.window = Node("FRAME", self.entry, Node("PANEL", self.a),
                           Node("PANEL", Node("BUTTON"), states={"hidden"}), self.b)
        self.api = api = Mock()
        api.getForegroundObject.return_value = self.window
        api.getFocusObject.return_value = self.entry
        api.getNavigatorObject.return_value = self.entry
        def move(obj):
            api.getNavigatorObject.return_value = obj
            return True
        api.setNavigatorObject.side_effect = move
        self.commands = Mock()
        modules = dict(api=api, globalPluginHandler=NS(GlobalPlugin=object, runningPlugins=[]),
                       scriptHandler=NS(script=lambda **kwargs: lambda f:f),
                       globalCommands=NS(commands=self.commands, SCRCAT_OBJECTNAVIGATION="nav"),
                       controlTypes=NS(State=NS(INVISIBLE="hidden", PROTECTED="protected")),
                       languageHandler=NS(getLanguage=lambda:"tr"), ui=Mock(), gui=Mock(),
                       linuxPlatform=NS(sessionLock=NS(isLocked=lambda:False), ownGui=None),
                       wx=NS(CallLater=lambda delay, fn,*args:fn(*args)))
        with patch.dict("sys.modules", modules):
            self.plugin = runpy.run_path(str(SOURCE))["GlobalPlugin"]()
        p = self.plugin
        self.keys = {}
        p.bindGesture = self.keys.__setitem__
        p.clearGestureBindings = self.keys.clear
        p._GlobalPlugin__gestures = {}
        p.bindGestures = self.keys.update
        p.script_navigationMode(None)

    def key(self, key):
        handler = getattr(self.plugin, "script_" + self.keys["kb:" + key])
        handler(NS(mainKeyName=key.split("+")[-1], modifierNames=set(key.split("+")[:-1])))

    def test_keyboard(self):
        for key, target in [("b",self.a), ("b",self.b), ("b",self.b), ("shift+b",self.a),
                            ("shift+e",self.entry)]:
            self.key(key)
            self.assertIs(self.api.getNavigatorObject(), target)
        self.key("escape")
        self.assertNotIn("kb:b", self.keys)

    def test_cancel_handoff(self):
        self.plugin.releaseAccessiMindNavigation()
        self.assertFalse(self.plugin.active)
        self.assertEqual(self.keys, {})

    def test_protected_subtree(self):
        self.a.parent.states = {"protected"}
        self.key("b")
        self.assertIs(self.api.getNavigatorObject(), self.b)

    def test_out_of_window(self):
        self.api.getNavigatorObject.return_value = Node("BUTTON")
        self.key("b")
        self.assertIs(self.api.getNavigatorObject(), self.a)

if __name__ == "__main__":
    unittest.main()
