using System;
using System.Text;
using System.IO;
using System.Windows.Forms;
using System.Drawing;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Runtime.InteropServices;

class Desktop : Form {
    [DllImport("user32.dll")] static extern bool RegisterHotKey(IntPtr h,int id,uint m,uint k);
    [DllImport("user32.dll")] static extern bool UnregisterHotKey(IntPtr h,int id);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr w);
    [DllImport("user32.dll")] static extern bool SetForegroundWindow(IntPtr h);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool ShowWindowAsync(IntPtr h,int mode);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder s,int size);
    delegate bool Visit(IntPtr h, IntPtr arg);
    [DllImport("user32.dll")] static extern bool EnumWindows(Visit v, IntPtr arg);
    static readonly string root=AppDomain.CurrentDomain.BaseDirectory;
    static readonly string sys=Environment.SystemDirectory;
    string user="reader";
    uint entryMods=5,entryKey=71;
    int generation;
    bool transferring;
    static string Label(uint mods,uint key){
        return (mods==5?"Alt+Shift":mods==12?"Windows+Shift":mods==3?"Ctrl+Alt":"Ctrl+Shift")+"+"+(char)key;
    }
    string Entry{get{return Label(entryMods,entryKey);}}
    string ExitChord{get{return Label(keyboard.ExitMods,keyboard.ExitKey);}}
    string guest{get{return "-d AccessiMind-OS --cd / -u "+user+" -e ";}}
    const string Prefs="Startup.txt";
    static bool ValidChord(uint m,uint key){
        return (m==5||m==12||m==6||m==3) && key>=65 && key<=90 && !(m==12 && (key==76||key==83));
    }
    // Startup.txt is the commit record. Older panels already wrote it last.
    internal static string[] StartupProfile(){
        var fields=PanelSettings.Lines(Prefs);
        var language=PanelSettings.Lines("PanelLanguage.txt");
        var bits=PanelSettings.Read("Accessibility.txt").Trim();
        uint a,b,c,d;
        if(fields.Length!=5 || !Account.Valid(fields[0]) || !uint.TryParse(fields[1],out a)
            || !uint.TryParse(fields[2],out b) || !uint.TryParse(fields[3],out c) || !uint.TryParse(fields[4],out d)
            || !ValidChord(a,b) || !ValidChord(c,d) || (a==c && b==d)
            || language.Length!=2 || (language[0]!="en" && language[0]!="tr")
            || (language[1]!="tr" && language[1]!="tr:f" && language[1]!="us")
            || bits.Length!=3 || bits.Trim('0','1').Length!=0)return null;
        return fields;
    }
    bool LoadPrefs(){
        var fields=StartupProfile();
        if(fields==null)return false;
        user=fields[0];entryMods=uint.Parse(fields[1]);entryKey=uint.Parse(fields[2]);
        keyboard.ExitMods=uint.Parse(fields[3]);keyboard.ExitKey=uint.Parse(fields[4]);
        return true;
    }
    void SavePrefs(){
        try{
            if(!PanelSettings.Write(Prefs,String.Join(Environment.NewLine,new[]{user,entryMods.ToString(),entryKey.ToString(),keyboard.ExitMods.ToString(),keyboard.ExitKey.ToString()})))throw new IOException();
        }catch(Exception){Status(PanelLanguage.T("Tercihler kaydedilemedi. Yalnızca bu oturumda geçerli."));}
    }
    const string SetupArgs="-NoLogo -NoProfile -NonInteractive -ExecutionPolicy RemoteSigned -File ";
    string Setup{get{return SetupArgs+"\""+root+"Start.ps1\"";}}
    Wizard pendingWizard;
    bool Available(uint mods,uint key){
        if(hotkey && entryMods==mods && entryKey==key)return true;
        if(!RegisterHotKey(Handle,2,0x4000|mods,key))return false;
        UnregisterHotKey(Handle,2);
        return true;
    }
    async Task<Wizard> SelectSettings(){
        Hardware.PendingFolder=null;
        var scan=await Run(Setup+" -ScanOnly",true);
        if(String.IsNullOrWhiteSpace(scan))throw new Exception(PanelLanguage.T("Donanım taraması tamamlanamadı."));
        bool english=PanelLanguage.English;
        for(;;){
            var wizard=new Wizard(scan,user,entryMods,entryKey,keyboard.ExitMods,keyboard.ExitKey);
            if(wizard.ShowDialog(this)!=DialogResult.OK){
                wizard.Dispose();Hardware.PendingFolder=null;
                PanelLanguage.English=english;
                return null;
            }
            if(Available(wizard.EntryMods,wizard.EntryKey))return wizard;
            MessageBox.Show(this,Label(wizard.EntryMods,wizard.EntryKey)+PanelLanguage.T(" Windows’ta kullanılıyor. Başka geçiş tuşu seçin."),Text);
            wizard.Dispose();
            PanelLanguage.English=english;
            Hardware.PendingFolder=null;
        }
    }
    async Task RunWizard(){
        if(starting || stopping || storeRunning)return;
        if(!ready){StartSession(true);return;}
        bool english=PanelLanguage.English;
        var wizard=await SelectSettings();
        if(wizard==null)return;
        if(ready && !starting && !stopping && !storeRunning){
            pendingWizard=wizard;
            Power(true,false);
            if(restarting)return;
            pendingWizard=null;
        }
        wizard.Dispose();
        PanelLanguage.English=english;
        Hardware.PendingFolder=null;
    }
    async Task<bool> Configure(bool force){
        var wizard=pendingWizard;
        pendingWizard=null;
        if(wizard==null){
            bool saved=LoadPrefs();
            if(!force && saved && !Available(entryMods,entryKey)){
                MessageBox.Show(this,Entry+PanelLanguage.T(" Windows’ta kullanılıyor. Başka geçiş tuşu seçin."),Text);
                force=true;
            }
            if(force || !saved){
                wizard=await SelectSettings();
                if(wizard==null)return false;
            }
        }
        using(wizard){
            string password=null;
            if(wizard!=null){
                PanelLanguage.KeyboardLayout=wizard.KeyboardLayout;
                entryKey=wizard.EntryKey;entryMods=wizard.EntryMods;
                keyboard.ExitMods=wizard.ExitMods;keyboard.ExitKey=wizard.ExitKey;
                user=wizard.UserName;
                password=wizard.Password;
            }
            ApplyLanguage();
            try{
                launchArgs=await Run(Setup,true);
                if(!System.Text.RegularExpressions.Regex.IsMatch(launchArgs,@"^\d+ \d+ (low|balanced|high)$"))throw new Exception(PanelLanguage.T("Profil alınamadı."));
                await Account.Prepare(user,password);
            }finally{password=null;}
            await Run(guest+"sh -c \"if test -x /usr/bin/accessimind-language; then /usr/bin/accessimind-language "+(PanelLanguage.English?"en":"tr")+"; fi\"");
#if !PUBLIC_RELEASE
            await Personal.Install(user);
#else
            try{await ReaderExtras.Install(user);}
            catch(Exception){Status(PanelLanguage.English?"Reader extensions could not be installed.":"Okuyucu eklentileri kurulamadı.");}
#endif
            await Hardware.MountPending();
            Audio.User=user;
            if(wizard!=null){
                bool languageSaved=PanelLanguage.Save(this);
                bool accessSaved=wizard.SaveAccessibility();
                if(languageSaved && accessSaved)SavePrefs();
            }
            focus.Text=PanelLanguage.T("Linux masaüstü (")+Entry+")";
            return true;
        }
    }
    string launchArgs;
    // Also support installed 1.3 Linux images that initially set the layout to tr.
    const string ApplyLayout = @"import subprocess as sp, sys
