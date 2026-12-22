using System;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Windows.Forms;
using System.Diagnostics;
using System.Threading.Tasks;
using Microsoft.Win32;
using System.Collections.Generic;
using System.Runtime.InteropServices;

internal static class Hardware {
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Config = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".wslconfig");
    const string Local = "DesktopCpus.txt";
    static readonly int Count = Environment.ProcessorCount;
    [DllImport("kernel32.dll")] static extern bool GetPhysicallyInstalledSystemMemory(out ulong kb);

    static int LocalCount() {
        int n;
        try {
            if (int.TryParse(PanelSettings.Read(Local), out n) && n > 0 && n <= Count) return n;
        } catch (IOException) {} catch (UnauthorizedAccessException) {}
        return 0;
    }
    public static string LaunchPrefix() {
        int n = LocalCount();
        return n == 0 ? "" : "taskset -c 0-"+(n-1)+" ";
    }

    // Preserve unrelated settings, original comments, whitespace and line endings.
    internal static string Update(string text, string key, string value, out string previous) {
        previous = null;
        if (text.IndexOf('\0') >= 0) throw new InvalidDataException(PanelLanguage.T("UTF-8 biçimli .wslconfig gerekiyor."));
        if(text.StartsWith("\uFEFF",StringComparison.Ordinal)) return "\uFEFF"+Update(text.Substring(1),key,value,out previous);
        string nl = text.Length==0 || text.Contains("\r\n") ? "\r\n" : "\n";
        bool inside = false, found = false;
        int insert = -1;
        var lines = new List<string>(Regex.Split(text, "(?<=\\n)"));
        for (int i=0; i<lines.Count; i++) {
            string line = lines[i];
            var h = Regex.Match(line, @"^\s*\[([^\]]+)\]");
            if (h.Success) {
                inside = h.Groups[1].Value.Trim().Equals("wsl2",StringComparison.OrdinalIgnoreCase);
                if (inside) {
                    if (found) throw new InvalidDataException(PanelLanguage.T("Birden çok [wsl2] bölümü var."));
                    found = true;
                    insert = i+1;
                }
            } else if (inside) {
                var m = Regex.Match(line, @"^([ \t]*"+Regex.Escape(key)+@"[ \t]*=[ \t]*)([^#;\r\n]*?)([ \t]*(?:[#;][^\r\n]*)?\r?\n?)\z",
                    RegexOptions.IgnoreCase|RegexOptions.CultureInvariant);
                if (!m.Success) continue;
                if (previous != null) throw new InvalidDataException(PanelLanguage.T("Yinelenen ayar var. ")+key);
                previous = m.Groups[2].Value;
                if (value != null) lines[i] = value.Length==0 ? "" : m.Groups[1].Value+value+m.Groups[3].Value;
            }
        }
        if (!String.IsNullOrEmpty(value) && previous==null) {
            var setting = key+"="+value+nl;
            if (!found) return text+(text.Length>0&&!text.EndsWith("\n")?nl:"")+"[wsl2]"+nl+setting;
            lines.Insert(insert,(lines[insert-1].EndsWith("\n")?"":nl)+setting);
        }
        return String.Concat(lines);
    }
    static string Read(string path) {
        if (!File.Exists(path)) return null;
        if ((File.GetAttributes(path) & FileAttributes.ReparsePoint)!=0) throw new IOException(PanelLanguage.T("Bağlantı dosyası düzenlenemez."));
        return new UTF8Encoding(false,true).GetString(File.ReadAllBytes(path));
    }
    static string Save(string path,string old,string value) {
        string temp=path+"."+Guid.NewGuid().ToString("N")+".tmp";
        string backup=path==Config && old!=null?temp+".bak":null;
        try {
            File.WriteAllText(temp,value,new UTF8Encoding(false,true));
            if (Read(path)!=old) throw new IOException(PanelLanguage.T("Dosya değişti. Ayarları yeniden açın."));
            if (old==null) File.Move(temp,path);
            else File.Replace(temp,path,backup);
            return backup;
        } finally { if(File.Exists(temp))File.Delete(temp); }
    }

    static void Add(TableLayoutPanel panel,string title,Control input) {
        int row=panel.RowCount++;
        panel.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        input.AccessibleName=title.Replace("&","");
        input.Dock=DockStyle.Fill;
        panel.Controls.Add(new Label{AutoSize=true,Text=title,Anchor=AnchorStyles.Left},0,row);
        panel.Controls.Add(input,1,row);
    }
    static ComboBox Options(string current,int max,bool memory,bool zero) {
        var c=new ComboBox{DropDownStyle=ComboBoxStyle.DropDownList};
        c.Items.Add(PanelLanguage.T("Koru • ")+(current??PanelLanguage.T("varsayılan")));
        c.Items.Add(PanelLanguage.T("WSL varsayılanı"));
        for(int i=zero?0:memory?2:1;i<=max;i++)c.Items.Add(i+(memory?"GB":""));
        c.SelectedIndex=0;
        return c;
    }
    static void Error(Form f, Exception ex) {
        MessageBox.Show(f,ex.Message,PanelLanguage.T("Donanım ayarları"),MessageBoxButtons.OK,MessageBoxIcon.Warning);
    }
    static void Mount(string folder) {
        using(var key=Registry.CurrentUser.OpenSubKey(@"Software\Microsoft\Windows\CurrentVersion\Lxss")){
            bool ok=false;
            if(key!=null)foreach(var name in key.GetSubKeyNames())using(var reg=key.OpenSubKey(name)){
                if(reg!=null && (string)reg.GetValue("DistributionName")=="AccessiMind-OS" &&
                   String.Equals(Convert.ToString(reg.GetValue("BasePath")).Replace(@"\\?\", "").TrimEnd('\\'),Path.Combine(Root,"System"),StringComparison.OrdinalIgnoreCase))ok=true;
            }
            if(!ok)throw new IOException(PanelLanguage.T("Bu uygulamaya ait WSL diski bulunamadı."));
        }
        if((Directory.CreateDirectory(folder).Attributes&FileAttributes.ReparsePoint)!=0)
            throw new IOException(PanelLanguage.T("Bağlantı klasörü kullanılamaz."));
        using(var p=Process.Start(new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"wsl.exe"),
            "-d AccessiMind-OS --cd / -u root -e /usr/local/sbin/am-share optional rw \""+folder+"\""){
            UseShellExecute=false, CreateNoWindow=true})) {
            p.WaitForExit();
            if(p.ExitCode!=0)throw new IOException(PanelLanguage.T("Klasör bağlanamadı. Önceki paylaşımı kullanan dosyaları kapatıp yeniden deneyin."));
        }
    }

    internal static string PendingFolder;
    internal static Task MountPending(){
        var folder=PendingFolder;
        PendingFolder=null;
        return folder==null ? Task.FromResult(true) : Task.Run(()=>Mount(folder));
    }
    public static void Show(Form owner) {
        bool configuring=owner is Wizard;
        try { using(var f=new Form{Text=PanelLanguage.T("İşlemci, bellek ve depolama"),Font=owner.Font,StartPosition=FormStartPosition.CenterParent,
                Width=660,Height=490,MinimizeBox=false,MaximizeBox=false}) {
            var pane=new TableLayoutPanel{Dock=DockStyle.Fill,AutoScroll=true,Padding=new Padding(10),ColumnCount=2};
            pane.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            pane.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
            f.Controls.Add(pane);
            var cpu=new NumericUpDown{Minimum=0,Maximum=Count,Value=LocalCount()};
            Add(pane,PanelLanguage.T("&Masaüstü işlemci sınırı (0 otomatik)"),cpu);
            var local=new Button{Text=PanelLanguage.T("Yalnız bu masaüstü için &kaydet"),AutoSize=true};
            Add(pane,PanelLanguage.T("Sonraki açılışta uygulanır"),local);
            local.Click+=(s,e)=>{
                try {
                    if(!PanelSettings.Write(Local,cpu.Value.ToString()))throw new IOException(PanelLanguage.English?"Could not save the processor limit.":"İşlemci sınırı kaydedilemedi.");
                    MessageBox.Show(f,PanelLanguage.T("Sınır sonraki masaüstü açılışında geçerli. Kullanılabilir işlemci sayısı aşılmaz."));
                }catch(Exception ex){Error(f,ex);}
            };
            var disk=new FileInfo(Path.Combine(Root,@"System\ext4.vhdx"));
            var drive=new DriveInfo(Path.GetPathRoot(Root));
            Add(pane,PanelLanguage.T("Linux disk dosyası ve boş alan"),new TextBox{ReadOnly=true,Text=String.Format(PanelLanguage.T("{0:N1} GiB, {1} boş {2:N1} GiB"),
                disk.Exists?disk.Length/1073741824d:0,drive.Name,drive.AvailableFreeSpace/1073741824d)});
            var storage=new Button{Text=PanelLanguage.T("Ek &veri klasörü bağla…"),AutoSize=true};
            Add(pane,configuring?PanelLanguage.T("Başlatınca ~/Windows"):PanelLanguage.T("Bu oturumda ~/Windows"),storage);
            bool mounting=false;
            f.FormClosing+=(s,e)=>{if(mounting)e.Cancel=true;};
            storage.Click+=async(s,e)=>{
                try {
                    using(var d=new FolderBrowserDialog{Description=PanelLanguage.T("Yerel diskte AccessiMindOSData klasörünün konumunu seçin")}){
                        if(d.ShowDialog(f)!=DialogResult.OK)return;
                        var folder=Path.Combine(d.SelectedPath,"AccessiMindOSData");
                        if(!Regex.IsMatch(folder,@"^[A-Za-z]:\\")||folder.Contains("\""))throw new IOException(PanelLanguage.T("Yerel bir disk seçin."));
                        if(MessageBox.Show(f,folder+PanelLanguage.T("\nBu klasör oluşturulacak veya varsa kullanılacak. Linux içeriği değiştirebilir ve silebilir. Mevcut isteğe bağlı paylaşımın yerini alacak. Devam edilsin mi?"),f.Text,MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
                        if(configuring){
                            PendingFolder=folder;
                            MessageBox.Show(f,folder+PanelLanguage.T(" klasörü sihirbaz tamamlandığında bağlanacak."));
                            return;
                        }
                        mounting=true;
                        pane.Enabled=false;
                        await Task.Run(()=>Mount(folder));
                        MessageBox.Show(f,folder+PanelLanguage.T("\nLinux ~/Windows üzerinden erişebilirsiniz. Bağlantıyı panelde Paylaşımı kes ile kapatabilirsiniz."));
                    }
                }catch(Exception ex){Error(f,ex);}
                finally{mounting=false;pane.Enabled=true;storage.Focus();}
            };
            var close=new Button{Text=PanelLanguage.T("Kapat"),AutoSize=true,DialogResult=DialogResult.Cancel};
            try {
                ulong kb;
                int max=GetPhysicallyInstalledSystemMemory(out kb)?Math.Max(0,(int)(kb/1048576)-2):0;
                var keys=new[]{"processors","memory","swap"};
                string snapshot=Read(Config);
                var choices=new ComboBox[3];
                for(int i=0;i<3;i++){
                    string old;
                    Update(snapshot??"",keys[i],null,out old);
                    choices[i]=Options(old,i==0?Count:i==1?max:64,i!=0,i==2);
                    Add(pane,new[]{PanelLanguage.T("Tüm WSL 2 • &İşlemci sayısı"),PanelLanguage.T("Tüm WSL 2 • &RAM üst sınırı"),PanelLanguage.T("Tüm WSL 2 • &Takas alanı")}[i],choices[i]);
                }
                var apply=new Button{Text=PanelLanguage.T("WSL değişikliklerini &incele…"),AutoSize=true};
                Add(pane,PanelLanguage.T("Ortak kaynaklar"),apply);
                apply.Click+=(s,e)=>{
                    try {
                        var text=snapshot??"";
                        string changes="";
                        for(int i=0;i<3;i++){
                            int index=choices[i].SelectedIndex;
                            if(index==0)continue;
                            string old;
                            text=Update(text,keys[i],index==1?"":choices[i].Text,out old);
                            changes+=keys[i]+" → "+choices[i].Text+"\n";
                        }
                        if(text==(snapshot??"")){MessageBox.Show(f,PanelLanguage.T("Değişiklik yok."));return;}
                        if(MessageBox.Show(f,changes+PanelLanguage.T("\nBu ayarlar tüm WSL 2 dağıtımlarını etkiler. Varsa .wslconfig önce yedeklenir. Ayarlar WSL tamamen kapatılıp açıldığında uygulanır. Şimdi yalnızca kaydedilsin mi?"),f.Text,MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
                        var backup=Save(Config,snapshot,text);
                        MessageBox.Show(f,PanelLanguage.T("Kaydedildi. Oturumlar kapatılmadı.")+(backup==null?"":PanelLanguage.T("\nYedek dosyası\n")+backup));
                        f.Close();
                    }catch(Exception ex){Error(f,ex);}
                };
            }catch(Exception ex){Add(pane,PanelLanguage.T("WSL ayarları kullanılamıyor"),new TextBox{ReadOnly=true,Text=ex.Message});}
            Add(pane,"Esc",close);
            f.CancelButton=close;
            f.ShowDialog(owner);
        }}catch(Exception ex){Error(owner,ex);}
    }
}