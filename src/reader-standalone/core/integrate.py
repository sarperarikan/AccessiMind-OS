# SPDX-License-Identifier: GPL-2.0-or-later
"""Install the built-in TouchWiz service into the matching Linda tree."""
import hashlib
import os
from pathlib import Path
import stat
import sys
import tempfile

base = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve(strict=True)
check = sys.argv[2:] == ["--check"]
if root.name != "linda" or root.parent.name != "share":
    raise ValueError(root)

def safe(path):
    if path.resolve() != path:
        raise ValueError(path)
    return path

legacy = safe(root / "globalPlugins/touchwizAccess")
expected = dict(line.split()[::-1] for line in (base / "legacy.sha256").read_text().splitlines())
if legacy.exists():
    for file in legacy.iterdir():
        safe(file)
        if file.name == "__pycache__" and file.is_dir():
            for cache in file.iterdir():
                if not safe(cache).is_file() or cache.suffix != ".pyc":
                    raise ValueError(cache)
        elif file.name not in expected or hashlib.sha256(file.read_bytes()).hexdigest() != expected[file.name]:
            raise ValueError(f"Locally modified TouchWiz file: {file}")

changes = {}
def insert(name, marker, lines):
    path = safe(root / name)
    data = changes.get(path, path.read_text())
    if data.count(marker) != 1:
        raise ValueError(f"Unsupported reader: {name} {marker}")
    if lines + marker not in data:
        data = data.replace(marker, lines + marker)
    changes[path] = data

insert("core.py", "\tglobalPluginHandler.initialize()", "\timport touchwiz\n\ttouchwiz.initialize()\n")
insert("core.py", "\t_terminate(globalPluginHandler)", "\timport touchwiz\n\t_terminate(touchwiz)\n")
insert("scriptHandler.py", "\tyield from ((p, None) for p in globalPluginHandler.runningPlugins)",
       "\timport touchwiz\n\tyield from ((controller, None) for controller in touchwiz.active())\n")
insert("inputCore.py", "\t\tfor plugin in globalPluginHandler.runningPlugins:",
       "\t\timport touchwiz\n\t\tfor controller in touchwiz.active():\n\t\t\tself.addObj(controller)\n")
insert("linuxPlatform/inputHook.py", "\tplugins = list(globalPluginHandler.runningPlugins)",
       "\timport touchwiz\n")
hook = root / "linuxPlatform/inputHook.py"
changes[hook] = changes[hook].replace("plugins = list(globalPluginHandler.runningPlugins)\n\tsignature", "plugins = list(globalPluginHandler.runningPlugins)\n\tplugins.extend(touchwiz.active())\n\tsignature")
insert("config/configSpec.py", "\tenableMouseTracking = boolean(default=True)", "\ttouchWizEnabled = boolean(default=True)\n")

package = safe(root / "touchwiz")
for source in (base / "touchwiz").glob("*.py"):
    dest = safe(package / source.name)
    changes[dest] = source.read_text()
    compile(changes[dest], str(dest), "exec")

def writable(directory, action):
    mode = stat.S_IMODE(directory.stat().st_mode)
    try:
        directory.chmod(mode | stat.S_IWUSR)
        action()
    finally:
        directory.chmod(mode)

def write(path, data):
    mode = stat.S_IMODE(path.stat().st_mode) if path.exists() else 0o644
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(data.encode())
    os.chmod(tmp.name, mode)
    os.replace(tmp.name, path)

if not check:
    if not package.exists():
        writable(root, lambda: package.mkdir(mode=0o755))
    for path, data in reversed(list(changes.items())):
        if not path.exists() or path.read_text() != data:
            writable(path.parent, lambda: write(path, data))
    if legacy.exists():
        def remove_old():
            for file in legacy.iterdir():
                if file.name == "__pycache__":
                    writable(file, lambda: [cache.unlink() for cache in file.iterdir()])
                    file.rmdir()
                else:
                    file.unlink()
        writable(legacy, remove_old)
        writable(legacy.parent, legacy.rmdir)
