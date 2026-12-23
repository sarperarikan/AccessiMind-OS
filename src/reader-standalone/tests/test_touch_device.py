# SPDX-License-Identifier: GPL-2.0-or-later
"""Synthetic evdev traces only. No input devices are opened by these tests."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("touch_device",
    Path(__file__).resolve().parents[1] / "globalPlugins/touchwizAccess/device.py")
d = importlib.util.module_from_spec(spec)
spec.loader.exec_module(d)


def packet(*events):
    return b"".join(d._EVENT.pack(12, 100, *e) for e in events)


class DeviceTests(unittest.TestCase):
    def setUp(self):
        self.pad = d.Touchpad.__new__(d.Touchpad)
        self.pad.fd = 80
        self.pad.slot = 0
        self.pad.slots = 2
        self.pad.points = [{}, {}]
        self.pad.buttons = set()
        self.pad.seat, self.pad.session = "seat0", "5"
        self.pad.x, self.pad.y = (0, 10, 110), (0, 0, 200)
        self.seat = self.enterContext(patch.object(d, "_check_session"))
        self.reader = self.enterContext(patch.object(d.os, "read"))
        self.close = self.enterContext(patch.object(d.os, "close"))

    def test_reject_keyboard_touchscreen_and_other_seat(self):
        props = {"ID_INPUT_TOUCHPAD": "1"}
        self.assertTrue(d._verified(props, "seat0"))
        self.assertFalse(d._verified(props, "seat1"))
        for tag in ("KEYBOARD", "TOUCHSCREEN"):
            self.assertFalse(d._verified({**props, "ID_INPUT_" + tag: "1"}, "seat0"))

    def test_multitouch_normalization_and_lift(self):
        self.reader.return_value = packet(
            (3,57,22), (3,53,35), (3,54,100), (3,47,1), (3,57,23), (3,53,90),
            (3,54,200), (0,0,0), (3,57,-1), (0,0,0), (3,47,0), (3,57,-1), (0,0,0))
        pair, one, end = self.pad.read()
        self.assertEqual(pair.contacts, (d.Contact(22, .25, .5), d.Contact(23, .8, 1.)))
        self.assertEqual(one.contact, pair.contacts[0])
        self.assertFalse(end.anyTip)

    def test_idle(self):
        self.reader.side_effect = BlockingIOError()
        self.assertEqual(self.pad.read(), [])
        self.close.assert_not_called()

    def test_lost_seat_stops_before_read(self):
        self.seat.side_effect = PermissionError()
        with self.assertRaises(PermissionError):
            self.pad.read()
        self.reader.assert_not_called()
        self.pad.close()
        self.close.assert_called_once_with(80)

    def test_disconnect_or_desync_closes(self):
        for data in (b"", packet((0,3,0)), packet((3,47,2))):
            self.pad.fd = 80
            self.reader.return_value = data
            with self.assertRaises(OSError):
                self.pad.read()
            self.assertIsNone(self.pad.fd)

    def test_click_and_palm_block_recognition(self):
        self.reader.return_value = packet((1,272,1), (0,0,0), (1,272,0), (3,57,15),
                                          (3,53,15), (3,54,30), (3,55,2), (0,0,0))
        button, palm = self.pad.read()
        self.assertTrue(button.clicked and palm.clicked)
        self.assertEqual(palm.contacts, ())
