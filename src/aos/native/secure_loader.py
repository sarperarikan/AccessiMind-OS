"""Install Debian's signed boot chain only after the target initramfs exists."""
from pathlib import Path
import sys
sys.path.insert(0, "/usr/lib/accessimind-desktop")
import secure_boot


def pretty_name():
    return "AccessiMind OS • UEFI Secure Boot"


def run():
    import libcalamares as cal
    try:
        value = cal.globalstorage.value
        secure_boot.install(Path(value("rootMountPoint")), value("partitions"),
                            value("amSecureBoot"), cal.utils.check_target_env_call)
    except Exception as exc:
        cal.utils.debug("Secure Boot: " + str(exc))
        tr = any(lang.startswith("tr") for lang in cal.utils.gettext_languages())
        return ("AccessiMind OS", "İmzalı önyükleyici kurulamadı. Windows Boot Manager ile başlatın."
                if tr else "Signed bootloader installation failed. Start Windows Boot Manager.")
