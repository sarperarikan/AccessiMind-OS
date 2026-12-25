"""AccessiMind OS 1.7.6 Notifications preview. Python 3.9+, standard library only."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import urllib.request

BASE = "https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.6-notifications-preview/"
HASHES = {
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip": "ab0e76135cb3b9e8c905fb949c32b6695205ecb0302ca00ce60f8a2c42a0e1ae",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.001": "74827ba0777c13fd598b0b12b6402ccf4eae570d9f3b3e7aeebd6f771da101c8",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.002": "dd804bf110c793af4a1033cdc2f0f2314dac0cf9bd8197ed3c539a9273b0f7b1",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.003": "bad9de00d389a6789e36bdb160419ca0840476b31cba0fe3eb6262a439fc574b",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.004": "fe5592fac7b92b12452b40d0fb89a146c95365b2272e7f3f6cecd27dce12610c",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.005": "6ba97c1f17bcbb69c6f0ce6fbe2b66a9987c32b671071702b9f1aa4ab82a55e9",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.006": "fcee5bb6be3281fee2fed9facc1b2f43659eb90b8100e1594ec589ea76615bca",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.007": "627a720ca61bf96fc330a61bb46118de74730e490272ac04f02102674f2a8f7b",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.008": "1f0f0bfb536ae6db50aafaabcfbd328c1617f5b3b46e1412b8edc40e5b1ce98d",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.009": "bbbe86b5d80b3ee7d65be0ce88dbdbf796ce471780dba30bb7a008076bd1532f",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.010": "16f7a7a31406f4b09b3908eb898a7d9f5a1d8f5988c947204635b593150edc61",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Portable-x64.zip.011": "21cda2b20d87fcac3aee8a1bfe47f625581c97bf0907ceb7768ad5c092c544af",
    "AccessiMind-OS-1.7.6-Notifications-Preview-Setup-x64.exe": "f96d5b108e0988c4d7bb7517fa4b764e683630c0ad626684bbf0c3b50316dcb4",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso": "a232e84a60e1a7701ffb251b6d6a8259e4c834603feb96279d1f9322b9978356",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.001": "8e6bf37c1a579c56e72bc7deb63cc055ed1a057520799484b8a2593801f12f8b",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.002": "869d7e3881c97f87f04413c8e31c6431f5021d2143d4bd9809431257c262b562",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.003": "3e167cce5f4da22f09b48bb253121bfefcdd959e2475486a46c0774ec715fe74",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.004": "f7faf734738007da270c77b57c1a141f34327d52e7ee5b8be9c295e9c0d9b206",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.005": "3e8cd5f06ab280bd86abc8a6a6e9159c5f958050d00d248a7299b13d339934c7",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.006": "0b42216e8a0f059877e2f8a906b36af01029b5037b4b941cdeb05fdae4a68958",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.007": "cda78548a899cce1659a63390da697ad2a79c5f64b73e2650230a0cbe1bb3c4c",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.008": "3709a85cdf68a1bb11e45ff19c126735e8b4725b920e98f9faeaff7810ce5884",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.009": "196789768f574f6c37b0a7745ed29634c8eedfb1bb2854907bde2309c1a16ef8",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.010": "b809c2a3b49d6e72aa17d31c4b21d33d564d923c4ee291cf9b2346b15189be86",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.011": "3e6789bc92f60880a38a4878409dd62a1a0db66a48fcd62862802f61f067e1e7",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.012": "7f36d7edfa191ee62caa051265d56d9d88053b82392720e70d54d141fcefc8cd",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.013": "efc711671f531094b62ad3f9e0c356a25be4b6e59175ff0a6fd14392f120a15e",
    "AccessiMind-OS-1.7.6-Notifications-Preview-amd64.iso.014": "72d7bed460ea97056b5564acf7efb782b01cd0dae86e0e0f44612e31db7dbe80"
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
