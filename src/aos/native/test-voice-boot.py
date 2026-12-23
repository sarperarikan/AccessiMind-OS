#!/usr/bin/env python3
"""Run on Linux with KVM, QEMU and ffmpeg. No guest disks besides read-only media.

python3 test-voice-boot.py image.iso
python3 test-voice-boot.py image.iso --uefi /var/tmp/aos-build/firmware.fd --english
python3 test-voice-boot.py image.iso --usb --menu-only
Inspect the PNGs and listen to the WAVs. Activity checks cannot certify meaning.
"""
import argparse
from array import array
import hashlib
import json
from pathlib import Path
import subprocess as sp
import tempfile
import time
import wave


def signals(data):
    samples = array("h", data[:len(data) // 4 * 4])
    # RMS and active duration exclude silence between key presses.
    active = [x for x in samples if abs(x) > 400]
    return {"peak": max(map(abs, samples), default=0),
            "active_ms": round(1000 * len(active) / 88200),
            "active_rms": round((sum(x*x for x in active) / max(len(active), 1)) ** .5)}


def test(args):
    iso = args.iso.resolve(strict=True)
    if not iso.is_file() or iso.suffix.lower() != ".iso" or "," in str(iso):
        raise SystemExit("Expected a regular .iso image without commas")
    out = Path(tempfile.mkdtemp(dir="/var/tmp", prefix="aos-voice-"))
    print(out, flush=True)
    audio = out / "boot.wav"
    media = (["-drive", f"file={iso},format=raw,if=none,id=stick,readonly=on",
              "-device", "qemu-xhci,id=usb", "-device", "usb-storage,drive=stick,bus=usb.0,bootindex=1"]
             if args.usb else
             ["-drive", f"file={iso},format=raw,media=cdrom,readonly=on", "-boot", "d"])
    firmware = ["-machine", "q35", "-bios", str(args.uefi.resolve(strict=True))] if args.uefi else []
    cmd = ["qemu-system-x86_64", "-name", "AccessiMind boot test", "-accel", "kvm",
           "-cpu", "host", "-m", "3584", "-smp", "2", "-display", "none",
           "-vga", "std", "-nic", "none", "-monitor", "none", "-no-reboot",
           "-audiodev", f"wav,id=out,path={audio},out.frequency=44100,out.channels=2,out.format=s16",
           "-device", "intel-hda", "-device", "hda-output,audiodev=out",
           *media, *firmware, "-serial", f"file:{out}/serial.log", "-qmp", "stdio"]
    with iso.open("rb") as f:
        identity = hashlib.file_digest(f, "sha256").hexdigest()
    report = {"command": cmd, "sha256": identity, "events": []}
    start = time.monotonic()
    vm = sp.Popen(cmd, stdout=sp.PIPE, stdin=sp.PIPE, text=True)

    def qmp(name, **kw):
        print(json.dumps({"execute": name, "arguments": kw}), file=vm.stdin, flush=True)
        for line in vm.stdout:
            response = json.loads(line)
            if "error" in response:
                raise RuntimeError(response)
            if "return" in response:
                return response["return"]
        raise RuntimeError("QMP disconnected")

    def capture(label):
        frame = out / "frame.ppm"
        qmp("screendump", filename=str(frame))
        sp.run(["ffmpeg", "-nostdin", "-y", "-loglevel", "error", "-i", str(frame),
                "-frames:v", "1", "-threads", "1", str(out / (label + ".png"))], check=True)
        frame.unlink()

    def speech(label, key=None, timeout=12, settle=1.2):
        before = max(44, audio.stat().st_size) if audio.exists() else 44
        if not key:
            before = 44
        else:
            time.sleep(.3)
            qmp("send-key", keys=[{"type": "qcode", "data": key}], **{"hold-time": 150})
        deadline = time.monotonic()+timeout
        last = None
        first = None
        data = bytearray()
        while time.monotonic() < deadline:
            time.sleep(.25)
            if vm.poll() is not None:
                raise RuntimeError("Guest exited during " + label)
            if not audio.exists():
                continue
            with audio.open("rb") as f:
                f.seek(before + len(data))
                chunk = f.read()
            data.extend(chunk)
            now = time.monotonic()
            if signals(chunk)["active_ms"] >= 3:
                first = first or now
                last = now
            if last and now-last > settle:
                break
        capture(label)
        with wave.open(str(out/(label + ".wav")), "wb") as w:
            w.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
            w.writeframes(data)
        result = {"event": label, "key": key, "onset_s": round(first-start, 2) if first else None,
                  **signals(data)}
        report["events"].append(result)
        print(result, flush=True)
        if not key and not first:
            raise RuntimeError("No boot speech after %s seconds" % timeout)

    try:
        if "QMP" not in json.loads(vm.stdout.readline()):
            raise RuntimeError("Missing QMP greeting")
        qmp("qmp_capabilities")
        speech("01-initial-tr", timeout=args.timeout, settle=2)
        if args.english:
            speech("02-english", "4", 28)
        speech("03-next", "down")
        speech("04-previous", "up")
        speech("05-repeat", "r", 26)
        speech("06-audio", "s", 26)
        if not args.menu_only:
            if args.english:
                key = "2"
            else:
                key = "1"
            time.sleep(.3)
            qmp("send-key", keys=[{"type": "qcode", "data": key}], **{"hold-time": 150})
            time.sleep(6)
            capture("08-confirm")
            time.sleep(args.wait)
            capture("09-desktop-or-preflight")
        if any(e["active_ms"] < 20 for e in report["events"]):
            raise RuntimeError("Missing or short voice response. Review event recordings.")
    finally:
        vm.terminate()
        try:
            vm.wait(timeout=8)
        except sp.TimeoutExpired:
            vm.kill()
            vm.wait()
        (out/"report.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("iso", type=Path)
    parser.add_argument("--uefi", type=Path)
    parser.add_argument("--usb", action="store_true")
    parser.add_argument("--english", action="store_true")
    parser.add_argument("--menu-only", action="store_true")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--wait", type=int, default=80)
    test(parser.parse_args())
