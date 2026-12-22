#!/bin/bash
# sudo bash aos/native/build.sh /var/tmp/aos-build/native /path/to/AccessiMind-OS-amd64.iso
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
root=$(realpath -e "$1")
out=$(realpath -m "$2")
test "$(id -u)" = 0
test "$root" != /
test ! -e "$out"
test -d "$(dirname "$out")"
case "$out" in "$root"/*) exit 2;; esac
detached() {
    if findmnt -rn -o TARGET | awk -v prefix="$root/" 'index($0,prefix)==1{found=1} END{exit !found}'; then
        echo 'Unmount chroot virtual filesystems first.' >&2
        exit 2
    fi
}
detached
bash "$src/setup.sh" "$root"
work=$(mktemp -d "$(dirname "$root")/native-iso.XXXXXX")
echo "ISO staging $work"
iso=$work/iso
mkdir -p "$iso/live" "$iso/.disk" "$iso/boot/grub"
printf 'AccessiMind OS 1.4 amd64\n' >"$iso/.disk/info"
touch "$iso/live/accessimind-os"
boot=$(mktemp -d "$root/tmp/bootfiles.XXXXXX")
cp "$src/grub.cfg" "$boot/grub.cfg"
# Mount only transient virtual filesystems inside a private namespace.
unshare --mount --propagation private bash -es "$root" "/tmp/$(basename "$boot")" <<'INNER'
root=$1
mount -t proc proc "$root/proc"
mount --bind /dev "$root/dev"
mount --bind /sys "$root/sys"
mount -o remount,bind,ro "$root/sys"
chroot "$root" /bin/bash -es "$2" <<'CHROOT'
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
cd "$1"
kernel=$(ls -1 /boot/vmlinuz-*amd64 | sort -V | tail -1)
version=${kernel#/boot/vmlinuz-}
test -s "$kernel"
if ! test -s "/boot/initrd.img-$version"; then
    update-initramfs -c -k "$version"
else
    update-initramfs -u -k "$version"
fi
lsinitramfs "/boot/initrd.img-$version" | grep -x 'scripts/live'
cp "$kernel" vmlinuz
cp "/boot/initrd.img-$version" initrd.img
modules='font gettext gfxterm video all_video part_gpt part_msdos fat iso9660 normal linux search search_fs_file configfile test echo boot reboot halt'
grub-mkstandalone -O i386-pc --install-modules="biosdisk $modules" --modules="biosdisk $modules" --locales='' --fonts='' --themes='' -o core.img boot/grub/grub.cfg=grub.cfg
cat /usr/lib/grub/i386-pc/cdboot.img core.img >bios.img
grub-mkstandalone -O x86_64-efi --install-modules="$modules" --modules="$modules" --locales='' --fonts='' --themes='' -o BOOTX64.EFI boot/grub/grub.cfg=grub.cfg
truncate -s 16M efi.img
mkfs.fat -F 16 efi.img
mmd -i efi.img ::EFI ::EFI/BOOT
mcopy -i efi.img BOOTX64.EFI ::EFI/BOOT/BOOTX64.EFI
mdir -i efi.img ::EFI/BOOT
CHROOT
INNER
detached
mkdir -p "$iso/EFI/BOOT" "$iso/boot/grub/locale"
cp "$root/usr/share/grub/unicode.pf2" "$iso/boot/grub/"
cp "$root/usr/share/locale/tr/LC_MESSAGES/grub.mo" "$iso/boot/grub/locale/tr.mo"
cp "$boot/BOOTX64.EFI" "$iso/EFI/BOOT/"
mv "$boot/vmlinuz" "$boot/initrd.img" "$iso/live/"
mv "$boot/bios.img" "$boot/grub.cfg" "$iso/boot/grub/"
mv "$boot" "$work/boot"
bash "$src/verify-hardware.sh" "$root"
source "$src/pack.sh"
