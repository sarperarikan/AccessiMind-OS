#if PUBLIC_RELEASE
using System;
using System.IO;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Reflection;
using System.Security.Cryptography;

internal static class ReaderExtras {
    public static async Task Install(string user){
        if(!Account.Valid(user))throw new InvalidDataException();
        var info=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"wsl.exe"),
            "-d AccessiMind-OS --cd / -u "+user+" -e /usr/bin/python3 -I -"){
            UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true};
        using(var input=Assembly.GetExecutingAssembly().GetManifestResourceStream("addons"))
        using(var p=Process.Start(info)){
            try{await input.CopyToAsync(p.StandardInput.BaseStream);}
            finally{p.StandardInput.Close();}
            await Task.Run(()=>p.WaitForExit());
            if(p.ExitCode!=0)throw new IOException();
        }
    }

    public static string Helper(){
        var path=Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"AccessiMindIbm-1.5.2.exe");
        using(var input=Assembly.GetExecutingAssembly().GetManifestResourceStream("bridge"))
        using(var sha=SHA256.Create()){
            if(!File.Exists(path)){
                using(var output=new FileStream(path,FileMode.CreateNew,FileAccess.Write))input.CopyTo(output);
                input.Position=0;
            }
            using(var file=File.OpenRead(path)){
                if(!Convert.ToBase64String(sha.ComputeHash(file)).Equals(Convert.ToBase64String(sha.ComputeHash(input))))throw new InvalidDataException();
            }
        }
        return path;
    }
}
#endif
