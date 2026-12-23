import os
from pathlib import Path
import sys

mode, launcher = sys.argv[1:]
target = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home()/".config")/"autostart/accessimind-reader-preview.desktop"
marker = "X-AccessiMind-Reader-Managed=true"
if target.is_symlink() or (target.exists() and marker not in target.read_text().splitlines()):
    sys.exit("Existing custom desktop entry / Özel başlangıç girdisi korunuyor")
if mode == "--autostart-off":
    target.unlink(missing_ok=True)
else:
    target.parent.mkdir(parents=True, exist_ok=True)
    if any(c in launcher for c in '\r\n'):
        raise ValueError("Invalid path")
    cmd = ''.join('\\'+c if c in '"$' + chr(96) + '\\' else c for c in launcher)
    cmd = cmd.replace('\\','\\\\').replace('%','%%')
    with target.with_suffix(".tmp").open("x") as out:
        out.write(f'[Desktop Entry]\nType=Application\nName=AccessiMind Reader Preview\nExec="{cmd}"\n{marker}\n')
    target.with_suffix(".tmp").replace(target)
print(target)
