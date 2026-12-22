# The fixture has only a text file, no scripts or device/network access.
mkdir -p "$r/tmp/fixture/DEBIAN" "$r/tmp/fixture/usr/share/accessimind-check"
cat > "$r/tmp/fixture/DEBIAN/control" <<'EOF'
Package: accessimind-check
Version: 1.0
Section: misc
Priority: optional
Architecture: all
Maintainer: Local Tests <test@example.invalid>
Description: Local file installation fixture
EOF
echo verified > "$r/tmp/fixture/usr/share/accessimind-check/proof"
chroot "$r" dpkg-deb --build /tmp/fixture "/tmp/Office file.deb"
chroot "$r" /usr/bin/python3 -B - <<'PY'
import sys, os, subprocess as sp
sys.path.insert(0,'/usr/lib/accessimind-store')
import store_backend as b
from local_deb import stage, staging_path
path='/tmp/Office file.deb'
info=b.inspect_deb(path)
assert info['package']=='accessimind-check'
assert info['architecture']=='all'
try:
    with stage(path,'0'*64):
        raise AssertionError('changed package accepted')
except RuntimeError:pass
with stage(path,info['sha256']) as request:
    cmd=['/usr/lib/accessimind-store/store_backend.py','local',request]
    dest=staging_path(request.split(':')[-1])
    with dest.open('ab') as f:f.write(b'changed')
    assert sp.run(cmd).returncode!=0
    assert not os.path.exists('/usr/share/accessimind-check/proof')
with stage(path,info['sha256']) as request:
    sp.run(['/usr/lib/accessimind-store/store_backend.py','local',request],check=True)
assert open('/usr/share/accessimind-check/proof').read().strip()=='verified'
print('Local file and change detection passed')
PY
test ! -e "$base/usr/share/accessimind-check/proof"
chroot "$r" "$helper" install hello
test -x "$r/usr/bin/hello"
echo 'Non-catalog repository installation passed'
