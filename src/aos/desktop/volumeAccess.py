"""Accessible percentage for MATE PulseAudio channel volumes, including boost."""
import globalPluginHandler
import languageHandler
from controlTypes import Role
from NVDAObjects import NVDAObject
from linuxPlatform.atspi import handler
from linuxPlatform.atspi.client import NodeGone

NORMAL = 65536  # PA_VOLUME_NORM
MAXIMA = (NORMAL, 99957)  # PA_VOLUME_UI_MAX (+11 dB)


class ChannelVolume(NVDAObject):
    def _get_value(self):
        try:
            value, low, high, text = handler.client().value(self.node)
        except NodeGone:
            return None
        if text or low != 0 or high not in MAXIMA or not 0 <= value <= high:
            return super()._get_value()
        # GTK snaps to a step on opening, so this reports the slider position.
        percent = round(value * 100 / NORMAL)
        snapped = value not in (0, high, NORMAL) and high == 99957
        if languageHandler.getLanguage().startswith("tr"):
            return ("yaklaşık " if snapped else "") + f"yüzde {percent}"
        return ("approximately " if snapped else "") + f"{percent} percent"


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        if (getattr(obj, "node", None) is not None and obj.role == Role.SLIDER
                and obj.appModule.appName == "mate-volume-control"
                and "Value" in obj.atspiInterfaces):
            clsList.insert(0, ChannelVolume)
