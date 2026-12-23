#!/usr/bin/env python3
"""Per-user menu integration. The portable directory remains in place."""
import os
import sys
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parent
home = Path.home()
binary = home/".local/bin/accessimind-reader-preview"
entry = Path(os.environ.get("XDG_DATA_HOME") or home/".local/share")/"applications/accessimind-reader-preview.desktop"
app = root/"start"
tr = (os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG","")).startswith("tr")
def msg(en, turkish):
    return turkish if tr else en

if os.geteuid()==0:
    sys.exit(msg("Run without sudo.", "Sudo kullanmadan çalıştırın."))
if sys.argv[1:] not in ([], ["--remove"]):
    sys.exit("install.py [--remove]")
if any(c in str(root) for c in "\r\n"):
    sys.exit("Invalid path")
marker = "X-AccessiMind-Portable=true"
if os.path.lexists(binary) and (not binary.is_symlink() or Path(os.readlink(binary)) != app):
    sys.exit(msg("Existing launcher preserved", "Önceki başlatıcı korundu")+" "+str(binary))
if entry.is_symlink() or (entry.exists() and marker not in entry.read_text().splitlines()):
    sys.exit(msg("Existing menu entry preserved", "Önceki menü girdisi korundu")+" "+str(entry))
if sys.argv[1:]:
    if binary.is_symlink():
        subprocess.run([str(app),"--autostart-off"],check=True)
        binary.unlink()
        entry.unlink(missing_ok=True)
    print(msg("Integration removed. Settings retained.", "Menü bağlantıları kaldırıldı. Ayarlar korundu."))
else:
    subprocess.run([str(app),"--doctor"],check=True)
    binary.parent.mkdir(parents=True,exist_ok=True)
    entry.parent.mkdir(parents=True,exist_ok=True)
    if not binary.is_symlink():
        binary.symlink_to(app)
    escaped = ''.join('\\'+c if c in '"$'+chr(96)+'\\' else c for c in str(app))
    escaped = escaped.replace('\\','\\\\').replace('%','%%')
    data=(root/"accessimind-reader-preview.desktop").read_text().replace('Exec=accessimind-reader-preview', 'Exec="'+escaped+'"')
    entry.write_text(data+marker+"\n")
    print(msg("Open AccessiMind Reader Preview from Applications.", "Uygulamalar menüsünden AccessiMind Reader Preview'ı açın."))
