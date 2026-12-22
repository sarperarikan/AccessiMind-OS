"""Capture a diskless, offline ISO session through .deb picker cancellation and repository search mode for visual review."""
from pathlib import Path
import json
import subprocess
import tempfile
import time
import sys


if __name__ == "__main__":
    iso = Path(sys.argv[1]).resolve(strict=True)
    if not iso.is_file() or iso.suffix.lower() != ".iso" or "," in str(iso):
        raise SystemExit("Expected a regular ISO file")
    evidence = Path(tempfile.mkdtemp(prefix="aos-deb-", dir="/var/tmp"))
    print("Screenshots", evidence, flush=True)
    with tempfile.TemporaryDirectory() as folder:
        firmware = ["-machine","q35","-bios",str(Path(sys.argv[2]).resolve(strict=True))] if len(sys.argv)>2 else []
        guest = subprocess.Popen([
            "qemu-system-x86_64", "-name", "AccessiMind OS store test", "-accel", "kvm",
            "-cpu", "host", "-m", "2944", "-smp", "2", "-display", "none", "-vga", "std",
            "-nic", "none", "-monitor","none", "-device", "intel-hda",
            "-audiodev", "none,id=test", "-device", "hda-output,audiodev=test",
            "-drive", f"file={iso},format=raw,media=cdrom,readonly=on", "-boot", "d",
            *firmware, "-serial", f"file:{folder}/boot.log", "-qmp", "stdio",
        ], stdout=subprocess.PIPE, stdin=subprocess.PIPE, text=True)

        def command(name, **args):
            print(json.dumps(dict(execute=name, arguments=args)), file=guest.stdin, flush=True)
            while True:
                data = guest.stdout.readline()
                if not data:
                    raise RuntimeError("QMP disconnected")
                reply = json.loads(data)
                if "error" in reply:
                    raise RuntimeError(reply["error"])
                if "return" in reply:
                    return reply["return"]

        def key(chord, delay=2):
            command("send-key", keys=[{"type":"qcode","data":k} for k in chord.split("+")])
            time.sleep(delay)

        def capture(name):
            output = evidence / (name + ".jpg")
            path = Path(folder) / "frame.ppm"
            command("screendump", filename=str(path))
            subprocess.run(["ffmpeg","-y","-loglevel","error","-i",str(path),"-vf","scale=1024:-2","-frames:v","1",str(output)],check=True)
            print(name, flush=True)

        try:
            assert "QMP" in json.loads(guest.stdout.readline())
            command("qmp_capabilities")
            for n in range(70):
                if guest.poll() is not None:
                    raise RuntimeError("Guest exited")
                if n in (5, 35, 65):
                    capture(f"boot-{n}")
                time.sleep(1)
            capture("welcome")
            key("ret")
            key("meta_l+r")
            time.sleep(2)
            # Turkish Q maps the US apostrophe position to i, and equals to minus.
            tr_keys = {"i": "apostrophe", "-": "equal"}
            for letter in "accessimind-store":
                key(tr_keys.get(letter, letter), 0.45)
            time.sleep(1)
            capture("command")
            key("ret")
            time.sleep(15)
            capture("store")
            key("ctrl+o", 5)
            capture("picker")
            key("esc", 3)
            capture("cancelled")
            key("ctrl+r", 4)
            capture("repository")
            for letter in "vlc":
                key(letter, 0.45)
            time.sleep(3)
            capture("query")
        finally:
            guest.terminate()
            try:
                guest.wait(timeout=8)
            except subprocess.TimeoutExpired:
                guest.kill()
                guest.wait()
