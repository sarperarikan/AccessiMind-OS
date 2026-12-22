using System;
using System.ComponentModel;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.Management;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

internal static class WslSetup {
    internal enum Step { Ready, Unsupported, Firmware, EnableWsl, Install, Platform, Update, Config, Restart, Unknown, Convert, Other }
    internal sealed class Facts {
        public int Build;
        public bool X64, HasExe, Inbox, Disabled, TimedOut, Foreign, V1;
        public bool? Platform, Hypervisor, Firmware;
        public string Version="";
        public int ExitCode=-1;
    }
    internal const string Distribution="AccessiMind-OS";
    static string T(string tr,string en){return PanelLanguage.English?en:tr;}
    static string SystemFile(string file){return Path.Combine(Environment.SystemDirectory,file);}
    internal static Step Decide(Facts f){
        if(!f.X64 || f.Build<19044)return Step.Unsupported;
        if(f.Foreign)return Step.Other;
        if(f.Disabled)return Step.Config;
        if(f.Hypervisor==false && f.Firmware==false)return Step.Firmware;
        if(!f.HasExe)return Step.EnableWsl;
        if(f.TimedOut)return Step.Unknown;
        string text=f.Version.Replace("\0","");
        if(f.ExitCode!=0 || String.IsNullOrWhiteSpace(text)){
            if(f.Inbox && f.Platform==false)return Step.Platform;
            return f.Inbox?Step.Update:Step.Install;
        }
        if(!Regex.IsMatch(text,@"(?im)^\s*WSL(?!g)[^\r\n]*?\d+\.\d+"))return Step.Unknown;
        if(f.Platform==false)return Step.Platform;
        if(!Regex.IsMatch(text,@"(?im)^\s*WSLg[^\r\n\d]*[1-9]\d*\.\d+"))return Step.Update;
        if(f.Hypervisor==false)return Step.Restart;
        if(f.V1)return Step.Convert;
        return Step.Ready;
    }
    static bool? ReadFlag(string query,string field,int enabled){
        try{
            using(var search=new ManagementObjectSearcher(query)){
                search.Options.Timeout=TimeSpan.FromSeconds(5);
                using(var values=search.Get()){
                    foreach(ManagementObject item in values){
                        if(item[field]!=null)return Convert.ToInt32(item[field])==enabled;
                    }
                }
            }
        }catch(ManagementException){}catch(UnauthorizedAccessException){}catch(System.Runtime.InteropServices.COMException){}
        return null;
    }
    internal static Facts Inspect(){
        var f=new Facts();
        f.X64=Environment.Is64BitProcess && String.Equals(Environment.GetEnvironmentVariable("PROCESSOR_ARCHITECTURE"),"AMD64",StringComparison.OrdinalIgnoreCase);
        int.TryParse(Convert.ToString(Registry.GetValue(@"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Windows NT\CurrentVersion","CurrentBuildNumber","")),out f.Build);
        if(!f.X64 || f.Build<19044)return f;
        using(var root=Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Lxss")){
            if(root!=null)foreach(string name in root.GetSubKeyNames()){
                using(var sub=root.OpenSubKey(name)){
                    if(sub==null || !String.Equals(sub.GetValue("DistributionName") as string,Distribution,StringComparison.OrdinalIgnoreCase))continue;
                    string disk=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"System");
                    string location=Convert.ToString(sub.GetValue("BasePath")).Replace(@"\\?\","").TrimEnd('\\');
                    f.Foreign=!String.Equals(location,disk,StringComparison.OrdinalIgnoreCase);
                    f.V1=Convert.ToInt32(sub.GetValue("Version",0))==1;
                }
            }
        }
        var config=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile),".wslconfig");
        if(File.Exists(config))foreach(string line in File.ReadLines(config)){
            if(Regex.IsMatch(line,@"(?i)^\s*guiApplications\s*=\s*false\s*(?:[#;].*)?$"))f.Disabled=true;
        }
        f.Hypervisor=ReadFlag("SELECT HypervisorPresent FROM Win32_ComputerSystem","HypervisorPresent",1);
        if(f.Hypervisor==false)f.Firmware=ReadFlag("SELECT VirtualizationFirmwareEnabled FROM Win32_Processor","VirtualizationFirmwareEnabled",1);
        f.Platform=ReadFlag("SELECT InstallState FROM Win32_OptionalFeature WHERE Name='VirtualMachinePlatform'","InstallState",1);
        if(!f.Platform.HasValue && f.Hypervisor==false){
            using(var compute=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\vmcompute")){
                if(compute==null)f.Platform=false;
            }
        }
        string path=SystemFile("wsl.exe");
        using(var legacy=Registry.LocalMachine.OpenSubKey(@"SYSTEM\CurrentControlSet\Services\LxssManager")){
            f.Inbox=legacy!=null;
        }
        f.HasExe=File.Exists(path);
        if(!f.HasExe)return f;
        using(var p=Process.Start(new ProcessStartInfo(path,"--version"){
            WorkingDirectory=Environment.SystemDirectory,UseShellExecute=false,CreateNoWindow=true,
            RedirectStandardInput=true,RedirectStandardOutput=true,RedirectStandardError=true
        })){
            p.StandardInput.Close();
            var output=p.StandardOutput.ReadToEndAsync();
            var error=p.StandardError.ReadToEndAsync();
            if(!p.WaitForExit(12000)){
                f.TimedOut=true;
                try{p.Kill();}catch(InvalidOperationException){}
                return f;
            }
            if(!Task.WaitAll(new Task[]{output,error},2000)){f.TimedOut=true;return f;}
            f.Version=output.Result;
            f.ExitCode=p.ExitCode;
        }
        return f;
    }
    internal static ProcessStartInfo Command(Step s){
        string app="wsl.exe",args;
        switch(s){
            case Step.EnableWsl:case Step.Platform:
                app="dism.exe";
                args="/online /enable-feature /featurename:"+(s==Step.Platform?"VirtualMachinePlatform":"Microsoft-Windows-Subsystem-Linux")+" /all /norestart";
                break;
            case Step.Install:args="--install --no-distribution";break;
            case Step.Update:args="--update";break;
            case Step.Convert:args="--set-version "+Distribution+" 2";break;
            default:return null;
        }
        return new ProcessStartInfo(SystemFile(app),args){
            WorkingDirectory=Environment.SystemDirectory,UseShellExecute=true,
            Verb=s==Step.Convert?"":"runas",WindowStyle=ProcessWindowStyle.Normal
        };
    }
    static string Explain(Step s){
        switch(s){
            case Step.Unsupported:return T("Bu uygulama Intel veya AMD x64 işlemci ve Windows 10 derleme 19044 veya üstünü ya da Windows 11 gerektirir.","Use Windows 10 build 19044 or later, or Windows 11, on Intel or AMD x64.");
            case Step.Firmware:return T("Donanım sanallaştırması kapalı. UEFI ayarlarında Intel VT-x veya AMD SVM seçeneğini etkinleştirin ve Windows’u yeniden başlatın.","Hardware virtualization is off. Enable Intel VT-x or AMD SVM in UEFI and restart Windows.");
            case Step.EnableWsl:return T("Windows’ta WSL komutu bulunamadı. WSL bileşeni etkinleştirilecek. Yeniden başlatma gerekebilir.","The WSL command is missing. Windows will enable the WSL feature. A restart may be needed.");
            case Step.Install:return T("WSL hazır değil. Microsoft’tan WSL indirilecek ve WSL 2 bileşenleri kurulacak. Ek Linux dağıtımı kurulmayacak. İnternet bağlantısı ve yeniden başlatma gerekebilir.","WSL is not ready. Windows will download WSL from Microsoft and install WSL 2 components without an extra Linux distribution. Internet access and a restart may be needed.");
            case Step.Platform:return T("WSL 2 için Sanal Makine Platformu etkinleştirilecek. Windows’u yeniden başlatmanız gerekebilir.","Windows will enable Virtual Machine Platform for WSL 2. You may need to restart Windows.");
            case Step.Update:return T("Grafik masaüstü için WSLg eksik veya eski. WSL Microsoft üzerinden güncellenecek. İnternet bağlantısı gerekir.","WSLg is missing or outdated. WSL will be updated from Microsoft. Internet access is required.");
            case Step.Config:return T("Kullanıcı klasörünüzdeki .wslconfig dosyasında guiApplications=false ayarı var. Grafik uygulamalarını etkinleştirin ve Windows’u yeniden başlatın.","Your .wslconfig sets guiApplications=false. Enable GUI applications and restart Windows.");
            case Step.Restart:return T("Windows hipervizörü çalışmıyor. Çalışmalarınızı kaydedip Windows’u yeniden başlatın. Sorun sürerse sanallaştırma ayarlarını kontrol edin.","The Windows hypervisor is not running. Save your work and restart Windows. If this persists, check virtualization settings.");
            case Step.Convert:return T("Bu klasörün AccessiMind sistemi WSL 1 kullanıyor. Önce dosyalarınızı yedekleyin ve Linux çalışmalarınızı kapatın. Dönüştürme zaman ve ek disk alanı gerektirir. Yalnız bu dağıtım WSL 2’ye dönüştürülecek.","This folder’s AccessiMind system uses WSL 1. Back up your files and close Linux applications first. Conversion needs extra disk space and time. Only this distribution will be converted to WSL 2.");
            case Step.Other:return T("Bu sürüm başka bir klasörde kayıtlı. Kayıtlı uygulama klasöründen açın. Linux diskine dokunulmadı.","This edition is registered in another folder. Open the original copy. Its Linux disk was left untouched.");
            default:return T("WSL sürümü doğrulanamadı. Windows Update’i ve WSL durumunu denetleyip yeniden deneyin.","Could not verify the WSL version. Check Windows Update and WSL status, then try again.");
        }
    }
    static bool Prompt(Form owner,Step s,string note,bool retry){
        using(var dlg=new Form{Text="AccessiMind OS • WSL 2",StartPosition=FormStartPosition.CenterParent,MinimizeBox=false,MaximizeBox=false,ClientSize=new Size(600,310),MinimumSize=new Size(430,320),AutoScaleMode=AutoScaleMode.Font}){
            var info=new TextBox{Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill,TabIndex=0};
            var row=new FlowLayoutPanel{Dock=DockStyle.Bottom,AutoSize=true,TabIndex=1};
            var go=new Button{AutoSize=true,DialogResult=DialogResult.OK};
            var later=new Button{AutoSize=true,DialogResult=DialogResult.Cancel};
            var wifi=new Button{AutoSize=true};
            var language=new Button{AutoSize=true};
            row.Controls.AddRange(new Control[]{go,wifi,language,later});
            dlg.Padding=new Padding(14);dlg.Controls.Add(info);dlg.Controls.Add(row);
            dlg.CancelButton=later;
            Action refresh=()=>{
                info.AccessibleName=T("Windows hazırlığı","Windows prerequisites");
                info.Text=note+Explain(s)+(retry || Command(s)==null || s==Step.Convert?"":T("\r\nWindows yönetici izni isteyecek. Bilgisayar otomatik yeniden başlatılmayacak.","\r\nWindows will ask for administrator permission. Your computer will not restart automatically."));
                go.Text=retry || Command(s)==null?T("Yeniden &denetle","&Check again"):
                    s==Step.Convert?T("WSL 2’ye &dönüştür","&Convert to WSL 2"):
                    s==Step.Update?T("&Güncelle","&Update"):
                    s==Step.Platform || s==Step.EnableWsl?T("&Etkinleştir","&Enable"):T("&Kur","&Install");
                later.Text=T("&Daha sonra","&Later");wifi.Text=T("&Wi-Fi ayarları","&Wi-Fi settings");
                language.Text=T("English","Türkçe");info.Select(0,0);info.Focus();
            };
            language.Click+=(o,e)=>{PanelLanguage.English=!PanelLanguage.English;note="";refresh();};
            wifi.Click+=(o,e)=>{try{Process.Start("ms-settings:network-wifi");}catch(Exception){MessageBox.Show(dlg,T("Windows ağ ayarlarını açın.","Open Windows network settings."));}};
            dlg.Shown+=(o,e)=>{refresh();Announce.Say(info.Text);};
            refresh();
            return dlg.ShowDialog(owner)==DialogResult.OK;
        }
    }
    internal static Task<bool> Ensure(Form owner,Action<string> report){
        return Prepare(()=>Task.Run(()=>Decide(Inspect())),(s,n,r)=>Prompt(owner,s,n,r),
            action=>Task.Run(()=>{
                using(var p=Process.Start(action)){
                    if(p==null)return -1;
                    p.WaitForExit();return p.ExitCode;
                }
            }),report,msg=>MessageBox.Show(owner,msg,"AccessiMind OS",MessageBoxButtons.OK,MessageBoxIcon.Information));
    }
    internal static async Task<bool> Prepare(Func<Task<Step>> inspect,Func<Step,string,bool,bool> ask,
        Func<ProcessStartInfo,Task<int>> execute,Action<string> report,Action<string> inform){
        string note="";
        bool retry=false;
        for(;;){
            Step step;
            try{step=await inspect();}catch(Exception){step=Step.Unknown;}
            if(step==Step.Ready)return true;
            var action=Command(step);
            if(!ask(step,note,retry))return false;
            note="";
            if(retry || action==null){retry=false;continue;}
            report(T("Windows bileşenleri hazırlanıyor. Lütfen işlem tamamlanana kadar bekleyin.","Preparing Windows components. Please wait for the process to finish."));
            int code;
            try{
                code=await execute(action);
            }catch(Win32Exception ex){
                note=ex.NativeErrorCode==1223?T("Yönetici izni verilmedi. ","Administrator permission was declined. "):T("Komut başlatılamadı. ","Could not start the command. ");
                report(note);retry=true;continue;
            }
            if(code==3010 || code==1641){
                var msg=T("Çalışmalarınızı kaydedin. Windows’u yeniden başlatıp AccessiMind OS’u tekrar açın.","Save your work. Restart Windows and reopen AccessiMind OS.");
                report(msg);inform(msg);return false;
            }
            if(code!=0){
                note=T("İşlem tamamlanamadı. İnternet bağlantınızı ve Windows Update’i denetleyin. Hata ","Operation failed. Check your connection and Windows Update. Error ")+"0x"+code.ToString("X8")+"\r\n";
                report(note);retry=true;continue;
            }
            report(T("WSL 2 yeniden denetleniyor.","Checking WSL 2 again."));
            Step after;
            try{after=await inspect();}catch(Exception){after=Step.Unknown;}
            if(after==Step.Ready)return true;
            if(after==step || after==Step.Restart){
                var msg=T("Windows işlemi tamamladı ancak WSL 2 henüz hazır değil. Çalışmalarınızı kaydedip Windows’u yeniden başlatın, ardından AccessiMind OS’u açın.","Windows finished the operation but WSL 2 is not ready. Save your work, restart Windows and reopen AccessiMind OS.");
                report(msg);inform(msg);return false;
            }
        }
    }
}
