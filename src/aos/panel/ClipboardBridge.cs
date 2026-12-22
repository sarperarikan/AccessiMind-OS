using System;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Threading.Tasks;

// An X11 selection belongs to a live process. WSL reaps xclip's forked
// background child when the launching command ends. Keep it in foreground.
internal sealed class ClipboardBridge : IDisposable {
    readonly string prefix;
    Process owner;
    const int Limit=1048576;
    static readonly Encoding Utf8=new UTF8Encoding(false,true);

    internal ClipboardBridge(string environment) { prefix=environment; }

    internal static void Validate(string text) {
        if (String.IsNullOrEmpty(text) || text.Length>Limit || text.IndexOf('\0')>=0)
            throw new ArgumentException();
    }
    Process Start(bool send) {
        var info=new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"wsl.exe"),
            prefix+(send?"":"/usr/bin/timeout 5 ")+"/usr/bin/xclip -selection clipboard "+
            (send?"-quiet -i":"-o")) {
            UseShellExecute=false,CreateNoWindow=true,RedirectStandardInput=true,
            RedirectStandardOutput=true,RedirectStandardError=true
        };
        var p=Process.Start(info);
        // Never include clipboard data or diagnostic output in panel logs.
        p.BeginErrorReadLine();
        return p;
    }
    static void Stop(Process p) {
        if(p==null)return;
        try {if(!p.HasExited)p.Kill();}
        catch(InvalidOperationException){}
        catch(System.ComponentModel.Win32Exception){}
        finally{p.Dispose();}
    }
    internal async Task<string> ReadAsync() {
        using(var p=Start(false)) {
            p.StandardInput.BaseStream.Close();
            var deadline=Task.Delay(8500);
            try {
                var buf=new byte[32768];
                using(var output=new MemoryStream()) {
                    while(true) {
                        var read=p.StandardOutput.BaseStream.ReadAsync(buf,0,buf.Length);
                        if(await Task.WhenAny(read,deadline)!=read)throw new TimeoutException();
                        int n=await read;
                        if(n==0)break;
                        if(output.Length+n>Limit*3)throw new ArgumentException();
                        output.Write(buf,0,n);
                    }
                    if(!await Task.Run(()=>p.WaitForExit(1500)))throw new TimeoutException();
                    if(p.ExitCode!=0 || output.Length==0)throw new InvalidDataException();
                    var text=Utf8.GetString(output.GetBuffer(),0,(int)output.Length);
                    Validate(text);
                    return text;
                }
            } finally { if(!p.HasExited)Stop(p); }
        }
    }
    static async Task Feed(Process p,byte[] bytes) {
        using(var stdin=p.StandardInput.BaseStream)
            await stdin.WriteAsync(bytes,0,bytes.Length);
    }
    internal async Task SendAsync(string text) {
        Validate(text);
        var bytes=Utf8.GetBytes(text);
        var next=Start(true);
        try {
            var write=Feed(next,bytes);
            if(await Task.WhenAny(write,Task.Delay(8500))!=write)throw new TimeoutException();
            await write;
            for(int i=0;i<4;i++) {
                await Task.Delay(90*(i+1));
                if(next.HasExited)break;
                try {
                    if(await ReadAsync()==text && !next.HasExited) {
                        Stop(owner);
                        owner=next;
                        next=null;
                        return;
                    }
                } catch(InvalidDataException) {}
            }
            throw new IOException();
        } finally { Stop(next); }
    }
    public void Dispose() { Stop(owner);owner=null; }
}
