from pathlib import Path
import os, tempfile, unittest
from unittest.mock import patch
import welcome as w

class SupportTest(unittest.TestCase):
    def test_support(self):
        with tempfile.TemporaryDirectory() as home, patch.object(w,"HIDDEN",Path(home)/"hide"), \
             patch.object(w.Gtk,"show_uri_on_window") as browser, patch.object(w.Path,"home",return_value=Path(home)), \
             patch.object(w.GLib,"get_user_special_dir",return_value=None), \
             patch.object(w,"LAUNCHER",Path(__file__).with_name("support.desktop")),patch("welcome.subprocess.run"):
            win=w.Support()
            win.show_all()
            self.assertEqual(win.get_focus(),win.use)
            self.assertFalse(browser.called)
            self.assertIn(w.SUPPORT_URL,w.LAUNCHER.read_text())
            self.assertEqual(win.link.get_accessible().get_name(),"Projeyi destekleyin" if w.TR else "Support the project")
            win.link.emit("activate-link")
            browser.assert_called_once_with(win,w.SUPPORT_URL,unittest.mock.ANY)
            win.hide_notice.set_active(True)
            self.assertTrue(w.HIDDEN.exists())
            with patch("sys.argv",["welcome","--support-session"]),patch.object(w,"Support") as popup:
                w.main()
                popup.assert_not_called()
            path=Path(home)/"Desktop"/w.LAUNCHER.name
            self.assertTrue(os.access(path,os.X_OK))
            path.write_text("local")
            w.shortcut()
            self.assertEqual(path.read_text(),"local")
            win.hide_notice.set_active(False)
            self.assertFalse(w.HIDDEN.exists())
            win.destroy()

if __name__=="__main__":unittest.main()
