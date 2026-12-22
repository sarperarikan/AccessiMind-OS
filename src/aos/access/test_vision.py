"""Use temporary HOME and GSETTINGS_BACKEND=memory in Xvfb."""
import unittest
import os

@unittest.skipUnless(os.environ.get("GSETTINGS_BACKEND")=="memory" and os.environ.get("PRIVATE_VISION")==os.environ.get("HOME") and os.environ.get("HOME","").startswith("/tmp/"), "isolated test required")
class TestVision(unittest.TestCase):
    def test_color(self):
        import vision as v
        self.assertAlmostEqual(v.ratio("#000000","#FFFFFF"),21)
        for bad in ("red","#aa","#ff3300;", "123456"):
            self.assertRaises(ValueError,v.validate,[bad,"#000000","#FFFFFF"])
        self.assertRaises(ValueError,v.validate,["#FFFEEE","#FFFFFF","#000000"])
        self.assertRaises(ValueError,v.validate,["#000000","#FFFFFF","#eeeeee"])
    def test_focus_and_restore(self):
        import vision as v
        win=v.Vision()
        initial=win.read()
        self.assertTrue(win.combo.get_accessible().get_name())
        self.assertTrue(win.get_focus()==win.combo or win.get_focus().is_ancestor(win.combo))
        self.assertEqual(win.get_title(), "Renk ve kontrast" if v.TR else "Color and contrast")
        for choice in ("HighContrast","HighContrastInverse","custom","BlackMATE"):
            win.combo.set_active_id(choice)
            win.size.set_value(17)
            win.pointer.set_value(48)
            win.apply(None)
            state=win.read()
            self.assertEqual(state["mouse"]["cursor-size"],48)
            self.assertIn("17",state["ui"]["font-name"])
            theme=state["ui"]["gtk-theme"]
            if choice=="custom":
                self.assertTrue(theme.startswith("AccessiMindVision"))
                v.Gtk.CssProvider().load_from_path(str(v.theme_path(theme)))
            else:self.assertEqual(theme, choice)
        win.restore(None)
        self.assertEqual(initial,win.read())
        win.destroy()

if __name__=="__main__":
    unittest.main()
