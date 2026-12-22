#!/usr/bin/python3
"""Live and first-login welcome. Only the existing preflight can start Calamares."""
import os
from pathlib import Path
import sys
import subprocess
import gi
gi.require_version("Gtk","3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, Gtk, GLib, GdkPixbuf

ICON = "/usr/share/pixmaps/accessimind-os.png"
TR = (os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG","")).startswith("tr")
def t(tr,en):
    return tr if TR else en

def route(live, command_line, auto, visited):
    if not auto: return "welcome"
    if live: return "install" if "accessimind.mode=install" in command_line.split() else "welcome"
    return "skip" if visited else "welcome"

def live_system():
    return Path("/run/live/medium/live/filesystem.squashfs").is_file()

SUPPORT_URL = "https://buymeacoffee.com/sarperarikd?new=1"
SUPPORT_NAME = t("Projeyi destekleyin", "Support the project")
MESSAGE = t("AccessiMind OS’un geliştirilmesine katkıda bulunmak için projeyi destekleyebilirsiniz.",
            "You can support the project to help develop AccessiMind OS.")
HIDDEN = Path(GLib.get_user_config_dir()) / "accessimind-os" / "hide-support"
LAUNCHER = Path("/usr/share/applications/accessimind-support.desktop")

def shortcut():
    home = Path.home()
    folder = Path(GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP) or home/"Desktop")
    if not folder.is_absolute() or folder.is_symlink() or folder.resolve()==home.resolve():
        return
    folder.resolve().relative_to(home.resolve())
    folder.mkdir(parents=True,exist_ok=True)
    dest = folder/LAUNCHER.name
    data = LAUNCHER.read_bytes()
    if dest.is_symlink():return
    if not dest.exists():
        with dest.open("xb") as file:file.write(data)
    if dest.is_file() and dest.stat().st_size==len(data) and dest.read_bytes()==data:
        dest.chmod(0o755)
        subprocess.run(["gio","set",str(dest),"metadata::trusted","true"],
                       stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=2)

def support(parent,box):
    def add(widget):
        box.pack_start(widget,False,False,0)
        return widget
    info=add(Gtk.Label(label=MESSAGE,wrap=True,justify=Gtk.Justification.CENTER))
    info.set_max_width_chars(58)
    link=add(Gtk.LinkButton.new_with_label(SUPPORT_URL,SUPPORT_NAME))
    link.set_image(Gtk.Image.new_from_icon_name("accessimind-support",Gtk.IconSize.BUTTON))
    link.set_always_show_image(True)
    link.get_accessible().set_name(SUPPORT_NAME)
    link.get_accessible().set_description(MESSAGE+" Buy Me a Coffee")
    def follow(widget):
        try:
            Gtk.show_uri_on_window(parent,SUPPORT_URL,Gtk.get_current_event_time())
        except GLib.Error:
            dialog=Gtk.MessageDialog(transient_for=parent,modal=True,message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.CLOSE,text=t("Tarayıcı açılamadı.","Could not open the browser."))
            dialog.format_secondary_text(SUPPORT_URL)
            dialog.run()
            dialog.destroy()
        return True
    link.connect("activate-link",follow)
    hide=add(Gtk.CheckButton.new_with_mnemonic(t("_Bir daha gösterme","_Don’t show again")))
    hide.set_halign(Gtk.Align.CENTER)
    hide.set_active(HIDDEN.exists())
    def toggle(button):
        try:
            if button.get_active():
                HIDDEN.parent.mkdir(mode=0o700,exist_ok=True,parents=True)
                HIDDEN.touch(mode=0o600,exist_ok=False)
            else:HIDDEN.unlink(missing_ok=True)
        except OSError:
            with button.handler_block(handler):button.set_active(HIDDEN.exists())
            error=Gtk.MessageDialog(transient_for=parent,modal=True,message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.CLOSE,text=t("Tercih kaydedilemedi.","Could not save the preference."))
            error.run()
            error.destroy()
    handler=hide.connect("toggled",toggle)
    return link,hide

class Support(Gtk.Window):
    def __init__(self):
        super().__init__(title=SUPPORT_NAME)
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_icon_name("accessimind-support")
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14,margin=22)
        self.add(box)
        self.link,self.hide_notice=support(self,box)
        self.use=Gtk.Button.new_with_mnemonic(t("_Kapat","_Close"))
        self.use.get_accessible().set_description(MESSAGE)
        box.pack_start(self.use,False,False,0)
        self.connect("key-press-event",lambda w,e:self.destroy() if e.keyval==Gdk.KEY_Escape else False)
        self.use.connect("clicked",lambda *_:self.destroy())
        self.use.grab_focus()

