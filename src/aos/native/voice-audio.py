#!/usr/bin/python3
"""Direct ALSA speech for the live console before a desktop audio server exists."""
from pathlib import Path
import re
import subprocess as sp
import threading


def devices(pcm):
    """Prefer USB headsets and analogue speakers over digital or HDMI outputs."""
    found = []
    for line in pcm.splitlines():
        m = re.match(r"^(\d+)-(\d+):", line)
        if not m or "playback" not in line:
            continue
        name = line.lower()
        digital = any(s in name for s in ("hdmi", "digital", "spdif", "s/pdif"))
        found.append((digital, "usb" not in name, *map(int, m.groups())))
    return [f"plughw:{card},{dev}" for _, _, card, dev in sorted(found)]


def outputs():
    try:
        return devices(Path("/proc/asound/pcm").read_text(errors="replace"))
    except OSError:
        return []


class Speech:
    """One replaceable utterance, one worker, at most one child process."""

    def __init__(self):
        self._cv = threading.Condition()
        self._closed = False
        self._child = self._job = self._device = None
        self._prepared = set()
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def _replace(self, job=None):
        self._job = job
        if self._child is not None:
            self._child.kill()
        self._cv.notify()

    def say(self, text, lang):
        with self._cv:
            if not self._closed:
                self._replace((text, "en-us" if lang == "en" else "tr"))

    def cycle(self):
        """Select the next output. Return a one-based position, or zero if absent."""
        choices = outputs()
        with self._cv:
            self._replace()
            if not choices:
                self._device = None
                return 0
            old = choices.index(self._device) if self._device in choices else 0
            new = (old + 1) % len(choices)
            self._device = choices[new]
            return new + 1

    def stop(self):
        with self._cv:
            self._replace()

    def close(self):
        with self._cv:
            self._closed = True
            self._replace()
        self._thread.join(timeout=1)

    def _run(self, job, args, timeout, data=None):
        with self._cv:
            if self._job is not job:
                return None
            try:
                child = self._child = sp.Popen(
                    args, stdin=sp.PIPE if data else sp.DEVNULL,
                    stdout=sp.PIPE, stderr=sp.DEVNULL)
            except OSError:
                return None
        try:
            result, _ = child.communicate(data, timeout=timeout)
            return result if child.returncode == 0 else None
        except (OSError, sp.TimeoutExpired):
            child.kill()
            child.wait()
            return None
        finally:
            with self._cv:
                self._child = None

    def _prepare(self, job, device):
        card = device.split(":")[1].split(",")[0]
        if card in self._prepared:
            return
        # Early HDA devices can have muted outputs even when ALSA accepts a PCM.
        # Avoid changing capture, microphone or boost controls.
        for control in ("Master", "PCM", "Speaker", "Headphone"):
            self._run(job, ["/usr/bin/amixer", "-q", "-c", card, "sset",
                            control, "playback", "70%", "unmute"], 1)
        with self._cv:
            if self._job is job:
                self._prepared.add(card)

    def _worker(self):
        probed = False
        cached_job = wave = None
        while True:
            with self._cv:
                self._cv.wait_for(lambda: self._closed or self._job is not None)
                if self._closed:
                    return
                job, preferred = self._job, self._device
            choices = outputs()
            if not choices and not probed:
                # udev normally probes these. Retry once if coldplug was incomplete.
                self._run(job, ["/usr/sbin/modprobe", "-a", "snd-hda-intel",
                                "snd-usb-audio", "virtio_snd"], 4)
                probed = True
                choices = outputs()
            if preferred in choices:
                choices.remove(preferred)
                choices.insert(0, preferred)
            if choices and cached_job is not job:
                text, voice = job
                wave = self._run(job, ["/usr/bin/espeak-ng", "-v", voice, "-s", "165",
                                       "-a", "120", "--stdout", "--stdin"], 5,
                                 text.encode("utf-8"))
                if wave:
                    cached_job = job
            if wave and cached_job is job:
                for device in choices:
                    self._prepare(job, device)
                    # 22050 Hz, signed 16-bit mono. Allow long first-screen prompts.
                    if self._run(job, ["/usr/bin/aplay", "-q", "-D", device],
                                 5 + len(wave) / 44100, wave) is not None:
                        with self._cv:
                            if self._job is job:
                                self._device = device
                                self._job = None
                        break
            with self._cv:
                if self._job is job:
                    # Hotplug, delayed card discovery or a device busy during boot.
                    self._cv.wait(timeout=1 if choices else .35)
