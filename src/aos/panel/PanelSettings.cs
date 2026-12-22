using System;
using System.IO;
using System.Text;

// Only known, short text preferences travel with this application folder.
internal static class PanelSettings {
    static readonly string root=AppDomain.CurrentDomain.BaseDirectory;
    static readonly string folder=Path.Combine(root,"Settings");
    static readonly string[] legacy={"Startup.txt","PanelLanguage.txt","Accessibility.txt","DesktopCpus.txt"};
    static readonly UTF8Encoding utf8=new UTF8Encoding(false,true);
    static void Check(string path){
        try{
            if((File.GetAttributes(path)&FileAttributes.ReparsePoint)!=0)throw new IOException("Settings");
        }catch(FileNotFoundException){}catch(DirectoryNotFoundException){}
    }
    static string Target(string key){
        if(Path.GetFileName(key)!=key || !key.EndsWith(".txt",StringComparison.Ordinal))throw new IOException("Settings");
        Check(folder);
        string path=Path.Combine(folder,key);
        Check(path);
        return path;
    }
    public static string Read(string key){
        try{
            var path=Target(key);
            bool migrate=!File.Exists(path) && Array.IndexOf(legacy,key)>=0;
            if(migrate){path=Path.Combine(root,key);Check(path);}
            if(!File.Exists(path) || new FileInfo(path).Length>4096)return "";
            string text=File.ReadAllText(path,utf8);
            if(migrate)Write(key,text);
            return text;
        }catch(IOException){}catch(UnauthorizedAccessException){}catch(DecoderFallbackException){}
        return "";
    }
    public static string[] Lines(string key){
        return Read(key).Replace("\r","").TrimEnd('\n').Split('\n');
    }
    public static bool Write(string key,string value){
        try{
            var path=Target(key);
            Directory.CreateDirectory(folder);
            Check(folder);
            var temp=Path.Combine(folder,Guid.NewGuid().ToString("N")+".tmp");
            try{
                File.WriteAllText(temp,value,utf8);
                Check(path);
                if(File.Exists(path))File.Replace(temp,path,null);
                else File.Move(temp,path);
                return true;
            }finally{if(File.Exists(temp))File.Delete(temp);}
        }catch(IOException){}catch(UnauthorizedAccessException){}catch(NotSupportedException){}
        return false;
    }
    public static string Support(string user){
        if(!Account.Valid(user))throw new ArgumentException("user");
        return "Support-"+user+".txt";
    }
    public static string Launch(string user){
        return Read(Support(user)).Trim()=="1"?"AM_HIDE_SUPPORT=1 ":"";
    }
}
