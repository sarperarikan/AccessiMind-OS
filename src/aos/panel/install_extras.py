"""Install bundled Reader extensions once for the current Linux desktop user."""
import os
import pwd
from pathlib import Path
import tempfile
import base64

FILES = {}  # populated at packaging time

def install(home, files):
    uid = os.getuid()
    if uid < 1000:
        raise PermissionError('Use a normal desktop account')
    os.umask(0o077)
    dest = home
    for part in ('.config', 'linda', 'addons'):
        dest = dest / part
        dest.mkdir(exist_ok=True)
        if dest.is_symlink() or dest.stat().st_uid != uid:
            raise PermissionError(part)
    for name, entries in files.items():
        marker = dest / ('.aos-' + name + '-1')
        if os.path.lexists(marker) or os.path.lexists(dest/name):
            continue
        if name == 'accessimind_ibm' and (dest/'accessimind_reader/synthDrivers/amIbm.py').exists():
            continue
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            folder = Path(tmp)/name
            for rel, data in entries.items():
                target = folder/rel
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(base64.b64decode(data, validate=True))
            folder.rename(dest/name)
            marker.touch(exist_ok=False)

if __name__ == '__main__':
    install(Path(pwd.getpwuid(os.getuid()).pw_dir), FILES)
