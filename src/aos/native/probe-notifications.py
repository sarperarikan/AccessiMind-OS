"""RAM-only probe for the disposable native VM in smoke-disks.py."""
import os
from pathlib import Path
import subprocess as sp
import sys
import time

import pyatspi as at
from gi.repository import Gio, GLib

cmdline = Path('/proc/cmdline').read_text()
live = 'boot=live' in cmdline
if live:
    assert Path('/tmp/aos-disk-probe-once').is_dir()
else:
    assert 'aos.test=notifications' in cmdline and 'root=/dev/vda' in cmdline
assert 'WSL_DISTRO_NAME' not in os.environ and 'AM_READER_PULSE' not in os.environ
assert 'microsoft' not in os.uname().release.lower()
sys.path.insert(0, '/usr/lib/accessimind-desktop')
import flightmode

assert not flightmode._windows()
print('NATIVE', os.uname().release, flightmode.state())
# Only touch a simulated radio in the disk-test VM; never use host hardware.
assert Path('/sys/class/dmi/id/sys_vendor').read_text().strip() == 'QEMU'
if live:
    assert not list(Path('/sys/class/rfkill').glob('rfkill[0-9]*'))
    sp.run(['sudo', '-n', 'modprobe', 'mac80211_hwsim', 'radios=1'], check=True)
    time.sleep(2)
    assert flightmode.state() == 'off', flightmode._read()
    sp.run(['sudo', '-n', 'python3', '-B', '-c', """
import sys
sys.path.insert(0, '/usr/lib/accessimind-desktop')
import flightmode as radio
assert radio.toggle() == 'on'
assert radio.state() == 'on'
assert radio.toggle() == 'off'
assert radio.state() == 'off'
print('NATIVE_RFKILL_OK')
"""], check=True)
assert Gio.Settings.new('org.mate.Marco.global-keybindings')['run-command-4'] == 'disabled'
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
interface = 'org.freedesktop.Notifications'


def call(method, args=None):
    return bus.call_sync(interface, '/org/freedesktop/Notifications', interface, method,
                         args, None, Gio.DBusCallFlags.NONE, 4000, None).unpack()


def key(chord):
    sp.run(['xdotool', 'key', chord], check=True)
    time.sleep(1)
    print(chord, sp.run(['xdotool', 'getwindowfocus', 'getwindowname'],
                        capture_output=True, text=True).stdout.strip()[:64])


def find(label, role=None, focused=False):
    def match(node):
        return (label in (node.name or '') and (role is None or node.getRole() in (role if isinstance(role, tuple) else (role,)))
                and node.getState().contains(at.STATE_SHOWING)
                and (not focused or node.getState().contains(at.STATE_FOCUSED)))
    for _ in range(8):
        for app in at.Registry.getDesktop(0):
            if 'taskbar' in (app.name or '').lower() or 'mate-panel' in (app.name or '').lower():
                result = at.findDescendant(app, match)
                if result:
                    print('FOUND', label, result.getRoleName(), result.name[:85])
                    return result
        time.sleep(.3)
    for app in at.Registry.getDesktop(0):
        if 'taskbar' in (app.name or '').lower():
            for node in at.findAllDescendants(app, lambda n: n.getState().contains(at.STATE_SHOWING)):
                print(node.getRoleName(), (node.name or '')[:64])
    raise AssertionError(('Missing', label))


def send(summary):
    return call('Notify', GLib.Variant('(susssasa{sv}i)',
                ('Calendar', 0, '', summary, 'Test', [], {}, 0)))[0]


print('SERVICE', call('GetServerInformation'))
assert call('GetServerInformation')[0] == 'AccessiMind OS'
key('Super_L+t')
find('Görev çubuğu', focused=True)
key('Super_L+b')
find('Ses', focused=True)
key('Super_L+Escape')
key('Down')
find('', (at.ROLE_MENU, at.ROLE_MENU_ITEM))
key('Escape')
key('Escape')
send('Ankara')
key('Super_L+n')
find('Ankara')
find('Uçak modu')
key('Delete')
mode = find('Odak modu', at.ROLE_CHECK_BOX, True)
key('space')
assert mode.getState().contains(at.STATE_CHECKED)
key('Escape')
print('QUIET', send('Bursa'))
time.sleep(.6)
key('Super_L+n')
find('Bursa')
key('Escape')
print('NATIVE_NOTIFICATIONS_OK')
