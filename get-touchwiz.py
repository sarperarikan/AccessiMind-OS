"""AccessiMind OS 1.7.4 TouchWiz preview. Python 3.9+, standard library only."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import urllib.request

BASE = "https://github.com/sarperarikan/AccessiMind-OS/releases/download/v1.7.4-touchwiz-preview/"
HASHES = {
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso": "4c510a4f69a9e786f2a1db574f2827b69325108c14195bc5fe42fbb866649f8d",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.001": "f336b8a38dbf4d1a2dfdd7117d625d22f24a4cb3684131cf2aaf975db8223bda",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.002": "b63cbc7ce0639aaf470ecaaa1365163a5b7088ba3495289f842c80c295ad28ae",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.003": "37a81874425f698f7b0bbac34d537a3d268d3223a9778783f3cb314e79e62196",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.004": "33034d202b3fe3ef3de78873dbf17c0e57e722edcc79af337076704b2188af0c",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.005": "04f4b846109cfec86ecbc914ee3c6aa401fde65443cec0195d596875d1c2ff77",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.006": "53a7433ac9f206073df5ae36a52a5eadfc9ef8ceb0ab84f0a226f3b7cc14df0f",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.007": "2382f03cc7ac6baeda3b8ca3637ef966849b2e91741f552d961df38026911e77",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.008": "67994bbb17e78a07ee46f7c2890bee54634ec9c25918e1f39ed53ffce03f8164",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.009": "6889e6df7c634607f80f00c188ddc74b28dd568765621bde142021f17504c036",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.010": "3206d8d33f64abe2fc6d700b2058190e10f52a118f93f19a28bb8b5abfd8ef70",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.011": "31b6c3dbdf521c11d91da821161923bef0227ba25ea156631cc31f6b3a3d1ca7",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.012": "5283a277a6af8055a0903bd3895da4201a41a1bb1b5c7b0a4f00896f0fad2eb4",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.013": "48034d3417898019dc43587b099abfef70bcbe33ba9d05d5cdb1c3d2ae8decd6",
    "AccessiMind-OS-1.7.4-TouchWiz-Guide-amd64.iso.014": "94c95544e0201ffabcd47f64762fc9790529e9cdfc03a8f52689459c735c7553",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip": "a5c73d756d88f53912183550431fd2f87282e09bf930a090956280e7b82878b7",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.001": "675e951d3a4da98f9772c9218f662bde0fc57abc1f7c179ca7228a19e80ba67c",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.002": "ea89b5f23bc005cd6f0fa2a17caa3eeb0cfbcd96e8b823d9b8a1117ccac0f211",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.003": "1a70f6050d0527d20c9782086d52b2835769ba13997f59a3354352dff0cd0d7b",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.004": "81efa36543e1fbb4851cf850492a1fa7d3274dbe1a4a41a334bbb1c6eea1ac2e",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.005": "907f4f2b5dc3370cbccacb7f9f5000c553c89c17940b73df67138188ed719d12",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.006": "3ce9bfa225c0b3df6121f423a80d76e6623e7a26fe4b7f4d5216d88a38cb49ed",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.007": "1fef3568d0e91d98afba0ac45609a3481dc52233c44dac52a7f93f05d7bf6e6e",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.008": "725ade10753b4d71eed190bb7e48f2779432f3c987ab285f923fb233a9353a51",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.009": "d39b360679dae370b9ab2d559bee438f7261d885c17930e623a6f1ae05fe6c65",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.010": "3b05171d86a070352e7bf9e0f9d1241c1cfe5ea80f4adc35a39eb57faf4e9fd3",
    "AccessiMind-OS-1.7.4-TouchWiz-Portable-x64.zip.011": "a28173fd5317ae5a34ae24d9720cf3a697d632622cf9f07615992b5983540fd9",
    "AccessiMind-OS-1.7.4-TouchWiz-Setup-x64.exe": "47148ff9cdc6ee8912a4f0b3949b5f28d275313a70ac99c3338acaa0898d1df8"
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
    if not path.exists():
        print("Downloading / İndiriliyor", name, flush=True)
        with tempfile.TemporaryDirectory(dir=".") as folder:
            tmp = Path(folder) / name
            with urllib.request.urlopen(BASE + name,timeout=180) as src, tmp.open('xb') as out:
                shutil.copyfileobj(src,out,1024**2)
            ensure(tmp)
            if not path.exists():
                tmp.rename(path)
    ensure(path)
    return path


def assemble(name):
    path = Path(name)
    if not path.exists():
        parts = [fetch(n) for n in sorted(HASHES) if n.startswith(name+".")]
        if not parts:
            raise ValueError(name)
        with tempfile.TemporaryDirectory(dir=".") as folder:
            tmp = Path(folder) / name
            with tmp.open('xb') as out:
                for part in parts:
                    with part.open('rb') as src:
                        shutil.copyfileobj(src,out,1024**2)
            ensure(tmp)
            if not path.exists():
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
