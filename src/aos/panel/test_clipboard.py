"""Run the compiled bridge on an isolated X server. Does not use the Windows clipboard."""
import os, subprocess as sp, tempfile
from pathlib import Path

root = Path(__file__).parent
prefix = ['wsl.exe','-d','AccessiMind-OS','-u','reader','--cd','/','-e']
source = r"""
using System;
using System.Threading;
class ClipTest {
    static void Main(string[] args) {
        using (var bridge = new ClipboardBridge("-d AccessiMind-OS -u reader --cd / -e env DISPLAY="+args[0]+" XAUTHORITY="+args[1]+" ")) {
            foreach (var sample in new[]{"Deneme", "\uFEFFIğdır Çığ 🌐\r\nİzmir\n ", new string('ğ',1048576)}) {
                bridge.SendAsync(sample).GetAwaiter().GetResult();
                Thread.Sleep(400);
                if (sample != bridge.ReadAsync().GetAwaiter().GetResult()) throw new Exception("Readback failed");
                Console.WriteLine("Verified "+sample.Length);
            }
            foreach (var invalid in new[]{"", "bad\0text", new string('a',1048577)}) {
                try { bridge.SendAsync(invalid).GetAwaiter().GetResult(); }
                catch (ArgumentException) { continue; }
                throw new Exception("Invalid input accepted");
            }
        }
    }
}
"""
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    (p/'Test.cs').write_text(source,encoding='utf-8-sig')
    csc = Path(os.environ['WINDIR'])/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    sp.run([csc,'/nologo','/codepage:65001','/out:'+str(p/'Test.exe'),root/'ClipboardBridge.cs',p/'Test.cs'],check=True)
    with sp.Popen(prefix+['xvfb-run','-a','sh','-c','echo "$DISPLAY $XAUTHORITY"; read done'],stdin=sp.PIPE,stdout=sp.PIPE) as server:
        display,auth = server.stdout.readline().decode().split()
        assert display.startswith(':') and display != ':75' and auth.startswith('/tmp/')
        try:
            sp.run([p/'Test.exe',display,auth],timeout=45,check=True)
        finally:
            server.stdin.write(b'done\n')
            server.stdin.close()
