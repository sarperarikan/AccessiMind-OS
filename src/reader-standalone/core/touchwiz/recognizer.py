# SPDX-License-Identifier: GPL-2.0-or-later
"""Linux contact frames to TouchWiz gestures. Positive angles point clockwise."""
from math import atan2, pi, hypot, radians
from .strokes import Stroke, TAP_SERIES_MS


class Recognizer:
    def __init__(self):
        self.stroke = Stroke()
        self.resetRotor()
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

    def resetRotor(self):
        self.pair = self.turn = None
        self.rotation = self.travel = 0.
        self.blocked = False

    def rotate(self, frame, aspect):
        if self.blocked or self.turn or not frame.anyTip:
            return
        if len(frame.contacts) != 2:
            self.blocked = self.pair is not None
            return
        a, b = sorted(frame.contacts, key=lambda c: c.id)
        ids = a.id, b.id
        dx, dy = b.x - a.x, (b.y - a.y) * aspect
        distance = hypot(dx, dy)
        if distance < .07:
            return
        angle = atan2(dy, dx)
        if self.pair is None:
            self.pair, self.distance, self.angle = ids, distance, angle
            return
        if ids != self.pair or not .55 <= distance / self.distance <= 1.8:
            self.blocked = True
            return
        delta = (angle - self.angle + pi) % (2 * pi) - pi
        if abs(delta) < radians(3):
            return
        self.angle = angle
        self.rotation += delta
        self.travel += abs(delta)
        if abs(self.rotation) >= max(radians(27), .7 * self.travel):
            self.turn = "nextType" if self.rotation > 0 else "previousType"

    def feed(self, frame, aspect, now):
        invalid = (frame.clicked or any(not c.confident for c in frame.contacts)
                   or len({c.id for c in frame.contacts}) != len(frame.contacts))
        result = self.stroke.feed(frame, aspect, invalid, frame.timestamp)
        if invalid or frame.count > 2 or self.stroke.blocked:
            self.blocked = True
            self.turn = None
        self.rotate(frame, aspect)
        if frame.anyTip:
            return None
        action = self.turn
        self.resetRotor()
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
        self.group, self.deadline = group, now + (.4 if n == 1 else TAP_SERIES_MS / 1000)
        action = {(1, None, 2): "activate", (2, "top", 2): "home", (2, "bottom", 2): "end",
                  (3, None, 3): "paste", (4, None, 1): "assistant"}.get((*group, self.taps))
        if action:
            self.resetTaps()
        return action
