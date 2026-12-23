# SPDX-License-Identifier: GPL-2.0-or-later
"""Receive Precision Touchpad reports in the private AccessiMind desktop."""
import json
import os
from pathlib import Path
import socket
from .device import Contact, Frame


def private_session():
    return (os.environ.get("DISPLAY") == ":75" and
            os.environ.get("XDG_RUNTIME_DIR") == str(Path.home() / ".cache/accessimind-os"))


class Bridge:
    aspect = 1.
    seq = stamp = None
    discard = False

    def __init__(self, path=None):
        self.path = path or Path.home() / ".cache/accessimind-os/touchwiz.sock"
        folder = self.path.parent.stat()
        if folder.st_uid != os.getuid() or folder.st_mode & 0o077 or self.path.is_symlink():
            raise PermissionError("Private user directory required")
        self.conn = socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM)
        try:
            self.conn.setblocking(False)
            if self.path.is_socket():
                with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as probe:
                    try:
                        probe.connect(str(self.path))
                    except ConnectionRefusedError:
                        self.path.unlink()
            self.conn.bind(str(self.path))
            self.inode = self.path.stat().st_ino
            self.path.chmod(0o600)
        except Exception:
            self.conn.close()
            raise

    def close(self):
        self.conn.close()
        if self.path.is_socket() and self.path.lstat().st_ino == self.inode:
            self.path.unlink()

    def decode(self, data):
        packet = json.loads(data)
        if not isinstance(packet, dict) or len(data) > 1024:
            raise ValueError
        if packet.get("cancel"):
            self.seq = self.stamp = None
            self.discard = False
            return None
        seq, stamp, points = packet.get("seq"), packet["time"], packet["contacts"]
        aspect = packet.get("aspect", 1.)
        if (type(stamp) is not int or not 0 <= stamp < 2**63 or
                (seq is not None and type(seq) is not int) or
                type(aspect) not in (float,int) or not .1 <= aspect <= 10 or
                not isinstance(points,list) or len(points)>5):
            raise ValueError
        contacts = []
        ids = set()
        for ident,x,y in points:
            if (type(ident) is not int or ident in ids or not 0 <= ident <= 65535 or
                    not all(type(v) in (int,float) and 0 <= v <= 1 for v in (x,y))):
                raise ValueError
            ids.add(ident)
            contacts.append(Contact(ident,x,y))
        if ((self.seq is not None and seq != self.seq+1) or
                (self.stamp is not None and stamp < self.stamp)):
            self.discard = True
        self.seq, self.stamp, self.aspect = seq, stamp, aspect
        if self.discard:
            self.discard = bool(contacts)
            return None
        n = len(contacts)
        return Frame(stamp,n,contacts[0] if n==1 else None,bool(n),False,5,tuple(contacts),stamp/1000)

    def read(self):
        result = []
        for _ in range(64):
            try:
                data = self.conn.recv(1025)
            except BlockingIOError:
                break
            try:
                result.append(self.decode(data))
            except (ValueError, KeyError, TypeError, RecursionError):
                self.discard = True
                self.seq = self.stamp = None
                result.append(None)
        return result
