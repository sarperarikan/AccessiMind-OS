"""Run with python3 tests/test_desktop.py from the 1.1 source folder."""
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import MagicMock, patch

mods = {key: MagicMock() for key in ("globalPluginHandler", "gui", "languageHandler", "ui",
                                     "wx", "linuxPlatform", "linuxPlatform.atspi", "scriptHandler")}
mods["globalPluginHandler"].GlobalPlugin = object
mods["scriptHandler"].script.side_effect = lambda **kwargs: lambda fn: fn
mods["linuxPlatform.atspi"].client.NodeGone = LookupError
mods["linuxPlatform"].sessionLock.isLocked.return_value = False
mods["languageHandler"].getLanguage.return_value = "en"
with patch.dict(sys.modules, mods):
    plugin = runpy.run_path(str(Path(__file__).parents[1]/"am_desktop.py"))

class Tree:
    def __init__(self, app):
        self.names = {"app": app, "top":"Top Panel", "tray":"System Tray",
                      "a":"Applications", "b":"Power", "secret":"Password"}
    def desktop(self): return "root"
    def children(self,n,limit): return {"root":["app"], "app":["top"], "top":["tray","a","secret","lost"], "tray":["b"]}.get(n, [])
    def role(self,n):
        return {"top":"panel","tray":"filler","a":"menu","b":"push button","secret":"password text"}[n]
    def states(self,n): return {"showing","enabled","sensitive"}
    def name(self,n):
        assert n != "secret"
        return self.names[n]
    def description(self,n): return ""

class DesktopTest(unittest.TestCase):
    def test_realistic_trees(self):
        for app in ["mate-panel","lxpanel","lxqt-panel","xfce4-panel","gnome-shell","plasmashell","cinnamon"]:
            with self.subTest(app=app):
                def items(mode):
                    return [item[0] for item in plugin["_scan"](Tree(app),mode) if item]
                self.assertEqual(items("menu"),["a"])
                self.assertIn("b",items("tray"))
                self.assertIn("top",items("panel"))

    def test_non_shell(self):
        self.assertFalse(any(plugin["_scan"](Tree("browser"),"panel")))

    def test_stale_target(self):
        c=Tree("mate-panel")
        old=next(item for item in plugin["_scan"](c,"menu") if item)
        c.names["a"]="Quit"
        c.doAction=MagicMock()
        plugin["_activate"](c,old)
        c.doAction.assert_not_called()

    def test_activate(self):
        c=Tree("mate-panel")
        c.interfaces=lambda n: {"Action"}
        c.doAction=MagicMock(return_value=True)
        plugin["_activate"](c,next(item for item in plugin["_scan"](c,"menu") if item))
        c.doAction.assert_called_once_with("a",0)

if __name__ == "__main__":
    unittest.main()
