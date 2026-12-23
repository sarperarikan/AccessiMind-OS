"""Exercise the plugin contract without a running Linux accessibility bus."""
import importlib.util
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch


class FakeAtSpi:
    atspiRole = "icon"
    appModule = SimpleNamespace(appName="nemo")
    atspiStates = frozenset({"focused"})

    @property
    def states(self):
        return self.reported


flags = SimpleNamespace(FOCUSED=1, INVISIBLE=2, DEFUNCT=3, OFFSCREEN=4)
path = Path(__file__).resolve().parents[1] / "globalPlugins" / "am_nemo.py"
spec = importlib.util.spec_from_file_location("am_nemo", path)
plugin = importlib.util.module_from_spec(spec)
with patch.dict(sys.modules, {
    "NVDAObjects.AtSpi": SimpleNamespace(AtSpi=FakeAtSpi),
    "globalPluginHandler": SimpleNamespace(GlobalPlugin=object),
    "controlTypes": SimpleNamespace(State=flags),
}):
    spec.loader.exec_module(plugin)


class NemoTest(unittest.TestCase):
    def overlays(self, obj):
        result = []
        plugin.GlobalPlugin().chooseNVDAObjectOverlayClasses(obj, result)
        return result

    def test_scope(self):
        obj = FakeAtSpi()
        self.assertEqual(1, len(self.overlays(obj)))
        obj.atspiRole = "button"
        self.assertEqual([], self.overlays(obj))
        obj.atspiRole = "icon"
        obj.appModule = SimpleNamespace(appName="caja")
        self.assertEqual([], self.overlays(obj))
        self.assertEqual([], self.overlays(object()))

    def test_only_active_icon(self):
        obj = self.overlays(FakeAtSpi())[0]()
        original = {flags.FOCUSED, flags.INVISIBLE, 99}
        obj.reported = original.copy()
        self.assertEqual({flags.FOCUSED, 99}, obj._get_states())
        self.assertEqual(original, obj.reported)
        for states in ({flags.INVISIBLE}, original | {flags.DEFUNCT}, original | {flags.OFFSCREEN}):
            obj.reported = states.copy()
            self.assertEqual(states, obj._get_states())


if __name__ == "__main__":
    unittest.main()
