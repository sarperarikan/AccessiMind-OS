using System;
using System.IO;
using System.Diagnostics;
using System.Text;
using System.Reflection;
using System.Text.RegularExpressions;

internal static partial class Host {
    static byte[] Speak(string line) {
        var f = line.Split(' ');
        if (f.Length!=5 || !Regex.IsMatch(f[0], @"^[a-z]{2}_[A-Z]{2}$")) return new byte[0];
        int rate=int.Parse(f[1]), pitch=int.Parse(f[2]), volume=int.Parse(f[3]);
        if (Math.Min(rate,Math.Min(pitch,volume))<0 || Math.Max(rate,Math.Max(pitch,volume))>100)
            return new byte[0];
        string text=Encoding.UTF8.GetString(Convert.FromBase64String(f[4]));
        text=Regex.Replace(text,@"[\x00-\x1f\x60]"," ");
        if(text.Length>600)return new byte[0];
        return Eci.Render(text,rate,pitch,volume,f[0]);
    }

    static int Main(string[] args) {
        bool direct=args.Length==3 && args[2]=="output";
        if((!direct && args.Length!=2) || !Regex.IsMatch(args[0],@"^[a-z_][a-z0-9_-]{0,31}$")) return 1;
        try {
            var owner=Process.GetProcessById(int.Parse(args[1]));
            string relay;
            using(var src=new StreamReader(Assembly.GetExecutingAssembly().GetManifestResourceStream(direct?"output":"relay")))
                relay="import base64;exec(base64.b64decode('"+Convert.ToBase64String(Encoding.UTF8.GetBytes(src.ReadToEnd()))+"'))";
            string wsl=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Windows),"Sysnative","wsl.exe");
            var info=new ProcessStartInfo(wsl,"-d AccessiMind-OS --cd / -u "+args[0]+" -e /usr/bin/python3 -I -c \""+relay+"\""){
                CreateNoWindow=true,UseShellExecute=false,RedirectStandardInput=true,RedirectStandardOutput=true};
            using(var child=Process.Start(info)){
                owner.EnableRaisingEvents=true;
                owner.Exited+=(s,e)=>Environment.Exit(0);
                if(owner.HasExited)return 0;
                if(direct)return Output(child);
                try {
                    using(var helper=Process.Start(new ProcessStartInfo(Assembly.GetExecutingAssembly().Location,
                        args[0]+" "+Process.GetCurrentProcess().Id+" output"){
                            UseShellExecute=false,CreateNoWindow=true})){}
                }catch(System.ComponentModel.Win32Exception){}
                var output=new BinaryWriter(child.StandardInput.BaseStream);
                string line;
                while((line=child.StandardOutput.ReadLine())!=null){
                    byte[] pcm;
                    try {pcm=Speak(line);} catch(Exception){pcm=new byte[0];}
                    output.Write(pcm.Length);
                    output.Write(pcm);
                    output.Flush();
                }
                child.WaitForExit();
                return child.ExitCode;
            }
        } catch(Exception){return 2;}
    }
}