#!/bin/bash
# Use disposable regular files exclusively. Debian fallback registers the private
# shim entry from BOOTX64.CSV in this VM's own temporary EFI variable store.
set -euo pipefail
root=$(realpath -e "${1:?supply staged Debian root}")
deps=$(realpath -e "${2:?supply unpacked Debian signed boot dependencies}")
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d /var/tmp/am-sb-installed.XXXXXXXX)
echo "$work"
cd "$work"
ovmf=$deps/usr/share/OVMF
shim=$deps/usr/lib/shim
grub=$deps/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed
signed=$root/usr/lib/accessimind-desktop/signed
cmp "$signed/grubx64.efi" "$grub"
cmp "$signed/shimx64.efi" "$shim/shimx64.efi.signed"
cmp "$signed/mmx64.efi" "$shim/mmx64.efi.signed"
kernel=$(ls "$root"/boot/vmlinuz-*-amd64 | sort -V | tail -1)
for f in "$kernel" "$shim/shimx64.efi.signed" "$grub";do "$deps/usr/bin/sbverify" --list "$f" >"$(basename "$f").signatures";done
mtool(){ "$root/usr/bin/$1" -i esp.img "${@:2}"; }
truncate -s 64M esp.img
mtool mformat -F ::
mtool mmd ::EFI ::EFI/BOOT ::EFI/AccessiMindOS
mtool mcopy "$shim/shimx64.efi.signed" ::EFI/BOOT/BOOTX64.EFI
mtool mcopy "$shim/fbx64.efi.signed" ::EFI/BOOT/fbx64.efi
mtool mcopy "$signed/shimx64.efi" ::EFI/AccessiMindOS/shimx64.efi
mtool mcopy "$signed/grubx64.efi" ::EFI/AccessiMindOS/grubx64.efi
printf 'shimx64.efi,AccessiMindOS,,AccessiMindOS\r\n' | iconv -t UTF-16LE > csv
mtool mcopy csv ::EFI/AccessiMindOS/BOOTX64.CSV

mkdir -p tree/@/boot/grub
cp "$kernel" tree/@/boot/vmlinuz
cat >tree/@/boot/grub/grub.cfg <<'CFG'
serial --unit=0 --speed=115200
terminal_output serial
echo AccessiMind-test-config
linux /@/boot/vmlinuz console=ttyS0,115200 panic=0
initrd /@/boot/test-initrd
boot
CFG
mkdir -p initramfs/dev
gcc -static -Os -s -x c -o initramfs/init - <<'C'
#include <unistd.h>
#include <sys/reboot.h>
int main(void){
    static const char result[] = "AccessiMind-test-init-ok\n";
    if (write(1, result, sizeof(result)-1) < 0) return 1;
    reboot(RB_POWER_OFF);
    for (;;) pause();
}
C
(cd initramfs;find . -print0 | cpio --quiet -0 -o -H newc) >tree/@/boot/test-initrd
truncate -s 256M linux.img
"$root/usr/sbin/mkfs.btrfs" -q -r tree linux.img
uuid=$(blkid -s UUID -o value linux.img)
(cd "$here"; python3 -B - "$uuid" <<'PYTHON'
from secure_boot import redirect
import sys
sys.stdout.buffer.write(redirect(sys.argv[1], '/@/boot/grub'))
PYTHON
) >loader.cfg
mtool mcopy loader.cfg ::EFI/AccessiMindOS/grub.cfg
truncate -s 324M disk.img
sfdisk disk.img >gpt.log <<'GPT'
label: gpt
start=2048, size=131072, type=U
start=133120, size=524288, type=L
GPT
dd if=esp.img of=disk.img bs=1M seek=1 conv=notrunc status=none
dd if=linux.img of=disk.img bs=1M seek=65 conv=notrunc status=none
cp "$ovmf/OVMF_VARS_4M.ms.fd" vars.fd
timeout 45 qemu-system-x86_64 -accel kvm -cpu host -smp 2 -m 1536 -machine q35,smm=on -global driver=cfi.pflash01,property=secure,value=on -drive "if=pflash,format=raw,readonly=on,file=$ovmf/OVMF_CODE_4M.secboot.fd" -drive if=pflash,format=raw,file=vars.fd -drive file=disk.img,format=raw,if=virtio,snapshot=on -display none -nic none -serial file:serial.log -monitor none >qemu.log
grep -iE 'AccessiMind-test-config|Linux version|secure boot|secureboot|locked down' serial.log |cut -c1-140
grep -q 'Linux version' serial.log
grep -qi 'Secure boot enabled' serial.log
grep -qi 'Kernel is locked down from EFI Secure Boot' serial.log
grep -q 'AccessiMind-test-init-ok' serial.log
grep -q 'AccessiMind-test-config' serial.log
echo "PASS Secure Boot signed Debian kernel and test initramfs through Btrfs /@/boot"
