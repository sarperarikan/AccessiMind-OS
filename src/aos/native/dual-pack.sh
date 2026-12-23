#!/bin/bash
# Release overlay for the approved 1.7.4 add-on edition. Use a fresh unpacked preview tree.
set -euo pipefail
work=$(realpath -e "${1:?staged tree}")
[[ $work == /var/tmp/am-public-sb.???????? ]]
root=$work/root
iso=$work/iso
here=$(cd "$(dirname "$0")" && pwd)
dest=$(realpath "$here/../../../../secure-assets")
name=AccessiMind-OS-1.7.4-DualBoot-SecureBoot-Preview2-amd64.iso
out=$work/$name
test ! -e "$out"
test ! -e "$dest/$name"
test ! -e "$iso/live/filesystem.squashfs"
bash "$here/publish-overlay.sh" "$root"
bash "$here/stage-signed.sh" "$root"
bash "$here/dual-setup.sh" "$root"
cmp "$iso/live/vmlinuz" "$root/boot/vmlinuz-6.12.122+deb13-amd64"
printf 'AccessiMind OS 1.7.4 Dual Boot Secure Boot Preview 2 amd64\n' > "$iso/.disk/info"
du -sx --block-size=1 "$root" | cut -f1 >"$iso/live/filesystem.size"
mksquashfs "$root" "$iso/live/filesystem.squashfs" -noappend -no-progress -comp zstd -Xcompression-level 3 -processors 8 -mem 768M -wildcards -e "proc/*" "sys/*" "dev/*" "run/*" "tmp/*" "root/.cache/*" "root/.local/share/calamares/*" "etc/brlapi.key" "etc/ssl/private/*" "etc/ssl/certs/ssl-cert-snakeoil.pem" "var/log/*" "var/cache/debconf/*-old"
(cd "$iso"; sha256sum live/{vmlinuz,initrd.img,filesystem.squashfs} boot/grub/grub.cfg EFI/BOOT/* >SHA256SUMS)
xorriso -as mkisofs -r -V ACCESSIMIND_OS -o "$out" \
    --grub2-mbr "$root/usr/lib/grub/i386-pc/boot_hybrid.img" \
    -partition_offset 16 --mbr-force-bootable \
    -append_partition 2 0xef "$work/boot/efi.img" -appended_part_as_gpt \
    -c boot/grub/boot.cat -b boot/grub/bios.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info \
    -eltorito-alt-boot -e '--interval:appended_partition_2:all::' -no-emul-boot "$iso"
xorriso -indev "$out" -report_el_torito plain > "$work/catalog"
grep -q 'BIOS' "$work/catalog"
grep -q 'UEFI' "$work/catalog"
for f in usr/bin/accessimind-install usr/lib/accessimind-desktop/{dual_guard.py,dual-boot,secure_boot.py,signed/shimx64.efi,signed/grubx64.efi,signed/mmx64.efi} usr/lib/calamares/modules/amloader/main.py usr/lib/calamares/modules/amdual/main.py etc/calamares-dual/settings.conf; do
    unsquashfs -cat "$iso/live/filesystem.squashfs" "$f" | cmp - "$root/$f"
done
(cd "$work"; sha256sum "$name" >"$name.sha256")
unsquashfs -l "$iso/live/filesystem.squashfs" >"$work/files"
if grep -Eq 'etc/brlapi.key$|etc/ssl/private/|ssl-cert-snakeoil|/home/[^/]+/|/root/.ssh/|/etc/NetworkManager/system-connections/' "$work/files"; then exit 1;fi
cp "$out" "$dest/$name.partial"
dd if="$dest/$name.partial" bs=8M status=none | sha256sum | grep -F "$(cut -d" " -f1 "$out.sha256")"
mv "$dest/$name.partial" "$dest/$name"
cp "$out.sha256" "$dest/"
cat "$out.sha256"
