"""Store repository API v1. Read-only, no cache writes or network access.

APT reads enabled .list and .sources entries and applies its policy. Results
are snapshots; callers must recheck candidate(package) before installation
and let APT enforce authentication. Refresh indices separately with F5.
"""
import heapq
import os
import re
import subprocess
from urllib.parse import urlsplit

_LIMIT = 100
_CACHE = '/usr/bin/apt-cache'
_GET = '/usr/bin/apt-get'


def _t(tr, en):
    lang = next((os.environ[k] for k in ('LC_ALL', 'LC_MESSAGES', 'LANG')
                 if os.environ.get(k)), 'tr')
    return tr if lang.startswith('tr') else en


def valid_name(name):
    # Do not allow APT's trailing command modifiers or architecture selectors.
    return isinstance(name, str) and bool(re.fullmatch('[a-z0-9][a-z0-9.+-]{0,126}[a-z0-9.]', name))


def _run(*argv):
    # Never surface subprocess diagnostics (may include private mirror URLs).
    try:
        return subprocess.run(argv, env={'LC_ALL': 'C', 'PATH': '/usr/bin:/bin'},
                              stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, errors='replace',
                              timeout=25, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        raise RuntimeError(_t('Paket dizini okunamadı. F5 ile yenileyin.',
                              'Could not read package index. Refresh with F5.')) from None


def _targets(configured=False):
    flags = ['--no-release-info'] if configured else []
    data = _run(_GET, 'indextargets', *flags, '--format',
                '$(SITE)\t$(RELEASE)\t$(COMPONENT)\t$(TRUSTED)', 'Identifier: Packages')
    for line in data.splitlines():
        fields = line.split('\t')
        if len(fields) == 4 and (configured or fields[3] == 'yes'):
            site, release, component = fields[:3]
            yield site.rstrip('/'), release, component


def repository_sources():
    """Show host, release and component only. Never print full URLs or keys."""
    trusted = set(_targets())
    rows = set()
    for target in _targets(configured=True):
        site, release, component = target
        try:
            parsed = urlsplit(site)
            host = parsed.hostname if parsed.scheme in ('http', 'https') else None
        except ValueError:
            host = None
        if not host or not re.fullmatch('[a-zA-Z0-9.:-]+', host):
            host = _t('Yerel veya özel depo', 'Local or private source')
        labels = [x for x in (release, component) if re.fullmatch('[a-zA-Z0-9.+_-]{1,48}', x)]
        status = (_t('Dizin hazır', 'Index ready') if target in trusted else
                  _t('Dizin doğrulanmadı. F5 ile yenileyin.', 'Index not verified. Refresh with F5.'))
        rows.add(' — '.join([host, *labels, status]))
    return '\n'.join(sorted(rows)) or _t('Etkin paket deposu yok.', 'No enabled package repositories.')


def _policy(names):
    sources = {(site, release + '/' + component) for site, release, component in _targets()}
    allowed = {}
    current = installed = version = selected = ''
    for line in _run(_CACHE, 'policy', *names).splitlines():
        if line.endswith(':') and not line.startswith(' '):
            current = line[:-1]
            installed = version = selected = ''
            continue
        parts = line.split()
        if not parts or not valid_name(current):
            continue
        if parts[0] == '***':
            parts = parts[1:]
        if len(parts) == 2:
            if parts[0] == 'Installed:':
                installed = '' if parts[1] == '(none)' else parts[1]
            elif parts[0] == 'Candidate:':
                version = parts[1]
            elif parts[1].lstrip('-').isdigit():
                selected = parts[0]
        elif (len(parts) == 5 and parts[-1] == 'Packages' and selected == version
              and (parts[1].rstrip('/'), parts[2]) in sources):
            allowed[current] = (version, installed)
    return allowed


def _rows(names):
    allowed = _policy(names)
    if not allowed:
        return []
    records = {}
    for paragraph in _run(_CACHE, '--no-all-versions', 'show', *allowed).split('\n\n'):
        fields = dict(row.split(': ', 1) for row in paragraph.splitlines()
                      if not row.startswith(' ') and ': ' in row)
        name = fields.get('Package')
        if not fields.get('Filename') or name not in allowed:
            continue
        version, installed = allowed[name]
        if version != fields.get('Version'):
            continue
        desc = fields.get('Description') or fields.get('Description-en') or name
        records[name] = dict(package=name, name=name, version=version, installed=installed,
                             category=_t('Depolar', 'Repositories'), description=desc[:400],
                             removable=False)
    return [records[name] for name in names if name in records]


def candidate(name):
    """Return an exact repository version or '' for unavailable or virtual packages."""
    if not valid_name(name):
        return ''
    rows = _rows([name])
    return rows[0]['version'] if rows else ''


def repo_search(query):
    """Bounded literal substring search, no regex or option from the user."""
    query = query.strip().lower()
    if not query:
        return []
    if not re.fullmatch('[a-z0-9.+-]{1,80}', query):
        raise RuntimeError(_t('Paket adını girin. Örneğin vlc veya mate-calc.',
                              'Enter a package name such as vlc or mate-calc.'))
    names = (p for p in _run(_CACHE, 'pkgnames').splitlines()
             if query in p and valid_name(p))
    best = heapq.nsmallest(_LIMIT, names, key=lambda p: (not p.startswith(query), len(p), p))
    return _rows(best) if best else []
