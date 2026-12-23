# SPDX-License-Identifier: GPL-2.0-or-later
"""Read an already accessible local touchpad. Never grab a device or change its ACL."""
from dataclasses import dataclass
import errno
import os
from pathlib import Path
import re
import stat
import struct

_EVENT = struct.Struct("@llHHi")
_ABS = struct.Struct("@iiiiii")
_SLOT, _X, _Y, _TOOL, _ID = 47, 53, 54, 55, 57


@dataclass(frozen=True)
class Contact:
    id: int
    x: float
    y: float
    confident: bool = True


@dataclass(frozen=True)
class Frame:
    scan: int
    count: int
    contact: Contact | None
    anyTip: bool
    clicked: bool
    slots: int
    contacts: tuple
    timestamp: float


def _props(path, prefix=""):
    return dict(line[len(prefix):].split("=", 1)
                for line in Path(path).read_text(errors="replace").splitlines()
                if line.startswith(prefix) and "=" in line)


def _check_session(seat, session):
    if not re.fullmatch(r"seat[\w-]*", seat) or not re.fullmatch(r"[a-zA-Z0-9_-]+", session):
        raise PermissionError("Local logind session required")
    active = _props("/run/systemd/seats/" + seat)
    info = _props("/run/systemd/sessions/" + session)
    if (active.get("ACTIVE") != session or info.get("SEAT") != seat
            or info.get("UID") != str(os.getuid()) or info.get("REMOTE") == "1"
            or info.get("LOCKED_HINT") == "1" or info.get("TYPE") not in ("x11", "wayland")):
        raise PermissionError("Local graphical session inactive")


def _verified(props, seat):
    return (props.get("ID_INPUT_TOUCHPAD") == "1" and props.get("ID_SEAT", "seat0") == seat
            and not any(props.get("ID_INPUT_" + k) == "1"
                        for k in ("KEYBOARD", "TOUCHSCREEN", "TABLET", "JOYSTICK")))


def _query(fd, number, size):
    from fcntl import ioctl
    return ioctl(fd, 0x80004500 | (size << 16) | number, bytes(size))


def _axis(fd, code):
    return _ABS.unpack(_query(fd, 0x40 + code, _ABS.size))


def _open(path, seat):
    dev = path.lstat()
    if not stat.S_ISCHR(dev.st_mode) or os.major(dev.st_rdev) != 13:
        raise OSError("Not an input device")
    index = "c13:" + str(os.minor(dev.st_rdev))
    if not _verified(_props("/run/udev/data/" + index, "E:"), seat):
        raise OSError("Not a touchpad")
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        if not os.path.samestat(dev, os.fstat(fd)):
            raise OSError("Device changed")
        # Reject keyboard keys independently of udev tags. BTN_* codes start at 256.
        if any(_query(fd, 0x21, 32)):
            raise OSError("Keyboard-like input rejected")
        axes = int.from_bytes(_query(fd, 0x23, 8), "little")
        if not all(axes & (1 << code) for code in (_SLOT, _X, _Y, _ID)):
            raise OSError("Type B multitouch required")
        current, low, high, *_ = _axis(fd, _SLOT)
        if low != 0 or not 0 <= current <= high < 64:
            raise OSError("Invalid touchpad slot range")
        x, y = _axis(fd, _X), _axis(fd, _Y)
        if x[2] <= x[1] or y[2] <= y[1]:
            raise OSError("Invalid touchpad dimensions")
        return fd, current, high + 1, x, y
    except BaseException:
        os.close(fd)
        raise


class Touchpad:
    def __init__(self):
        self.fd = None
        self.seat = os.environ.get("XDG_SEAT", "seat0")
        self.session = os.environ.get("XDG_SESSION_ID", "")
        _check_session(self.seat, self.session)
        denied = False
        for path in sorted(Path("/dev/input").glob("event[0-9]*")):
            try:
                self.fd, self.slot, self.slots, self.x, self.y = _open(path, self.seat)
            except PermissionError:
                denied = True
                continue
            except OSError:
                continue
            self.aspect = (self.y[2] - self.y[1]) / (self.x[2] - self.x[1])
            if self.x[5] > 0 and self.y[5] > 0:
                self.aspect *= self.x[5] / self.y[5]
            self.points = [{} for _ in range(self.slots)]
            self.buttons = set()
            return
        if denied:
            raise PermissionError(errno.EACCES, "Touchpad access unavailable")
        raise OSError(errno.ENODEV, "No compatible touchpad on active seat")

    def close(self):
        fd, self.fd = self.fd, None
        if fd is not None:
            os.close(fd)

    def _feed(self, sec, usec, kind, code, value):
        if kind == 3:
            if code == _SLOT:
                if not 0 <= value < self.slots:
                    raise OSError("Invalid contact slot")
                self.slot = value
            elif code in (_X, _Y, _ID, _TOOL):
                self.points[self.slot][code] = value
        elif kind == 1 and 272 <= code <= 279:
            (self.buttons.add if value else self.buttons.discard)(code)
        elif kind == 0 and code == 3:
            raise OSError(errno.EOVERFLOW, "Lost touchpad synchronization")
        elif kind == 0 and code == 0:
            def normalize(v, axis):
                return min(1., max(0., (v - axis[1]) / (axis[2] - axis[1])))
            active = [p for p in self.points if p.get(_ID, -1) >= 0]
            contacts = tuple(Contact(p[_ID], normalize(p[_X], self.x), normalize(p[_Y], self.y))
                             for p in active if _X in p and _Y in p and p.get(_TOOL, 0) == 0)
            scan = sec * 1000000 + usec
            return Frame(scan, len(active), contacts[0] if len(contacts) == 1 else None,
                         bool(active), bool(self.buttons) or len(contacts) != len(active),
                         self.slots, contacts, scan / 1000000)

    def read(self):
        if self.fd is None:
            raise OSError(errno.EBADF, "Touchpad closed")
        try:
            _check_session(self.seat, self.session)
            try:
                data = os.read(self.fd, 256 * _EVENT.size)
            except BlockingIOError:
                return []
            if not data or len(data) % _EVENT.size:
                raise OSError(errno.ENODEV, "Touchpad disconnected")
            return [frame for event in _EVENT.iter_unpack(data)
                    if (frame := self._feed(*event)) is not None]
        except OSError:
            self.close()
            raise
