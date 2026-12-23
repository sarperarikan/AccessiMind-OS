# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise the Linux adapter and original Stroke implementation without wx."""
from importlib import import_module
from pathlib import Path
import sys
from types import ModuleType
import unittest
from unittest.mock import patch


class TouchRecognizerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        isolated = ModuleType("_reader_test_touchwiz")
        isolated.__path__ = [str(Path(__file__).resolve().parents[1] / "core/touchwiz")]
        with patch.dict(sys.modules, {isolated.__name__: isolated}):
            cls.device = import_module(".device", isolated.__name__)
            cls.Recognizer = import_module(".recognizer", isolated.__name__).Recognizer

    def setUp(self):
        self.rec = self.Recognizer()
        self.t = 0.

    def frame(self, *points, clicked=False):
        self.t += .04
        contacts = tuple(self.device.Contact(i, x, y) for i, (x, y) in enumerate(points))
        frame = self.device.Frame(round(self.t * 1e6), len(points),
                                  contacts[0] if len(points) == 1 else None,
                                  bool(points), clicked, 5, contacts, self.t)
        return self.rec.feed(frame, 1., self.t)

    def tap(self, n, y=.5):
        self.assertIsNone(self.frame(*[(.1 + .15 * i, y) for i in range(n)]))
        return self.frame()

    def test_swipes(self):
        for n, dx, dy, expected in (
            (1, .2, 0, "next"), (1, -.2, 0, "previous"),
            (1, 0, .2, "tab"), (1, 0, -.2, "backTab"),
            (3, .2, 0, "window"), (3, -.2, 0, "backWindow"), (4, 0, .2, "run"),
        ):
            with self.subTest(expected):
                start = [(.3 + i * .1, .5) for i in range(n)]
                self.assertIsNone(self.frame(*start))
                self.assertIsNone(self.frame(*[(x + dx, y + dy) for x, y in start]))
                self.assertEqual(self.frame(), expected)

    def test_tap_and_edges(self):
        for n, y, expected in ((1, .5, "activate"), (2, .1, "home"), (2, .9, "end")):
            self.assertIsNone(self.tap(n, y))
            self.assertEqual(self.tap(n, y), expected)
        self.assertEqual(self.tap(4), "assistant")

    def test_copy_waits_for_possible_paste(self):
        self.assertIsNone(self.tap(3))
        self.assertIsNone(self.tap(3))
        self.assertIsNone(self.rec.expire(self.t + .1))
        self.t += .5
        self.assertEqual(self.rec.expire(self.t), "copy")
        self.assertIsNone(self.tap(3))
        self.assertIsNone(self.tap(3))
        self.assertEqual(self.tap(3), "paste")
        self.assertIsNone(self.rec.expire(self.t + .5))

    def test_rotor_selects_once_on_release(self):
        for y, expected in ((.8, "nextType"), (.2, "previousType"), (.51, None)):
            self.assertIsNone(self.frame((.3, .5), (.6, .5)))
            self.assertIsNone(self.frame((.3, .5), (.6, y)))
            self.assertIsNone(self.frame((.3, .5)))
            self.assertEqual(self.frame(), expected)
            self.assertIsNone(self.frame())

    def test_click_or_too_many_contacts_block_stroke_and_reset(self):
        self.frame((.1, .5))
        self.frame((.5, .5), clicked=True)
        self.assertIsNone(self.frame())
        self.frame(*[(.1 * i, .5) for i in range(6)])
        self.frame((.2, .5), (.6, .5))
        self.frame((.2, .5), (.6, .9))
        self.assertIsNone(self.frame())
        self.assertIsNone(self.tap(1))
        self.assertEqual(self.tap(1), "activate")

    def test_precision_swipe_thresholds(self):
        for dx, dy, expected in ((.078, 0, None), (0, .10, None), (.09, 0, "next"), (0, -.12, "backTab")):
            self.frame((.4, .5))
            self.frame((.4 + dx, .5 + dy))
            self.assertEqual(self.frame(), expected)
        self.frame((.2, .5))
        self.t += .86
        self.frame((.5, .5))
        self.assertIsNone(self.frame())
        self.frame((.2, .5))
        self.frame((.5, .5))
        self.frame((.35, .5))
        self.assertIsNone(self.frame())

    def test_precision_rotor_and_pinch(self):
        self.frame((.25, .5), (.55, .5))
        self.frame((.25, .5), (.51, .65))
        self.assertEqual(self.frame(), "nextType")
        self.frame((.25, .5), (.55, .5))
        self.frame((.25, .5), (.32, .57))
        self.assertIsNone(self.frame())
        self.frame((.25, .5), (.55, .5))
        self.frame((.25, .5), (.55, .4))
        self.frame((.25, .5), (.55, .72))
        self.assertIsNone(self.frame())

    def test_rotor_rejects_changed_finger_id(self):
        self.frame((.25, .5), (.55, .5))
        points = (self.device.Contact(0, .25, .5), self.device.Contact(2, .55, .8))
        self.t += .04
        frame = self.device.Frame(2, 2, None, True, False, 5, points, self.t)
        self.rec.feed(frame, 1., self.t)
        self.assertIsNone(self.frame())

    def test_double_tap_timing(self):
        self.tap(1)
        self.t += .30
        self.assertEqual(self.tap(1), "activate")
        self.frame((.5, .5))
        self.t += .20
        self.frame()
        self.assertIsNone(self.tap(1))
