"""Run as an ordinary Linux user with Xvfb, xauth and dbus-run-session installed.

python3 tests/speech.py /opt/accessimind-reader/start

Based on Kaynaklar/aos/reader/check-espeak.py. Only isolated audio capture is
used. A nonzero output signal is not evidence of intelligibility.
"""
from array import array
import json
import os
from pathlib import Path
import subprocess as sp
import sys
import tempfile
import time
import wave

PLUGIN = """
from pathlib import Path
import globalPluginHandler, json, wx, synthDriverHandler, languageHandler

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.timer = wx.CallLater(3000, self.test)

    def test(self):
        synth = synthDriverHandler.getSynth()
        voices = list(synth.availableVoices.values())
        synth.cancel()
        Path.home().joinpath("voices.json").write_text(json.dumps({
            "ui": languageHandler.getLanguage(), "engine": synth.name, "language": synth.language,
            "prior": {p.name: p.stat().st_size for p in Path.home().glob("*.wav")},
            "locales": sorted(set(v.language for v in voices)), "voices": len(voices)
        }))
        synth.speak(["Belgeler klasörü, on iki öğeden üçü. Ekran okuyucuya hoş geldiniz."])
        import core
        self.shutdown = wx.CallLater(5000, core.triggerNVDAExit)
"""


def trial(language):
    home = Path.home()
    config = home / "profile"
    plugins = config / "scratchpad" / "globalPlugins"
    plugins.mkdir(parents=True)
    plugin = PLUGIN
    if language == "en":
        plugin = plugin.replace("Belgeler klasörü, on iki öğeden üçü. Ekran okuyucuya hoş geldiniz.",
                                "Documents folder, three of twelve items. Welcome to the screen reader.")
    (plugins / "voiceCheck.py").write_text(plugin)
    (config / "nvda.ini").write_text(f"""schemaVersion = 25
[general]
language = {language}
playStartAndExitSounds = False
showWelcomeDialogAtStartup = False
[development]
enableScratchpadDir = True
[speech]
synth = espeak
[[espeak]]
voice = {"tr" if language == "tr" else "en-us"}
rate = 45
[braille]
display = noBraille
[addonStore]
automaticUpdates = disabled
baseServerURL = http://127.0.0.1:1
""")
    log = home / "nvda.log"
    marker = home / "voices.json"
    with sp.Popen([os.environ["LINDA_EXE"], "-c", str(config), "-f", str(log)], start_new_session=True) as reader:
        try:
            for _ in range(450):
                if marker.exists() or reader.poll() is not None:
                    break
                time.sleep(.1)
            if marker.exists():
                reader.wait(timeout=15)
            result = json.loads(marker.read_text())
            prior = result.pop("prior")
            print(language, result["engine"], result["language"], result["ui"], result["voices"])
            assert result["ui"].startswith(language)
            assert result["language"].startswith(language)
            assert result["engine"] == "espeak"
            for path in home.glob("*.wav"):
                if path.stat().st_mtime_ns < marker.stat().st_mtime_ns:
                    continue
                with wave.open(str(path)) as stream:
                    assert stream.getsampwidth() == 2
                    offset = prior.get(path.name, 0) // (2 * stream.getnchannels())
                    if offset >= stream.getnframes():
                        continue
                    stream.setpos(offset)
                    length = (stream.getnframes() - offset) / stream.getframerate()
                    samples = array("h", stream.readframes(stream.getnframes()))
                    peak = max(map(abs, samples), default=0)
                    print(path.name, length, "seconds, peak", peak)
                    if length > 1 and peak > 5000:
                        return
            raise AssertionError("No non-silent speech captured")
        except Exception:
            if log.exists():
                print(log.read_text(errors="replace")[-3000:])
            raise
        finally:
            try:
                os.killpg(reader.pid, 15)
            except ProcessLookupError:
                pass


if __name__ == "__main__":
    if sys.argv[1:] == ["--trial"] and os.getenv("PRIVATE_VOICE_TEST") == "1":
        trial(os.environ["TEST_LANGUAGE"])
        sys.exit(0)
    if len(sys.argv) != 2 or os.getuid() == 0:
        raise SystemExit("Run as a non-root user. Usage: python3 speech.py /path/to/start")
    binary = Path(sys.argv[1]).absolute()
    if not os.access(binary, os.X_OK):
        raise SystemExit("Reader is missing or is not executable")
    for language in ("tr", "en"):
        with tempfile.TemporaryDirectory() as directory:
            env = dict(PATH=os.environ["PATH"], HOME=directory, XDG_RUNTIME_DIR=directory,
                       XDG_SESSION_TYPE="x11", GDK_BACKEND="x11", XDG_CURRENT_DESKTOP="MATE",
                       XDG_DATA_DIRS="/usr/local/share:/usr/share", ACCESSIBILITY_ENABLED="1",
                       LANG="C.UTF-8", PRIVATE_VOICE_TEST="1", LINDA_EXE=str(binary), TEST_LANGUAGE=language,
                       LINDA_AUDIO_SINK="capture", LINDA_AUDIO_CAPTURE_DIR=directory)
            sp.run(["xvfb-run", "-a", "dbus-run-session", "--", sys.executable,
                              str(Path(__file__).resolve()), "--trial"], env=env, cwd=directory, check=True, timeout=75)
