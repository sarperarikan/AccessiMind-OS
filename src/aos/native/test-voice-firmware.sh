#!/bin/bash
set -euo pipefail
iso=$(realpath "$1")
base=${AOS_BUILD:-/var/tmp/aos-build}
d="$base/voice17/boot/deps/usr/share/OVMF"
dest=$(mktemp -d "$base/firmware-voice.XXXXXX")
echo "$dest"
cd "$dest"
case "$2" in
  sb) code=OVMF_CODE_4M.secboot.fd; vars=OVMF_VARS_4M.ms.fd; fw=(-machine q35,smm=on -global driver=cfi.pflash01,property=secure,value=on);;
  ia) code=OVMF32_CODE_4M.fd; vars=OVMF32_VARS_4M.fd; fw=(-machine q35);;
  bios) fw=();;
  *) exit 1;;
esac
if [ "$2" != bios ]; then
    cp "$d/$vars" vars.fd
    fw+=(-drive "if=pflash,format=raw,readonly=on,file=$d/$code" -drive if=pflash,format=raw,file=vars.fd)
fi
{ sleep 44;echo 'screendump menu.ppm'
  for key in down up;do echo "sendkey $key 150"; sleep 3;echo "screendump $key.ppm";done
  echo 'sendkey 1 150';sleep 58;echo 'screendump desktop.ppm';sleep 1;echo quit
} | qemu-system-x86_64 -accel kvm -cpu host -smp 2 -m 3072 -audiodev wav,id=out,path=speech.wav -device intel-hda -device hda-output,audiodev=out -device qemu-xhci -drive "if=none,id=live,file=$iso,format=raw,readonly=on" -device usb-storage,drive=live,bootindex=1 -monitor stdio -display none -nic none "${fw[@]}" >monitor.log
for shot in *.ppm; do ffmpeg -loglevel error -i "$shot" -vf scale=800:-2 "${shot%.ppm}.png";done
sha256sum *.png
ffmpeg -i speech.wav -af volumedetect -f null - 2>&1 |grep 'max_volume'
