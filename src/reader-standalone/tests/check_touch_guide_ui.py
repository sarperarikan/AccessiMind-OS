# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise the packaged reader under Xvfb without using an existing profile."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile

PLUGIN = """
from pathlib import Path
import globalPluginHandler, gui, wx, languageHandler, touchwiz, core, traceback

class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        self.timer = wx.CallLater(3000,self.test)

    def test(self):
        try:
            c, = touchwiz.active()
            tr = languageHandler.getLanguage().startswith('tr')
            assert c.category in gui.NVDASettingsDialog.categoryClasses
            assert c.helpItem.GetItemLabelText().startswith('TouchWiz')
            c.settings()
            self.timer = wx.CallLater(900,self.inspect)
        except Exception:
            self.done(traceback.format_exc())

    def inspect(self):
        try:
            dialog = next(w for w in wx.GetTopLevelWindows() if isinstance(w,gui.NVDASettingsDialog))
            cat = dialog.currentCategory
            assert cat.title == 'TouchWiz'
            tr = languageHandler.getLanguage().startswith('tr')
            assert cat.gesture.GetCount()==15
            assert cat.gesture.GetName()==('Hareket' if tr else 'Gesture')
            assert cat.scope.GetName()==('Profil' if tr else 'Profile')
            assert cat.action.GetName()==('Eylem' if tr else 'Action')
            cat.action.SetSelection(cat.keys.index("readFocus"))
            cat.changed(None)
            cat.gesture.SetSelection(1)
            cat.refresh()
            cat.action.SetSelection(cat.keys.index("title"))
            cat.changed(None)
            dialog._doSave()
            from touchwiz.profiles import Profiles
            saved = Profiles(touchwiz.active()[0].bindings().path.parent)
            assert saved.resolve("","next")=="readFocus"
            assert saved.resolve("","previous")=="title"
            cat.action.SetSelection(cat.keys.index("disabled"))
            cat.changed(None)
            dialog.Close()
            assert touchwiz.active()[0].bindings().resolve("","previous")=="title"
            self.timer = wx.CallLater(500,self.openGuide)
        except Exception:
            self.done(traceback.format_exc())

    def openGuide(self):
        try:
            self.timer=wx.CallLater(500,self.inspectGuide)
            touchwiz.active()[0].guide()
        except Exception:
            self.done(traceback.format_exc())

    def inspectGuide(self):
        try:
            guide = next(w for w in wx.GetTopLevelWindows() if isinstance(w,wx.Dialog) and w.IsModal() and w.GetTitle().startswith('TouchWiz'))
            tr = languageHandler.getLanguage().startswith('tr')
            assert guide.GetTitle()==('TouchWiz kullanım kılavuzu' if tr else 'TouchWiz user guide')
            sections = next(child for child in guide.GetChildren() if isinstance(child,wx.Choice))
            text = next(child for child in guide.GetChildren() if isinstance(child,wx.TextCtrl))
            assert sections.GetCount()==5 and not text.IsEditable()
            assert text.GetValue().startswith('TouchWiz, AccessiMind' if tr else 'TouchWiz provides')
            for i in range(5):
                sections.SetSelection(i)
                evt = wx.CommandEvent(wx.EVT_CHOICE.typeId,sections.GetId())
                evt.SetEventObject(sections)
                sections.GetEventHandler().ProcessEvent(evt)
                assert text.GetName()==sections.GetString(i)
                assert text.GetInsertionPoint()==0
                assert len(text.GetValue())>100
            guide.EndModal(wx.ID_CANCEL)
            self.done('PASS '+languageHandler.getLanguage())
        except Exception:
            self.done(traceback.format_exc())

    def done(self, result):
        Path.home().joinpath('result').write_text(result)
        self.timer = wx.CallLater(400,core.triggerNVDAExit)
"""

for language in ('tr','en'):
    with tempfile.TemporaryDirectory() as directory:
        home=Path(directory)
        profile=home/'profile'
        plugins=profile/'scratchpad/globalPlugins'
        plugins.mkdir(parents=True)
        (plugins/'guideCheck.py').write_text(PLUGIN)
        (profile/'nvda.ini').write_text(f"""schemaVersion = 25
[general]
language = {language}
showWelcomeDialogAtStartup = False
[development]
enableScratchpadDir = True
[speech]
synth = silence
[braille]
display = noBraille
[addonStore]
automaticUpdates = disabled
baseServerURL = http://127.0.0.1:1
""")
        env=dict(PATH=os.environ['PATH'],HOME=directory,XDG_RUNTIME_DIR=directory,
                 XDG_SESSION_TYPE='x11',GDK_BACKEND='x11',XDG_CURRENT_DESKTOP='MATE',
                 XDG_DATA_DIRS='/usr/local/share:/usr/share',ACCESSIBILITY_ENABLED='1',
                 LANG='C.UTF-8',LINDA_AUDIO_SINK='capture',LINDA_AUDIO_CAPTURE_DIR=directory)
        log=home/'nvda.log'
        subprocess.run(['xvfb-run','-a','dbus-run-session','--','timeout','-k','2','30',
                        sys.argv[1],'-c',str(profile),'-f',str(log)],cwd=directory,
                       env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        result=(home/'result').read_text() if (home/'result').exists() else "No result"
        print(result,flush=True)
        if not result.startswith('PASS '+language):
            if log.exists():
                print(log.read_text(errors='replace')[-1800:])
            raise SystemExit(1)
