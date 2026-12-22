"""AccessiMind OS preview download helper. Python 3.9+, standard library."""
import argparse
import hashlib
from pathlib import Path
import shutil
import sys
import urllib.request

BASE = "https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.5/"
FILES = {
    "AccessiMind-Additional-Debian-Sources.tar": {
        "sha256": "014ca2e8c7fc6dd1625425b308cdb30dfc1e9718d8288b6d22e9490364f02a0c",
        "size": 478668800,
        "parts": [
            "AccessiMind-Additional-Debian-Sources.tar"
        ],
        "editions": [
            "sources"
        ]
    },
    "AccessiMind-OS-1.4-TTS-amd64.iso": {
        "sha256": "5d9af2a3a079d7b1a428323389e4533a114d754bafc2acc9844009ca294aa070",
        "size": 3243282432,
        "parts": [
            "AccessiMind-OS-1.4-TTS-amd64.iso.001",
            "AccessiMind-OS-1.4-TTS-amd64.iso.002",
            "AccessiMind-OS-1.4-TTS-amd64.iso.003",
            "AccessiMind-OS-1.4-TTS-amd64.iso.004"
        ],
        "editions": [
            "iso"
        ]
    },
    "AccessiMind-OS-1.5-Portable-x64.zip": {
        "sha256": "96edd5e55f645922ddcbc7615237e283fe403d2db8d9b5caf0c97eafd89b89fa",
        "size": 2623728361,
        "parts": [
            "AccessiMind-OS-1.5-Portable-x64.zip.001",
            "AccessiMind-OS-1.5-Portable-x64.zip.002",
            "AccessiMind-OS-1.5-Portable-x64.zip.003"
        ],
        "editions": [
            "windows",
            "portable"
        ]
    },
    "AccessiMind-OS-1.5-Setup-x64.exe": {
        "sha256": "0079640262ed44f9cc87f5c90652c3a9b3e016dcc5c56c0f36624fc1e57d5b87",
        "size": 168440,
        "parts": [
            "AccessiMind-OS-1.5-Setup-x64.exe"
        ],
        "editions": [
            "windows"
        ]
    },
    "AccessiMind-OS-Debian-Sources.tar": {
        "sha256": "9f95730a4662ebed8b4cc632c15f807a4db484e22c7f94e314b2385d92be1dc8",
        "size": 4501258240,
        "parts": [
            "AccessiMind-OS-Debian-Sources.tar.001",
            "AccessiMind-OS-Debian-Sources.tar.002",
            "AccessiMind-OS-Debian-Sources.tar.003",
            "AccessiMind-OS-Debian-Sources.tar.004",
            "AccessiMind-OS-Debian-Sources.tar.005"
        ],
        "editions": [
            "sources"
        ]
    },
    "AccessiMind-Reader-Source.tar.gz": {
        "sha256": "8009b243c85a1a749c43ebde949197a0faae4858d6ebe72edaa09535a1a4155a",
        "size": 56630708,
        "parts": [
            "AccessiMind-Reader-Source.tar.gz"
        ],
        "editions": [
            "sources"
        ]
    },
    "Office-Debian-Sources.tar": {
        "sha256": "4f42cdedbe89b4f1ff0385e6aaac6ba02ef6e103eb4fd69dbf75492a64fcbefc",
        "size": 941260800,
        "parts": [
            "Office-Debian-Sources.tar"
        ],
        "editions": [
            "sources"
        ]
    }
}

def get(name, local, tr):
    item = FILES[name]
    output = Path(name)
    if output.exists():
        if digest(output) == item["sha256"]:
            print(("Doğrulandı " if tr else "Verified ") + name)
            return
        raise FileExistsError(name)
    tmp = Path(name + ".partial")
    if tmp.exists():
        raise FileExistsError(str(tmp))
    with tmp.open("xb") as dest:
        try:
            for part in item["parts"]:
                print(("İşleniyor " if tr else "Reading ") + part, flush=True)
                source = Path(part)
                if source.is_file() or local:
                    stream = source.open("rb")
                else:
                    stream = urllib.request.urlopen(BASE + part, timeout=120)
                with stream:
                    shutil.copyfileobj(stream, dest, 1024 * 1024)
            dest.close()
            if tmp.stat().st_size != item["size"] or digest(tmp) != item["sha256"]:
                raise ValueError(("SHA-256 doğrulanamadı " if tr else "SHA-256 mismatch ") + name)
            if output.exists():
                raise FileExistsError(name)
            tmp.rename(output)
        except BaseException:
            dest.close()
            tmp.unlink(missing_ok=True)
            raise
    print(("Doğrulandı " if tr else "Verified ") + name, flush=True)

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as src:
        for chunk in iter(lambda: src.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("edition", choices=["windows", "portable", "iso", "sources"])
    cli.add_argument("--local", action="store_true", help="Use downloaded parts only")
    cli.add_argument("--tr", action="store_true", help="Türkçe durum iletileri")
    options = cli.parse_args()
    for name, item in FILES.items():
        if options.edition in item["editions"]:
            get(name, options.local, options.tr)

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as err:
        sys.exit(str(err))
