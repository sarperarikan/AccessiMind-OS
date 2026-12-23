from pathlib import Path
import unittest
import sys
import importlib
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]

class BuiltinTests(unittest.TestCase):
    def test_lifetime(self):
        sys.path.insert(0, str(ROOT / 'core'))
        self.addCleanup(sys.path.pop, 0)
        import touchwiz
        instance = Mock()
        with patch.dict(sys.modules, {'touchwiz.controller': Mock(TouchWiz=Mock(return_value=instance))}):
            touchwiz.initialize()
            touchwiz.initialize()
            self.assertEqual(touchwiz.active(), (instance,))
            touchwiz.terminate()
            touchwiz.terminate()
            instance.terminate.assert_called_once()
            self.assertFalse(touchwiz.active())

    def test_no_plugin(self):
        self.assertFalse((ROOT / "globalPlugins/touchwizAccess").exists())
        source = (ROOT / "core/touchwiz/controller.py").read_text()
        self.assertNotIn("globalPluginHandler", source)
        self.assertIn("baseObject.ScriptableObject", source)

    def test_auto_start_and_fallback(self):
        sys.path.insert(0, str(ROOT / 'core'))
        self.addCleanup(sys.path.pop, 0)
        names = ('api controlTypes baseObject config globalCommands globalVars gui keyboardHandler '
                 'languageHandler linuxPlatform scriptHandler ui wx touchwiz.device touchwiz.recognizer touchwiz.bridge touchwiz.settings').split()
        mocks = {name: Mock() for name in names}
        mocks['gui'].NVDASettingsDialog.categoryClasses = []
        mocks['baseObject'].ScriptableObject = object
        mocks['languageHandler'].getLanguage.return_value = 'tr'
        mocks['scriptHandler'].script = lambda **kw: lambda fn: fn
        mocks['wx'].CallAfter = lambda fn: fn()
        mocks['globalVars'].appArgs.secure = False
        mocks['linuxPlatform'].sessionLock.isLocked.return_value = False
        mouse = {'touchWizEnabled': True, 'enableMouseTracking': True}
        mocks['config'].conf = {'mouse': mouse}
        mocks['touchwiz.bridge'].private_session.return_value = False
        device = mocks['touchwiz.device'].Touchpad
        with patch.dict(sys.modules, mocks):
            controller = importlib.import_module('touchwiz.controller').TouchWiz
            service = controller()
            device.assert_called_once()
            service.toggle()
            device.return_value.close.assert_called_once()
            self.assertFalse(mouse['touchWizEnabled'])
            self.assertTrue(mouse['enableMouseTracking'])
            service.terminate()
            controller().terminate()
            device.assert_called_once()
            mouse['touchWizEnabled'] = True
            device.side_effect = OSError()
            mocks['ui'].message.reset_mock()
            fallback = controller()
            mocks['ui'].message.assert_not_called()
            fallback.script_nextType(None)
            mocks['ui'].message.assert_called_once_with("Düğme")
            fallback.terminate()
            mocks['globalVars'].appArgs.secure = True
            controller().terminate()
            self.assertEqual(2, device.call_count)
