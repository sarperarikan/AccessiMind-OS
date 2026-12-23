"""Settings bridge tests without loading the reader or touching a profile."""
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import Mock, patch


class NativeDialog:
    categoryClasses = []

    def _doSave(self):
        self.validate()

    def onCharHook(self, evt):
        evt.Skip()


class SettingsTests(unittest.TestCase):
    def setUp(self):
        modules = {name: Mock() for name in (
            "globalPluginHandler", "gui", "languageHandler", "NVDAState", "ui",
            "wx", "linuxPlatform", "scriptHandler", "config", "logHandler")}
        modules["globalPluginHandler"].GlobalPlugin = object
        modules["gui"].NVDASettingsDialog = NativeDialog
        modules["scriptHandler"].script = lambda **kwargs: lambda fn: fn
        modules["languageHandler"].getLanguage.return_value = "tr_TR"
        modules["linuxPlatform"].sessionLock.isLocked.return_value = False
        modules["wx"].OK, modules["wx"].ICON_ERROR = 1, 2
        modules["wx"].CallAfter = lambda fn, *args: fn(*args)
        with patch.dict(sys.modules, modules):
            self.plugin = runpy.run_path(str(Path(__file__).parents[1] / "globalPlugins/am_settings.py"))
        self.plugin["GlobalPlugin"].__init__.__globals__["_desktopPanel"] = lambda: None
        self.m = modules
        self.dialog = object.__new__(self.plugin["ReaderSettings"])
        self.dialog.validate = Mock()
        self.save = modules["config"].conf.save

    def test_linux_panel_titles(self):
        sound = type("SoundThemesPanel", (), {"title": "Sound Themes"})
        monitor = type("ResourceMonitorPanel", (), {"title": "Resource Monitor"})
        panels = [sound, monitor]
        self.plugin["_localize"](panels)
        self.assertEqual([c.title for c in panels], ["Ses temaları", "Kaynak izleyicisi"])
        self.m["languageHandler"].getLanguage.return_value = "en_US"
        self.plugin["_localize"](panels)
        self.assertEqual([c.title for c in panels], ["Sound Themes", "Resource Monitor"])

    def test_validation_blocks_save(self):
        self.dialog.validate.side_effect = ValueError
        with self.assertRaises(ValueError):
            self.dialog._doSave()
        self.save.assert_not_called()

    def test_write_success(self):
        self.dialog._doSave()
        self.dialog.validate.assert_called_once()
        self.save.assert_called_once()
        self.m["ui"].message.assert_called_once_with("Ayarlar kaydedildi")

    def test_write_failure_keeps_dialog(self):
        self.save.side_effect = PermissionError
        with self.assertRaises(ValueError):
            self.dialog._doSave()
        self.m["gui"].messageBox.assert_called_once()
        self.m["ui"].message.assert_not_called()

    def test_session_only(self):
        self.m["languageHandler"].getLanguage.return_value = "en_GB"
        self.m["NVDAState"].shouldWriteToDisk.return_value = False
        self.dialog._doSave()
        self.save.assert_not_called()
        self.m["ui"].message.assert_called_once_with("Settings applied for this session only.")

    def test_lock_blocks_shortcut_and_menu(self):
        instance = self.plugin["GlobalPlugin"]()
        self.m["linuxPlatform"].sessionLock.isLocked.return_value = True
        instance.script_readerSettings(None)
        instance._open(None)
        self.m["linuxPlatform"].ownGui.whenNvdaKeysReleased.assert_not_called()
        self.m["gui"].mainFrame.onNVDASettingsCommand.assert_not_called()

    def test_category_focus_and_tab_passthrough(self):
        self.dialog.catListCtrl = Mock()
        self.dialog._announce = Mock()
        event = Mock()
        event.GetModifiers.return_value = self.m["wx"].MOD_CONTROL
        event.GetKeyCode.return_value = ord("L")
        self.dialog.onCharHook(event)
        self.dialog.catListCtrl.SetFocus.assert_called_once()
        event.GetKeyCode.return_value = 9
        self.dialog.onCharHook(event)
        event.Skip.assert_called_once()

    def test_preferences_remains_first_and_keyboard_menu_is_mapped(self):
        tray = self.m["gui"].mainFrame.sysTrayIcon
        instance = self.plugin["GlobalPlugin"]()
        tray.menu.Insert.assert_not_called()
        tray.menu.Append.assert_not_called()
        tray.PopupMenu(tray.menu)
        self.m["linuxPlatform"].menuWindow.popUp.assert_called_once_with(
            tray, tray.menu, "AccessiMind Okuyucu")
        instance._open()
        self.m["gui"].mainFrame.onNVDASettingsCommand.assert_called_once_with(None)

    def test_desktop_applies_only_changed_options_and_verifies(self):
        import os
        from types import SimpleNamespace
        fake = {"globalVars": SimpleNamespace(appArgs=SimpleNamespace(secure=False)),
                "gui.settingsDialogs": SimpleNamespace(SettingsPanel=object)}
        with patch.dict(sys.modules, fake), patch.dict(os.environ, XDG_CURRENT_DESKTOP="MATE"), \
                patch("os.path.isfile", return_value=True):
            panel = self.plugin["_desktopPanel"]()()
        keep, blink = Mock(), Mock()
        blink.GetLabel.return_value = "Cursor"
        keep.IsChecked.return_value = True
        blink.IsChecked.return_value = False
        panel.options = {"enable-animations": (keep, "true"), "cursor-blink": (blink, "true")}
        with patch("subprocess.run") as runner:
            runner.return_value.stdout = "false"
            panel.onSave()
            self.assertEqual(runner.call_count, 2)
            self.assertEqual(runner.call_args_list[0].args[0][1:],
                             ["set", "org.mate.interface", "cursor-blink", "false"])
            self.assertEqual(runner.call_args_list[1].args[0][1:],
                             ["get", "org.mate.interface", "cursor-blink"])
            panel.onSave()
            self.assertEqual(runner.call_count, 2)
            blink.IsChecked.return_value = True
            with self.assertRaises(ValueError):
                panel.onSave()
            self.m["gui"].messageBox.assert_called_once()

    def test_no_desktop_changes_in_secure_session(self):
        from types import SimpleNamespace
        fake = {"globalVars": SimpleNamespace(appArgs=SimpleNamespace(secure=True)),
                "gui.settingsDialogs": SimpleNamespace(SettingsPanel=object)}
        with patch.dict(sys.modules, fake), patch("subprocess.run") as runner:
            self.assertIsNone(self.plugin["_desktopPanel"]())
            runner.assert_not_called()
