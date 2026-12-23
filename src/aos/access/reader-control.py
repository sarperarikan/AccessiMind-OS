#!/usr/bin/python3
"""Reader commands in the active language. Retain the session's audio route."""
import os
import subprocess
import gi
gi.require_version("Gtk","3.0")
from gi.repository import Gtk
tr=(os.getenv("LC_ALL") or os.getenv("LC_MESSAGES") or os.getenv("LANG","")).startswith("tr")
title="AccessiMind Okuyucu" if tr else "AccessiMind Reader"
dialog=Gtk.Dialog(title=title)
dialog.set_default_size(440,180)
dialog.set_border_width(14)
box=dialog.get_content_area()
box.set_spacing(12)
help_text=("Okuyucu menüsü için Insert+N, konuşmayı durdurmak için Control tuşuna basın. Okuyucuyu yeniden başlatmak için Windows+Alt+O kullanın." if tr else "Press Insert+N for the reader menu and Control to silence speech. Press Super+Alt+O to restart the reader.")
box.add(Gtk.Label(label=help_text,wrap=True,max_width_chars=46))
menu=Gtk.Button.new_with_mnemonic("_Okuyucu menüsünü aç" if tr else "_Open reader menu")
box.add(menu)
menu.connect("clicked",lambda *_:dialog.response(1))
settings=Gtk.Button.new_with_mnemonic("_Ayarlar…" if tr else "_Settings…")
box.add(settings)
settings.connect("clicked",lambda *_:dialog.response(3))
dialog.add_button("_Yeniden başlat" if tr else "_Restart",2)
dialog.add_button("_Kapat" if tr else "_Close",Gtk.ResponseType.CLOSE)
dialog.show_all()
menu.grab_focus()
choice=dialog.run()
dialog.destroy()
while Gtk.events_pending(): Gtk.main_iteration()
if choice in (1,3):
    subprocess.run(["xdotool","sleep","0.2","key","--clearmodifiers","Insert+n" if choice==1 else "Insert+Shift_L+Alt_L+s"])
elif choice==2:
    env=dict(os.environ)
    if env.get("AM_READER_PULSE"):env["PULSE_SERVER"]=env["AM_READER_PULSE"]
    subprocess.Popen(["/usr/bin/accessimind-session","--replace"],env=env,start_new_session=True)
