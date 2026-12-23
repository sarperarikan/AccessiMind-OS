using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Collections.Generic;

// Read-only planning. No credentials, partition changes or boot configuration.
internal sealed class DualBoot : Form {
    static string T(string tr,string en){return PanelLanguage.English?en:tr;}
    const string query=@"$ErrorActionPreference='Stop'
$WarningPreference='SilentlyContinue'
$letter=$env:SystemDrive.TrimEnd(':')
$p=Get-Partition -DriveLetter $letter
$d=Get-Disk -Number $p.DiskNumber
$v=Get-Volume -DriveLetter $letter
$layout=[int]($env:PROCESSOR_ARCHITECTURE -eq 'AMD64' -and (Get-ComputerInfo -Property BiosFirmwareType).BiosFirmwareType -eq 'Uefi' -and $d.PartitionStyle -eq 'GPT' -and $d.IsBoot -and $d.IsSystem -and !$d.IsReadOnly -and !$d.IsOffline -and $d.HealthStatus -eq 'Healthy' -and $v.FileSystem -eq 'NTFS' -and $v.HealthStatus -eq 'Healthy')
$secure='?'
try{$secure=Get-ItemPropertyValue 'HKLM:\SYSTEM\CurrentControlSet\Control\SecureBoot\State' UEFISecureBootEnabled}catch{}
$locked='?'
try{
 $b=Get-BitLockerVolume -MountPoint $env:SystemDrive
 if($b.VolumeStatus -eq 'FullyDecrypted'){$locked=0}
 elseif($b.VolumeStatus -eq 'FullyEncrypted'){$locked=1}
}catch{}
$shrink=-1
try{
 $min=(Get-PartitionSupportedSize -DriveLetter $letter).SizeMin
 if($min -gt 0 -and $min -le $p.Size){$shrink=$p.Size-$min}
}catch{}
@($letter,$d.Number,$layout,$secure,$locked,$v.SizeRemaining,$shrink,$d.LargestFreeExtent) -join '|'";
    internal static Disk Scan(){
        var path=Path.Combine(Environment.SystemDirectory,@"WindowsPowerShell\v1.0\powershell.exe");
        var args="-NoProfile -NonInteractive -EncodedCommand "+Convert.ToBase64String(Encoding.Unicode.GetBytes(query));
        try{
            using(var p=Process.Start(new ProcessStartInfo(path,args){UseShellExecute=false,CreateNoWindow=true,RedirectStandardOutput=true,RedirectStandardError=true})){
                var output=p.StandardOutput.ReadToEndAsync();
                p.BeginErrorReadLine();
                if(!p.WaitForExit(45000)){p.Kill();return new Disk();}
                if(p.ExitCode==0 && output.Wait(2000))return Disk.Parse(output.Result.Trim());
            }
        }catch(Exception){ /* A failed probe never enables a plan. */ }
        return new Disk();
    }
    internal sealed class Disk {
        const long unit=1073741824;
        string drive,secure,locked;
        bool supported;
        int number;
        long free,shrink,extent;
        static string Size(long n){return n<0?T("bilinmiyor","unknown"):(n/unit)+" GiB"+" ("+(n/1048576)+" MiB)";}
        static string State(string n){return n=="1"?T("açık","on"):n=="0"?T("kapalı","off"):T("bilinmiyor","unknown");}
        internal static Disk Parse(string input){
            var a=input.Split('|');
            var d=new Disk();
            if(a.Length!=8 || a[0].Length!=1 || a[0][0]<'A' || a[0][0]>'Z' ||
               !int.TryParse(a[1],out d.number) || d.number<0 ||
               !long.TryParse(a[5],out d.free) || d.free<0 ||
               !long.TryParse(a[6],out d.shrink) ||
               !long.TryParse(a[7],out d.extent) || d.extent<0)return new Disk();
            d.drive=a[0]+":";
            d.supported=a[2]=="1";d.secure=a[3];d.locked=a[4];
            return d;
        }
        internal string Report(int gib,bool backup,bool key){
            if(drive==null)return T("Durun. Disk okunamadı. Erişim izinlerini kontrol edip taramayı yenileyin.","Stop. Disk scan failed. Check permissions and rescan.");
            var issues=new List<string>();
            if(!supported)issues.Add(T("Sağlıklı, yazılabilir x64 UEFI/GPT ve NTFS düzeni doğrulanamadı.","Cannot verify a healthy, writable x64 UEFI/GPT and NTFS layout."));
            if(secure!="0" && secure!="1")issues.Add(T("Güvenli Önyükleme durumu doğrulanamadı. Kuruluma devam etmeyin.","Secure Boot status is unknown. Do not proceed."));
            if(locked!="0" && locked!="1")issues.Add(T("BitLocker durumu belirsiz. Windows'ta şifrelemeyi doğrulayın.","BitLocker status is uncertain. Verify encryption in Windows."));
            if(gib<32)issues.Add(T("En az 32 GiB seçin.","Select at least 32 GiB."));
            if(locked=="1")issues.Add(T("Şifreli Windows diskinde bu kurulum yolu desteklenmiyor. Korumayı değiştirmeyin.","This setup path does not support encrypted Windows drives. Leave protection unchanged."));
            if(locked=="1" && !key)issues.Add(T("Kurtarma anahtarına çevrimdışı erişimi doğrulayın.","Verify offline access to your recovery key."));
            if(!backup)issues.Add(T("Dosya yedeğinizi ve Windows kurtarma ortamını doğrulayın.","Verify your file backup and Windows recovery media."));
            long need=gib*unit;
            bool separate=extent>=need;
            if(!separate && (shrink<need || free<=need))issues.Add(T("Tek parça alan yetersiz. Windows bölümünün yeterince küçültülebileceği doğrulanamadı.","No sufficient contiguous space. Windows shrink capacity is insufficient or unknown."));
            string plan=issues.Count>0?T("Durun. ","Stop. ")+String.Join(Environment.NewLine,issues):
                T("Yalnızca plan. ","Plan only. ")+(separate?
                    T("Ayrılmamış alanı canlı oturumda doğrulayın. Windows'u küçültmeyin.","Check the unallocated space in the live session. Do not shrink Windows."):
                    T("Windows Disk Yönetimi'nde önerilen küçültme miktarı ","Proposed reduction in Windows Disk Management is ")+(gib*1024)+" MiB. "+
                    T("Windows için yeterli boş alan bırakın. İşlemden sonra tekrar tarayın.","Leave adequate free space for Windows. Rescan afterwards."));
            if(secure=="1")plan+=Environment.NewLine+T(
                "UEFI, Microsoft imzalı Debian shim önyükleyicisine güvenmelidir. Bu araç bunu doğrulayamaz. Diskte değişiklik yapmadan önce güncel canlı USB'yi Güvenli Önyükleme açıkken başlatın. Canlı ortamda imza doğrulaması etkin değilse veya açılış başarısız olursa durun.",
                "UEFI must trust the Microsoft-signed Debian shim. This tool cannot verify that trust. Before changing the disk, boot the updated live USB with Secure Boot on. Stop if startup fails or signature verification is not active in the live session.");
            return String.Join(Environment.NewLine,new[]{plan,"",
                T("Disk ","Disk ")+number+" · Windows "+drive+" · "+gib+" GiB",
                T("Windows boş alanı ","Free within Windows ")+Size(free),
                T("En büyük ayrılmamış alan ","Largest unallocated extent ")+Size(extent),
                T("En fazla küçültme ","Maximum shrink ")+Size(shrink),
                T("Güvenli Önyükleme ","Secure Boot ")+State(secure)+" · BitLocker "+State(locked),"",
                T("Bu araç diski değiştirmez. Önce canlı USB'de sesi ve klavyeyi sınayın. Diski silmeyin. Windows, EFI ve kurtarma bölümlerini biçimlendirmeyin.",
                  "This tool leaves disks unchanged. Test audio and keyboard from a live USB first. Never erase the disk or format Windows, EFI or recovery partitions.")});
        }
    }
    readonly TextBox result=new TextBox{Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill,ShortcutsEnabled=true};
    readonly NumericUpDown size=new NumericUpDown{Minimum=32,Maximum=65536,Value=150,Width=135};
    readonly CheckBox backup=new CheckBox{AutoSize=true},key=new CheckBox{AutoSize=true};
    readonly Button scan=new Button{AutoSize=true},review=new Button{AutoSize=true};
    Disk disk;
#if STANDALONE
    [STAThread] static void Main(){
        Application.EnableVisualStyles();
        Application.Run(new DualBoot());
    }
#endif
    internal DualBoot(){
        Text=T("Windows yanında kurulum hazırlığı","Prepare to install alongside Windows");
        StartPosition=FormStartPosition.CenterScreen;
        AutoScaleMode=AutoScaleMode.Font;
        Width=720;Height=530;
        var layout=new TableLayoutPanel{Dock=DockStyle.Fill,ColumnCount=1,RowCount=6,Padding=new Padding(12),AutoScroll=true};
        layout.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        for(int i=1;i<6;i++)layout.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        Controls.Add(layout);
        result.AccessibleName=T("Salt okunur disk raporu","Read-only disk report");
        result.Text=T("Disk taranıyor. Hiçbir değişiklik yapılmayacak.","Scanning disk. No changes will be made.");
        layout.Controls.Add(result,0,0);
        size.AccessibleName=T("AccessiMind OS için hedef alan (GiB)","Target space for AccessiMind OS (GiB)");
        layout.Controls.Add(new Label{Text=size.AccessibleName,AutoSize=true},0,1);
        layout.Controls.Add(size,0,2);
        backup.Text=T("Dosyalarımı yedekledim ve Windows kurtarma ortamım hazır","My files are backed up and Windows recovery media is ready");
        key.Text=T("BitLocker kurtarma anahtarıma çevrimdışı erişebiliyorum","I can access my BitLocker recovery key offline");
        layout.Controls.Add(backup,0,3);layout.Controls.Add(key,0,4);
        var buttons=new FlowLayoutPanel{AutoSize=true,Dock=DockStyle.Fill};
        layout.Controls.Add(buttons,0,5);
        review.Text=T("&Planı incele","Review &plan");scan.Text=T("&Yeniden tara","&Rescan");
        var close=new Button{AutoSize=true,Text=T("&Kapat","&Close"),DialogResult=DialogResult.Cancel};
        buttons.Controls.AddRange(new Control[]{review,scan,close});
        CancelButton=close;
        review.Click+=(s,e)=>Render(true);
        scan.Click+=async(s,e)=>await RefreshDisk();
        Shown+=async(s,e)=>await RefreshDisk();
        size.ValueChanged+=(s,e)=>Render(false);
        backup.CheckedChanged+=(s,e)=>Render(false);
        key.CheckedChanged+=(s,e)=>Render(false);
    }
    void Render(bool focus){
        if(disk==null)return;
        result.Text=disk.Report((int)size.Value,backup.Checked,key.Checked);
        result.Select(0,0);result.ScrollToCaret();
        if(focus)result.Focus();
    }
    async Task RefreshDisk(){
        disk=null;
        scan.Enabled=review.Enabled=false;
        result.Text=T("Disk taranıyor. Hiçbir değişiklik yapılmayacak.","Scanning disk. No changes will be made.");
        size.Focus();
        var data=await Task.Run(()=>Scan());
        if(IsDisposed || Disposing)return;
        disk=data;
        scan.Enabled=review.Enabled=true;
        Render(true);
    }
}
