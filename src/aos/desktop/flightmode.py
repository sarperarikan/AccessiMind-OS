"""Airplane mode for the local desktop and the Windows settings bridge."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import threading

RADIOS = Path('/sys/class/rfkill')
SAVED = Path.home() / '.local/state/accessimind-os/flightmode.json'
BRIDGE = Path.home() / '.cache/accessimind-os/hardware.sock'
LOCK = threading.Lock()


def _windows():
    # A migrated home may contain an old socket. Only the panel's WSL
    # desktop explicitly supplies AM_READER_PULSE to its session.
    return bool(os.environ.get('AM_READER_PULSE') and BRIDGE.is_socket())


def _read():
    radios = {}
    for folder in sorted(RADIOS.glob('rfkill[0-9]*')):
        index = folder.name[6:]
        if not index.isdecimal():
            continue
        def read(key):
            return (folder / key).read_text().strip()
        hard, soft = read('hard'), read('soft')
        if hard not in ('0', '1') or soft not in ('0', '1'):
            raise ValueError('Invalid rfkill status')
        if hard == '0':
            # Kernel indexes can change after a reboot. Restore only matching radios.
            identity = read('type') + ':' + read('name') + ':' + str(folder.resolve().parent)
            radios[index] = (identity, soft == '1')
    return radios


def _status(radios):
    if not radios:
        return 'unavailable'
    return 'on' if all(blocked for _, blocked in radios.values()) else 'off'


def state():
    if _windows():
        return 'windows'
    try:
        return _status(_read())
    except (OSError, ValueError):
        return 'unavailable'


def _save(identities):
    SAVED.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    output = tempfile.NamedTemporaryFile('w', dir=SAVED.parent, delete=False)
    try:
        with output:
            json.dump(identities, output)
        os.replace(output.name, SAVED)
    finally:
        Path(output.name).unlink(missing_ok=True)


def _set(index, blocked):
    tool = '/usr/sbin/rfkill' if Path('/usr/sbin/rfkill').exists() else '/usr/bin/rfkill'
    command = [tool, 'block' if blocked else 'unblock', index]
    if not os.access('/dev/rfkill', os.W_OK):
        command.insert(0, '/usr/bin/pkexec')
    subprocess.run(command, check=True, timeout=60, stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _local():
    radios = _read()
    if not radios:
        return 'unavailable'
    enable = _status(radios) == 'off'
    if enable:
        targets = [key for key, blocked in radios.values() if not blocked]
    elif SAVED.exists():
        targets = json.loads(SAVED.read_text())
        if not isinstance(targets, list) or not all(isinstance(key, str) for key in targets):
            raise ValueError('Invalid radio history')
    else:
        # Already blocked outside this desktop. Only a deliberate off request gets here.
        targets = [key for key, _ in radios.values()]

    changed = []
    try:
        for index, (key, blocked) in radios.items():
            if key in targets and blocked != enable:
                if _read().get(index) != (key, blocked):
                    raise RuntimeError('Radio changed during request')
                _set(index, enable)
                changed.append(index)
        current = _read()
        if (_status(current) != ('on' if enable else 'off') or not changed
                or any(current.get(i) != (radios[i][0], enable) for i in changed)):
            raise RuntimeError('Radio state not confirmed')
        if enable:
            _save(targets)
        else:
            SAVED.unlink(missing_ok=True)
        return _status(current)
    except (OSError, subprocess.SubprocessError, RuntimeError, ValueError):
        for index in reversed(changed):
            try:
                if _read().get(index) == (radios[index][0], enable):
                    _set(index, not enable)
            except (OSError, subprocess.SubprocessError, ValueError):
                pass
        raise


def toggle():
    """Return the verified radio state or open Windows settings without claiming a change."""
    with LOCK:
        try:
            if _windows():
                from shelltray import request
                request(BRIDGE, 'airplane')
                return 'windows'
            return _local()
        except (OSError, subprocess.SubprocessError, ValueError) as error:
            raise RuntimeError('Airplane mode unavailable') from error
