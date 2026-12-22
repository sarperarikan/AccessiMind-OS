#!/usr/bin/python3
"""Apply reversible MATE settings and user-scoped GTK 3 color themes."""
import os
from pathlib import Path
import json
import re
import tempfile
import gi

gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gio, GLib, Gdk, Pango

TR = (os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG", "")).startswith("tr")
BACKUP = Path(GLib.get_user_config_dir()) / "accessimind-os" / "vision-original.json"
FIELDS = {
    "ui": ("org.mate.interface", ("gtk-theme","icon-theme","font-name","document-font-name",
                                    "monospace-font-name","enable-animations","gtk-enable-animations")),
    "wm": ("org.mate.Marco.general", ("theme","titlebar-font")),
    "mouse": ("org.mate.peripherals-mouse", ("cursor-size","locate-pointer","cursor-theme")),
}


def t(tr, en):
    return tr if TR else en


def ratio(a,b):
    def luminance(code):
        def linear(c):
            return c/12.92 if c <= .04045 else ((c+.055)/1.055)**2.4
        return sum(w*linear(int(code[i:i+2],16)/255) for i,w in zip((1,3,5),(.2126,.7152,.0722)))
    lo,hi=sorted((luminance(a),luminance(b)))
    return (hi+.05)/(lo+.05)


def validate(colors):
    if any(not re.fullmatch("#[a-fA-F0-9]{6}",code) for code in colors):
        raise ValueError(t("Renkleri #RRGGBB biçiminde girin.", "Enter colors as #RRGGBB."))
    fg,bg,accent=colors
    if ratio(fg,bg)<4.5 or ratio(accent,bg)<4.5:
        raise ValueError(t("Yazı ve vurgu renklerinin zeminle kontrastı en az 4,5 olmalı.",
                           "Text and accent each need at least 4.5 contrast against the background."))


def theme_path(name):
    return Path.home()/".themes"/name/"gtk-3.0"/"gtk.css"


def write_file(path, text):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        stream.write(text)
    os.replace(stream.name,path)


def custom_theme(colors):
    validate(colors)
    fg,bg,accent=colors
    name="AccessiMindVision-"+"-".join(code[1:] for code in colors)
    suffix="-inverse" if ratio(bg,"#ffffff")>ratio(bg,"#000000") else ""
    css=f'''@import url("resource:///org/gtk/libgtk/theme/HighContrast/gtk-contained{suffix}.css");
window, .background, .view, textview text, entry, headerbar, toolbar, menu, popover,
menubar, menuitem, button, row, list, treeview, notebook header, notebook stack, modelbutton {{
 color:{fg}; background-color:{bg}; background-image:none; border-color:{fg}; text-shadow:none;
}}
label {{ color:inherit; text-shadow:none; }}
*:focus {{ outline:3px solid {accent}; outline-offset:-3px; }}
button:hover, row:selected, treeview:selected, selection, menuitem:hover, modelbutton:hover {{
 background-image:none; background-color:{accent}; color:{bg};
}}
button:disabled, entry:disabled {{ border-style:dashed; }}
'''
    Gtk.CssProvider().load_from_data(css.encode())
    write_file(theme_path(name),css)
    return name


class Vision(Gtk.Window):
    def __init__(self):
        super().__init__(title=t("Renk ve kontrast","Color and contrast"))
        self.prefs={key:Gio.Settings.new(schema) for key,(schema,_) in FIELDS.items()}
        self.set_default_size(565,490)
        self.set_border_width(12)
        scroll=Gtk.ScrolledWindow()
        self.add(scroll)
        grid=Gtk.Grid(column_spacing=12,row_spacing=10,margin=6)
        scroll.add(grid)

        def field(row,title,widget):
            label=Gtk.Label.new_with_mnemonic(title)
            label.set_xalign(0)
            label.set_mnemonic_widget(widget)
            if not isinstance(widget,Gtk.ComboBox):
                widget.get_accessible().set_name(label.get_text())
            grid.attach(label,0,row,1,1)
            grid.attach(widget,1,row,1,1)
            widget.set_hexpand(True)
            return widget

        def note(row,text):
            label=Gtk.Label(label=text,xalign=0,wrap=True,max_width_chars=48)
            grid.attach(label,0,row,2,1)
            return label

        self.combo=field(0,t("_Görünüm","_Appearance"),Gtk.ComboBoxText())
        for code,name in [
            ("keep",t("Geçerli renkleri koru","Keep current colors")),
            ("HighContrast",t("Yüksek kontrast, açık","High contrast, light")),
            ("HighContrastInverse",t("Yüksek kontrast, koyu","High contrast, dark")),
            ("BlackMATE",t("Koyu tema","Dark theme")),
            ("Adwaita",t("Açık tema","Light theme")),
            ("custom",t("Özel renkler","Custom colors"))]:
            self.combo.append(code,name)
        self.colors=[field(row,title,Gtk.Entry(max_length=7)) for row,title in enumerate(
            (t("_Yazı","_Text"),t("_Zemin","_Background"),t("_Vurgu","A_ccent")),1)]
        self.hint=note(4,t("Özel renk örneği #FFFFFF. Bazı uygulamalar kendi temasını kullanır.",
                           "Example color #FFFFFF. Some apps use their own themes."))
        self.size=field(5,t("Yazı boyutu, _punto","Font size, _points"),Gtk.SpinButton.new_with_range(8,32,1))
        self.pointer=field(6,t("İşaretçi boyutu, p_iksel","Po_inter size, pixels"),Gtk.SpinButton.new_with_range(16,96,4))
        self.locate=Gtk.CheckButton.new_with_mnemonic(t("Ctrl ile işaretçiyi _bul","_Locate pointer with Ctrl"))
        self.reduce=Gtk.CheckButton.new_with_mnemonic(t("Hareketi _azalt","Reduce _motion"))
        grid.attach(self.locate,0,7,2,1)
        grid.attach(self.reduce,0,8,2,1)
        self.notice=Gtk.Entry(editable=False)
        self.notice.set_no_show_all(True)
        self.notice.get_accessible().set_name(t("Sonuç","Result"))
        grid.attach(self.notice,0,9,2,1)
        for row,(label,handler) in enumerate([
            (t("_Uygula","Appl_y"),self.apply),
            (t("İlk ayarları geri yük_le","_Restore original settings"),self.restore),
            (t("_Kapat","Cl_ose"),lambda *_:self.close())],10):
            button=Gtk.Button.new_with_mnemonic(label)
            button.connect("clicked",handler)
            grid.attach(button,0,row,2,1)
        self.combo.connect("changed",self.changed)
        self.connect("key-press-event",lambda _,ev: ev.keyval==Gdk.KEY_Escape and self.close())
        self.populate()
        self.show_all()
        self.combo.grab_focus()

    def populate(self):
        self.combo.set_active_id("keep")
        prefs=self.read()
        ui=prefs["ui"]
        font=Pango.FontDescription.from_string(ui["font-name"])
        self.initial_size=round(font.get_size()/Pango.SCALE)
        self.size.set_value(self.initial_size)
        self.pointer.set_value(prefs["mouse"]["cursor-size"])
        self.locate.set_active(prefs["mouse"]["locate-pointer"])
        self.reduce.set_active(not ui["gtk-enable-animations"])
        colors=["FFFFFF","101820","FFE26B"]
        if re.fullmatch(r"AccessiMindVision(-[0-9A-Fa-f]{6}){3}",ui["gtk-theme"]):
            colors=ui["gtk-theme"].split("-")[1:]
        for entry,code in zip(self.colors,colors):
            entry.set_text("#"+code)

    def changed(self,*_):
        for entry in self.colors:
            entry.set_sensitive(self.combo.get_active_id()=="custom")

    def read(self):
        return {group:{key:self.prefs[group][key] for key in keys}
                for group,(_,keys) in FIELDS.items()}

    def commit(self,state):
        for group,(_,keys) in FIELDS.items():
            for key in keys:
                new=state[group][key]
                if self.prefs[group][key]!=new and not self.prefs[group].is_writable(key):
                    raise ValueError("locked")
        for group,(_,keys) in FIELDS.items():
            for key in keys:
                if self.prefs[group][key]!=state[group][key]:
                    self.prefs[group][key]=state[group][key]
        Gio.Settings.sync()

    def announce(self,message):
        self.notice.set_text(message)
        self.notice.show()
        self.notice.grab_focus()

    def apply(self,*_):
        state=self.read()
        ui=state["ui"]
        mouse=state["mouse"]
        theme=self.combo.get_active_id()
        try:
            if theme=="custom":
                try:
                    theme=custom_theme([entry.get_text().upper() for entry in self.colors])
                except ValueError as exc:
                    self.announce(str(exc))
                    return
            if theme!="keep":
                high=theme.startswith(("HighContrast","AccessiMindVision"))
                ui["gtk-theme"]=theme
                ui["icon-theme"]="ContrastHigh" if high else "mate"
                state["wm"]["theme"]=("HighContrastInverse" if theme=="HighContrastInverse" else
                                       "HighContrast" if high else "BlackMATE" if theme=="BlackMATE" else "Menta")
            size=self.size.get_value_as_int()
            if size!=self.initial_size:
                for dest,key in [(ui,"font-name"),(ui,"document-font-name"),(ui,"monospace-font-name"),
                                 (state["wm"],"titlebar-font")]:
                    font=Pango.FontDescription.from_string(dest[key])
                    font.set_size(size*Pango.SCALE)
                    dest[key]=font.to_string()
            mouse["locate-pointer"]=self.locate.get_active()
            if mouse["cursor-size"]!=self.pointer.get_value_as_int():
                mouse["cursor-size"]=self.pointer.get_value_as_int()
                mouse["cursor-theme"]="Adwaita"
            ui["enable-animations"]=ui["gtk-enable-animations"]=not self.reduce.get_active()
            if not BACKUP.exists():
                write_file(BACKUP,json.dumps(self.read()))
            self.commit(state)
            self.initial_size=size
            self.announce(t("Görünüm uygulandı.","Appearance applied."))
        except (OSError,ValueError,GLib.Error,TypeError):
            self.announce(t("Görünüm uygulanamadı.","Could not apply appearance."))

    def restore(self,*_):
        if not BACKUP.is_file():
            self.announce(t("Kayıtlı ilk ayar yok.","No original settings saved."))
            return
        try:
            self.commit(json.loads(BACKUP.read_text(encoding="utf-8")))
            BACKUP.unlink()
            self.populate()
            self.announce(t("İlk ayarlar geri yüklendi.","Original settings restored."))
        except (OSError,ValueError,KeyError,TypeError,GLib.Error):
            self.announce(t("Ayarlar geri yüklenemedi.","Could not restore settings."))


if __name__=="__main__":
    win=Vision()
    win.connect("destroy",Gtk.main_quit)
    Gtk.main()
