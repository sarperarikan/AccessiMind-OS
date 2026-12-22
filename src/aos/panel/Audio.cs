using System;
using System.Diagnostics;
using System.Globalization;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;
using System.Windows.Forms;

internal static class Audio
{
    public static string User="reader";
    public static void Show(Form owner)
    {
        using(var dialog = new Mixer(owner)) dialog.ShowDialog(owner);
    }

    // Only literal commands, bounded numeric percentages and flags are sent.
    // No audio is recorded. The WSLg server can be shared by multiple distros.
    const string Query = "pactl info; pactl get-sink-volume @DEFAULT_SINK@; pactl get-sink-mute @DEFAULT_SINK@; "+
        "echo AM_INPUT; pactl get-source-volume @DEFAULT_SOURCE@; pactl get-source-mute @DEFAULT_SOURCE@";

    static async Task<string> Exchange(string changes)
    {
        var info = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"wsl.exe"),
            "-d AccessiMind-OS --cd / -u "+User+" -e env LC_ALL=C PULSE_SERVER=unix:/mnt/wslg/PulseServer sh -c \""+
            changes+Query+"\"") {
            UseShellExecute=false, CreateNoWindow=true, RedirectStandardOutput=true,
            RedirectStandardError=true, StandardOutputEncoding=Encoding.UTF8
        };
        using(var p = Process.Start(info))
        {
            var output = p.StandardOutput.ReadToEndAsync();
            var errors = p.StandardError.ReadToEndAsync();
            if (!await Task.Run(()=>p.WaitForExit(10000)))
            {
                if(!p.HasExited) p.Kill();
                throw new TimeoutException(PanelLanguage.T("WSLg ses bağlantısı zaman aşımına uğradı."));
            }
            var result = await output;
            await errors;
            if(result.IndexOf("AM_INPUT",StringComparison.Ordinal)<0)
                throw new IOException(PanelLanguage.T("WSLg ses sunucusuna ulaşılamadı."));
            return result;
        }
    }

    static string FileName {get{return "Audio-"+User+".txt";}}
    internal static string RestoreCommands(string text){
        var values=text.Trim().Split(',');
        if(values.Length!=2)return "";
        var parts=new[]{"sink","source"};
        var result=new StringBuilder();
        for(int i=0;i<2;i++){
            int n;
            if(!Int32.TryParse(values[i],NumberStyles.None,CultureInfo.InvariantCulture,out n) || n<0 || n>150)continue;
            result.Append("pactl set-"+parts[i]+"-volume @DEFAULT_"+parts[i].ToUpperInvariant()+"@ "+n.ToString(CultureInfo.InvariantCulture)+"% || echo AM_ERROR; ");
        }
        return result.ToString();
    }
    public static async Task Restore(Action<string> report){
        var changes=RestoreCommands(PanelSettings.Read(FileName));
        if(changes.Length==0)return;
        try{if(!(await Exchange(changes)).Contains("AM_ERROR"))return;}catch(Exception){}
        report(PanelLanguage.English?"Some saved audio levels could not be restored.":"Kaydedilen bazı ses düzeyleri geri yüklenemedi.");
    }

    sealed class Endpoint
    {
        readonly string type;
        readonly NumericUpDown level;
        readonly CheckBox mute;
        int original;
        bool silenced;
        public bool Available { get {return level.Enabled;} }
        public Endpoint(TableLayoutPanel grid, int row, string title, string parameter)
        {
            type=parameter;
            level=new NumericUpDown {AccessibleName=title+PanelLanguage.T(" düzeyi, yüzde"), Maximum=150, Dock=DockStyle.Fill};
            mute=new CheckBox {Text=title+PanelLanguage.T(" sesini kapat"),AutoSize=true};
            grid.Controls.Add(new Label{Text=title+PanelLanguage.T(" düzeyi (%)"),AutoSize=true},0,row);
            grid.Controls.Add(level,1,row);
            grid.Controls.Add(mute,2,row);
            Clear();
        }
        public void Clear() {level.Enabled=mute.Enabled=false;}
        public void Load(string data)
        {
            var volume=Regex.Match(data,@"Volume:[^\n]*?(\d+)%");
            var state=Regex.Match(data,@"Mute: (yes|no)");
            if(!volume.Success || !state.Success) return;
            original=int.Parse(volume.Groups[1].Value,CultureInfo.InvariantCulture);
            level.Maximum=Math.Max(100,original);
            level.Value=original;
            mute.Checked=silenced=state.Groups[1].Value=="yes";
            level.Enabled=mute.Enabled=true;
        }
        public string SavedLevel {get{return Available?original.ToString(CultureInfo.InvariantCulture):"";}}
        public string Changes()
        {
            if(!Available) return "";
            string target=type=="sink"?" @DEFAULT_SINK@ ":" @DEFAULT_SOURCE@ ";
            string commands="";
            if(level.Value!=original)
                commands+="pactl set-"+type+"-volume"+target+level.Value.ToString("0",CultureInfo.InvariantCulture)+"% || echo AM_ERROR; ";
            if(mute.Checked!=silenced)
                commands+="pactl set-"+type+"-mute"+target+(mute.Checked?"1":"0")+" || echo AM_ERROR; ";
            return commands;
        }
    }

    sealed class Mixer : Form
    {
        readonly Endpoint output,input;
        readonly Button apply=new Button{Text=PanelLanguage.T("&Uygula"),AutoSize=true};
        readonly Button reload=new Button{Text=PanelLanguage.T("&Yenile"),AutoSize=true};
        readonly TextBox status=new TextBox{AccessibleName=PanelLanguage.T("Ses durumu"),ReadOnly=true,Multiline=true,
            ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill,Height=82};
        readonly CheckBox remember=new CheckBox{AutoSize=true,Text=PanelLanguage.English?
            "Remember audio levels for this folder (affects WSLg sessions)":
            "Ses düzeylerini bu klasör için hatırla (WSLg oturumlarını etkiler)"};
        bool saving;
        bool wasRemembered;
        public Mixer(Form owner)
        {
            Text=PanelLanguage.T("Ses ve mikrofon");
            Font=owner.Font;
            AutoScaleMode=AutoScaleMode.Font;
            StartPosition=FormStartPosition.CenterParent;
            Width=690;
            Height=490;
            var grid=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=3,AutoScroll=true,Padding=new Padding(14)};
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,110));
            grid.ColumnStyles.Add(new ColumnStyle(SizeType.AutoSize));
            Controls.Add(grid);
            var note=new Label{Text=PanelLanguage.T("Ses düzeyi ve susturma diğer WSLg oturumlarını da etkileyebilir. Çıkışı kapatmak ekran okuyucuyu da susturur. Fiziksel ses kartını ve mikrofonu Windows’ta seçin. Bu seçim diğer Windows uygulamalarını da etkileyebilir."),
                MaximumSize=new System.Drawing.Size(610,0),AutoSize=true};
            grid.Controls.Add(note,0,0);
            grid.SetColumnSpan(note,3);
            output=new Endpoint(grid,1,PanelLanguage.T("Çıkış"),"sink");
            input=new Endpoint(grid,2,PanelLanguage.T("Mikrofon"),"source");
            grid.Controls.Add(status,0,3);
            grid.SetColumnSpan(status,3);
            var row=new FlowLayoutPanel{AutoSize=true,Dock=DockStyle.Fill};
            remember.Checked=wasRemembered=RestoreCommands(PanelSettings.Read(FileName)).Length>0;
            grid.Controls.Add(remember,0,4);
            grid.SetColumnSpan(remember,3);
            grid.Controls.Add(row,0,5);
            grid.SetColumnSpan(row,3);
            var close=new Button{Text=PanelLanguage.T("Kapat"),AutoSize=true,DialogResult=DialogResult.Cancel};
            row.Controls.AddRange(new Control[]{apply,reload,Device(PanelLanguage.T("&Çalma aygıtları"),0),Device(PanelLanguage.T("&Kayıt aygıtları"),1),close});
            CancelButton=close;
            apply.Enabled=false;
            reload.Click+=async (s,e)=>await RefreshSettings("");
            apply.Click+=async (s,e)=>{
                var changes=output.Changes()+input.Changes();
                if(changes.Length==0 && remember.Checked!=wasRemembered){
                    SaveLevels();status.Focus();return;
                }
                if(changes.Length==0){status.Text=PanelLanguage.T("Değişiklik yok.");return;}
                if(MessageBox.Show(this,PanelLanguage.T("Değişiklikler WSLg sesine hemen uygulanacak. Devam edilsin mi?"),
                    Text,MessageBoxButtons.YesNo,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)==DialogResult.Yes)
                    await RefreshSettings(changes);
            };
            FormClosing+=(s,e)=>{if(saving && e.CloseReason==CloseReason.UserClosing)e.Cancel=true;};
            Shown+=async (s,e)=>await RefreshSettings("");
        }
        Button Device(string title,int index)
        {
            var b=new Button{Text=title,AutoSize=true};
            b.Click+=(s,e)=>{
                try{Process.Start(Path.Combine(Environment.SystemDirectory,"control.exe"),"mmsys.cpl,,"+index);}
                catch(Exception){status.Text=PanelLanguage.T("Windows ses paneli açılamadı. Windows Ayarları içinden Sistem ve Ses seçeneklerine gidin.");status.Focus();}
            };
            return b;
        }
        void SaveLevels(){
            if(!PanelSettings.Write(FileName,remember.Checked?output.SavedLevel+","+input.SavedLevel:"")){
                status.Text=PanelLanguage.English?"Could not save audio preferences.":"Ses tercihleri kaydedilemedi.";
                return;
            }
            wasRemembered=remember.Checked;
            status.Text=wasRemembered?(PanelLanguage.English?"Audio levels saved. Mute is not changed on startup.":"Ses düzeyleri kaydedildi. Açılışta susturma durumu değiştirilmez."):
                (PanelLanguage.English?"Saved audio levels cleared.":"Kayıtlı ses düzeyleri temizlendi.");
        }
        async Task RefreshSettings(string changes)
        {
            saving=changes.Length!=0;
            reload.Enabled=apply.Enabled=false;
            input.Clear();
            output.Clear();
            status.Text=PanelLanguage.T("Ses aygıtları okunuyor…");
            try{
                var data=await Exchange(changes);
                if(IsDisposed || Disposing)return;
                var sections=data.Split(new[]{"AM_INPUT"},StringSplitOptions.None);
                output.Load(sections[0]);
                input.Load(sections[1]);
                var sink=Regex.Match(data,@"Default Sink: (\S+)").Groups[1].Value;
                var source=Regex.Match(data,@"Default Source: (\S+)").Groups[1].Value;
                if(source.EndsWith(".monitor",StringComparison.Ordinal))input.Clear();
                apply.Enabled=output.Available||input.Available;
                status.Text=(data.Contains("AM_ERROR")?PanelLanguage.T("Bazı ayarlar uygulanamadı. "):saving?PanelLanguage.T("Güncel ayarlar okundu. "):"")+
                    PanelLanguage.T("Çıkış ")+(output.Available?sink:PanelLanguage.T("kullanılamıyor"))+PanelLanguage.T(". Mikrofon ")+(input.Available?source:PanelLanguage.T("kullanılamıyor"))+
                    PanelLanguage.T(". Windows aygıtı değişince sesi yeniden başlatmak gerekebilir.");
                if(saving && apply.Enabled && !data.Contains("AM_ERROR") && (remember.Checked||wasRemembered))SaveLevels();
                if(saving||!apply.Enabled)status.Focus();
            }catch(Exception){
                if(!IsDisposed){status.Text=PanelLanguage.T("Ses durumu doğrulanamadı. WSLg bağlantısını denetleyip Yenile düğmesini kullanın.");status.Focus();}
            }finally{
                saving=false;
                if(!IsDisposed)reload.Enabled=true;
            }
        }
    }
}