#!/bin/bash
# Configure a dedicated Debian live root. Does not install a boot loader on a disk.
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
root=$(realpath -e "$1")
test "$root" != /
grep -qx 'VERSION_CODENAME=trixie' "$root/etc/os-release"
cd "$root"
test -f etc/calamares/settings.conf
test -x usr/bin/calamares-install-debian
test -x usr/bin/accessimind-session
test -x usr/sbin/grub-install
test -f usr/lib/grub/i386-pc/boot_hybrid.img
test -d usr/lib/grub/x86_64-efi
# A live image must not inherit the build machine's CPU selection.
sed -i '/^AMD64UCODE_INITRAMFS=/d' etc/default/amd64-microcode
sed -i '/^IUCODE_TOOL_\(INITRAMFS\|SCANCPUS\)=/d' etc/default/intel-microcode
printf '\nAMD64UCODE_INITRAMFS=early\n' >>etc/default/amd64-microcode
printf '\nIUCODE_TOOL_INITRAMFS=early\nIUCODE_TOOL_SCANCPUS=no\n' >>etc/default/intel-microcode
install -Dm644 "$src/Hardware.md" usr/share/doc/accessimind-os/Hardware.md
bash "$src/../desktop/taskbar-install.sh" "$root"
install -Dm755 "$src/disks.py" usr/bin/accessimind-disks
install -Dm755 "$src/hardware.py" usr/bin/accessimind-hardware
install -Dm644 "$src/hardware.desktop" usr/share/applications/accessimind-hardware.desktop
install -Dm755 "$src/preflight.py" usr/bin/accessimind-install
install -Dm644 "$src/live.desktop" usr/share/applications/calamares-install-debian.desktop
install -Dm644 "$src/tune.desktop" etc/xdg/autostart/accessimind-tune.desktop
install -Dm644 "$src/reader.desktop" etc/xdg/autostart/accessimind-reader.desktop
install -Dm644 "$src/defaults.override" usr/share/glib-2.0/schemas/99_accessimind.gschema.override
chroot "$root" glib-compile-schemas /usr/share/glib-2.0/schemas
install -d etc/default/grub.d etc/lightdm/lightdm.conf.d
printf '[Seat:*]\nuser-session=mate\n' >etc/lightdm/lightdm.conf.d/60-accessimind.conf
printf 'GRUB_DISTRIBUTOR="AccessiMind OS"\nGRUB_DISABLE_OS_PROBER=false\n' >etc/default/grub.d/accessimind.cfg
if test -e etc/default/zramswap; then
    printf 'ALGO=lz4\nPERCENT=25\nPRIORITY=100\n' >etc/default/zramswap
fi
# Official Debian live media switch to an on-ISO apt repository to install GRUB.
# Both GRUB platforms are already present. Keep installed firmware update sources.
sed -i -E '/^  - (sources-media|sources-media-unmount|sources-final|bootloader-config)$/d;s/^prompt-install: false/prompt-install: true/' etc/calamares/settings.conf
grep -qx 'prompt-install: true' etc/calamares/settings.conf
grep -qx '  - bootloader' etc/calamares/settings.conf
sed -i 's/^installEFIFallback:.*/installEFIFallback: false/' etc/calamares/modules/bootloader.conf
sed -i -E 's/^([ ]+(productName|shortProductName|versionedName|shortVersionedName|bootloaderEntryName):).*/\1 AccessiMind OS/;s/^([ ]+(version|shortVersion):).*/\1 "1.7.5"/;/^    (productUrl|supportUrl|knownIssuesUrl|releaseNotesUrl|donateUrl):/d;/^slideshow(API)?:/d' etc/calamares/branding/debian/branding.desc
sed -i -E 's/^(show[A-Za-z]+Url:).*/\1 false/' etc/calamares/modules/welcome.conf
# The Debian installer package removes this live-only launcher on the target.
grep -q calamares-settings-debian etc/calamares/modules/packages.conf
# Prevent MATE from speaking twice. Keep Orca installed as the explicit rescue.
if test -f etc/xdg/autostart/orca-autostart.desktop; then
    sed -i '/^OnlyShowIn=/s/MATE;//g' etc/xdg/autostart/orca-autostart.desktop
fi
# Use a neutral icon from the installed adwaita-icon-theme package.
brand=etc/calamares/branding/debian
if test -s usr/share/icons/Adwaita/scalable/devices/computer.svg; then
    cp usr/share/icons/Adwaita/scalable/devices/computer.svg "$brand/computer.svg"
    sed -i -E 's/"(debian-logo|welcome)\.png"/"computer.svg"/' "$brand/branding.desc"
fi
# Force secure greeter mode (no user plug-ins) even when LightDM omits its class.
if test -f etc/lightdm/lightdm-gtk-greeter.conf; then
    cat >usr/bin/accessimind-greeter-reader <<'GREETER'
#!/bin/sh
export XDG_SESSION_CLASS=greeter
exec /usr/bin/accessimind-session
GREETER
    chmod 755 usr/bin/accessimind-greeter-reader
    sed -i -E '/^(reader|a11y-states|at-spi-enabled)=/d' etc/lightdm/lightdm-gtk-greeter.conf
    printf '\nreader=/usr/bin/accessimind-greeter-reader\na11y-states=+reader\nat-spi-enabled=true\n' >>etc/lightdm/lightdm-gtk-greeter.conf
fi

bash "$src/../access/locale-install.sh" "$root"
bash "$src/../access/access-install.sh" "$root"

bash "$src/speech-install.sh" "$root"
bash "$src/dual-setup.sh" "$root"
