"""Boot ISO with disposable ext4 disks or pass --windows-fs for NTFS and exFAT."""
import subprocess as sp
import sys
import tempfile
import time
from pathlib import Path

PROBE = r"""#!/bin/bash
mkdir /tmp/aos-disk-probe-once || exit 0
exec > >(sudo -n tee /dev/ttyS0 >/dev/null) 2>&1
set -eu
unset DESKTOP_AUTOSTART_ID
echo AOS_BEGIN
trap 'echo AOS_FAIL' ERR
id
sleep 5
pgrep -x caja
export LC_ALL=C.UTF-8
timeout 15 gio list -a standard::display-name computer:/// > /tmp/computer-list
cat /tmp/computer-list
grep -F AOSUSB /tmp/computer-list || echo "MISSING AOSUSB"
if test -x /usr/bin/accessimind-disks; then
    if [ -z "${SKIP_VIEW:-}" ] && grep -q -- '--list' /usr/bin/accessimind-disks; then
        /usr/local/bin/accessimind-computer </dev/null >/dev/null 2>&1 &
        timeout 35 python3 -u - <<'PY'
import pyatspi as at
import time
desktop = at.Registry.getDesktop(0)
for attempt in range(25):
    time.sleep(.5)
    labels = []
    def visit(node):
        if node.getRole() == at.ROLE_TABLE_CELL and node.getState().contains(at.STATE_SHOWING):
            labels.append(node.name)
        for child in node:
            visit(child)
    for app in desktop:
        if app.name == "caja":
            visit(app)
    if all(any(name in label and "/dev/" in label for label in labels)
           for name in ("AOSDISK", "AOSUSB")):
        print("THIS PC", [label for label in labels if "/dev/" in label])
        break
else:
    raise SystemExit("Missing drive names in This PC: " + repr(labels[:30]))
PY
    fi
    python3 -u - <<'PY'
import runpy
import os
from pathlib import Path
print('Checking disk manager')
window = runpy.run_path('/usr/bin/accessimind-disks', run_name='disk_probe')['Disks']()
labels = [row[0].split(' · ')[0] for row in window.model]
print('MODEL', labels)
if not {'AOSDISK', 'AOSUSB'} <= set(labels):
    raise SystemExit('Test labels missing from the GTK model')
from gi.repository import GLib
def mounted(label):
    return next(row[3] for row in window.model if row[0].startswith(label))
def operate(label, action):
    index = next(i for i, row in enumerate(window.model) if row[0].startswith(label))
    window.view.set_cursor(index)
    window.run_action(action)
    while not window.get_child().get_sensitive():
        GLib.MainContext.default().iteration(True)
    print(label, action, mounted(label), flush=True)
for label in ('AOSDISK', 'AOSUSB'):
    if mounted(label):
        operate(label, 'unmount')
        assert not mounted(label)
    operate(label, 'open')
    assert mounted(label)
    window.refresh()
    print("Mounted details", next(row[0] for row in window.model if row[0].startswith(label)))
    file = Path(mounted(label)) / 'check'
    with file.open('x') as stream:
        stream.write(label)
        stream.flush()
        os.fsync(stream.fileno())
    assert file.read_text() == label
    print('Read/write OK', label)
    operate(label, 'unmount')
    assert not mounted(label)
print('AOS_DONE')
PY
    exit 0
fi
for label in AOSUSB AOSDISK; do
    dev=$(readlink -e "/dev/disk/by-label/$label")
    udisksctl info -b "$dev" | grep IdLabel
    dir=$(findmnt -nr -o TARGET -S "$dev" || true)
    if [ -z "$dir" ]; then
        udisksctl mount --no-user-interaction -b "$dev"
        dir=$(findmnt -nr -o TARGET -S "$dev")
    fi
    test -n "$dir"
    echo "$label" > "$dir/check"
    sync "$dir/check"
    grep -Fx "$label" "$dir/check"
    udisksctl unmount --no-user-interaction -b "$dev"
done
echo AOS_DONE
"""

if '--notifications' in sys.argv[2:]:
    desktop_test = Path(__file__).with_name('probe-notifications.py').read_text()
    PROBE = PROBE.replace('export LC_ALL=C.UTF-8',
                          "timeout 70 python3 -u - <<'NOTIFICATIONS'\n" +
                          desktop_test + "\nNOTIFICATIONS\nexport LC_ALL=C.UTF-8")

iso = Path(sys.argv[1]).resolve(strict=True)
if not iso.is_file() or iso.suffix.lower() != '.iso' or ',' in str(iso):
    raise SystemExit('Expected a regular ISO file')

