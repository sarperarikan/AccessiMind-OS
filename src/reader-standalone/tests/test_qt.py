"""Regression tests for the PCManFM-Qt hierarchy found with pyatspi."""
from pathlib import Path
from unittest.mock import MagicMock,patch
import runpy,sys,unittest
mods = {k:MagicMock() for k in ("api","eventHandler","globalPluginHandler","inputCore","wx",
    "linuxPlatform","linuxPlatform.atspi","logHandler")}
mods["globalPluginHandler"].GlobalPlugin=object
with patch.dict(sys.modules,mods):
    fileFocus=runpy.run_path(str(Path(__file__).parents[1]/"globalPlugins/am_qt.py"))["focusedFile"]

class Selection(unittest.TestCase):
    def setUp(self):
        self.client=c=MagicMock()
        self.states={"frame":{"active","showing"},"page tab":{"focused","showing"},
            "filler":{"focused","showing"},"list":{"manages-descendants","showing"},
            "list item":{"focused","showing","selected"}}
        c.states.side_effect=self.states.__getitem__
        c.children.side_effect=lambda n,limit:{"frame":["page tab","filler"],"filler":["list"]}.get(n,[])
        c.role.side_effect=lambda n:n
        c.parent.return_value="filler"
        c.interfaces.return_value=set()
        c.childCount.return_value=100000
        c.childAt.side_effect=lambda n,i:"list item" if i==99992 else None
        c.name.return_value="BravoReader.txt"

    def test_tab_does_not_hide_active_file(self):
        self.assertEqual(fileFocus(self.client,"frame",{}),"list item")
        self.assertLessEqual(self.client.childAt.call_count,64)

    def test_stale_selection_rejected(self):
        self.states["filler"].remove("focused")
        self.assertIsNone(fileFocus(self.client,"frame"))

    def test_background_window_rejected(self):
        self.states["frame"].remove("active")
        self.assertIsNone(fileFocus(self.client,"frame"))

    def test_hidden_file_rejected(self):
        self.states["list item"].remove("showing")
        self.assertIsNone(fileFocus(self.client,"frame"))

if __name__ == "__main__":
    unittest.main()