layout, variant = {'tr':('tr',''), 'tr:f':('tr','f'), 'us':('us','')}[sys.argv[1]]
sp.run(['setxkbmap','-layout',layout,'-variant',variant], check=True)
current = dict(line.split(':',1) for line in sp.check_output(['setxkbmap','-query'], text=True).splitlines() if ':' in line)
if current.get('layout','').strip()!=layout or current.get('variant','').strip()!=variant:
    sys.exit(1)";
    async Task SetKeyboardLayout(){
        await Run(guest+"env DISPLAY=:75 XAUTHORITY=/home/"+user+
            "/.cache/accessimind-os/Xauthority /usr/bin/python3 -I -c \""+ApplyLayout.Replace("\r","")+"\" "+PanelLanguage.KeyboardLayout);
    }
    const string share="-d AccessiMind-OS --cd / -u root -e /usr/local/sbin/am-share optional ";
    const string driveHelper="-d AccessiMind-OS --cd / -u root -e /usr/local/sbin/am-drive ";
    TextBox log=new TextBox{AccessibleName="Oturum durumu",ReadOnly=true,Multiline=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Top,Height=135};
    FlowLayoutPanel controls=new FlowLayoutPanel{Dock=DockStyle.Fill,AutoScroll=true,Padding=new Padding(8)};
    bool ready,hotkey,busy,starting=true,closing;
    Navigation navigation;
    protected override bool ProcessCmdKey(ref Message msg,Keys key){
        if(navigation!=null && navigation.Key(key))return true;
        return base.ProcessCmdKey(ref msg,key);
    }
    Button focus;
    StreamWriter commands;
    [DllImport("user32.dll")] static extern short GetAsyncKeyState(int key);
    bool EntryHeld(){return GetAsyncKeyState(16)<0 || GetAsyncKeyState(18)<0 || GetAsyncKeyState((int)entryKey)<0 || GetAsyncKeyState(17)<0 || GetAsyncKeyState(91)<0 || GetAsyncKeyState(92)<0;}
    volatile bool failed;
    Task pump;
    Keyboard keyboard;
    TouchRelay touch;
    System.Collections.Concurrent.BlockingCollection<string> queue;
    bool restarting,stopping,heard;
    Playback playback;
    Button power,report,setupWizard,dualBoot;
    void Speak(string message){Status(message);Announce.Say(message);}
    void Power(bool restart,bool exit){
        if(!ready || stopping || starting || storeRunning)return;
        var prompt=restart?PanelLanguage.T("Linux masaüstü yeniden başlatılsın mı?"):PanelLanguage.T("Linux masaüstü kapatılsın mı?");
        if(MessageBox.Show(this,prompt+PanelLanguage.T(" Kaydedilmemiş Linux çalışmaları kaybolabilir."),Text,MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
        stopping=true;restarting=restart;closing=exit;
        keyboard.WatchPointer(null);keyboard.Stop(false);controls.Enabled=false;
        Speak(restart?PanelLanguage.T("Linux yeniden başlatılıyor."):PanelLanguage.T("Linux kapatılıyor."));
        WriteCommand("stop");
    }
    Button supportProject;
    void Mode(bool active){
        controls.Enabled=true;
        foreach(Control c in controls.Controls)c.Enabled=active || c==power || c==dualBoot || c==setupWizard || c==report || c==supportProject;
        power.Text=active?PanelLanguage.T("Linux’u &kapat"):PanelLanguage.T("Linux’u &başlat");
    }
    void WriteCommand(string key){
        if(queue.IsAddingCompleted || failed)return;
        if(key=="release"){string pending;while(queue.TryTake(out pending)){if(pending.StartsWith("store-result ") || pending.StartsWith("hardware-result ")){queue.TryAdd(pending);break;}if(pending=="stop"){queue.TryAdd("stop");return;}}}
        if(queue.TryAdd(key))return;
        string discarded;
        while(queue.TryTake(out discarded)){}
        queue.TryAdd(key=="stop"?"stop":"release");
        BeginInvoke(new Action(()=>keyboard.Stop(true)));
    }
    bool storeRunning;
    void OpenComputer(){
        var explorer=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"explorer.exe");
        using(Process.Start(new ProcessStartInfo(explorer,"shell:MyComputerFolder"){UseShellExecute=false})){}
        Status(PanelLanguage.English?"This PC opened in Windows.":"Windows’ta Bu Bilgisayar açıldı.");
    }
    // Keep at most one outstanding probe per letter, even if a device stops responding.
    readonly Task<object>[] probes=new Task<object>[26];
    static object ProbeDrive(char letter){
        try{
            var drive=new DriveInfo(letter+@":\");
            var type=drive.DriveType;
            if((type!=DriveType.Fixed && type!=DriveType.Removable) || !drive.IsReady)return null;
            return new {letter=letter.ToString(),label=drive.VolumeLabel,total=drive.TotalSize,free=drive.AvailableFreeSpace};
        }catch(IOException){return null;}
        catch(UnauthorizedAccessException){return null;}
        catch(System.Security.SecurityException){return null;}
    }
    async Task<string> DriveRequest(string request){
        bool listing=request=="drives";
        var tasks=new System.Collections.Generic.List<Task<object>>();
        foreach(var rootPath in Environment.GetLogicalDrives()){
            char letter=rootPath[0];
            if(letter<'A' || letter>'Z' || (!listing && request!="mount"+letter))continue;
            int i=letter-'A';
            if(probes[i]==null || probes[i].IsCompleted)probes[i]=Task.Run(()=>ProbeDrive(letter));
            tasks.Add(probes[i]);
        }
        await Task.WhenAny(Task.WhenAll(tasks),Task.Delay(2000));
        var rows=new System.Collections.Generic.List<object>();
        foreach(var probe in tasks){
            if(probe.Status==TaskStatus.RanToCompletion && probe.Result!=null)rows.Add(probe.Result);
        }
        if(!listing)return rows.Count==1?request[5].ToString():null;
        var json=new System.Web.Script.Serialization.JavaScriptSerializer().Serialize(rows);
        return "drives "+Convert.ToBase64String(Encoding.UTF8.GetBytes(json));
    }
    async void OpenHardware(string line){
        var match=System.Text.RegularExpressions.Regex.Match(line,@"\AHARDWARE ([a-f0-9]{24}) ([a-z]+|(?:mount|eject)[A-Z])\z");
        if(!match.Success || !ready || stopping)return;
        var prefix="hardware-result "+match.Groups[1].Value+" ";
        var en=PanelLanguage.English;
        string uri,label;
        var request=match.Groups[2].Value;
        switch(request){
            case "wifi": uri="ms-settings:network-wifi";label="Wi-Fi";break;
            case "airplane": uri="ms-settings:network-airplanemode";label=en?"Airplane mode":"Uçak modu";break;
            case "network": uri="ms-settings:network";label=en?"Network":"Ağ";break;
            case "bluetooth": uri="ms-settings:bluetooth";label="Bluetooth";break;
            case "display": uri="ms-settings:display";label=en?"Display":"Ekran";break;
            case "sound": uri="ms-settings:sound";label=en?"Sound":"Ses";break;
            case "microphone": uri="ms-settings:privacy-microphone";label=en?"Microphone permissions":"Mikrofon izinleri";break;
            case "printers": uri="ms-settings:printers";label=en?"Printers":"Yazıcılar";break;
            default:
                if(!System.Text.RegularExpressions.Regex.IsMatch(request,@"\A(?:drives|(?:mount|eject)[A-Z])\z")){
                    WriteCommand(prefix+"failed");return;
                }
                uri=null;label=null;break;
        }
        if(busy || storeRunning){WriteCommand(prefix+"busy");return;}
        storeRunning=true;
        var channel=queue;
        var result="failed";
        try{
            if(uri==null){
                bool detach=request.StartsWith("eject",StringComparison.Ordinal);
                var answer=detach?request[5].ToString():await DriveRequest(request);
                if(answer==null || !ready || stopping || channel!=queue || IsDisposed)return;
                if(request=="drives"){result=answer;return;}
                if(!Account.Valid(user))return;
                var mode=detach?"off":"rw";
                await Run(driveHelper+user+" "+mode+" "+answer);
                result="ok";
                return;
            }
            keyboard.Stop(true);
            await Task.Yield();
            if(!ready || stopping || channel!=queue || IsDisposed)return;
            using(Process.Start(new ProcessStartInfo(uri){UseShellExecute=true})){}
            Status(en?"Windows settings opened. "+label:"Windows ayarları açıldı. "+label);
            result="ok";
        }catch(Exception ex){Status(ex.Message);}
        finally{
            storeRunning=false;
            if(ready && !stopping && channel==queue && !IsDisposed)WriteCommand(prefix+result);
        }
    }
    async void ApproveStore(string line){
        var match=System.Text.RegularExpressions.Regex.Match(line,@"\ASTORE ([a-f0-9]{24}) (install|remove|refresh|local) ([a-z0-9][a-z0-9.+-]{1,127})(:[0-9a-f]{64}:[0-9a-f]{32})?\z");
        if(!match.Success || !ready || stopping)return;
        var prefix="store-result "+match.Groups[1].Value+" ";
        var op=match.Groups[2].Value;
        var pkg=match.Groups[3].Value;
        var local=op=="local";
        if(local!=match.Groups[4].Success)return;
        var request=pkg+match.Groups[4].Value;
        if(busy || storeRunning){WriteCommand(prefix+"busy");return;}
        storeRunning=true;
        var channel=queue;
        var result="cancel";
        try{
            keyboard.Stop(true);
            var en=PanelLanguage.English;
            var question=local ? (en?"Install this local Debian package? Its scripts can run as administrator. Only approve files from a trusted source.":"Yerel Debian paketi kurulsun mu? Betikleri yönetici olarak çalışabilir. Yalnızca kaynağına güvendiğiniz dosyaları onaylayın.") :
                op=="refresh" ? (en?"Refresh the Debian package lists?":"Debian paket listeleri güncellensin mi?") :
                op=="install" ? (en?"Install this package and required dependencies?":"Bu paket ve gereken bağımlılıkları kurulsun mu?") :
                (en?"Remove this package?":"Bu paket kaldırılsın mı?");
            var title=en?"AccessiMind App Store":"AccessiMind Uygulama Mağazası";
            var body=question+(op=="refresh"?"":"\n\n"+pkg)+(en?"\n\nApplies to all Linux accounts.":"\n\nTüm Linux hesaplarını etkiler.");
            if(local)body+="\n\nSHA-256\n"+match.Groups[4].Value.Substring(1,64);
            if(MessageBox.Show(this,body,title,MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes && ready && !stopping && queue==channel){
                result="failed";
                Status(en?"Working on the Linux package request…":"Linux paket işlemi sürüyor…");
                await Run("-d AccessiMind-OS --cd / -u root -e /usr/lib/accessimind-store/store_backend.py "+op+" "+request);
                result="ok";
            }
        }catch(Exception ex){Status(ex.Message);}
        finally{
            storeRunning=false;
            if(ready && !stopping && queue==channel && !IsDisposed){
                WriteCommand(prefix+result);
                Speak((PanelLanguage.English?"Check the result in Linux with ":"Sonucu Linux’ta kontrol etmek için ")+Entry+".");
            }
        }
    }
    Task Send(string key){WriteCommand(key);return Task.FromResult(true);}
    async Task Pump(){
        try{
            foreach(var key in queue.GetConsumingEnumerable()){
                await commands.WriteLineAsync(key).ConfigureAwait(false);
                await commands.FlushAsync().ConfigureAwait(false);
            }
        }catch(Exception){failed=true;if(!IsDisposed)BeginInvoke(new Action(()=>keyboard.Stop(true)));}
    }
    void Status(string s){
        if(IsDisposed || Disposing)return;
        if(InvokeRequired){BeginInvoke(new Action<string>(Status),s);return;}
        if(log.TextLength>8000)log.Clear();
        log.AppendText(s+Environment.NewLine);
    }
    static bool GuestDesktop(IntPtr w){
        var title=new StringBuilder(256);
        GetWindowText(w,title,256);
        return (title.ToString().EndsWith("AccessiMind OS (AccessiMind-OS)",StringComparison.Ordinal)
            || title.ToString()=="AccessiMind OS") && Keyboard.Guest(w);
    }
    async void Toggle(bool button=false){
        if(transferring || storeRunning || keyboard.Active || !ready || failed || (busy && !button) || stopping || !Enabled)return;
        transferring=true;
        int token=++generation;
        try{
            for(int i=0;i<60 && EntryHeld();i++)await Task.Delay(25);
            if(EntryHeld() || token!=generation || !ready || stopping || storeRunning || !Enabled)return;
            var h=IntPtr.Zero;
            EnumWindows(delegate(IntPtr w,IntPtr a){
                if(GuestDesktop(w))h=w;
                return h==IntPtr.Zero;
            },IntPtr.Zero);
            if(h==IntPtr.Zero){Speak(PanelLanguage.T("Linux penceresi bulunamadı. Klavye ve işaretçi Windows’ta."));return;}
            if(GetForegroundWindow()!=h){if(IsIconic(h))ShowWindowAsync(h,9);SetForegroundWindow(h);}
            for(int i=0;i<24 && GetForegroundWindow()!=h;i++)await Task.Delay(25);
            if(token!=generation || !ready || stopping || storeRunning || !Enabled)return;
            if(EntryHeld() || !keyboard.Start(h)){
                Speak(PanelLanguage.T("Klavye ve işaretçi Windows’ta. Linux penceresini seçip ")+Entry+PanelLanguage.T(" tuşlarına tekrar basın."));return;
            }
            WriteCommand(keyboard.DirectPointer?"capture-pointer":"capture");
            touch.Update(Handle,keyboard.TouchCaptured);
            Speak(PanelLanguage.T("Klavye ve işaretçi Linux’ta. Dönüş ")+ExitChord+".");
            await Task.Delay(1950);
            if(token==generation && ready && keyboard.Idle && !stopping && !storeRunning)WriteCommand("focus");
        }finally{transferring=false;}
    }
    protected override void WndProc(ref Message m){
        if(m.Msg==0x312 && m.WParam.ToInt32()==1 && ready && hotkey &&
            ((uint)m.LParam.ToInt64() & 0xffff000f)==((entryKey<<16)|entryMods))Toggle();
        if((m.Msg==0xff || m.Msg==0xfe) && keyboard!=null && keyboard.TouchCaptured)
            touch.Receive(m.Msg,m.LParam);
        base.WndProc(ref m);
    }
    async Task<string> Run(string args,bool setup=false,bool session=false){
        var si=new ProcessStartInfo(setup?sys+@"\WindowsPowerShell\v1.0\powershell.exe":sys+@"\wsl.exe",args){
            UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=root,
            RedirectStandardOutput=true,RedirectStandardError=true,RedirectStandardInput=true,
            StandardOutputEncoding=Encoding.UTF8,StandardErrorEncoding=Encoding.UTF8};
        bool automaticPointer=false;
        using(var p=Process.Start(si)){
            var errors=new StringBuilder();
            p.ErrorDataReceived+=(o,e)=>{if(e.Data!=null){if(errors.Length>4096)errors.Clear();errors.AppendLine(e.Data);}};
            p.BeginErrorReadLine();
            if(session){commands=p.StandardInput;pump=Task.Run((Func<Task>)Pump);}
            else p.StandardInput.Close();
            string value="",line;
            while((line=await p.StandardOutput.ReadLineAsync())!=null){
                if(session && (line=="SUPPORT_HIDDEN 1" || line=="SUPPORT_HIDDEN 0")){
                    if(!PanelSettings.Write(PanelSettings.Support(user),line.Substring(line.Length-1)))
                        Status(PanelLanguage.English?"Reminder preference saved only on the Linux disk.":"Hatırlatma tercihi yalnızca Linux diskine kaydedildi.");
                    continue;
                }
                if(session && (line=="TOUCH_READY" || line=="TOUCH_OFF")){
                    touch.Ready=line=="TOUCH_READY";
                    touch.Update(Handle,keyboard.TouchCaptured);
                    continue;
                }
                if(session && line=="POINTER_AUTO_READY"){automaticPointer=true;continue;}
                if(session && line=="POINTER_READY"){keyboard.DirectPointer=true;continue;}
                if(session && line.StartsWith("PCM ")){var frame=Convert.FromBase64String(line.Substring(4)); playback.Push(frame); if(!heard && Array.Exists(frame,v=>v!=0)){heard=true;Status(PanelLanguage.T("Okuyucudan ses sinyali alındı."));}continue;}
                if(session && line.StartsWith("HARDWARE ")){OpenHardware(line);continue;}
                if(session && line.StartsWith("STORE ")){ApproveStore(line);continue;}
                if(line=="VOICE_ERROR"){Speak(PanelLanguage.T("Okuyucunun ses bağlantısı kesildi. Linux’u yeniden başlatın."));continue;}
                if(setup && line.StartsWith("SCAN "))value=line.Substring(5);
                else if(setup && line.StartsWith("LAUNCH "))value=line.Substring(7);
                else if(line=="POINTER_ERROR"){
                    keyboard.WatchPointer(null);
                    keyboard.Stop(true);
                    Speak(PanelLanguage.English?"Pointer transfer failed. Control returned to Windows.":"İşaretçi aktarılamadı. Denetim Windows’a döndü.");
                }
                else if(line=="KEY_ERROR"){keyboard.Stop(true);Status(PanelLanguage.T("Tuş iletilemedi."));}
                else if(line.StartsWith("PROFILE "))Status(PanelLanguage.T("Linux profili ")+line.Split(' ')[1]+", "+line.Split(' ')[2]+PanelLanguage.T(" işlemci, ")+line.Split(' ')[3]+" MiB RAM.");
                else if(setup)Status(PanelLanguage.T(line));
                else if(session && line=="READY"){
                    try{await SetKeyboardLayout();}
                    catch(Exception){
                        Status(PanelLanguage.English?"Linux keyboard layout could not be verified.":"Linux klavye düzeni doğrulanamadı.");
                    }
                    starting=false;ready=true;Mode(true);
                    if(automaticPointer && keyboard.DirectPointer)keyboard.WatchPointer(GuestDesktop);
                    hotkey=RegisterHotKey(Handle,1,0x4000|entryMods,entryKey);
                    ShowWindowAsync(Handle,9);Activate();SetForegroundWindow(Handle);navigation.FocusCommand(report);
                    Speak(PanelLanguage.T("Linux açık. Klavye ve işaretçi Windows’ta. ")+(hotkey?PanelLanguage.T("Linux için ")+Entry+PanelLanguage.T(". Dönüş ")+ExitChord+".":PanelLanguage.T("Geçiş kısayolu kullanılıyor. Linux masaüstü düğmesini kullanın.")));
                }
            }
            await Task.Run(()=>p.WaitForExit());
            if(p.ExitCode!=0)throw new Exception(PanelLanguage.T("İşlem tamamlanamadı (")+p.ExitCode+"). "+errors.ToString());
            return value;
        }
    }
    Button Add(string text,Func<Task> action){
        var b=new Button{Text=text,AutoSize=true,Padding=new Padding(8,5,8,5),Margin=new Padding(5)};
        b.Click+=async (o,e)=>{
            if(busy)return;
            busy=true;
            try{await action();}
            catch(Exception ex){Status(ex.Message);log.Focus();}
            finally{busy=false;}
        };
        navigation.Add(b);return b;
    }
    async Task Folder(bool write){
        using(var d=new FolderBrowserDialog{Description=PanelLanguage.T("Linux'a açılacak klasörü seçin"),ShowNewFolderButton=false}){
            if(d.ShowDialog()!=DialogResult.OK)return;
            string path=d.SelectedPath;
            if(path.Length<=3 || path.StartsWith(@"\\") || path.EndsWith(@"\"))throw new Exception("Yerel bir alt klasör seçin.");
            if(write && MessageBox.Show(path+PanelLanguage.T(" içindeki dosyalar Linux tarafından değiştirilebilir veya silinebilir. Devam edilsin mi?"),Text,MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
            await Run(share+(write?"rw":"ro")+" \""+path+"\"");
            Status("~/Windows "+(write?PanelLanguage.T("okuma ve yazma"):PanelLanguage.T("salt okunur"))+PanelLanguage.T(" erişimi açıldı. ")+path);
        }
    }
    ClipboardBridge clipboardBridge;
    string lastClipboardStatus;
    void ClipboardStatus(string message){
        lastClipboardStatus=message;
        Speak(message);
    }
    static async Task<string> HostClipboard(string write){
        for(int attempt=0;;attempt++){
            try{
                if(write!=null)Clipboard.SetText(write,TextDataFormat.UnicodeText);
                string result=Clipboard.GetText(TextDataFormat.UnicodeText);
                if(write!=null && write!=result)throw new IOException();
                ClipboardBridge.Validate(result);
                return result;
            }catch(ExternalException){
                if(attempt>=4)throw;
            }
            await Task.Delay(80);
        }
    }
    async Task TransferClipboard(bool send,bool copyLog=false){
        bool en=PanelLanguage.English;
        string failedText=copyLog?(en?"Could not copy the panel output.":"Panel çıktısı kopyalanamadı."):
            send?(en?"Windows to Linux transfer failed.":"Windows’tan Linux’a aktarım başarısız."):
                 (en?"Linux to Windows transfer failed.":"Linux’tan Windows’a aktarım başarısız.");
        try{
            if(clipboardBridge==null)clipboardBridge=new ClipboardBridge(guest+"env DISPLAY=:75 XAUTHORITY=/home/"+user+"/.cache/accessimind-os/Xauthority ");
            if(copyLog){
                string output=log.SelectionLength>0?log.SelectedText:log.Text;
                ClipboardBridge.Validate(output);
                await HostClipboard(output);
                ClipboardStatus(en?"Panel output copied to Windows and verified.":"Panel çıktısı Windows panosuna kopyalandı ve doğrulandı.");
            }else if(send){
                string text=await HostClipboard(null);
                await clipboardBridge.SendAsync(text);
                ClipboardStatus(en?"Windows text verified on the Linux clipboard. Paste with Control V.":"Windows metni Linux panosunda doğrulandı. Ctrl+V ile yapıştırabilirsiniz.");
            }else{
                string text=await clipboardBridge.ReadAsync();
                await HostClipboard(text);
                ClipboardStatus(en?"Linux text verified on the Windows clipboard. Paste with Control V.":"Linux metni Windows panosunda doğrulandı. Ctrl+V ile yapıştırabilirsiniz.");
            }
        }catch(ArgumentException){
            ClipboardStatus(failedText+" "+PanelLanguage.T("Panoda 1 ile 1048576 karakter arasında metin olmalı."));
        }catch(InvalidDataException){
            ClipboardStatus(failedText+(en?" No readable text on the Linux clipboard.":" Linux panosunda okunabilir metin yok."));
        }catch(TimeoutException){
            ClipboardStatus(failedText+(en?" Clipboard timed out.":" Pano zaman aşımına uğradı."));
        }catch(Exception){
            ClipboardStatus(failedText+(en?" Clipboard could not be verified. Try again.":" Pano doğrulanamadı. Yeniden deneyin."));
        }
    }
    readonly Action refresh;
    Desktop(){
        Text="AccessiMind OS • Denetim paneli";
        Font=new Font("Segoe UI",11);
        ClientSize=new Size(890,590);
        MinimumSize=new Size(390,340);
        StartPosition=FormStartPosition.CenterScreen;
        navigation=new Navigation(this,controls,log);
        touch=new TouchRelay(WriteCommand,Speak);
        keyboard=new Keyboard(WriteCommand,activate=>{
            touch.Update(IntPtr.Zero,false);
            generation++;
            if(activate){ShowWindowAsync(Handle,9);Activate();SetForegroundWindow(Handle);navigation.FocusCommand(report);}
            Speak(PanelLanguage.T("Klavye ve işaretçi Windows’ta. Linux için ")+Entry+".");
        });
        keyboard.SuppressTouchMouse=touch.SuppressMouse;
        controls.Enabled=false;
        LoadPrefs();
        focus=Add("Linux masaüstü ("+Entry+")",()=>{Toggle(true);return Task.FromResult(true);});
        report=Add("Durumu &oku",()=>{Speak(ready?PanelLanguage.T("Linux açık. ")+(keyboard.Active?PanelLanguage.T("Klavye ve işaretçi Linux’ta."):PanelLanguage.T("Klavye ve işaretçi Windows’ta."))+(heard?PanelLanguage.T(" Bu oturumda okuyucu sesi alındı."):PanelLanguage.T(" Henüz okuyucu sesi alınmadı.")):PanelLanguage.T("Linux masaüstü kapalı."));return Task.FromResult(true);});
        Add("Linux’u &yeniden başlat",()=>{Power(true,false);return Task.FromResult(true);});
        power=Add("Linux’u &kapat",()=>{if(ready)Power(false,false);else StartSession();return Task.FromResult(true);});
        setupWizard=Add("İlk kurulum sihirbazını yeniden çalıştır",RunWizard);
        navigation.Group=1;
        Add("Okuyucuyu yeniden &başlat",()=>{WriteCommand("reader");Speak(PanelLanguage.T("Ekran okuyucu yeniden başlatılıyor."));return Task.FromResult(true);});
        navigation.Group=2;
        dualBoot=Add("Windows yanında kurulum hazırlığı",()=>{
            using(var dialog=new DualBoot())dialog.ShowDialog(this);
            return Task.FromResult(true);
        });
        Add("&Donanım ve depolama",()=>{Hardware.Show(this);return Task.FromResult(true);});
        Add("Se&s ve mikrofon",()=>{Audio.Show(this);return Task.FromResult(true);});
        foreach(string pair in new[]{"&Uygulamalar|applications","Uygulama mağazası|market","&Reader menüsü|menu","&Paneller|panels","&Çerçeveler|frames","&Eklentiler|addons","Odağı oku|focus","Dosyalar|home","&Terminal|terminal","Enter|enter","Esc|escape"}){
            string[] parts=pair.Split('|');
            switch(parts[1]){
                case "applications":case "market":case "terminal":navigation.Group=3;break;
                case "home":navigation.Group=5;break;
                case "enter":case "escape":navigation.Group=4;break;
                default:navigation.Group=1;break;
            }
            Add(parts[0],async ()=>{await Send(parts[1]);});
        }
        navigation.Group=3;
        ollamaButton=Add("Windows Ollama bağlantısını aç",ToggleOllama);
        navigation.Group=5;
        Add("Shared klasörünü aç",()=>{Process.Start(Path.Combine(root,"Shared"));return Task.FromResult(true);});
        var computer=Add("Bu Bilgisayar",()=>{keyboard.Stop(true);OpenComputer();return Task.FromResult(true);});
        Add("Klasör paylaş (salt okunur)",()=>Folder(false));
        Add("Klasör paylaş (yazılabilir)",()=>Folder(true));
        Add("Paylaşımı kes",async ()=>{await Run(share+"off");Status(PanelLanguage.T("İsteğe bağlı paylaşım kapandı."));});
        navigation.Group=6;
        Add("Panoyu Linux’a gönder",()=>TransferClipboard(true));
        Add("Panoyu Windows’a al",()=>TransferClipboard(false));
        Add("Son pano işlemini oku",()=>{
            Announce.Say(lastClipboardStatus??PanelLanguage.T("Henüz pano işlemi yapılmadı."));
            return Task.FromResult(true);
        });
        Add("Panel çıktısını Windows panosuna kopyala",()=>TransferClipboard(false,true));
        navigation.Group=7;
        supportProject=Add("Projeyi destekleyin",()=>{
            try{Process.Start(new ProcessStartInfo("https://buymeacoffee.com/sarperarikd?new=1"){UseShellExecute=true});}
            catch(Exception){Speak(PanelLanguage.English?"Could not open the browser.":"Tarayıcı açılamadı.");}
            return Task.FromResult(true);
        });
        supportProject.AccessibleDescription="Buy Me a Coffee";
        supportProject.Image=System.Drawing.SystemIcons.Information.ToBitmap();
        supportProject.TextImageRelation=TextImageRelation.ImageBeforeText;
        supportProject.Disposed+=(s,e)=>{if(supportProject.Image!=null)supportProject.Image.Dispose();};
#if PUBLIC_RELEASE
        Add("Güncellemeleri denetle",()=>PanelUpdate.Check(Speak,true));
        Shown+=async (o,e)=>await PanelUpdate.Check(Status,false);
        Add("Kurulum ve kullanım",()=>{Process.Start("notepad.exe","\""+Path.Combine(root,PanelLanguage.English?"Guide-en.md":"Guide-tr.md")+"\"");return Task.FromResult(true);});
#else
        Add("Kurulum ve kullanım",()=>{Process.Start(Path.Combine(root,"Kullanim.txt"));return Task.FromResult(true);});
#endif
        refresh=PanelLanguage.Bind(this);
        refresh+=()=>computer.Text=PanelLanguage.English?"This PC":"Bu Bilgisayar";
        ApplyLanguage();
        Shown+=(o,e)=>StartSession();
        FormClosing+=(o,e)=>{
            if(starting || stopping || storeRunning){e.Cancel=true;Status(PanelLanguage.T("İşlemin bitmesini bekleyin."));return;}
            if(!ready)return;
            e.Cancel=true;
            if(!busy)Power(false,true);
        };
        FormClosed+=(o,e)=>{keyboard.Dispose();Announce.Stop();};
    }
    void ApplyLanguage(){
        refresh();
#if PUBLIC_RELEASE
        Text=Text.Replace("AccessiMind OS "+(char)0x2022,"AccessiMind OS "+typeof(Desktop).Assembly.GetName().Version.ToString(3)+" "+(char)0x2022);
#endif
        Text=Text.Replace("AccessiMind OS •","AccessiMind OS 1.7.6 •");
        navigation.Translate();
        focus.Text=PanelLanguage.T("Linux masaüstü (")+Entry+")";
        log.AccessibleName=PanelLanguage.T("Oturum durumu");
    }
    Process ollama;
    Button ollamaButton;
    void DisconnectOllama(){
        var bridge=ollama;
        ollama=null;
        if(bridge!=null){
            try{if(!bridge.HasExited)bridge.Kill();}catch(InvalidOperationException){}
            finally{bridge.Dispose();}
        }
        ollamaButton.Text=PanelLanguage.T("Windows Ollama bağlantısını aç");
    }
    async Task ToggleOllama(){
        if(!ready || stopping || !Account.Valid(user))return;
        if(ollama!=null && !ollama.HasExited){
            DisconnectOllama();
            Speak(PanelLanguage.English?"Ollama disconnected.":"Ollama bağlantısı kapatıldı.");
            return;
        }
        DisconnectOllama();
        string helper=Path.Combine(root,"OllamaBridge.exe");
        if(!File.Exists(helper))throw new FileNotFoundException("OllamaBridge.exe");
        var bridge=Process.Start(new ProcessStartInfo(helper,user+" "+Process.GetCurrentProcess().Id){
            CreateNoWindow=true,UseShellExecute=false});
        ollama=bridge;
        try{
            await Task.Delay(1250);
            if(bridge!=ollama)return;
            await Run(guest+"curl --noproxy * -fsS --max-time 5 -o /dev/null http://127.0.0.1:11434/api/tags");
            if(bridge!=ollama)return;
            if(bridge.HasExited)throw new IOException();
            ollamaButton.Text=PanelLanguage.English?"Disconnect Windows Ollama":"Windows Ollama bağlantısını kapat";
            Speak(PanelLanguage.English?"Windows Ollama connected for this Linux user.":"Windows Ollama bu Linux kullanıcısına bağlandı.");
        }catch(Exception){
            if(bridge!=ollama)return;
            DisconnectOllama();
            Speak(PanelLanguage.English?"Check Windows Ollama and Linux port 11434.":"Windows Ollama uygulamasını ve Linux’ta 11434 bağlantı noktasını kontrol edin.");
        }
    }
    Process StartIbm(){
        string engine=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),
            @"nvda\addons\IBMTTS\synthDrivers\ibmtts\ECI.DLL");
#if PUBLIC_RELEASE
        if(!Account.Valid(user) || !File.Exists(engine))return null;
        string helper;
        try{helper=ReaderExtras.Helper();}
        catch(Exception){Status(PanelLanguage.English?"IBM TTS bridge unavailable.":"IBM TTS köprüsü kullanılamıyor.");return null;}
#else
        string helper=Path.Combine(root,"IbmHost.exe");
        if(!Account.Valid(user) || !File.Exists(engine) || !File.Exists(helper) ||
           !File.Exists(Path.Combine(root,"Personal.tar")))return null;
#endif
        try{
            return Process.Start(new ProcessStartInfo(helper,user+" "+Process.GetCurrentProcess().Id){
                CreateNoWindow=true,UseShellExecute=false});
        }catch(System.ComponentModel.Win32Exception){return null;}
    }
    async void StartSession(bool forceWizard=false){
        do {
            bool resume=restarting;
            generation++;starting=true;keyboard.DirectPointer=false;failed=false;heard=false;restarting=false;
            queue=new System.Collections.Concurrent.BlockingCollection<string>(512);
            controls.Enabled=false;
            playback=new Playback(Status);
            Speak(PanelLanguage.T("AccessiMind başlatılıyor. Donanım taranıyor."));
            try{
                if(!resume && !await WslSetup.Ensure(this,Speak)){
                    playback.Dispose();queue.Dispose();starting=false;
                    ApplyLanguage();Mode(false);navigation.FocusCommand(power);
                    return;
                }
                if((!resume || pendingWizard!=null) && !await Configure(forceWizard)){
                    playback.Dispose();queue.Dispose();starting=false;
                    Hardware.PendingFolder=null;
                    Mode(false);navigation.FocusCommand(power);Speak(PanelLanguage.T("Başlatma iptal edildi. Linux kapalı."));return;
                }
                await Audio.Restore(Status);
                var args=launchArgs;
                Speak(PanelLanguage.T("Linux masaüstü ve AccessiMind Okuyucu hazırlanıyor."));
                using(var ibm=StartIbm()){
                    try{
                    await Run(guest+Hardware.LaunchPrefix()+"env "+PanelSettings.Launch(user)+FirstRun.EnvironmentArgs+"AM_KEYBOARD="+PanelLanguage.KeyboardLayout+" /usr/local/bin/am-broker "+args,session:true);
                    }
                    finally{
                        if(ibm!=null && !ibm.HasExited){
                            try{ibm.Kill();}catch(InvalidOperationException){}
                        }
                    }
                }
                Status(PanelLanguage.T("Linux masaüstü kapandı."));
            }catch(Exception ex){Status(ex.Message);}
            {
                DisconnectOllama();
                if(clipboardBridge!=null){clipboardBridge.Dispose();clipboardBridge=null;}
                lastClipboardStatus=null;
                generation++;stopping=true;touch.Ready=false;keyboard.WatchPointer(null);keyboard.Stop(false);
                queue.CompleteAdding();if(pump!=null)await pump;
                playback.Dispose();queue.Dispose();
                if(hotkey)UnregisterHotKey(Handle,1);
                hotkey=false;controls.Enabled=false;
                bool wasReady=ready;
                ready=false;
                if(wasReady && Account.Valid(user))try{await Run(driveHelper+user+" off all");}catch(Exception ex){Status(ex.Message);}
                if(wasReady)try{await Run(share+"off");}catch(Exception ex){Status(ex.Message);}
                starting=stopping=false;
                if(closing){Close();return;}
                if(!restarting){
                    Mode(false);navigation.FocusCommand(power);
                    Announce.Say(wasReady?PanelLanguage.T("Linux kapandı. Panel açık."):PanelLanguage.T("Linux başlatılamadı. Durum alanını kontrol edin."));
                }
            }
        }while(restarting);
    }
    [STAThread] static void Main(string[] args){
        if(args.Length==1 && args[0]=="--dual-boot"){
            Application.EnableVisualStyles();
            Application.Run(new DualBoot());
            return;
        }
#if PUBLIC_RELEASE
        if(PanelUpdate.Bootstrap(args))return;
#endif
        bool first;
        using(var mutex=new System.Threading.Mutex(true,@"Local\AccessiMindOS1",out first)){
            if(!first){MessageBox.Show(PanelLanguage.T("AccessiMind OS zaten açık. Denetim paneline geçin."));return;}
            Application.EnableVisualStyles();
            Application.Run(new Desktop());
#if PUBLIC_RELEASE
            PanelUpdate.Finish();
#endif
        }
    }
}
