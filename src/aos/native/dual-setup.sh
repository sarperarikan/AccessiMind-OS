#!/bin/bash
set -eu
src=$(cd "$(dirname "$0")" && pwd)
root=$(realpath -e "$1")
test "$root" != /
test -x "$root/usr/sbin/mkfs.btrfs"
test -x "$root/usr/sbin/sfdisk"
bash "$src/dual-boot-install.sh" "$root"
install -Dm755 "$src/preflight.py" "$root/usr/bin/accessimind-install"
install -Dm644 "$src/dual_guard.py" "$root/usr/lib/accessimind-desktop/dual_guard.py"
install -Dm755 "$src/dual_launch.py" "$root/usr/lib/accessimind-desktop/dual_launch.py"
job=$root/usr/lib/calamares/modules/amdual
install -Dm644 "$src/dual_job.py" "$job/main.py"
printf '%s\n' '---' 'type: job' 'name: amdual' 'interface: python' 'script: main.py' >"$job/module.desc"
conf=$root/etc/calamares-dual
mkdir -p "$conf"
brand="$root/etc/calamares/branding/debian/branding.desc"
grep -q "^slideshow:" "$brand" || echo "slideshow: [accessimind-os.png]" >>"$brand"
cp -a "$root/etc/calamares/." "$conf/"
test "$(grep -cx '  - partition' "$conf/settings.conf")" = 2
sed -i '/^- show:/,/^- exec:/{/^  - partition$/d;};s/^  - partition$/  - amdual/' "$conf/settings.conf"
grep -qx '  - amdual' "$conf/settings.conf"
grep -qx 'prompt-install: true' "$conf/settings.conf"
grep -qx 'installEFIFallback: false' "$conf/modules/bootloader.conf"
! grep -qx '  - partition' "$conf/settings.conf"

ln -sfn /usr/share/calamares/qml "$conf/qml"
loader=$root/usr/lib/x86_64-linux-gnu/calamares/modules/bootloader
dual=$root/usr/lib/calamares/modules/amloader
mkdir -p "$dual"
install -m644 "$src/secure_loader.py" "$dual/main.py"
install -Dm644 "$src/secure_boot.py" "$root/usr/lib/accessimind-desktop/secure_boot.py"
sed 's/"bootloader"/"amloader"/;s/"partition"/"amdual"/' "$loader/module.desc" > "$dual/module.desc"
cp "$conf/modules/bootloader.conf" "$conf/modules/amloader.conf"
sed -i '/^  - bootloader$/d; /^  - initramfs$/a\  - amloader' "$conf/settings.conf"

grep -qx "  - amloader" "$conf/settings.conf"

for doc in Hardware.md DualBoot-en.md DualBoot-tr.md;do
    install -Dm644 "$src/$doc" "$root/usr/share/doc/accessimind-os/$doc"
done
