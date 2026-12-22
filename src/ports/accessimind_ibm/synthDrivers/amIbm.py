"""Local Windows IBM TTS bridge for AccessiMind Reader on WSL."""
import array
import math
import base64
from collections import OrderedDict
import os
import queue
import socket
import struct
import threading
import time
import textwrap

import nvwave
import synthDriverHandler as drivers
import wx
from speech.commands import IndexCommand, BreakCommand, CharacterModeCommand

VOICES = "en_US en_GB es_ES es_MX fr_FR fr_CA de_DE it_IT pt_BR fi_FI ja_JP ko_KR zh_CN".split()


def smooth_pcm(data):
    """Taper just the first and last 4 ms of each complete ECI utterance."""
    pcm = array.array("h", data)
    width = min(44, len(pcm) // 2)
    for i in range(width):
        gain = (1 - math.cos(math.pi * i / width)) / 2
        pcm[i] = round(pcm[i] * gain)
        pcm[-1-i] = round(pcm[-1-i] * gain)
    return pcm.tobytes()


def render(text, voice, rate, pitch, volume):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(3)
        sock.connect('\0am-eci-' + str(os.getuid()))
        if struct.unpack('3i', sock.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1] != os.getuid():
            raise PermissionError()
        sock.sendall(f"{voice} {rate} {pitch} {volume} ".encode() + base64.b64encode(text.encode()) + b'\n')
        with sock.makefile('rb') as source:
            size, = struct.unpack('<I', source.read(4))
            if not size or size > 17 * 1024 * 1024 or size % 2:
                raise ValueError()
            data = source.read(size)
            if len(data) != size:
                raise EOFError()
            return smooth_pcm(data)


class DirectPlayer:
    """The worker owns the socket. UI-thread cancel and pause never wait on I/O."""
    def __init__(self):
        self.socket = socket.socket(socket.AF_UNIX)
        self.controls = queue.SimpleQueue()
        try:
            self.socket.settimeout(.5)
            self.socket.connect('\0am-eci-output-' + str(os.getuid()))
            if struct.unpack('3i', self.socket.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1] != os.getuid():
                raise PermissionError()
            self.request(b'Q')
            self.socket.settimeout(2)
        except Exception:
            self.close()
            raise

    def request(self, command):
        self.socket.sendall(command + b'\n')
        status = self.socket.recv(1)
        if status not in (b'\0', b'\1'):
            raise OSError('IBM audio output unavailable')
        return status == b'\1'

    def update(self):
        while not self.controls.empty():
            self.request(self.controls.get_nowait())

    def stop(self):
        self.controls.put(b'S')

    def pause(self, switch):
        self.controls.put(b'P' if switch else b'R')

    def sync(self):
        while True:
            self.update()
            if self.request(b'Q'):
                return
            time.sleep(.012)

    idle = sync

    def close(self):
        self.socket.close()


class SynthDriver(drivers.SynthDriver):
    name = "amIbm"
    description = "IBM TTS"
    supportedSettings = (drivers.SynthDriver.VoiceSetting(), drivers.SynthDriver.RateSetting(),
                         drivers.SynthDriver.PitchSetting(), drivers.SynthDriver.VolumeSetting())
    supportedCommands = {IndexCommand, BreakCommand, CharacterModeCommand}
    supportedNotifications = {drivers.synthIndexReached, drivers.synthDoneSpeaking}

    @classmethod
    def check(cls):
        try:
            return bool(render("test", "en_US", 50, 50, 80))
        except (OSError, ValueError, EOFError, struct.error):
            return False

    def __init__(self):
        if not self.check():
            raise RuntimeError("IBM TTS unavailable")
        self._voice = "en_US"
        self._rate, self._pitch, self._volume = 50, 48, 90
        self.player = None
        if os.environ.get("LINDA_AUDIO_SINK") == "pulse":
            try:
                self.player = DirectPlayer()
            except OSError:
                pass
        if self.player is None:
            self.player = nvwave.WavePlayer(1, 11025, 16)
        self.jobs = queue.Queue()
        self.epoch = 0
        self.thread = threading.Thread(target=self._worker, daemon=True)
        self.thread.start()

    def _getAvailableVoices(self):
        return OrderedDict((v, drivers.VoiceInfo(v, v.replace('_', '-'), v)) for v in VOICES)

    def _get_voice(self):
        return self._voice

    def _set_voice(self, value):
        if value in VOICES:
            self._voice = value

    def _get_rate(self):
        return self._rate

    def _set_rate(self, value):
        self._rate = int(value)

    def _get_pitch(self):
        return self._pitch

    def _set_pitch(self, value):
        self._pitch = int(value)

    def _get_volume(self):
        return self._volume

    def _set_volume(self, value):
        self._volume = int(value)

    def speak(self, speechSequence):
        self.jobs.put((self.epoch, list(speechSequence), (self.voice, self.rate, self.pitch, self.volume)))

    def cancel(self):
        self.epoch += 1
        self.player.stop()
        self._wake()

    def _wake(self):
        if isinstance(self.player, DirectPlayer):
            self.jobs.put(False)

    def pause(self, switch):
        self.player.pause(switch)
        self._wake()

    def terminate(self):
        self.cancel()
        self.jobs.put(None)
        super().terminate()

    def _fallback(self):
        if drivers.getSynth() is self:
            drivers.setSynth("espeak")

    def _worker(self):
        try:
            while (job := self.jobs.get()) is not None:
                try:
                    if isinstance(self.player, DirectPlayer):
                        self.player.update()
                    if job is False:
                        continue
                    epoch, sequence, settings = job
                    if epoch != self.epoch:
                        continue
                    self._play(epoch, sequence, settings)
                except Exception:
                    wx.CallAfter(self._fallback)
                    while self.jobs.get() is not None:
                        pass
                    return
        finally:
            self.player.close()

    def _play(self, epoch, sequence, settings):
        spelling = False
        for item in sequence:
            if epoch != self.epoch:
                return
            if isinstance(item, IndexCommand):
                self.player.sync()
                if epoch == self.epoch:
                    drivers.synthIndexReached.notify(synth=self, index=item.index)
                continue
            if isinstance(item, CharacterModeCommand):
                spelling = item.state
                continue
            if isinstance(self.player, DirectPlayer):
                if isinstance(item, BreakCommand):
                    self.player.request(b'B %d' % min(10000, max(0, item.time)))
                elif isinstance(item, str):
                    header = ('F %s %d %d %d ' % settings).encode()
                    for chunk in textwrap.wrap(' '.join(item) if spelling else item, width=180):
                        self.player.update()
                        if epoch != self.epoch:
                            return
                        self.player.request(header + base64.b64encode(chunk.encode()))
                continue
            if isinstance(item, BreakCommand):
                packets = [bytes(int(11025 * min(10000, max(0, item.time)) / 1000) * 2)]
            elif isinstance(item, str):
                packets = (render(chunk, *settings) for chunk in textwrap.wrap(
                    ' '.join(item) if spelling else item, width=180))
            else:
                continue
            for packet in packets:
                if epoch != self.epoch:
                    return
                if packet:
                    self.player.feed(packet)
                if epoch != self.epoch:
                    self.player.stop()
                    return
        # Keep the final samples through PulseAudio drain on legacy hosts.
        if not isinstance(self.player, DirectPlayer) and epoch == self.epoch:
            self.player.feed(bytes(441 * 2))
        self.player.idle()
        if epoch == self.epoch:
            drivers.synthDoneSpeaking.notify(synth=self)