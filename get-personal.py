"""AccessiMind OS 1.7.6 Notifications Personal preview. Python 3.9+, standard library only."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import urllib.request

BASE = "https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.6-notifications-preview/"
HASHES = {
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip": "b41390430541905fac4d88391672d986300fffb71ce4f93d01a8c1814ce06250",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.001": "627051803ac0cb57d027d9c12c56feb1a4b66fc7c659eab79932de7125b94a02",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.002": "0f8420a3b7316bf6bd8279e9b4eff908b65acfe8dcc6da7ccb03e0ba823db490",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.003": "d904493c636f22ab874070e976fddaa2ab8c66647bc9c06e4ad1209d3491c330",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.004": "776bfd8316e36f3e0c06d576600d2fddd56cc79b9a9abcd11883391fab16a323",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.005": "20b8dc56e9711111d380a98adda1e6158ddd7dbe2cb2d24ecda4c5b6b34faba2",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.006": "4ad3ca5e7b6df08d98b250126547ebee8ff6a0938ebd58cfa466506802612a55",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.007": "109ebd5b716afbb37185ee92c9cfd6ed3ea10a3a5a55470b57f2e0be2b8683b8",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.008": "92ec920da7a5ce74d3dfcfb0ee52e8482aa97ec233df39e78d6e969dbc196dfe",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.009": "6835b188de15fabe3c7f06ad068a4204830bfd58fbf82ae3cc235d4b62023112",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.010": "8a118476ac48d04b5d9939a6025803eced7bc12bce753db74e66203589e7cbc9",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Portable-x64.zip.011": "c517d3addeba8f249c0f87eb8f49e09c07d62ad1726fb9f9f13e9bc169ad0112",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-Setup-x64.exe": "fec020c760e708007a5a8ce86430ca217e3dbe9c0d2ccf2deeb9ded4698a8c24",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso": "ecda5ff77bb87a10c13579a832c4eb938693ea881f919af3e728b3b520dec311",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.001": "ad05a08316aa9a5017387280dcb52dea9d03f3a8c44e8800ea992135fc1ecf72",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.002": "33a9433ab5bd85b99d777b1da14b6922c7b6bb2e6f9a80242e4758d64aa29acb",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.003": "bcc516b0a2a3c121d3aafa109f4bad74fdc8ab4578cabffd0df73c5a5ed2a6b0",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.004": "fb4a48f458d490f274db783917c4edbf42b3fb504cef10a4b443abed6afb4517",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.005": "18eea861e7942f8735aa005b92912c0fca720980dbd4393f6324c13ce7dd1610",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.006": "2fc999400ba11c399955209899970c6f9ad27cadd19d31efab1c81558df3ca02",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.007": "68e59c3685e6753ac81033c14912f4bc794675133033552a6a2d0a9ea0704fef",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.008": "c6fe05156bc0a24a3d6cee5090ff9df6cbced5e0fb09f06f58f8764c5ae4996a",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.009": "7fa56443aad97de6722ce6ad3223e08f5269aa773bb986841318ac5c844751fe",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.010": "bc2ccc76d12a6eca87a724fe3a90f24c46749399355996d65634ac4f3c7d3dc3",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.011": "056b374b90ea80a8a5c2c4646bdbc130259cc0c1d9ca7fecb89b1e79ab1d84b5",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.012": "ceae1f5caa31463f34f54fb0320ebcf098d27a540e6726cac5c8d600b66ba10c",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.013": "03af3543034c866a8e12f355f82b1b778be56a8befe74d116a03b35bd6d67b2f",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Personal-amd64.iso.014": "52af8c02c63d6e1d7fb180ae901ebfd6507ae1999681c8606f8ec0db09df0bd8"
}


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as src:
        for block in iter(lambda:src.read(1024**2), b''):
            h.update(block)
    return h.hexdigest()


def ensure(path):
    if path.is_symlink() or not path.is_file() or digest(path) != HASHES[path.name]:
        raise ValueError(f"Check file / Dosyayı kontrol edin: {path}")


def fetch(name):
    path = Path(name)
    if not path.exists() and not path.is_symlink():
        print("Downloading / İndiriliyor", name, flush=True)
        with tempfile.TemporaryDirectory(dir=".") as folder:
            tmp = Path(folder) / name
            with urllib.request.urlopen(BASE + name,timeout=300) as src, tmp.open('xb') as out:
                shutil.copyfileobj(src,out,1024**2)
            ensure(tmp)
            if not path.exists() and not path.is_symlink():
                tmp.rename(path)
    ensure(path)
    return path


def assemble(name):
    path = Path(name)
    if not path.exists() and not path.is_symlink():
        parts = [fetch(n) for n in sorted(HASHES) if n.startswith(name+".")]
        if not parts:
            raise ValueError(name)
        print("Assembling / Birleştiriliyor", name, flush=True)
        with tempfile.TemporaryDirectory(dir=".") as folder:
            tmp = Path(folder) / name
            with tmp.open('xb') as out:
                for part in parts:
                    with part.open('rb') as src:
                        shutil.copyfileobj(src,out,1024**2)
            ensure(tmp)
            if not path.exists() and not path.is_symlink():
                tmp.rename(path)
    ensure(path)
    print("Verified / Doğrulandı", path.absolute())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", choices=["iso","windows"])
    target = parser.parse_args().target
    for name in HASHES:
        if name.endswith(".iso" if target=="iso" else ".zip"):
            assemble(name)
        if target=="windows" and name.endswith(".exe"):
            print("Verified / Doğrulandı",fetch(name).absolute())
