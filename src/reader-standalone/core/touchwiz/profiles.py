# SPDX-License-Identifier: GPL-2.0-or-later
"""Local per-application assignments. Only reader-defined actions are executable."""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

GESTURES = {
    "next": ("Swipe right","Sağa kaydır"),
    "previous": ("Swipe left","Sola kaydır"),
    "tab": ("Swipe down","Aşağı kaydır"),
    "backTab": ("Swipe up","Yukarı kaydır"),
    "nextType": ("Clockwise","Saat yönünde döndür"),
    "previousType": ("Counterclockwise","Saat yönünün tersine döndür"),
    "activate": ("Double tap","Çift dokun"),
    "home": ("Two fingers, double tap at top","İki parmakla üstte çift dokun"),
    "end": ("Two fingers, double tap at bottom","İki parmakla altta çift dokun"),
    "window": ("Three fingers right","Üç parmak sağa"),
    "backWindow": ("Three fingers left","Üç parmak sola"),
    "copy": ("Three fingers, double tap","Üç parmakla çift dokun"),
    "paste": ("Three fingers, triple tap","Üç parmakla üç kez dokun"),
    "assistant": ("Four fingers, tap","Dört parmakla dokun"),
    "run": ("Four fingers down","Dört parmak aşağı"),
}
ACTIONS = {
    "next": ("Next item","Sonraki öğe"), "previous": ("Previous item","Önceki öğe"),
    "tab": ("Next field","Sonraki alan"), "backTab": ("Previous field","Önceki alan"),
    "nextType": ("Next rotor type","Sonraki rotor türü"),
    "previousType": ("Previous rotor type","Önceki rotor türü"),
    "activate": ("Activate","Etkinleştir"), "home": ("Document start","Belge başı"),
    "end": ("Document end","Belge sonu"), "window": ("Next window","Sonraki pencere"),
    "backWindow": ("Previous window","Önceki pencere"), "copy": ("Copy","Kopyala"),
    "paste": ("Paste","Yapıştır"), "assistant": ("OpenDive","OpenDive"),
    "run": ("Run","Çalıştır"), "readFocus": ("Report focus","Odağı oku"),
    "title": ("Report window title","Pencere başlığını oku"),
    "disabled": ("Disabled","Devre dışı"),
}


class Profiles:
    def __init__(self, directory):
        self.path = Path(directory) / "touchwiz-linux.json"
        self.data = {}
        try:
            data = json.loads(self.path.read_text(encoding="utf8"))
            if isinstance(data,dict):
                for app, bindings in data.items():
                    if isinstance(bindings,dict):
                        self.data[app] = {k:v for k,v in bindings.items()
                                          if k in GESTURES and isinstance(v,str) and v in ACTIONS}
        except (OSError, ValueError, RecursionError):
            pass

    def resolve(self, app, gesture):
        default = self.data.get("",{}).get(gesture,gesture)
        return self.data.get(app.casefold(),{}).get(gesture,default)

    def assign(self, app, gesture, action):
        self.apply({(app,gesture):action})

    def apply(self,changes,persist=True):
        data = {key:dict(values) for key,values in self.data.items()}
        for (app,gesture),action in changes.items():
            if gesture not in GESTURES or action and action not in ACTIONS:
                raise ValueError
            bindings = data.setdefault(app.casefold(),{})
            if action:
                bindings[gesture] = action
            else:
                bindings.pop(gesture,None)
        if not persist:
            self.data = data
            return
        with NamedTemporaryFile("w",dir=self.path.parent,delete=False,encoding="utf8") as stream:
            tmp = Path(stream.name)
            try:
                json.dump(data,stream,ensure_ascii=False)
                stream.close()
                tmp.replace(self.path)
            finally:
                tmp.unlink(missing_ok=True)
        self.data = data
