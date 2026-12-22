using System;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Windows.Forms;
class TestWsl {
    static int count;
    static WslSetup.Facts Good(){
        return new WslSetup.Facts{Build=22631,X64=true,HasExe=true,Platform=true,Hypervisor=true,ExitCode=0,Version="WSL sürümü: 2.6.3.0\r\nWSLg sürümü: 1.0.71"};
    }
    static void Check(bool ok,string name){
        if(!ok)throw new Exception(name);
        Console.WriteLine("PASS "+name);count++;
    }
    static void Case(Action<WslSetup.Facts> change,WslSetup.Step expected){
        var f=Good(); change(f);Check(WslSetup.Decide(f)==expected,expected.ToString());
    }
    [STAThread] static void Main(){
        Case(f=>{},WslSetup.Step.Ready);
        Case(f=>f.Build=19043,WslSetup.Step.Unsupported);
        Case(f=>f.HasExe=false,WslSetup.Step.EnableWsl);
        Case(f=>f.Version="",WslSetup.Step.Install);
        Case(f=>{f.Inbox=true;f.ExitCode=1;},WslSetup.Step.Update);
        Case(f=>f.Platform=false,WslSetup.Step.Platform);
        Case(f=>{f.Hypervisor=false;f.Firmware=false;},WslSetup.Step.Firmware);
        Case(f=>f.Hypervisor=false,WslSetup.Step.Restart);
        Case(f=>f.Disabled=true,WslSetup.Step.Config);
        Case(f=>f.Version="WSL: 1.2.0",WslSetup.Step.Update);
        Case(f=>f.Version="WSL版本: 2.1.0\nWSLg版本: 1.0.71",WslSetup.Step.Ready);
        Case(f=>f.Version=String.Join("\0",f.Version.ToCharArray()),WslSetup.Step.Ready);
        Case(f=>f.Version="WSL version: 2.6.0\nWSLg version: 0.0.0",WslSetup.Step.Update);
        Case(f=>f.Version="WSLg version: 1.0",WslSetup.Step.Unknown);
        Case(f=>f.TimedOut=true,WslSetup.Step.Unknown);
        Case(f=>f.V1=true,WslSetup.Step.Convert);
        Case(f=>{f.V1=true;f.Foreign=true;},WslSetup.Step.Other);
        Check(WslSetup.Command(WslSetup.Step.Other)==null,"other registration protected");
        Check(WslSetup.Command(WslSetup.Step.Platform).Arguments.EndsWith("/norestart"),"no forced restart");
        Check(WslSetup.Command(WslSetup.Step.Install).Arguments=="--install --no-distribution","no extra distribution");
        Check(WslSetup.Command(WslSetup.Step.Convert).Arguments=="--set-version "+WslSetup.Distribution+" 2","scoped conversion");
        Check(WslSetup.Command(WslSetup.Step.Update).Verb=="runas","Windows UAC");
        int calls=0, prompts=0;
        string message="";
        Action<string> info=x=>message=x;
        Func<Task<WslSetup.Step>> missing=()=>Task.FromResult(WslSetup.Step.Install);
        Func<WslSetup.Step,string,bool,bool> yes=(s,n,r)=>{prompts++;return !r;};
        Check(!WslSetup.Prepare(missing,(s,n,r)=>false,a=>{calls++;return Task.FromResult(0);},info,info).Result && calls==0,"defer");
        Check(!WslSetup.Prepare(missing,yes,a=>{calls++;throw new System.ComponentModel.Win32Exception(1223);},info,info).Result && calls==1 && message.Length>0,"UAC decline");
        Check(!WslSetup.Prepare(missing,yes,a=>Task.FromResult(3010),info,info).Result && message.Contains("Windows"),"reboot required");
        Check(!WslSetup.Prepare(missing,yes,a=>Task.FromResult(5),info,info).Result && message.Contains("00000005"),"failed install");
        Check(!WslSetup.Prepare(missing,yes,a=>Task.FromResult(0),info,info).Result,"pending reboot after success");
        int stages=0;
        Check(WslSetup.Prepare(()=>Task.FromResult(stages++==0?WslSetup.Step.Install:WslSetup.Step.Ready),yes,a=>Task.FromResult(0),info,info).Result,"continue after recheck");
        Check(WslSetup.Prepare(()=>Task.FromResult(WslSetup.Step.Ready),(s,n,r)=>{throw new Exception();},a=>{throw new Exception();},info,info).Result,"no changes when ready");
        Console.WriteLine(count+" passed");
        var facts=WslSetup.Inspect();
        Console.WriteLine("Host check "+WslSetup.Decide(facts)+" Build="+facts.Build+" Platform="+facts.Platform+" Hypervisor="+facts.Hypervisor+" WslExit="+facts.ExitCode);
    }
}
