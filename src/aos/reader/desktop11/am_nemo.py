"""Correct missing AT-SPI visible state on Nemo's focused file icon."""
# SPDX-License-Identifier: GPL-2.0-or-later
import globalPluginHandler
from controlTypes import State
from NVDAObjects.AtSpi import AtSpi


class NemoFileIcon(AtSpi):
    def _get_states(self):
        states = super().states
        # Nemo can omit VISIBLE even for its active icon. Avoid changing
        # the upstream cached set, detached nodes or nonfocused items.
        if (State.INVISIBLE in states and State.FOCUSED in states
                and State.DEFUNCT not in states and State.OFFSCREEN not in states):
            return states - {State.INVISIBLE}
        return states


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def chooseNVDAObjectOverlayClasses(self, obj, clsList):
        if (isinstance(obj, AtSpi) and obj.atspiRole == "icon"
                and getattr(obj.appModule, "appName", "") == "nemo"):
            clsList.insert(0, NemoFileIcon)
