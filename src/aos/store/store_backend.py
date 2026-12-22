#!/usr/bin/python3 -I
"""AccessiMind Store. Explicitly approved APT and local transactions."""
from pathlib import Path
import os
import socket
import subprocess as sp
import sys

HERE = Path(__file__).resolve().parent
ROWS = [line.split('|') for line in (HERE/'catalog.txt').read_text().splitlines()]
PACKAGES = {row[0] for row in ROWS}
sys.path.insert(0,str(HERE))
from repositories import repo_search, repository_sources, valid_name, candidate
from local_deb import inspect_deb, stage, LOCAL, approved_copy
OPTIONS = ['-o','APT::Get::AllowUnauthenticated=false','-o','Acquire::AllowInsecureRepositories=false']
def t(tr, en):
    return tr if os.environ.get('LC_ALL', os.environ.get('LC_MESSAGES', os.getenv('LANG','tr'))).startswith('tr') else en

def run(*args):
    return sp.run(args, env={'PATH':'/usr/sbin:/usr/bin:/sbin:/bin','LC_ALL':'C',
                              'DEBIAN_FRONTEND':'noninteractive','HOME':'/root' if os.getuid()==0 else str(Path.home())},
                  stdin=sp.DEVNULL, stdout=sp.PIPE, stderr=sp.STDOUT, text=True, errors='replace')

def catalog():
    current = run('/usr/bin/dpkg-query','-W','-f=${Package} ${db:Status-Status} ${Version}\\n')
    if current.returncode:
        raise RuntimeError(t('Paket kayıtları okunamadı.', 'Could not read package records.'))
    versions = {}
    for line in current.stdout.splitlines():
        parts = line.split()
        if len(parts)==3 and parts[1]=='installed':
            versions[parts[0]]=parts[2]
    policy=run('/usr/bin/apt-cache',*OPTIONS,'policy',*sorted(PACKAGES))
    candidates={}
    name=None
    for line in policy.stdout.splitlines():
        if line.endswith(':') and not line.startswith(' '):
            name=line[:-1]
        elif name in PACKAGES and line.startswith('  Candidate: '):
            v=line.split()[-1]
            if v!='(none)':
                candidates[name]=v
    return [dict(package=p, name=n, category=t(ct,ce), description=t(dt,de),
                 installed=versions.get(p,''), version=candidates.get(p,''))
            for p,n,ct,ce,dt,de in ROWS]

def valid(op, pkg):
    return ((op=='refresh' and pkg=='index') or (op=='remove' and pkg in PACKAGES)
            or (op=='install' and valid_name(pkg)) or (op=='local' and LOCAL.fullmatch(pkg) is not None))

def admin(op, pkg):
    if not valid(op,pkg) or os.geteuid()!=0:
        return 2
    os.chdir('/')
    apt=['/usr/bin/apt-get',*OPTIONS,'-o','Acquire::Retries=2','-o','Acquire::https::Timeout=25']
    if op=='remove':
        # dpkg refuses to break dependent packages. Never autoremove or purge.
        result=run('/usr/bin/dpkg','--remove',pkg)
    elif op=='refresh':
        result=run(*apt,'-o','APT::Update::Error-Mode=any','update')
    elif op=='local':
        with approved_copy(pkg) as path:
            result=run(*apt,'--no-remove','--no-install-recommends','-y','install',path)
    else:
        version=candidate(pkg)
        if not version:
            return 2
        result=run(*apt,'--no-remove','--no-upgrade','--no-install-recommends','-y','install',pkg+'='+version)
    if result.returncode:
        print(result.stdout[-1600:],file=sys.stderr)
        return 1
    return 0

def install_deb(path, sha256):
    with stage(path, sha256) as request:
        return transact(request, 'local')

def transact(pkg, op):
    if not valid(op,pkg):
        raise RuntimeError(t('Bu işlem desteklenmiyor.', 'Unsupported operation.'))
    if Path('/usr/local/bin/am-broker').exists():
        address=Path.home()/'.cache/accessimind-os/store.sock'
        try:
            with socket.socket(socket.AF_UNIX) as s:
                s.settimeout(900)
                s.connect(str(address))
                s.sendall(f'{op} {pkg}'.encode('ascii'))
                result=s.recv(64)
        except (TimeoutError, OSError):
            raise RuntimeError(t('Mağaza destekli AccessiMind OS panelinden Linux oturumunu başlatın. İşlemin durumunu listeyi yeniden açarak kontrol edin.',
                                 'Start Linux from the store-enabled AccessiMind OS panel. Reopen the list to check transaction status.')) from None
    else:
        code=sp.run(['/usr/bin/pkexec',str(HERE/'store_backend.py'),op,pkg]).returncode
        result={0:b'ok',126:b'cancel',127:b'denied'}.get(code,b'failed')
    if result==b'cancel':
        return t('İşlem iptal edildi.', 'Operation cancelled.')
    if result==b'denied':
        raise RuntimeError(t('Yönetici izni alınamadı.', 'Administrator approval unavailable.'))
    if result==b'busy':
        raise RuntimeError(t('Başka bir işlem sürüyor.', 'Another transaction is running.'))
    if result!=b'ok':
        raise RuntimeError(t('İşlem tamamlanamadı. Ağı, paket bağımlılıklarını ve disk alanını kontrol edin. F5 ile listeyi güncelleyin.',
                             'Operation failed. Check network, dependencies and disk space. Refresh with F5.'))
    return {'local':t('Yerel paket işlemi tamamlandı.', 'Local package operation completed.'),
            'refresh':t('Paket listesi güncellendi.', 'Package list refreshed.'),
            'install':t('Uygulama kuruldu.', 'Application installed.'),
            'remove':t('Uygulama kaldırıldı.', 'Application removed.')}[op]

def refresh():
    return transact('index','refresh')

if __name__=='__main__':
    try:
        sys.exit(admin(*sys.argv[1:]) if len(sys.argv)==3 else 2)
    except (RuntimeError, OSError) as exc:
        print(str(exc), file=sys.stderr)
        sys.exit(1)
