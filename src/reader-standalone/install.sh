#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
lang=${LC_ALL:-${LC_MESSAGES:-${LANG:-en}}}
msg() { if [[ $lang == tr* ]]; then echo "$2"; else echo "$1"; fi; }
die() { msg "$@" >&2; exit 1; }
dry=no
mode=auto
for arg in "$@"; do
 case $arg in
 --dry-run) dry=yes;;
 --portable) mode=portable;;
 *) echo 'bash install.sh [--dry-run] [--portable]'; exit 2;;
 esac
done
[[ $(uname -sm) == 'Linux x86_64' ]] || die 'Requires Linux x86_64' 'Linux x86_64 gerekiyor'
if [[ $mode == auto ]]; then
 mode=portable
 if [[ -r /etc/os-release ]]; then
  . /etc/os-release
  for os in "${ID:-}" ${ID_LIKE:-}; do
   case $os in
   debian|ubuntu) mode=deb; break;;
   opensuse*|suse|sles) mode=suse; break;;
   fedora|rhel|centos) mode=rpm; break;;
   arch|manjaro) mode=arch; break;;
   esac
  done
 fi
fi
name=accessimind-reader-preview-1.1.4-linux-x86_64
case $mode in
 deb) files=(packages/deb/*.deb); cmd=(apt install);;
 rpm) files=(packages/rpm/*.rpm); cmd=(dnf install);;
 suse) files=(packages/rpm/*.rpm); cmd=(zypper install);;
 arch) files=(packages/arch/*.pkg.tar.zst); cmd=(pacman -U);;
 portable) files=("packages/portable/$name.tar.zst");;
esac
file=${files[0]}
if [[ ! -f "$file" ]]; then
 case $mode in
  deb) files=(accessimind-reader-preview_1.1.4-1_amd64.deb);;
  rpm|suse) files=(accessimind-reader-preview-1.1.4-1.x86_64.rpm);;
  arch) files=(accessimind-reader-preview-1.1.4-1-x86_64.pkg.tar.zst);;
  portable) files=("$name.tar.zst");;
 esac
 file=${files[0]}
fi
[[ ${#files[@]} == 1 && -f $file ]] || die 'Check package directory' 'Paket dizinini kontrol edin'
echo "$file"
hash=$(awk -v p="$file" '$2==p || $2=="packages/deb/"p || $2=="packages/rpm/"p || $2=="packages/arch/"p || $2=="packages/portable/"p {print $1}' SHA256SUMS)
[[ $hash =~ ^[0-9a-f]{64}$ ]] || die 'Missing checksum' 'Dosya özeti bulunamadı'
printf '%s  %s\n' "$hash" "$file" | sha256sum -c -
if [[ $mode != portable ]]; then
 echo "sudo ${cmd[*]} ./$file"
 [[ $dry == yes ]] && exit 0
 if (( EUID )); then exec sudo "${cmd[@]}" "./$file"; else exec "${cmd[@]}" "./$file"; fi
fi
base=$HOME/.local/opt
echo "$base/$name"
[[ $dry == yes ]] && exit 0
(( EUID )) || die 'Run without sudo' 'Sudo kullanmadan çalıştırın'
for tool in python3 tar zstd; do command -v "$tool" >/dev/null || die "Install $tool" "$tool kurun"; done
mkdir -p "$base"
if [[ -e "$base/$name" || -L "$base/$name" ]]; then
 die 'Directory already exists. Check install.py inside it.' 'Dizin zaten var. İçindeki install.py dosyasını kontrol edin.'
fi
tmp=$(mktemp -d "$base/.reader-XXXXXXXX")
trap 'chmod -R u+w -- "$tmp" && rm -rf -- "$tmp"' EXIT
tar --zstd -xf "$file" -C "$tmp"
mv -Tn "$tmp/$name" "$base/$name"
[[ ! -e "$tmp/$name" ]]
python3 "$base/$name/install.py"
