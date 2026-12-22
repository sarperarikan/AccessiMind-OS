"""Run inside an isolated Xvfb desktop only."""
import os
import unittest

from magnifier import Gdk, GLib, Gtk, Lens, crop


class LensTests(unittest.TestCase):
    def test_crop_avoids_lens_and_clips_edges(self):
        for py in range(480):
            for px in (0, 320, 639):
                region = crop(px, py, 640, 480, 270, 70, (50, 0, 540, 200))
                if 50 <= px < 590 and py < 200:
                    self.assertIsNone(region)
                    continue
                x, y, w, h = region
                self.assertTrue(0 <= x <= px < x+w <= 640)
                self.assertTrue(0 <= y <= py < y+h <= 480)
                self.assertTrue(y >= 200 or x >= 590 or x+w <= 50)

    @unittest.skipUnless(os.getenv("AM_LENS_TEST") == "1", "requires private Xvfb")
    def test_desktop(self):
        import subprocess
        import time

        def settle():
            until = time.monotonic() + .24
            while time.monotonic() < until:
                GLib.MainContext.default().iteration(False)
                time.sleep(.004)

        def key(symbol):
            subprocess.run(["xdotool", "key", symbol], check=True)
            settle()

        app = Gtk.Application(application_id="org.accessimind.LensTest")
        self.assertTrue(app.register(None))
        window = Lens(app)
        window.show_all()
        self.addCleanup(window.destroy)
        window.present()
        subprocess.run(["xdotool", "mousemove", "500", "340"], check=True)
        settle()
        self.assertTrue(window.get_title().startswith("Büyüteç" if os.environ["LANG"].startswith("tr") else "Magnifier"))
        self.assertIn("2×", window.get_title())
        self.assertIsNotNone(window.image.get_pixbuf())
        key("plus")
        self.assertIn("3×", window.get_title())
        key("minus")
        self.assertIn("2×", window.get_title())
        y = window.get_position()[1]
        key("F8")
        self.assertGreater(window.get_position()[1], y)
        key("Escape")
        self.assertFalse(window.get_visible())


if __name__ == "__main__":
    unittest.main()
