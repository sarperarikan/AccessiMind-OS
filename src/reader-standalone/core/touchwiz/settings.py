# SPDX-License-Identifier: GPL-2.0-or-later
"""TouchWiz settings and keyboard-readable offline help."""
import config
import gui
import NVDAState
import wx
from gui.settingsDialogs import SettingsPanel
from linuxPlatform import sessionLock
from .guide import chapters
from .profiles import ACTIONS, GESTURES


def showGuide(parent, translate):
    if sessionLock.isLocked():
        return
    sections = chapters(translate(False, True))
    dialog = wx.Dialog(parent, title=translate("TouchWiz user guide", "TouchWiz kullanım kılavuzu"),
                       style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    layout = wx.BoxSizer(wx.VERTICAL)
    label = translate("Section","Bölüm")
    layout.Add(wx.StaticText(dialog,label=label),0,wx.ALL,6)
    section = wx.Choice(dialog, choices=[title for title,_ in sections])
    section.SetName(label)
    section.SetSelection(0)
    layout.Add(section,0,wx.EXPAND|wx.ALL,6)
    text = wx.TextCtrl(dialog, size=(510,270),style=wx.TE_MULTILINE|wx.TE_READONLY|wx.TE_WORDWRAP)
    def load(event=None):
        title,content = sections[section.GetSelection()]
        text.SetName(title)
        text.ChangeValue(content)
        text.SetInsertionPoint(0)
        text.ShowPosition(0)
    section.Bind(wx.EVT_CHOICE,load)
    load()
    layout.Add(text,1,wx.EXPAND|wx.ALL,6)
    close = wx.Button(dialog,wx.ID_CANCEL,translate("Close","Kapat"))
    layout.Add(close,0,wx.ALIGN_RIGHT|wx.ALL,6)
    dialog.SetEscapeId(wx.ID_CANCEL)
    dialog.SetSizerAndFit(layout)
    dialog.CentreOnParent()
    try:
        wx.CallAfter(section.SetFocus)
        dialog.ShowModal()
    finally:
        dialog.Destroy()


def category(controller,t):
    class TouchWizSettings(SettingsPanel):
        title = "TouchWiz"
        panelDescription = t("Touchpad commands and gesture assignments",
                             "Dokunmatik yüzey komutları ve hareket atamaları")

        def makeSettings(self,sizer):
            self.enabled = wx.CheckBox(self,label=t("Enable touchpad commands","Dokunmatik yüzey komutlarını etkinleştir"))
            self.enabled.SetValue(config.conf["mouse"]["touchWizEnabled"])
            sizer.Add(self.enabled,0,wx.ALL,6)
            self.pending = {}
            profiles = controller.bindings()
            current = controller.application()
            self.apps = [""]
            if current and current not in ("linda","nvda","accessimind-reader"):
                self.apps.append(current)
            self.apps.extend(sorted(set(profiles.data)-set(self.apps)))
            def choice(label, options):
                sizer.Add(wx.StaticText(self,label=label),0,wx.LEFT|wx.TOP,6)
                widget = wx.Choice(self,choices=options)
                widget.SetName(label)
                widget.SetSelection(0)
                sizer.Add(widget,0,wx.EXPAND|wx.ALL,6)
                return widget
            self.scope = choice(t("Profile","Profil"),[t("All applications","Tüm uygulamalar"),*self.apps[1:]])
            self.gesture = choice(t("Gesture","Hareket"),[t(*v) for v in GESTURES.values()])
            self.action = choice(t("Action","Eylem"),[t("Use default","Varsayılanı kullan")]+[t(*v) for v in ACTIONS.values()])
            self.keys = ["",*ACTIONS]
            self.scope.Bind(wx.EVT_CHOICE,self.refresh)
            self.gesture.Bind(wx.EVT_CHOICE,self.refresh)
            self.action.Bind(wx.EVT_CHOICE,self.changed)
            self.refresh()
            guide = wx.Button(self,label=t("Open TouchWiz user guide","TouchWiz kullanım kılavuzunu aç"))
            guide.Bind(wx.EVT_BUTTON,lambda evt: showGuide(self,t))
            sizer.Add(guide,0,wx.ALL,6)

        def selection(self):
            return self.apps[self.scope.GetSelection()],list(GESTURES)[self.gesture.GetSelection()]

        def changed(self,evt):
            self.pending[self.selection()] = self.keys[self.action.GetSelection()]

        def refresh(self,evt=None):
            app,key = self.selection()
            data = controller.bindings().data
            globalAction = self.pending.get(("",key),data.get("",{}).get(key)) or key
            default = globalAction if app else key
            self.action.SetString(0,t("Use default","Varsayılanı kullan")+" — "+t(*ACTIONS[default]))
            self.action.SetSelection(self.keys.index(self.pending.get((app,key),data.get(app,{}).get(key,""))))

        def onSave(self):
            if sessionLock.isLocked() or controller.closed:
                raise ValueError("TouchWiz unavailable")
            if self.pending:
                try:
                    controller.bindings().apply(self.pending,NVDAState.shouldWriteToDisk())
                except OSError as exc:
                    gui.messageBox(t("Could not save gestures.","Hareketler kaydedilemedi."),
                                   self.title, wx.OK|wx.ICON_ERROR,parent=self)
                    raise ValueError("TouchWiz") from exc
                self.pending.clear()
            enabled = self.enabled.IsChecked()
            config.conf["mouse"]["touchWizEnabled"] = enabled
            if not enabled:
                controller.stop()
            elif not controller.device:
                controller.stop()
                controller.start(True)
    return TouchWizSettings
