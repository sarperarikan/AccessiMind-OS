using System;
using System.Diagnostics;
using System.IO;
using System.Net.NetworkInformation;
using System.Windows.Forms;

internal static class FirstRun {
    const string pref="Accessibility.txt";
    static string Load(){
        var value=PanelSettings.Read(pref).Trim();
        return value.Length==3 && value.Trim('0','1').Length==0 ? value : "100";
    }
    static string bits=Load();
    public static string EnvironmentArgs {
        get{return "AM_BOOT_READER="+bits[0]+" AM_BOOT_MAGNIFIER="+bits[1]+" AM_BOOT_VISION="+bits[2]+" ";}
    }
    public static bool Enabled(int i){return bits[i]=='1';}
    public static bool Save(bool reader,bool lens,bool vision){
        bits=(reader?"1":"0")+(lens?"1":"0")+(vision?"1":"0");
        try{
            return PanelSettings.Write(pref,bits);
        }catch(IOException){return false;}catch(UnauthorizedAccessException){return false;}
    }
}

sealed partial class Wizard {
    const int WifiPage=3,AccessPage=4,SummaryPage=5;
    readonly CheckBox readerChoice=new CheckBox(), lensChoice=new CheckBox(), visionChoice=new CheckBox();
    readonly TextBox network=Readout();
    readonly Button wifi=ActionButton(""), checkNetwork=ActionButton("");
    readonly Label networkHint=new Label(), accessHint=new Label();
    static string Local(string tr,string en){return PanelLanguage.English?en:tr;}
    public bool SaveAccessibility(){
        if(!FirstRun.Save(readerChoice.Checked,lensChoice.Checked,visionChoice.Checked)){
            MessageBox.Show(this,Local("Erişilebilirlik seçenekleri yalnızca bu oturum için geçerli.","Accessibility choices apply to this session only."));
            return false;
        }
        return true;
    }
    void FullRow(int index,Control control){
        var pane=pages[index];
        int row=pane.RowCount++;
        pane.RowStyles.Add(new RowStyle(SizeType.AutoSize));
        control.TabIndex=row;
        control.Margin=new Padding(3,7,3,7);
        if(control!=network)control.AutoSize=true;
        control.Anchor=AnchorStyles.Left|AnchorStyles.Right;
        pane.Controls.Add(control,0,row);
        pane.SetColumnSpan(control,2);
        if(first[index]==null && control.TabStop)first[index]=control;
    }
    void AddFirstRun(){
        network.Height=78;
        FullRow(WifiPage,networkHint);
        FullRow(WifiPage,network);
        FullRow(WifiPage,wifi);
        FullRow(WifiPage,checkNetwork);
        wifi.Click+=(s,e)=>{
            try{Process.Start(new ProcessStartInfo("ms-settings:network-wifi"){UseShellExecute=true});}
            catch(Exception){
                MessageBox.Show(this,Local("Windows Ayarları içinden Ağ ve İnternet bölümünü açın.","Open Network & Internet in Windows Settings."),Text,MessageBoxButtons.OK,MessageBoxIcon.Information);
            }
        };
        checkNetwork.Click+=(s,e)=>{RefreshNetwork();network.Focus();};
        Activated+=(s,e)=>{if(page==WifiPage)RefreshNetwork();};
        FullRow(AccessPage,accessHint);
        FullRow(AccessPage,readerChoice);
        FullRow(AccessPage,lensChoice);
        FullRow(AccessPage,visionChoice);
        readerChoice.Checked=FirstRun.Enabled(0);
        lensChoice.Checked=FirstRun.Enabled(1);
        visionChoice.Checked=FirstRun.Enabled(2);
    }
    void TranslateFirstRun(){
        titles[WifiPage]=Local("Wi-Fi ve ağ bağlantısı","Wi-Fi and network connection");
        titles[AccessPage]=Local("Erişilebilirlik seçenekleri","Accessibility options");
        networkHint.Text=Local("Windows ile aynı bağlantı kullanılır. Ağı Windows’ta seçin ve Alt+Tab ile geri dönün. Çevrimdışı devam etmek için İleri’yi seçin.",
            "Linux shares the Windows connection. Choose a network in Windows, then press Alt+Tab to return. Choose Next to continue offline.");
        network.AccessibleName=Local("Ağ durumu","Network status");
        network.AccessibleDescription=networkHint.Text;
        wifi.Text=Local("&Wi-Fi ayarlarını aç","Open &Wi-Fi settings");
        checkNetwork.Text=Local("Ağ durumunu &yenile","&Refresh network status");
        accessHint.Text=Local("Linux masaüstü açılırken çalışacak araçları seçin. Seçimi Boşluk tuşuyla değiştirin.",
            "Select tools to launch with the Linux desktop. Press Space to toggle each choice.");
        readerChoice.Text=Local("AccessiMind &Okuyucu’yu başlat","Start AccessiMind &Reader");
        readerChoice.AccessibleDescription=accessHint.Text;
        lensChoice.Text=Local("Büyü&teci başlat","Start &Magnifier");
        visionChoice.Text=Local("&Renk ve kontrast ayarlarını aç","Open &Color and contrast settings");
    }
    void RefreshNetwork(){
        try{
            bool available=false,connected=false;
            foreach(var adapter in NetworkInterface.GetAllNetworkInterfaces()){
                if(adapter.NetworkInterfaceType!=NetworkInterfaceType.Wireless80211)continue;
                available=true;
                if(adapter.OperationalStatus==OperationalStatus.Up)connected=true;
            }
            network.Text=(connected?Local("Wi-Fi bağlı.","Wi-Fi connected."):
                available?Local("Wi-Fi bağlı değil.","Wi-Fi disconnected."):Local("Wi-Fi bağdaştırıcısı bulunamadı.","No Wi-Fi adapter found."))+
                " "+Local("İnternet erişimi sınanmadı. Çevrimdışı devam edebilirsiniz.","Internet access was not tested. You may continue offline.");
        }catch(NetworkInformationException){
            network.Text=Local("Ağ bilgisi alınamadı. Çevrimdışı devam edebilirsiniz.","Network status unavailable. You may continue offline.");
        }
        network.Select(0,0);
    }
    string AccessibilitySummary(){
        string result="";
        foreach(var control in new[]{readerChoice,lensChoice,visionChoice})
            result+="\r\n"+control.Text.Replace("&","")+"   "+(control.Checked?Local("Evet","Yes"):Local("Hayır","No"));
        return result;
    }
}
