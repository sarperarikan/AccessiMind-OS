"""Exercise the private staged locale setup without touching session profiles."""
import os
from pathlib import Path
import shutil
import subprocess as sp
from tempfile import TemporaryDirectory

src = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp:
    root = Path(tmp)
    script = root / "usr/bin/accessimind-reader"
    script.parent.mkdir(parents=True)
    script.touch(mode=0o755)
    skel = root / "etc/skel"
    ini = skel / ".config/linda/nvda.ini"
    ini.parent.mkdir(parents=True)
    shutil.copyfile(src / "common/nvda.ini", ini)
    (skel/"Desktop").mkdir()
    (skel/"Desktop/AccessiMind-OS.txt").write_text("old")
    sp.run(["bash",src/"access/locale-install.sh",tmp],check=True)
    assert not (skel/"Desktop/AccessiMind-OS.txt").exists()
    assert "showWelcomeDialogAtStartup = False" in ini.read_text()
    for lang, voice in (("en","en-us"),("tr","tr")):
        greeter = root/f"etc/accessimind-reader/greeter-{lang}/nvda.ini"
        assert "language = "+lang in greeter.read_text()
        assert "voice = "+voice in greeter.read_text()
        env=dict(HOME=str(skel),PATH="/usr/bin:/bin",LANG="tr_TR.UTF-8" if lang=="en" else "en_US.UTF-8")
        pref = skel / ".config/accessimind-os/language"
        pref.parent.mkdir(exist_ok=True)
        pref.write_text(lang+"\n")
        out=sp.check_output(["sh","-ec",'. "$1"; "$2" --sync-reader; "$3"; echo "$LANG $LANGUAGE $LC_MESSAGES"',
            "sh", root/"etc/X11/Xsession.d/80accessimind-language", root/"usr/bin/accessimind-language",
            root/"usr/lib/accessimind-desktop/locale-guide"],env=env,text=True)
        assert out.split()[1]==lang and all(k.startswith(lang) for k in out.split())
        assert "language = "+lang in ini.read_text() and "voice = "+voice in ini.read_text()
        guide = (skel/"Desktop/AccessiMind-OS.txt").read_text()
        assert ("AccessiMind Okuyucu" in guide) == (lang=="tr")
        assert ("AccessiMind Reader" in guide) == (lang=="en")
        print(lang, "desktop locale, Reader, voice, greeter and guide OK")
