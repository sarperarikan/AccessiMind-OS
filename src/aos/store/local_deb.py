"""Local packages: inspect as a regular user, copy to protected storage before apt."""
from contextlib import contextmanager
import hashlib
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess as sp
import tempfile

LOCAL = re.compile(r'([a-z0-9][a-z0-9+.-]{1,127}):([0-9a-f]{64}):([0-9a-f]{32})')
MAX = 2 * 1024**3

def text(tr, en):
    lang = os.environ.get('LC_ALL') or os.environ.get('LC_MESSAGES') or os.getenv('LANG','tr')
    return tr if lang.startswith('tr') else en

def failure():
    return RuntimeError(text('Geçerli bir Debian paketi seçin. Boyut sınırı 2 GiB.',
                             'Select a valid Debian package, no larger than 2 GiB.'))

@contextmanager
def opened(path):
    if not str(path).lower().endswith('.deb'):
        raise failure()
    try:
        fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
    except OSError:
        raise failure() from None
    with os.fdopen(fd,'rb') as stream:
        info=os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or not 0<info.st_size<=MAX:
            raise failure()
        yield stream

def metadata(stream):
    stream.seek(0)
    low={'user':'nobody','group':'nogroup','extra_groups':[]} if os.geteuid()==0 else {}
    try:
        result=sp.run(['/usr/bin/dpkg-deb','-f','-','Package','Version','Architecture','Description'],
                      stdin=stream,stdout=sp.PIPE,stderr=sp.DEVNULL,timeout=25,
                      env={'PATH':'/usr/bin:/bin','LC_ALL':'C.UTF-8'},cwd='/',**low)
    except (sp.TimeoutExpired,OSError):
        raise failure() from None
    if result.returncode:
        raise failure()
    fields={}
    for line in result.stdout.decode('utf8','replace').splitlines():
        if line and not line[0].isspace() and ': ' in line:
            k,v=line.split(': ',1)
            fields[k.lower()]=v
    if not re.fullmatch(r'[a-z0-9][a-z0-9+.-]{1,127}',fields.get('package','')) or not re.fullmatch(r'[0-9a-zA-Z:.+~-]{1,160}',fields.get('version','')):
        raise failure()
    arch=sp.check_output(['/usr/bin/dpkg','--print-architecture'],text=True).strip()
    if fields.get('architecture') not in ('all',arch):
        raise RuntimeError(text('Paket mimarisi uyumsuz. Beklenen ', 'Incompatible package. Expected ')+arch+' / all')
    desc=fields.get('description','')
    fields['description']=''.join(c for c in desc if c.isprintable())[:400]
    return fields

def copy_digest(stream, dest=None):
    h=hashlib.sha256()
    n=0
    stream.seek(0)
    for chunk in iter(lambda: stream.read(1024*1024),b''):
        n+=len(chunk)
        if n>MAX:
            raise failure()
        h.update(chunk)
        if dest is not None:
            dest.write(chunk)
    return h.hexdigest(),n

def inspect_deb(path):
    with opened(path) as stream:
        fields=metadata(stream)
        digest,size=copy_digest(stream)
    return dict(fields,sha256=digest,size=f'{size:,} B')

def ensure_match(actual,expected):
    if actual!=expected:
        raise RuntimeError(text('Dosya değişti. Paketi yeniden seçin.', 'File changed. Select the package again.'))

def staging_path(token):
    return Path('/tmp')/('accessimind-'+token+'.deb')

@contextmanager
def stage(path, expected):
    token=secrets.token_hex(16)
    target=staging_path(token)
    with opened(path) as source:
        fd=os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        try:
            with os.fdopen(fd,'wb') as dest:
                digest,_=copy_digest(source,dest)
            ensure_match(digest,expected)
            with opened(target) as verified:
                pkg=metadata(verified)['package']
            yield f'{pkg}:{digest}:{token}'
        finally:
            target.unlink(missing_ok=True)

@contextmanager
def approved_copy(request):
    match=LOCAL.fullmatch(request)
    if not match:
        raise failure()
    name,expected,token=match.groups()
    with tempfile.TemporaryDirectory(prefix='accessimind-',dir='/var/cache/apt') as private:
        target=Path(private)/'package.deb'
        with opened(staging_path(token)) as source, target.open('xb') as dest:
            digest,_=copy_digest(source,dest)
        ensure_match(digest,expected)
        with opened(target) as verified:
            ensure_match(metadata(verified)['package'],name)
        yield str(target)
