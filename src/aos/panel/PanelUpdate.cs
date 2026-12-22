#if PUBLIC_RELEASE
using System;
using System.Diagnostics;
using System.IO;
using System.Net;
using System.Reflection;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Web.Script.Serialization;
using System.Windows.Forms;
using System.Text.RegularExpressions;

[assembly: AssemblyVersion("1.5.1.0")]
internal static class PanelUpdate {
    const string Key = "<RSAKeyValue><Modulus>w4f+pH0G9pzEXChqHQVaDOYWRzjSRCiQ6Lbf4Gwq9dl0dS3Ppf/HlAFR7IYsbAFMc+gvQY5wONwuRwo4GDk+gwcgyv8faR6Gma2p+n7hcZrplnJBZopG8mwdehJh1WEKPcNKZCfO3orT+j4UNpWaCJJxWpruZ+IO40mJAH0ghscY8D/78hVDDwMlRZr9OyYSXotFhuJRnj4jn4+zbB13epVsi976VCjPf3IIc6kruRm1X9u0sGXn2ci7yVTHp1kErebByEbXEcPJZzKfrjER52grqfRsoFtPfYwVeyFjRVyh6Dw67PGYaEl1x09Vbcf8NExJU+Actp8+pPFF1FgvX53+kvHZeg0f5F3QozJ3LJTH3gQNIxUZliaT8v8gHu1G7266bDuqVktJQpLZWpcSSHrtE79sBLg1Ziinkzr7A6ha9SYrbVoIPVO/iP0wThYSgW7Sg3XdX8XJT0SkgVROJNCH/np87o4awDQVEgM898WUwJYAHyErixeDGC2iN+ZF</Modulus><Exponent>AQAB</Exponent></RSAKeyValue>";
    // windows.py expands this marker separately for installed and portable builds.
    const string Distro = "AccessiMind-OS";
    static readonly string Edition = Distro.Substring(Distro.LastIndexOf('-')+1);
    const string Project = "github.com/sarperarikan/AccessiMind-"+"OS";
    static readonly string Root = AppDomain.CurrentDomain.BaseDirectory;
    static readonly string Target = Path.Combine(Root,"AccessiMindOS.exe");
    static readonly Version Current = typeof(PanelUpdate).Assembly.GetName().Version;
    static bool busy;
    static string pending;
    static byte[] expected;
    static Version staged;
    static string T(string tr,string en){return PanelLanguage.English?en:tr;}
    internal static bool Compatible(){
        return (Edition=="Portable" || Edition=="Installed") &&
            File.ReadAllText(Path.Combine(Root,"Start.ps1")).Contains(Distro);
    }
    static byte[] Fetch(string url,int limit){
        var req=(HttpWebRequest)WebRequest.Create(url);
        req.UserAgent="AccessiMindOS-Panel/"+Current;
        req.Timeout=req.ReadWriteTimeout=15000;
        using(var response=req.GetResponse())
        using(var src=response.GetResponseStream())
        using(var data=new MemoryStream()){
            if(response.ResponseUri.Scheme!="https")throw new IOException();
            var b=new byte[32768];
            int n;
            while((n=src.Read(b,0,b.Length))>0){
                if(data.Length+n>limit)throw new IOException();
                data.Write(b,0,n);
            }
            return data.ToArray();
        }
    }
    public class Release { public string tag_name{get;set;} public bool draft{get;set;} public bool prerelease{get;set;} public Asset[] assets{get;set;} }
    public class Asset { public string name{get;set;} }
    internal static Version Latest(string json,Version installed,string edition){
        var list=new JavaScriptSerializer().Deserialize<Release[]>(json);
        Version latest=installed;
        foreach(var r in list){
            if(r.draft || r.assets==null || !Regex.IsMatch(r.tag_name??"",@"^v\d{1,5}\.\d{1,5}\.\d{1,5}$"))continue;
            Version v;
            if(!Version.TryParse(r.tag_name.Substring(1)+".0",out v) || v<=latest)continue;
            string file="Panel-"+edition+".exe";
            if(Array.Exists(r.assets,a=>a.name==file) && Array.Exists(r.assets,a=>a.name==file+".sig"))latest=v;
        }
        return latest;
    }
    internal static bool Verify(byte[] data,byte[] signature,Version version,string edition){
        using(var rsa=new RSACryptoServiceProvider(new CspParameters(24)))
        using(var hash=SHA256.Create()){
            rsa.PersistKeyInCsp=false;
            rsa.FromXmlString(Key);
            byte[] header=Encoding.ASCII.GetBytes("Panel/"+edition+"/"+version.ToString(3)+"\n");
            hash.TransformBlock(header,0,header.Length,header,0);
            hash.TransformFinalBlock(data,0,data.Length);
            return rsa.VerifyHash(hash.Hash,CryptoConfig.MapNameToOID("SHA256"),signature);
        }
    }
    static string Stage(){
        if(!Compatible())throw new IOException();
        ServicePointManager.SecurityProtocol|=SecurityProtocolType.Tls12;
        string api="https://api.github.com/repos/sarperarikan/AccessiMind-"+"OS/releases?per_page=30";
        Version version=Latest(Encoding.UTF8.GetString(Fetch(api,2000000)),Current,Edition);
        if(version==Current)return null;
        string url="https://"+Project+"/releases/download/v"+version.ToString(3)+"/Panel-"+Edition+".exe";
        var sig=Fetch(url+".sig",512);
        var bytes=Fetch(url,8388608);
        if(!Verify(bytes,sig,version,Edition))throw new InvalidDataException();
        expected=sig;
        staged=version;
        string path=Path.Combine(Root,"Panel-"+version.ToString(3)+".exe");
        if(File.Exists(path))path=Path.Combine(Root,Guid.NewGuid().ToString("N")+".exe");
        using(var stream=new FileStream(path,FileMode.CreateNew,FileAccess.Write))stream.Write(bytes,0,bytes.Length);
        if(AssemblyName.GetAssemblyName(path).Version!=version){File.Delete(path);throw new InvalidDataException();}
        return path;
    }
    public static async Task Check(Action<string> report,bool manual){
        if(busy){if(manual)report(T("Denetim sürüyor.","Checking for updates."));return;}
        busy=true;
        try{
            if(pending==null)pending=await Task.Run(()=>Stage());
            if(pending!=null)report(T("Panel güncellemesi doğrulandı. Panel kapandığında uygulanacak.","Panel update verified. It will be applied when you close the panel."));
            else if(manual)report(T("Panel güncel.","Your panel is up to date."));
        }catch(Exception){report(T("Güncelleme denetlenemedi. Mevcut panel korunuyor.","Could not check for updates. Your current panel is unchanged."));}
        finally{busy=false;}
    }
    public static void Finish(){
        try{if(pending!=null && Verify(File.ReadAllBytes(pending),expected,staged,Edition))Process.Start(new ProcessStartInfo(pending,"--apply "+Process.GetCurrentProcess().Id){UseShellExecute=false});}catch(Exception){MessageBox.Show(T("Panel güncellenemedi.","Panel update failed."));}
    }
    internal static void Replace(string source,string target){
        string temp=target+"."+Guid.NewGuid().ToString("N");
        try{
            File.Copy(source,temp);
            File.Replace(temp,target,target+".previous");
        }finally{if(File.Exists(temp))File.Delete(temp);}
    }
    public static bool Bootstrap(string[] args){
        if(String.Equals(Application.ExecutablePath,Target,StringComparison.OrdinalIgnoreCase))return false;
        try{
            if(args.Length==2 && args[0]=="--apply"){
                Process parent=null;
                try{parent=Process.GetProcessById(int.Parse(args[1]));}catch(ArgumentException){}
                if(parent!=null && !parent.WaitForExit(30000))throw new IOException();
            }
            if(!Compatible() || !File.Exists(Target) || AssemblyName.GetAssemblyName(Target).Version>=Current)throw new IOException();
            Replace(Application.ExecutablePath,Target);
            if(args.Length==0)MessageBox.Show(T("Panel güncellendi. AccessiMindOS.exe dosyasını açın.","Panel updated. Open AccessiMindOS.exe."));
        }catch(Exception){MessageBox.Show(T("Panel güncellenemedi. Paneli kapatın ve doğru sürümü uygulama klasöründe çalıştırın.","Could not update. Close the panel and run the matching edition inside the app folder."));}
        return true;
    }
}
#endif
