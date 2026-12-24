"""Exercise selection announcements without a desktop or speech engine."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch


spec = importlib.util.spec_from_file_location("am_selection", Path(__file__).with_name("am_selection.py"))
plugin = importlib.util.module_from_spec(spec)
modules = {name: MagicMock() for name in (
    "api", "globalPluginHandler", "inputCore", "languageHandler", "ui", "wx",
    "linuxPlatform", "linuxPlatform.atspi", "logHandler", "speech.extensions")}
modules["globalPluginHandler"].GlobalPlugin = object
with patch.dict(sys.modules, modules):
    spec.loader.exec_module(plugin)


class SelectionTest(unittest.TestCase):
    def setUp(self):
        self.client = MagicMock()
        self.client.role.return_value = "icon"
        self.client.parent.return_value = "desktop"
        self.client.interfaces.return_value = {"Selection"}
        self.client.name.side_effect = lambda item: item
        self.client.states.return_value = {"selectable", "focused"}

    def snapshot(self, focus, *selected):
        self.client.selectedCount.return_value = len(selected)
        self.client.selectedChild.side_effect = lambda parent, index: selected[index]
        return plugin.snapshot(self.client, focus)

    def test_focus_and_ctrl_space(self):
        off = self.snapshot("Belgeler")
        on = self.snapshot("Belgeler", "Belgeler")
        self.assertEqual(plugin.announcement(None, off, True, False), "seçili değil")
        self.assertEqual(plugin.announcement(None, on, False, False), "selected")
        self.assertEqual(plugin.announcement(off, on, True, True), "Belgeler seçildi, 1 öğe seçili")
        self.assertEqual(plugin.announcement(on, off, False, True), "Belgeler deselected, 0 selected")
        self.assertIsNone(plugin.announcement(on, on, False, True))

    def test_shift_arrows(self):
        one = self.snapshot("A", "A")
        two = self.snapshot("B", "A", "B")
        self.assertEqual(plugin.announcement(one, two, False, True), "B selected, 2 selected")
        self.assertEqual(plugin.announcement(two, one, True, True), "B seçimden çıkarıldı, 1 öğe seçili")

    def test_table_rows(self):
        self.client.role.return_value = "table cell"
        self.client.interfaces.return_value = {"Table", "Selection"}
        self.client.selectedRows.return_value = [1, 2]
        self.client.cellPosition.return_value = (2, 1)
        self.client.name.side_effect = None
        self.client.name.return_value = ""
        result = plugin.snapshot(self.client, "2", "Bursa; Boyut: 0 öğe")
        self.assertEqual(result.count, 2)
        self.assertEqual(result.items, {"2": "Bursa"})
        self.client.selectedCount.assert_not_called()
        self.client.selectedRows.return_value = [1]
        self.client.cellPosition.return_value = (1, 1)
        one = plugin.snapshot(self.client, "1", "Ankara; Boyut: 0 öğe")
        self.assertEqual(plugin.announcement(one, result, True, True), "Bursa seçildi, 2 öğe seçili")
        self.assertEqual(plugin.announcement(result, one, False, True), "Bursa deselected, 1 selected")

    def test_large_list_and_unrelated_focus(self):
        self.snapshot("A", *range(1000))
        self.client.selectedChild.assert_not_called()
        self.client.role.return_value = "text"
        self.assertIsNone(plugin.snapshot(self.client, "A"))


if __name__ == "__main__":
    unittest.main()