with tempfile.TemporaryDirectory(prefix='aos-disk-test-') as folder:
    tmp = Path(folder)
    for label in ('AOSDISK', 'AOSUSB'):
        with (tmp / label).open('xb') as f:
            f.truncate(128 << 20)
        command = ['mkfs.ext4', '-q', '-L', label, '-E', 'root_owner=1000:1000']
        if '--windows-fs' in sys.argv[2:]:
            command = (['mkntfs', '-F', '-Q', '-L', label] if label == 'AOSDISK'
                       else ['mkfs.exfat', '-L', label])
        sp.run([*command, label], cwd=tmp, check=True)
    sp.run(['xorriso', '-osirrox', 'on', '-indev', str(iso), '-extract',
            '/live/vmlinuz', 'kernel', '-extract', '/live/initrd.img', 'initrd'],
           cwd=tmp, check=True)
    # Add the test only to this VM's RAM overlay, leaving the ISO immutable.
    hook = tmp / 'scripts/init-bottom/zz-disk-test'
    hook.parent.mkdir(parents=True)
    hook.write_text("""#!/bin/sh
[ "$1" = prereqs ] && exit 0
echo AOS_HOOK >/dev/ttyS0
cat > "$rootmnt/etc/systemd/system/aos-trace.service" <<'EOF'
[Unit]
DefaultDependencies=no
After=local-fs.target
[Service]
ExecStart=/bin/sh -c 'sleep 45; systemctl status live-config.service > /dev/ttyS0'
EOF
mkdir -p "$rootmnt/etc/systemd/system/sysinit.target.wants"
ln -s ../aos-trace.service "$rootmnt/etc/systemd/system/sysinit.target.wants/aos-trace.service"
cat > "$rootmnt/etc/xdg/autostart/aos-test.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=Disk test
Exec=/bin/bash /opt/aos-probe
EOF
cat > "$rootmnt/opt/aos-probe" <<'EOF'
""" + ("SKIP_VIEW=1\n" if "--skip-view" in sys.argv else "") + PROBE + "EOF\n")
    hook.chmod(0o755)
    # initramfs-tools runs a precomputed ORDER list. Keep all its original hooks.
    config = tmp / 'conf/conf.d/aos-disk-test'
    config.parent.mkdir(parents=True)
    config.write_text("echo '/scripts/init-bottom/zz-disk-test' >> /scripts/init-bottom/ORDER\n")
    (tmp / 'initrd').chmod(0o600)
    with (tmp / 'initrd').open('ab') as f:
        f.write(bytes(-f.tell() % 512))
        sp.run(['cpio', '-o', '-H', 'newc'], input=b'scripts/init-bottom/zz-disk-test\nconf/conf.d/aos-disk-test\n',
               cwd=tmp, stdout=f, check=True)
    log = tmp / 'serial'
    print('Boot', iso.name, folder, flush=True)
    vm = sp.Popen([
        'qemu-system-x86_64', '-accel', 'kvm', '-cpu', 'host', '-m', '3072', '-smp', '2',
        '-display', 'none', '-vga', 'std', '-nic', 'none', '-monitor', 'stdio',
        '-serial', 'file:serial', '-kernel', 'kernel', '-initrd', 'initrd',
        '-device', 'intel-hda', '-audiodev', 'none,id=test', '-device', 'hda-output,audiodev=test',
        '-append', 'boot=live components username=liveuser hostname=accessimind locales=tr_TR.UTF-8 '
                   'keyboard-layouts=tr timezone=Europe/Istanbul accessimind.mode=live quiet',
        '-drive', f'file={iso},format=raw,media=cdrom,readonly=on',
        '-drive', 'file=AOSDISK,format=raw,if=virtio',
        '-device', 'qemu-xhci', '-drive', 'file=AOSUSB,format=raw,id=stick,if=none',
        '-device', 'usb-storage,drive=stick,removable=on',
    ], cwd=tmp, stdin=sp.PIPE, stdout=sp.DEVNULL)
    try:
        for elapsed in range(210):
            time.sleep(1)
            output = log.read_text(errors='replace') if log.exists() else ''
            if vm.poll() is not None or 'AOS_DONE' in output or 'AOS_FAIL' in output:
                break
            if elapsed in (20, 30) and 'AOS_BEGIN' not in output:
                # The spoken boot menu waits indefinitely. 1 selects the live desktop.
                vm.stdin.write(b'sendkey 1\n')
                vm.stdin.flush()
        print(output[-4000:])
        if 'AOS_DONE' not in output or 'MISSING ' in output:
            raise SystemExit('Disk probe failed or timed out')
    finally:
        vm.terminate()
        try:
            vm.wait(timeout=8)
        except sp.TimeoutExpired:
            vm.kill()
            vm.wait()