class Welcome(Gtk.Window):
    def __init__(self,live,icon=ICON):
        super().__init__(title=t("AccessiMind OS'a hoş geldiniz","Welcome to AccessiMind OS"))
        self.set_position(Gtk.WindowPosition.CENTER)
        self.set_default_size(580,460)
        self.set_icon_from_file(icon)
        self.set_name("welcome")
        scroll=Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER,Gtk.PolicyType.AUTOMATIC)
        self.add(scroll)
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,margin=22)
        scroll.add(box)
        def add(widget):
            box.pack_start(widget,False,False,0)
            return widget
        logo=add(Gtk.Image.new_from_pixbuf(GdkPixbuf.Pixbuf.new_from_file_at_scale(icon,250,118,True)))
        logo.get_accessible().set_name(t("Dünya üzerinde erişilebilirlik simgesi, iki yanda hoparlörler ve ses dalgaları","Globe with an accessibility symbol, speakers and sound waves on both sides"))
        add(Gtk.Label()).set_markup('<span size="xx-large" weight="bold">AccessiMind OS</span>')
        text=t("Canlı oturumda hemen çalışmaya başlayın. Kaydetmediğiniz oturum değişiklikleri yeniden başlatıldığında silinir.","Try the live desktop now. Session changes are lost when you restart.") if live else t("Başlat menüsü için Windows tuşuna basın. Masaüstü bölümleri arasında F6 ile geçiş yapın.","Press the Windows key for Start. Use F6 to move between desktop areas.")
        label=add(Gtk.Label(label=text,wrap=True,justify=Gtk.Justification.CENTER))
        label.set_max_width_chars(48)
        def button(row,name,action):
            b=Gtk.Button.new_with_mnemonic(name)
            b.set_size_request(-1,42)
            b.connect("clicked",action)
            row.pack_start(b,True,True,0)
            return b
        actions=add(Gtk.Box(spacing=12,homogeneous=True))
        self.use=button(actions,t("_Hemen kullan","_Use now"),lambda *_:self.destroy())
        self.use.get_style_context().add_class("suggested-action")
        if live:
            self.install=button(actions,t("_Kurulumu başlat","_Start installation"),lambda *_:self.open("install"))
        add(Gtk.Separator())
        add(Gtk.Label()).set_markup("<b>"+t("Erişilebilirlik","Accessibility")+"</b>")
        aids=add(Gtk.Box(spacing=8,homogeneous=True))
        for name,command in [(t("AccessiMind _Okuyucu","AccessiMind _Reader"),"reader-control"),
                             (t("_Büyüteç","_Magnifier"),"magnifier"),
                             (t("_Renk ve kontrast","_Color and contrast"),"vision")]:
            button(aids,name,lambda _,c=command:self.open(c))
        if not HIDDEN.exists():
            add(Gtk.Separator())
            self.link,self.hide_notice=support(self,box)
            self.set_default_size(600,min(640,self.get_screen().get_height()-92))
        self.connect("key-press-event",self.on_key)
        self.use.grab_focus()

    def open(self,tool):
        if tool=="install" and not live_system():return
        try:
            subprocess.Popen(["/usr/bin/accessimind-"+tool],start_new_session=True)
            if tool=="install":self.destroy()
        except OSError:
            dialog=Gtk.MessageDialog(transient_for=self,modal=True,message_type=Gtk.MessageType.ERROR,
                buttons=Gtk.ButtonsType.CLOSE,text=t("Araç açılamadı.","Could not start the tool."))
            dialog.run()
            dialog.destroy()

    def on_key(self,widget,event):
        if event.keyval==Gdk.KEY_Escape:
            self.destroy()
            return True
        return False

def main():
    marker=Path(GLib.get_user_config_dir())/"accessimind-os"/"welcomed"
    live=live_system()
    auto="--autostart" in sys.argv
    mode=route(live,Path("/proc/cmdline").read_text(),auto,marker.exists())
    session="--support-session" in sys.argv
    if auto or session or "--shortcut" in sys.argv:
        try:shortcut()
        except (OSError,ValueError,subprocess.TimeoutExpired) as err:print(err,file=sys.stderr)
    if "--shortcut" in sys.argv:return
    reminder=session or mode=="skip"
    if reminder and HIDDEN.exists():return
    if mode=="install":
        os.execl("/usr/bin/accessimind-install","accessimind-install")
    window=Support() if reminder else Welcome(live)
    window.connect("destroy",lambda *_:Gtk.main_quit())
    def show():
        window.show_all()
        window.present()
        window.use.grab_focus()
        if not live and auto and not reminder:
            marker.parent.mkdir(parents=True,exist_ok=True)
            marker.touch()
        return False
    GLib.timeout_add(2200 if auto or session else 1,show)
    Gtk.main()

if __name__=="__main__":
    main()
