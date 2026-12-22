# Always match both boot files to the newest kernel in the staged target.
kernel=$(find "$root/boot" -maxdepth 1 -name 'vmlinuz-*-amd64' -printf '%f\n' | sort -V | tail -1)
test -n "$kernel"
version=${kernel#vmlinuz-}
test -d "$root/usr/lib/modules/$version"
install -m644 "$root/boot/$kernel" "$iso/live/vmlinuz"
install -m644 "$root/boot/initrd.img-$version" "$iso/live/initrd.img"
chroot "$root" dpkg-query -W >"$iso/live/filesystem.packages"
du -sx --block-size=1 "$root" | cut -f1 >"$iso/live/filesystem.size"
mksquashfs "$root" "$iso/live/filesystem.squashfs" -noappend -no-progress -comp zstd -Xcompression-level 7 -processors 4 -mem 768M -wildcards -e "proc/*" "sys/*" "dev/*" "run/*" "tmp/*"
(cd "$iso"; sha256sum live/vmlinuz live/initrd.img live/filesystem.squashfs >SHA256SUMS)
xorriso -as mkisofs -r -V ACCESSIMIND_OS -o "$out" \
    --grub2-mbr "$root/usr/lib/grub/i386-pc/boot_hybrid.img" \
    -partition_offset 16 --mbr-force-bootable \
    -append_partition 2 0xef "$work/boot/efi.img" -appended_part_as_gpt \
    -c boot/grub/boot.cat -b boot/grub/bios.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info \
    -eltorito-alt-boot -e '--interval:appended_partition_2:all::' -no-emul-boot "$iso"
xorriso -indev "$out" -report_el_torito plain -report_system_area plain
(cd "$(dirname "$out")"; sha256sum "$(basename "$out")" >"$out.sha256")
