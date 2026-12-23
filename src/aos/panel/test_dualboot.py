from pathlib import Path
import subprocess as sp
import os,tempfile

root=Path(__file__).resolve().parent
csc=Path(os.environ['windir'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
with tempfile.TemporaryDirectory() as tmp:
    test=Path(tmp)/'Check.cs'
    exe=test.with_suffix('.exe')
    test.write_text(r'''using System;
class Check {
    static void Assert(bool value){if(!value)throw new Exception("Unexpected result");}
    [STAThread] static void Main(){
        string good="C|1|1|0|0|214748364800|161061273600|0";
        foreach(bool en in new[]{true,false}){
            PanelLanguage.English=en;
            var d=DualBoot.Disk.Parse(good);
            Assert(d.Report(150,true,false).StartsWith(en?"Plan only":"Yalnızca plan"));
            Assert(d.Report(150,false,true).StartsWith(en?"Stop":"Durun"));
            var secure=DualBoot.Disk.Parse(good.Replace("|0|0|","|1|0|"));
            string report=secure.Report(150,true,false);
            Assert(report.StartsWith(en?"Plan only":"Yalnızca plan"));
            Assert(report.Contains("Microsoft") && report.Contains("Debian") && report.Contains("shim"));
            Assert(report.Contains(en?"live USB":"canlı USB"));
            Assert(secure.Report(150,false,true).StartsWith(en?"Stop":"Durun"));
            foreach(string state in new[]{"1","?"})
                Assert(DualBoot.Disk.Parse(good.Replace("|0|0|","|1|"+state+"|")).Report(150,true,true).StartsWith(en?"Stop":"Durun"));
            foreach(string s in new[]{"",good.Replace("C|1|1","C|1|0"),good.Replace("|0|0|","|?|0|"),good.Replace("|0|0|","|2|0|"),good.Replace("|0|0|","|0|?|"),good.Replace("161061273600","161061273599")}){
                Assert(DualBoot.Disk.Parse(s).Report(150,true,true).StartsWith(en?"Stop":"Durun"));
            }
            d=DualBoot.Disk.Parse(good.Replace("|0|0|","|0|1|"));
            Assert(d.Report(150,true,false).StartsWith(en?"Stop":"Durun"));
            Assert(d.Report(150,true,true).StartsWith(en?"Stop":"Durun"));
            Assert(DualBoot.Disk.Parse(good).Report(31,true,true).StartsWith(en?"Stop":"Durun"));
            Assert(DualBoot.Disk.Parse(good).Report(32,true,true).StartsWith(en?"Plan only":"Yalnızca plan"));
            Assert(DualBoot.Disk.Parse(good.Replace("161061273600|0","0|161061273600")).Report(150,true,false).StartsWith(en?"Plan only":"Yalnızca plan"));
            using(var f=new DualBoot()){Assert(f.CancelButton!=null);}
        }
        PanelLanguage.English=true;
        Console.WriteLine(DualBoot.Scan().Report(150,false,false));
    }
}''',encoding='utf8')
    sp.run([csc,'/nologo','/platform:x64','/define:PUBLIC_RELEASE','/codepage:65001','/out:'+str(exe),test,root/'DualBoot.cs',root/'Account.cs',root/'PanelSettings.cs',root/'PanelLanguage.cs'],check=True)
    sp.run([exe],check=True)
