"""Map exact installed source versions to signed Debian Sources entries."""
import pathlib, sys, re
out=pathlib.Path(sys.argv[1])
want=set()
for row in (out/'packages.tsv').read_text().splitlines():
    binary,version,source,sv=row.split('\t')
    want.add((source,sv))
def field(item,name):
    m=re.search('^'+name+': (.*)$',item,re.M)
    return m.group(1) if m else ''
seen=set()
with (out/'debian-sources.tsv').open('w') as target:
    for item in pathlib.Path(sys.argv[2]).read_text().split('\n\n'):
        pair=field(item,'Package'),field(item,'Version')
        if pair not in want: continue
        directory=field(item,'Directory')
        if directory.startswith(('pool/updates/main/', 'pool/updates/non-free-firmware/')):
            base='https://deb.debian.org/debian-security/'
        elif directory.startswith(('pool/main/', 'pool/non-free-firmware/')):
            base='https://deb.debian.org/debian/'
        else:
            raise ValueError(directory)
        for sha,size,fn in re.findall('^ ([0-9a-f]{64}) ([0-9]+) (\\S+)$',item,re.M):
            print(*pair,sha,size,base+directory+'/'+fn,sep='\t',file=target)
            seen.add(pair)
print('Debian source versions indexed',len(seen),'of',len(want))
if want-seen: raise SystemExit('Missing sources: '+str(want-seen))
