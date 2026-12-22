"""Build isolated WSL app variants. Only ship files from the explicit allowlist."""
import hashlib, os, re, shutil, subprocess as sp, sys, tempfile, zipfile
from pathlib import Path
src=Path(__file__).resolve().parents[2]
project=src.parent if src.name=="Kaynaklar" else src
public="--public" in sys.argv
out=project/("GitHubRelease/assets" if public else "Paketler/Windows")
out.mkdir(parents=True,exist_ok=True)
base=project/"AccessiMind OS"
payload=project/"aos-payload"
if not (payload/"System.tar.gz").is_file():payload=base
name="AccessiMind-OS-1.5-Portable-x64.zip"
def digest(p):
    with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
def checksum(p):
    h=digest(p)
    p.with_name(p.name+".sha256").write_text(h+"  "+p.name+"\n")
    return h

def build(tmp,variant):
    tree=tmp/variant
    dest=tree/"files"
    dest.mkdir(parents=True)
    for folder in ("panel","ibm","opendive/ollama"):
        for p in (src/"aos"/folder).glob("*"):
            if p.is_file() and p.suffix in (".cs",".ps1",".txt",".py"):
                target=tree/folder/p.name
                target.parent.mkdir(parents=True,exist_ok=True)
                if p.suffix not in (".cs",".ps1"):shutil.copyfile(p,target); continue
                text=p.read_text(encoding="utf-8-sig").replace("AccessiMind-OS","AccessiMind-OS-"+variant)
                target.write_text(text,encoding="utf-8-sig")
    if public:
        import runpy
        runpy.run_path(str(src/"aos/panel/bundle_extras.py"))["prepare"](src,tree)
    sp.run(["powershell.exe","-NoProfile","-NonInteractive","-ExecutionPolicy","RemoteSigned","-File",str(tree/"panel/build.ps1"),"-Destination",str(dest)]+(["-PublicRelease"] if public else []),check=True)
    (dest/"Chrome").mkdir()
    for file in ["Chrome.ps1","README.md","install.sh"]:
        p=src/"aos/chrome"/file
        if file.endswith(".ps1"):
            (dest/"Chrome"/file).write_text(p.read_text(encoding="utf-8-sig").replace("AccessiMind-OS","AccessiMind-OS-"+variant),encoding="utf-8-sig")
        else:shutil.copyfile(p,dest/"Chrome"/file)
    return dest

def main():
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        portable=build(tmp,"Portable")
        installed=build(tmp,"Installed")
        if "--compile" in sys.argv:return
        assert digest(payload/"System.tar.gz")== (payload/"System.tar.gz.sha256").read_text().split()[0].lower()
        if not public:assert digest(base/"Personal.tar")==re.search(r'Digest = "([0-9a-f]+)"',(src/"aos/panel/Personal.cs").read_text(encoding="utf8"))[1]
        files={p.relative_to(portable).as_posix():p for p in portable.rglob("*") if p.is_file()}
        files.update({p.relative_to(base).as_posix():p for p in (base/"Legal").glob("*") if p.is_file()})
        files.update({"System.tar.gz":payload/"System.tar.gz","System.tar.gz.sha256":payload/"System.tar.gz.sha256"})
        if not public:files["Personal.tar"]=base/"Personal.tar"
        for lang in ("tr","en"):
            guide="Guide-"+lang+".md"
            path=src/"aos/panel"/guide
            if public:
                text=path.read_text(encoding="utf-8").replace("This personal package","This package").replace(" Keep personal add-ons private.","").replace("Kişisel paketiniz için","Bu paket için").replace(" Paketteki kişisel eklentileri başkalarına dağıtmayın.","")
                path=tmp/guide
                path.write_text(text,encoding="utf-8-sig")
            files[guide]=path
        if public:
            allowed={"AccessiMindOS.exe","Start.ps1","Probe.ps1","OllamaBridge.exe","Guide-tr.md","Guide-en.md","Chrome/Chrome.ps1","Chrome/README.md","Chrome/install.sh","System.tar.gz","System.tar.gz.sha256"}
            allowed.update("Legal/"+n for n in ("NOTICE.txt","PROVENANCE.txt","Store.md","copying.txt","debian-sources.tsv","packages.tsv","paths"))
            if set(files)!=allowed:raise ValueError(set(files)^allowed)
        archive=out/name
        temp=out/(name+".building")
        with zipfile.ZipFile(temp,"w",allowZip64=True) as z:
            for key,p in files.items():
                if p.is_symlink():raise ValueError(key)
                z.write(p,"AccessiMind OS/"+key)
        with zipfile.ZipFile(temp) as z:
            assert z.testzip() is None
            assert set(z.namelist())=={"AccessiMind OS/"+n for n in files}
        temp.replace(archive)
        sha=checksum(archive)
        print(archive,sha,flush=True)
        nsis=Path(os.environ["ProgramFiles(x86)"])/"NSIS/makensis.exe"
        deletes='\n'.join('Delete "$INSTDIR\\'+key.replace('/','\\')+'"' for key in files)
        (tmp/"delete.nsh").write_text(deletes,encoding="utf-8-sig")
        ps=(src/"aos/panel/expand.ps1").read_text(encoding="utf-8-sig").replace("@HASH@",sha)
        (tmp/"expand.ps1").write_text(ps,encoding="utf-8-sig")
        setup=out/"AccessiMind-OS-1.5-Setup-x64.exe"
        sp.run([str(nsis),"/V2",*(["/DPUBLIC_RELEASE"] if public else []),"/INPUTCHARSET","UTF8","/DSTAGE="+td,"/DOUTPUT="+str(setup),"/DPORTABLE="+name,str(src/"aos/panel/setup.nsi")],check=True)
        print(setup,checksum(setup),flush=True)
if __name__=="__main__":main()
