"""Read-only, diskless OS KVM test. Stop at preflight and review the captured images."""
from pathlib import Path
import json
import subprocess
import tempfile
import time
import sys
import os

iso = Path(sys.argv[1]).resolve(strict=True)
if not iso.is_file() or iso.suffix.lower() != ".iso" or "," in str(iso):
    raise SystemExit("Expected a regular ISO file")
evidence = Path(tempfile.mkdtemp(prefix="aos-native-", dir="/var/tmp"))
print("Screenshots", evidence, flush=True)
with tempfile.TemporaryDirectory() as folder:
    firmware = ["-machine","q35","-bios",str(Path(sys.argv[2]).resolve(strict=True))] if len(sys.argv)>2 else []
    audio = [] if os.getenv("AM_NO_AUDIO") else [
        "-device", "intel-hda", "-audiodev", f"wav,id=test,path={evidence}/boot.wav",
        "-device", "hda-output,audiodev=test"]
    guest = subprocess.Popen([
        "qemu-system-x86_64", "-name", "AccessiMind OS preflight test", "-accel", "kvm",
        "-cpu", "host", "-m", "3072", "-smp", "2", "-display", "none", "-vga", "std",
        "-nic", "none", "-monitor","none", *audio,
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

    def key(chord):
        command("send-key", keys=[{"type":"qcode","data":k} for k in chord.split("+")])
        time.sleep(2)

    def capture(name):
        output = evidence / (name + ".jpg")
        path = Path(folder) / "frame.ppm"
        command("screendump", filename=str(path))
        subprocess.run(["ffmpeg","-nostdin","-y","-loglevel","error","-i",str(path),"-vf","scale=1024:-2","-frames:v","1",str(output)],check=True)
        print(name, flush=True)

    try:
        assert "QMP" in json.loads(guest.stdout.readline())
        command("qmp_capabilities")
        english = bool(firmware)
        time.sleep(6)
        capture("boot")
        if english:
            key("4")
            capture("english")
            key("2")
        time.sleep(44)
        capture("during")
        time.sleep(52)
        capture("welcome")
        if english:
            key("esc")
        else:
            key("ret")
            capture("desktop")
            key("meta_l+f9")
            capture("install")
            key("esc")
        key("meta_l")
        capture("menu")
    finally:
        guest.terminate()
        try:
            guest.wait(timeout=8)
        except subprocess.TimeoutExpired:
            guest.kill()
            guest.wait()
