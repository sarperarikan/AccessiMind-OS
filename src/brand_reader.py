"""Apply the AccessiMind Reader UI to an unpacked Linda source archive."""

import argparse
from pathlib import Path


ABOUT = '''_ABOUT_TR = """{name}
Sürüm {version} ({version_detailed})

{name}, Linda projesinin Linux için geliştirdiği NVDA uyarlamasını temel alır.
Linda kaynak kodu https://github.com/Mudb0y/linda
NVDA {version}, NV Access ve NVDA katkıcılarının eseridir. Bu uyarlamanın
NV Access ile bağlantısı veya NV Access onayı yoktur.
NVDA {url}
{copyright}

Bu yazılım GNU Genel Kamu Lisansı sürüm 2 veya sonrası kapsamındadır.
Lisansı ve kaynak kodunu birlikte sunarak yazılımı paylaşabilir ve
değiştirebilirsiniz. Aynı koşullar değiştirilmiş ve türetilmiş sürümler
için de geçerlidir. Lisansa Yardım menüsünden erişebilirsiniz.
https://www.gnu.org/licenses/old-licenses/gpl-2.0.html"""

'''

TR_LABELS = '''\t\tif context == "addonStore" and self._turkish:
\t\t\tif message.startswith("The {store} holds add-ons written for {nvda}"):
\t\t\t\treturn (
\t\t\t\t\t"{store}, Windows üzerinde {nvda} için yazılan eklentiler içerir. "
\t\t\t\t\t"Birçoğu Linux üzerinde çalışmaz. Bazıları {name} uygulamasının "
\t\t\t\t\t"çalışmasını veya başlamasını engelleyebilir. Linux desteği belirtilen "
\t\t\t\t\t"eklentileri seçin.\\nBir sorun yaşarsanız {command} komutuyla "
\t\t\t\t\t"başlatıp son yüklediğiniz eklentiyi kaldırın.\\n{store} etkinleştirilsin mi?"
\t\t\t\t)
\t\t\tif message == "&Enable the {store}":
\t\t\t\treturn "{store} özelliğini &etkinleştir"
'''

RECOVERY = 'f"{buildVersion.name.lower()} --disable-addons"'
COMMAND = '"linda --disable-addons"'
EDITS = {
    "source/buildVersion.py": [('name = "Linda"', 'name = "AccessiMind Reader"')],
    "source/linuxPlatform/branding.py": [
        ('LONG_NAME = "Linda Is Non-visual Desktop Access"', 'LONG_NAME = NAME'),
        ("{match['article']} {NAME}", "{match['article']}n {NAME}"),
        ("{longName} ({name})", "{name}\nBased on Linda for Linux (https://github.com/Mudb0y/linda)"),
        ("def aboutMessage(", ABOUT + "def aboutMessage("),
        ("return _ABOUT.format(", 'import languageHandler\n\treturn (_ABOUT_TR if languageHandler.getLanguage().startswith("tr") else _ABOUT).format('),
        ("self.upstream = upstream", 'self.upstream = upstream\n\t\tself._turkish = upstream.info().get("language", "").startswith("tr")'),
        ("\t\treturn self._rename(self.upstream.pgettext", TR_LABELS + "\t\treturn self._rename(self.upstream.pgettext"),
        ("if (linux := _LINUX_WORDING", 'if self._turkish and message == "No browse mode for this document":\n\t\t\treturn "Bu belge için tarama kipi kullanılamıyor."\n\t\tif self._turkish and message == "A free and open source screen reader for Linux":\n\t\t\treturn "Linux için özgür ve açık kaynaklı ekran okuyucu"\n\t\tif (linux := _LINUX_WORDING'),
    ],
    "source/addonStore/models/version.py": [(RECOVERY, COMMAND)],
    "source/linuxPlatform/addonPortability.py": [(RECOVERY, COMMAND)],
    "source/linuxPlatform/nvdaAddonStore.py": [(RECOVERY.replace("buildVersion.name", "branding.NAME"), COMMAND)],
    "source/linuxPlatform/audioOutput/pulseSink.py": [('b"Linda"', 'b"AccessiMind Reader"')],
    "linux/linda.desktop": [
        ("Name=Linda\n", "Name=AccessiMind Reader\nGenericName[tr]=Ekran Okuyucu\nComment[tr]=NVDA komutlarıyla masaüstünü sesli ve Braille olarak okuyun\n"),
    ],
    "linux/gdm/linda-gdm.desktop": [
        ("Name=Linda screen reader", "Name=AccessiMind Reader screen reader\nName[tr]=AccessiMind Reader ekran okuyucusu"),
    ],
}


def brand(root: Path) -> None:
    changes = {}
    for relative, substitutions in EDITS.items():
        path = root / relative
        data = path.read_text(encoding="utf-8")
        for old, new in substitutions:
            if data.count(old) != 1:
                raise ValueError(f"Unexpected Linda source in {relative}: {old!r}")
            data = data.replace(old, new)
        changes[path] = data
    for path, data in changes.items():
        path.write_text(data, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    brand(parser.parse_args().source)
