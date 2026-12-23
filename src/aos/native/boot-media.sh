#!/bin/bash
# Repack the private 1.6 media after replacing the live initrd. No changes to the source ISO.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
base=${AOS_BUILD:-/var/tmp/aos-build}
src=${AOS_SOURCE:-$base/ibm-personal.staged}
work=${AOS_VOICE:-$base/voice17}
root=$src/root
iso=$work/iso
boot=$work/boot
deps=$boot/deps
out=$work/AccessiMind-OS-1.7-Voice-Personal-amd64.iso
case "${1:-}" in
build)
    bash "$here/boot-media.sh" stage
    bash "$here/boot-media.sh" loaders
    bash "$here/voice-initrd.sh" "$src" "$iso"
    bash "$here/boot-media.sh" pack
    ;;
stage)
    mkdir -p "$boot" "$work"/{debs,lists/partial}
    test ! -e "$iso"
    cp -a --reflink=auto "$src/iso" "$iso"
    cd "$work/debs"
    opts=(-o Dir::Etc::sourcelist="$base/deb.list" -o Dir::Etc::sourceparts=- -o Dir::State::lists="$work/lists" -o Acquire::Languages=none)
    apt-get "${opts[@]}" update
    apt-get "${opts[@]}" download grub-efi-ia32-bin grub-efi-amd64-signed shim-signed shim-helpers-amd64-signed ovmf ovmf-ia32 sbsigntool
    ;;
loaders)
    cd "$work/debs"
    sha256sum -c "$here/boot-media.sha256"
    mkdir -p "$deps"
    for pkg in *.deb; do dpkg-deb -x "$pkg" "$deps"; done
    grep -q '^CONFIG_EFI_MIXED=y' "$root"/boot/config-*
    install -m644 "$here/boot-voice.cfg" "$iso/boot/grub/grub.cfg"
    printf 'AccessiMind OS 1.7 Personal amd64\n' > "$iso/.disk/info"
    efi=$iso/EFI/BOOT
    install -m644 "$deps/usr/lib/shim/shimx64.efi.signed" "$efi/BOOTX64.EFI"
    install -m644 "$deps/usr/lib/shim/mmx64.efi.signed" "$efi/mmx64.efi"
    install -m644 "$deps/usr/lib/grub/x86_64-efi-signed/gcdx64.efi.signed" "$efi/grubx64.efi"
    for f in "$efi/BOOTX64.EFI" "$efi/grubx64.efi" "$iso/live/vmlinuz"; do
        "$deps/usr/bin/sbverify" --list "$f" | grep '^signature 1'
    done
    cp "$iso/boot/grub/grub.cfg" "$boot/grub.cfg"
    cp "$efi/"{BOOTX64.EFI,grubx64.efi,mmx64.efi} "$boot/"
    export root boot deps
    unshare --mount --propagation private bash -es <<'NS'
set -euo pipefail
t=$(mktemp -d)
mkdir "$t"/{root,upper,scratch}
mount -t overlay overlay -o "lowerdir=$deps:$root,upperdir=$t/upper,workdir=$t/scratch" "$t/root"
mkdir -p "$t/root/build"
mount --bind "$boot" "$t/root/build"
mount --bind /dev "$t/root/dev"
chroot "$t/root" /bin/bash -es <<'CH'
set -euo pipefail
cd /build
grub-script-check grub.cfg
modules='part_gpt part_msdos fat iso9660 normal linux search search_fs_file configfile test echo boot sleep'
make_loader(){
    grub-mkstandalone -O "$1" --install-modules="$2" --modules="$2" --locales='' --fonts='' --themes='' -o "$3" boot/grub/grub.cfg=grub.cfg
}
make_loader i386-pc "biosdisk $modules" core.img
cat /usr/lib/grub/i386-pc/cdboot.img core.img >bios.img
make_loader i386-efi "$modules" BOOTIA32.EFI
truncate -s 0 efi.img
truncate -s 16M efi.img
mkfs.fat -F 16 efi.img
mmd -i efi.img ::EFI ::EFI/BOOT ::boot ::boot/grub
mcopy -i efi.img BOOTX64.EFI BOOTIA32.EFI grubx64.efi mmx64.efi ::EFI/BOOT/
mcopy -i efi.img grub.cfg ::boot/grub/grub.cfg
mdir -i efi.img ::EFI/BOOT
CH
NS
    install -m644 "$boot/BOOTIA32.EFI" "$efi/"
    install -m644 "$boot/bios.img" "$iso/boot/grub/"
    ;;
pack|probe)
    if [ "$1" = probe ]; then
        iso=$work/probe
        mkdir -p "$iso/live"
        cp -a "$work/iso/"{boot,EFI,.disk} "$iso/"
        cp "$src/iso/live/"{vmlinuz,initrd.img,accessimind-os} "$iso/live/"
        sed -i 's/ quiet / console=ttyS0,115200 /' "$iso/boot/grub/grub.cfg"
        out=$work/probe.iso
    else
        test -s "$iso/live/filesystem.squashfs"
        ! cmp -s "$src/iso/live/initrd.img" "$iso/live/initrd.img" || exit 1
        (cd "$iso"; sha256sum live/{vmlinuz,initrd.img,filesystem.squashfs} boot/grub/grub.cfg EFI/BOOT/* >SHA256SUMS)
    fi

xorriso -as mkisofs -r -V ACCESSIMIND_OS -o "$out" \
    --grub2-mbr "$root/usr/lib/grub/i386-pc/boot_hybrid.img" \
    -partition_offset 16 --mbr-force-bootable \
    -append_partition 2 0xef "$work/boot/efi.img" -appended_part_as_gpt \
    -c boot/grub/boot.cat -b boot/grub/bios.img -no-emul-boot -boot-load-size 4 -boot-info-table --grub2-boot-info \
    -eltorito-alt-boot -e '--interval:appended_partition_2:all::' -no-emul-boot "$iso"
xorriso -indev "$out" -report_el_torito plain -report_system_area plain
(cd "$(dirname "$out")"; sha256sum "$(basename "$out")" >"$out.sha256")
;;
*) echo "usage: $0 build|stage|loaders|probe|pack" >&2;exit 2;;
esac
