"""Run under xvfb-run. Actual GTK widgets, no access to disks or sudo."""
import json
import os
import unittest
from unittest.mock import patch
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, GLib
import preflight


def children(control):
    yield control
    if isinstance(control, Gtk.Container):
        for child in control.get_children():
            yield from children(child)


class Dialog(unittest.TestCase):
    def test_cancel(self):
        for lang, heading in (("tr", "Windows yanında kur"), ("en", "Install alongside Windows")):
            for data in ({"error": "space"}, dict(start=8192, disk="/dev/example", mib=49152, esp="/dev/example1")):
                seen = []
                def interact():
                    dialog = next(w for w in Gtk.Window.list_toplevels() if isinstance(w, Gtk.MessageDialog) and w.get_visible())
                    try:
                        seen.append(dialog.get_property("text"))
                        if "disk" in data:
                            ok = dialog.get_widget_for_response(Gtk.ResponseType.OK)
                            seen.append(ok.get_sensitive())
                            check = next(c for c in children(dialog) if isinstance(c, Gtk.CheckButton))
                            check.set_active(True)
                            seen.append(ok.get_sensitive())
                    finally:
                        dialog.response(Gtk.ResponseType.CANCEL)
                    return False
                with patch.dict(os.environ, LC_ALL=lang), patch.object(preflight, "probe", return_value=json.dumps(data)), patch.object(preflight.subprocess, "run") as run:
                    GLib.idle_add(interact)
                    preflight.alongside(Gtk, None)
                    run.assert_not_called()
                    self.assertEqual(seen, [heading] if "error" in data else [heading, False, True])


if __name__ == "__main__":
    unittest.main()
