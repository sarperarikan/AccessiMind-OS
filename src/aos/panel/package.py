"""Include only installation files. Never include a registered disk or user data."""
from pathlib import Path
import zipfile
import hashlib
root = Path(__file__).resolve().parents[2]
import argparse
import re
cli = argparse.ArgumentParser()
cli.add_argument('--personal', action='store_true')
cli.add_argument('--release11', action='store_true')
cli.add_argument('--release12', action='store_true')
cli.add_argument('--release13', action='store_true')
args = cli.parse_args()
if sum((args.release11,args.release12,args.release13))>1:
    cli.error("Choose one release")
release=next((v for v in ('1.3','1.2','1.1') if getattr(args,'release'+v.replace('.',''))),None)
personal = args.personal
base = root / ('Release-'+release) if release else (root.parent if root.name=='Kaynaklar' else root)
folder = base / 'AccessiMind OS'
if release:
    image = folder/'System.tar.gz'
    with image.open("rb") as stream:
        actual = hashlib.file_digest(stream, 'sha256').hexdigest()
    if actual != (folder/'System.tar.gz.sha256').read_text().strip():
        raise ValueError('System.tar.gz verification failed')
target = root / ('AccessiMind-OS-1-Personal-Windows-x64.zip' if personal else 'AccessiMind-OS-1-Windows-x64.zip')
if release:
    target = base / target.name.replace('OS-1-', 'OS-1.1-').replace('Personal-', 'Personal-Office-')
if args.release12 or args.release13:
    target = base / target.name.replace('OS-1.1-', 'OS-'+release+'-').replace('Personal-Office-', 'Personal-Store-')
if personal:
    src = Path(__file__).with_name('Personal.cs').read_text(encoding='utf-8-sig')
    pin = re.search(r'Digest = "([a-fA-F0-9]{64})"', src)
    data = folder / 'Personal.tar'
    if not pin or data.is_symlink() or data.stat().st_size > 67108864 or hashlib.sha256(data.read_bytes()).hexdigest() != pin[1].lower():
        raise ValueError("Personal.tar verification failed")
licenses = folder / "Legal"
notices = sorted(p for p in licenses.rglob("*") if p.is_file())
if not notices:
    raise ValueError("Missing Legal/ notices")
with zipfile.ZipFile(target, "x", allowZip64=True) as out:
    for name in ("AccessiMindOS.exe", "Probe.ps1", "Start.ps1", "Kullanim.txt",
                 "System.tar.gz", "System.tar.gz.sha256"):
        out.write(folder / name, f"{folder.name}/{name}")
    for name in ("Chrome.ps1", "install.sh", "README.md"):
        out.write(root / "aos" / "chrome" / name, f"{folder.name}/Chrome/{name}")
    out.write(folder/"OllamaBridge.exe", f"{folder.name}/OllamaBridge.exe")
    if personal:
        out.write(data, f"{folder.name}/Personal.tar")
        out.write(folder/"IbmHost.exe", f"{folder.name}/IbmHost.exe")
    for path in notices:
        if not path.resolve().is_relative_to(licenses.resolve()) or path.is_symlink():
            raise ValueError(path)
        out.write(path, path.relative_to(base).as_posix())
with zipfile.ZipFile(target) as archive:
    bad = archive.testzip()
    if bad:
        raise ValueError(bad)
digest = hashlib.sha256()
with target.open("rb") as f:
    for part in iter(lambda: f.read(1024*1024), b""):
        digest.update(part)
target.with_suffix(".zip.sha256").write_text(f"{digest.hexdigest()}  {target.name}\n")
print(target, target.stat().st_size)