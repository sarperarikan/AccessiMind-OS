# SPDX-License-Identifier: GPL-2.0-or-later
"""Linux contact frames to TouchWiz gestures. Positive angles point clockwise."""
from math import atan2, sin, cos, hypot
from .strokes import Stroke, TAP_SERIES_MS


class Recognizer:
    def __init__(self):
        self.stroke = Stroke()
        self.angle = self.turn = None
        self.taps = 0
        self.group = self.deadline = None

    def expire(self, now):
        if self.deadline is None or now < self.deadline:
            return None
        action = "copy" if self.group == (3, None) and self.taps == 2 else None
        self.resetTaps()
        return action

    def resetTaps(self):
        self.taps = 0
        self.deadline = self.group = None

    def feed(self, frame, aspect, now):
        result = self.stroke.feed(frame, aspect, frame.clicked, frame.timestamp)
        if frame.clicked or frame.count > 2:
            self.angle = self.turn = None
        if frame.count == 2 and not self.stroke.blocked:
            a, b = sorted(frame.contacts, key=lambda c: c.id)
            dx, dy = b.x - a.x, (b.y - a.y) * aspect
            if hypot(dx, dy) >= .06:
                angle = atan2(dy, dx)
                if self.angle is None:
                    self.angle = angle
                delta = angle - self.angle
                delta = atan2(sin(delta), cos(delta))
                if abs(delta) >= .55 and self.turn is None:
                    self.turn = "nextType" if delta > 0 else "previousType"
        if frame.anyTip:
            return None
        action, self.angle, self.turn = self.turn, None, None
        if action or not result or not isinstance(result.pattern, dict):
            self.resetTaps()
            return action
        n, direction = result.pattern["fingers"], result.pattern["gesture"]
        if direction != "tap":
            self.resetTaps()
            return {(1, "swiperight"): "next", (1, "swipeleft"): "previous",
                    (1, "swipedown"): "tab", (1, "swipeup"): "backTab",
                    (3, "swiperight"): "window", (3, "swipeleft"): "backWindow",
                    (4, "swipedown"): "run"}.get((n, direction))
        group = (n, result.tapRegion)
        self.taps = self.taps + 1 if group == self.group and now <= self.deadline else 1
        self.group, self.deadline = group, now + TAP_SERIES_MS / 1000
        action = {(1, None, 2): "activate", (2, "top", 2): "home", (2, "bottom", 2): "end",
                  (3, None, 3): "paste", (4, None, 1): "assistant"}.get((*group, self.taps))
        if action:
            self.resetTaps()
        return action
