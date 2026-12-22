using System;
using System.Diagnostics;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading.Tasks;

// Called only after Start.ps1 has verified this installation and its WSL registration.
internal static class Account
{
    public static bool Valid(string name)
    {
        return name != null && name != "root" && name != "nobody" &&
            Regex.IsMatch(name, @"\A[a-z][a-z0-9_-]{0,30}\z", RegexOptions.CultureInvariant);
    }

    public static bool ValidPassword(string password)
    {
        if (String.IsNullOrEmpty(password)) return true;
        if (password.IndexOfAny(new[] { ':', '\r', '\n', '\0' }) != -1) return false;
        try { return new UTF8Encoding(false, true).GetByteCount(password) <= 511; }
        catch (EncoderFallbackException) { return false; }
    }

    // WSL receives only the procedure, account name and Shared path via argv.
    // Account ownership is tracked outside writable homes. All home edits run
    // with the target uid/gid, including the initial creation of desktop links.
    const string Procedure = @"import os, sys, pwd, grp, re, stat, subprocess as sp, tempfile
from pathlib import Path
name, shared = sys.argv[1:]
os.environ['PATH'] = '/usr/sbin:/usr/bin:/sbin:/bin'
os.umask(0o077)
def require(ok, code):
    if not ok:
        sys.exit(code)

require(os.getuid()==0 and Path('/etc/accessimind-release').read_text().strip()=='accessimind-os-1', 20)
require(re.fullmatch('[a-z][a-z0-9_-]{0,30}',name) and name not in ('root','nobody'), 21)
secret = sys.stdin.buffer.read(512)
require(len(secret)<512 and not any(b in secret for b in (0,10,13,58)), 22)
base = Path('/var/lib/accessimind-accounts')
base.mkdir(mode=0o700, exist_ok=True)
require(not base.is_symlink() and base.stat().st_uid==0 and not base.stat().st_mode & 0o077, 20)
marker = base/name
home = Path('/home')/name
try:
    user = pwd.getpwnam(name)
except KeyError:
    require(name!='reader' and not os.path.lexists(home) and not marker.exists(), 21)
    try:
        grp.getgrnam(name)
    except KeyError:
        pass
    else:
        sys.exit(21)
    require(sp.run(['useradd','-m','-U','-K','HOME_MODE=0700','-s','/bin/bash',name]).returncode==0, 23)
    user = pwd.getpwnam(name)
    marker.write_text(str(user.pw_uid))
uid,gid = user.pw_uid,user.pw_gid
require((name=='reader' and uid==1000) or (name!='reader' and 1000<uid<65534 and marker.exists() and marker.read_text()==str(uid)), 21)
require(gid>=1000 and grp.getgrgid(gid).gr_name==name and user.pw_shell=='/bin/bash' and user.pw_dir==str(home), 21)
require(not home.is_symlink() and home.is_dir() and home.stat().st_uid==uid, 21)

pid = os.fork()
if pid==0:
    os.setgroups([])
    os.setgid(gid)
    os.setuid(uid)
    (home/'Desktop').mkdir(exist_ok=True)
    for folder in (home, home/'Desktop'):
        for label in ('Shared','Windows'):
            link = folder/label
            if not os.path.lexists(link):
                link.symlink_to('/mnt/'+label)
    os._exit(0)
require(os.waitpid(pid,0)[1]==0,24)

helper = Path('/usr/local/sbin/am-share')
require(stat.S_ISREG(helper.lstat().st_mode) and helper.stat().st_uid==0 and not helper.stat().st_mode & 0o022, 25)
original=helper.read_text()
target='uid='+str(uid)+',gid='+str(gid)+',umask=077,nosuid,nodev'
updated,n=re.subn('uid=[0-9]+,gid=[0-9]+,umask=0[0-7]{2},nosuid,nodev',target,original)
require(n==1,25)
mount=Path('/mnt/Shared')
if updated!=original or mount.stat().st_uid!=uid:
    if os.path.ismount(mount) or sp.run(['mountpoint','-q',str(mount)]).returncode==0:
        require(sp.run([str(helper),'shared','off']).returncode==0,25)
    if updated!=original:
        with tempfile.NamedTemporaryFile(dir=helper.parent,mode='w',delete=False) as tmp:
            tmp.write(updated)
        os.chmod(tmp.name,0o755)
        os.replace(tmp.name,helper)
    require(sp.run([str(helper),'shared','rw',shared]).returncode==0,25)
require(mount.stat().st_uid==uid,25)
if secret:
    require(sp.run(['chpasswd'],input=name.encode()+b':'+secret+b'\n',stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0,26)
";

    public static async Task Prepare(string name, string password)
    {
        if (!Valid(name)) throw new ArgumentException(PanelLanguage.T("Linux kullanıcı adı geçersiz."));
        if (!ValidPassword(password)) throw new ArgumentException(PanelLanguage.T("Linux parolası geçersiz."));
        string shared = Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"Shared");
        var info = new ProcessStartInfo(Path.Combine(Environment.SystemDirectory,"wsl.exe"),
            "-d AccessiMind-OS --cd / -u root -e /usr/bin/python3 -I -c \"" +
            Procedure.Replace("\r","") + "\" " + name + " \"" + shared + "\"") {
            UseShellExecute=false, CreateNoWindow=true, RedirectStandardInput=true,
            RedirectStandardOutput=true, RedirectStandardError=true
        };
        using (var p = Process.Start(info)) {
            var stdout = p.StandardOutput.BaseStream.CopyToAsync(Stream.Null);
            var stderr = p.StandardError.BaseStream.CopyToAsync(Stream.Null);
            var bytes = Encoding.UTF8.GetBytes(password ?? "");
            try {
                if (bytes.Length>0) await p.StandardInput.BaseStream.WriteAsync(bytes,0,bytes.Length);
            } finally {
                Array.Clear(bytes,0,bytes.Length);
                p.StandardInput.Close();
            }
            await Task.WhenAll(stdout, stderr, Task.Run(()=>p.WaitForExit()));
            switch (p.ExitCode) {
                case 0: return;
                case 21: throw new IOException(PanelLanguage.T("Bu ad ayrılmış veya farklı bir Linux hesabına ait. Başka ad seçin."));
                case 23: throw new IOException(PanelLanguage.T("Linux kullanıcısı oluşturulamadı. Disk alanını ve kullanıcı adını kontrol edin."));
                case 24: throw new IOException(PanelLanguage.T("Kullanıcı masaüstü hazırlanamadı."));
                case 25: throw new IOException(PanelLanguage.T("Paylaşılan klasör hesaba bağlanamadı. Açık paylaşımları kapatıp tekrar deneyin."));
                case 26: throw new IOException(PanelLanguage.T("Linux hesabı hazır ancak parola atanamadı. Parolayı kontrol edip tekrar deneyin."));
                default: throw new IOException(PanelLanguage.T("Linux kullanıcı hesabı hazırlanamadı. WSL bağlantısını ve kurulumu kontrol edin."));
            }
        }
    }
}
