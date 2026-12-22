"""Keep MATE's actual XEmbed notification host beside the taskbar."""
from gi.repository import Gio

def layout():
    panel = Gio.Settings.new('org.mate.panel')
    if 'amtray' in panel['toplevel-id-list'] and 'amicons' in panel['object-id-list']:
        return
    def configure(schema,path,options):
        prefs = Gio.Settings.new_with_path("org.mate.panel."+schema,"/org/mate/panel/"+path+"/")
        for key, value in options.items():
            if prefs[key] != value:
                prefs[key] = value
    configure('toplevel','toplevels/amtray', {
        'expand':False,'orientation':'bottom','size':42,'x-centered':False,
        'y-centered':False,'x-right':0,'y-bottom':0,'auto-hide':False,
        'enable-buttons':False,'enable-animations':False})
    configure('toplevel.background','toplevels/amtray/background',
              {'type':'color','color':'#172437','opacity':65535})
    configure('object','objects/amicons',{'object-type':'applet',
              'applet-iid':'NotificationAreaAppletFactory::NotificationArea',
              'toplevel-id':'amtray','position':0,'locked':True})
    panel.delay()
    panel['toplevel-id-list'] = ['amtray']
    panel['object-id-list'] = ['amicons']
    panel.apply()
    Gio.Settings.sync()
