#!/bin/bash
# Add a live-only initramfs layer. The installed system keeps its own services.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
orig=$(realpath "$1")
iso=$(realpath "$2")
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
mkdir -p scripts/init-bottom payload
"$orig/root/usr/bin/unmkinitramfs" "$orig/iso/live/initrd.img" unpack
cp unpack/main/scripts/init-bottom/ORDER scripts/init-bottom/
cat >>scripts/init-bottom/ORDER <<'ORDER'

if grep -qw 'boot=live' /proc/cmdline; then
    mkdir -p "$rootmnt/etc/systemd/system/live-config.service.d" "$rootmnt/usr/lib/accessimind-desktop"
    cp /payload/voice.conf "$rootmnt/etc/systemd/system/live-config.service.d/"
    cp /payload/voice*.py /payload/boot-speech "$rootmnt/usr/lib/accessimind-desktop/"
    cp /payload/accessimind-welcome /payload/live-config "$rootmnt/usr/bin/"
fi
ORDER
install -m755 "$src/voice-menu.py" payload/voice-menu.py
install -m644 "$src/voice-audio.py" payload/voice_audio.py
install -m755 "$orig/root/usr/bin/accessimind-welcome" payload/
install -m755 "$orig/root/usr/lib/accessimind-desktop/boot-speech" payload/
install -m755 "$orig/root/usr/bin/live-config" payload/
sed -i 's@Path("/proc/cmdline").read_text()@Path("/run/accessimind-boot.cmdline").read_text() if Path("/run/accessimind-boot.cmdline").is_file() else Path("/proc/cmdline").read_text()@g' payload/accessimind-welcome
sed -i 's@cmd = read("/proc/cmdline")@cmd = read("/run/accessimind-boot.cmdline") or read("/proc/cmdline")@' payload/boot-speech
sed -i 's@$(cat /proc/cmdline)@$(cat /run/accessimind-boot.cmdline || cat /proc/cmdline)@' payload/live-config
for f in payload/{accessimind-welcome,live-config,boot-speech}; do grep -q 'accessimind-boot.cmdline' "$f"; done
cat >payload/voice.conf <<'EOF'
[Unit]
After=systemd-udev-trigger.service keyboard-setup.service
[Service]
TimeoutStartSec=infinity
StandardInput=tty-force
StandardOutput=tty
StandardError=journal
TTYPath=/dev/tty3
TTYReset=yes
Environment=LANG=C.UTF-8
Environment=PATH=/usr/sbin:/usr/bin:/sbin:/bin
ExecStartPre=/usr/bin/python3 -B /usr/lib/accessimind-desktop/voice-menu.py
EOF
bash -n payload/live-config
python3 -B -c 'import sys; [compile(open(p).read(),p,"exec") for p in sys.argv[1:]]' payload/*.py payload/boot-speech payload/accessimind-welcome
( cat "$orig/iso/live/initrd.img"
  pad=$(( (4 - $(stat -c %s "$orig/iso/live/initrd.img") % 4) % 4 ))
  head -c "$pad" /dev/zero
  find scripts payload -print0 | cpio --null --quiet -o -H newc
) > "$iso/live/initrd.img.new"
mv "$iso/live/initrd.img.new" "$iso/live/initrd.img"
