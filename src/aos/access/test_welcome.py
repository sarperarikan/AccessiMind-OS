import os
from pathlib import Path
import unittest
from unittest.mock import patch
from welcome import Gtk, Welcome, route, TR

class WelcomeTest(unittest.TestCase):
    def test_choice(self):
        self.assertEqual(route(True,"accessimind.mode=install",True,False),"install")
        self.assertEqual(route(True,"accessimind.mode=live",True,True),"welcome")
        self.assertEqual(route(False,"accessimind.mode=install",True,True),"skip")
        self.assertEqual(route(False,"",True,False),"welcome")
        self.assertEqual(route(False,"",False,True),"welcome")

    def test_view(self):
        for live in (True, False):
            win=Welcome(live,str(Path(__file__).with_name("accessimind-os.png")))
            win.show_all()
            self.assertEqual(win.get_focus(),win.use)
            self.assertEqual(win.use.get_accessible().get_name(),"Hemen kullan" if TR else "Use now")
            self.assertEqual(hasattr(win,"install"),live)
            if live:
                with patch("welcome.live_system",return_value=True),patch("welcome.subprocess.Popen") as proc:
                    win.install.clicked()
                    proc.assert_called_once_with(["/usr/bin/accessimind-install"],start_new_session=True)
            else:
                win.use.clicked()

if __name__=="__main__":unittest.main()
