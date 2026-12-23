from pathlib import Path
import tempfile, subprocess as sp, shutil, os, zipfile
root=Path(__file__).resolve().parent
csc=Path(os.environ['windir'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
with tempfile.TemporaryDirectory() as t:
    d=Path(t)
    test=d/'Test.cs'
    test.write_text(r'''using System;
using System.IO;
using System.Windows.Forms;
class PreferenceTest {
    static void Require(bool b){if(!b)throw new Exception("preference mismatch");}
    [STAThread] static void Main(string[] args){
        string user="reader";
        string[] profile=Desktop.StartupProfile();
        Require((profile!=null)==(args[0]!="fresh" && args[0]!="invalid"));
        switch(args[0]){
            case "invalid":break;
            case "custom":
                Require(profile[0]=="reader" && profile[1]=="3" && profile[2]=="74");
                Require(!PanelLanguage.English && PanelLanguage.KeyboardLayout=="tr:f");
                Require(!FirstRun.Enabled(0) && FirstRun.Enabled(1));
                Require(PanelLanguage.T("İlk kurulum sihirbazını yeniden çalıştır")=="İlk kurulum sihirbazını yeniden çalıştır");
                break;
            case "write":
                Require(PanelLanguage.English && PanelLanguage.KeyboardLayout=="us");
                Require(PanelSettings.Read("DesktopCpus.txt")=="3");
                Require(PanelSettings.Read("Startup.txt").StartsWith("reader"));
                Require(FirstRun.Enabled(0));
                Require(FirstRun.Save(true,true,false));
                Require(PanelSettings.Write(PanelSettings.Support(user),"1"));
                Require(PanelSettings.Write("Audio-reader.txt","62,45"));
                break;
            case "read":
                Require(PanelLanguage.T("İlk kurulum sihirbazını yeniden çalıştır")=="Run setup wizard again");
                Require(PanelLanguage.English && PanelLanguage.KeyboardLayout=="us");
                Require(FirstRun.Enabled(1) && !FirstRun.Enabled(2));
                Require(PanelSettings.Launch(user)=="AM_HIDE_SUPPORT=1 ");
                Require(PanelSettings.Launch("someone")=="");
                Require(Audio.RestoreCommands(PanelSettings.Read("Audio-reader.txt")).Contains("62%"));
                Require(Audio.RestoreCommands("151,0;echo x")=="");
                Require(!Audio.RestoreCommands("34,46").Contains("mute"));
                Require(PanelSettings.Write(PanelSettings.Support(user),"0"));
                break;
            case "fresh":
                Require(!FirstRun.Enabled(1));
                Require(PanelSettings.Launch(user)=="");
                Require(PanelSettings.Read("Startup.txt")=="");
                break;
            case "cleared":Require(PanelSettings.Launch(user)=="");break;
        }
        Console.WriteLine("PASS "+args[0]);
    }
}''',encoding='utf8')
    exe=d/'Test.exe'
    sp.run([str(csc),'/nologo','/main:PreferenceTest','/define:PUBLIC_RELEASE','/reference:System.Web.Extensions.dll','/reference:System.Management.dll','/platform:x64','/codepage:65001','/out:'+str(exe),str(test),*map(str,[root/(n+'.cs') for n in ('FirstRun','PanelSettings','PanelLanguage','Account','Audio','Hardware','Wizard','Keyboard','Desktop','DualBoot','Navigation','Playback','Announce','ReaderExtras','PanelUpdate','WslSetup','ClipboardBridge')])],check=True)
    for item in ['Installed','Portable']:
        folder=d/item
        folder.mkdir()
        shutil.copy(exe,folder)
        proc=folder/exe.name
        sp.run([proc,'fresh'],check=True)
        for n,v in [('Startup','reader\n5\n71\n12\n71'),('PanelLanguage','en\nus'),('Accessibility','100'),('DesktopCpus','3')]:
            (folder/(n+'.txt')).write_text(v)
        sp.run([proc,'write'],check=True)
        for f in folder.glob('*.txt'):f.unlink()
        sp.run([proc,'read'],check=True)
        sp.run([proc,'cleared'],check=True)
        assert not list((folder/'Settings').glob('*.tmp'))

        config=folder/'Settings'
        def setpref(name,text):
            (config/(name+'.txt')).write_text(text,encoding='utf8')
        setpref('PanelLanguage','tr\ntr:f')
        setpref('Accessibility','010')
        setpref('Startup','reader\n3\n74\n12\n71')
        sp.run([proc,'custom'],check=True)
        for k,v in [('Startup','reader\n5\n71\n5\n71'),('Startup','root\n5\n71\n12\n71'),('Accessibility','0'),('PanelLanguage','en\nunknown'),('Startup','')]:
            path=config/(k+'.txt')
            old=path.read_bytes()
            setpref(k,v)
            sp.run([proc,'invalid'],check=True)
            path.write_bytes(old)
