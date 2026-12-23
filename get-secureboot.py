"""AccessiMind OS Secure Boot preview. Run with Python 3.9+ in a writable folder."""
import hashlib
from pathlib import Path
import shutil
import sys
import urllib.request

BASE = "https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.4-secureboot-preview.2/"
ISO = "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso"
HASHES = {
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso": "1bce82bbf6867f80ae8fed20607f306155aaffac9361732942c43f401aaf5035",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.001": "d4890834af89d728e0337dab73ef6fa6ca49dbae2eff8622d1bb489d8ff54235",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.002": "3d935ffc27d8d22ba8889c31ee2f83a58cfc98777c605046e6fad46777a07411",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.003": "4c2d3f6860bfc3e9d4e9ba8e68b2b99db4545a157ce737849b2a707b42a1e8cc",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.004": "950f1d9bfa053020a0f84ea173a04b7aacdb86edd359228932d2ccb1fb84672e",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.005": "ddfb9e59e18cafbec4551533c6949a820ceae4e54a2ad1efebf282160db3417e",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.006": "f961d0b69b4e65ca68f2c7b108f446ca7cacb7421bec29cfda1cf3460b1c9330",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.007": "f23c431a7c96af91304280095e96d1e30ffe7ffb6debe9dba6b72851d128e611",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.008": "29f42dcb59fe0610f47cbd98cf6fb6832b9975a07f50af4a8cdab0d682eca8bc",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.009": "2ffc27aba5b90aa5687065b5c5bafa4128a6c90c14825c3728ba636b174626f3",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.010": "87263c724b535251d57eaab37be80ecadc24ab3368033b0072ba37e9c4e9f3aa",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.011": "b65b3bcb2c54a9e8f9153fecb97cd3d5ddd227865951c66546ce9f02b00449c8",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.012": "4ac427eb30f6db726a38d979c9ee2c6d059b60180ccec064113189ac65938545",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.013": "7d7baa31379d80741aa1d260ca587434c69ce06ea5fd0829379721d8374603ff",
    "AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso.014": "93b1877c6a1e839c38a941304a9779c1ab8e5461d48b584b7575ebaad10cfb38"
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(name):
    path = Path(name)
    if not path.exists():
        tmp = Path(name + ".partial")
        with urllib.request.urlopen(BASE + name, timeout=120) as src, tmp.open("xb") as out:
            shutil.copyfileobj(src, out, 1024 * 1024)
        if digest(tmp) != HASHES[name]:
            raise ValueError(str(tmp))
        tmp.rename(path)
    elif digest(path) != HASHES[name]:
        raise ValueError(name)
    return path


def main():
    out = Path(ISO)
    if out.exists():
        if digest(out) != HASHES[ISO]:
            raise ValueError(ISO)
        return
    pieces = sorted(k for k in HASHES if k.startswith(ISO + "."))
    for i, name in enumerate(pieces, 1):
        print(f"{i}/{len(pieces)}  {name}", flush=True)
        fetch(name)
    tmp = Path(ISO + ".assembling")
    with tmp.open("xb") as target:
        for name in pieces:
            with open(name, "rb") as source:
                shutil.copyfileobj(source, target, 1024 * 1024)
    if digest(tmp) != HASHES[ISO]:
        raise ValueError(str(tmp))
    tmp.rename(out)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as e:
        sys.exit(f"Stopped / İşlem durdu. Check the file or connection / Dosyayı veya bağlantıyı kontrol edin. {e}")
    print("SHA-256 OK / Doğrulandı", ISO)
