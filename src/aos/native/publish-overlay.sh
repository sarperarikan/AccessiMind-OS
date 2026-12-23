#!/bin/bash
# Only on a freshly extracted disposable staging tree.
set -euo pipefail
root=$(realpath -e "${1:?staging root}")
[[ "$root" == /var/tmp/am-public-sb.????????/root ]]
cd "$root"
test -f usr/lib/accessimind-desktop/secure_boot.py
test -s opt/accessimind-ibm/ECI.DLL
test "$(find etc/skel/.config/linda/addons -mindepth 1 -maxdepth 1 -type d |wc -l)" -eq 11
test ! -s etc/machine-id
test -z "$(find home root/.ssh etc/NetworkManager/system-connections -type f -print -quit)"
mkdir -p etc/systemd/system/{brltty,cups}.service.d
cat >etc/systemd/system/brltty.service.d/unique-key.conf <<'UNIT'
[Service]
ExecStartPre=/bin/sh -ec 'if ! test -s /etc/brlapi.key; then umask 027; /usr/bin/mcookie > /etc/brlapi.key; fi'
UNIT
cat >etc/systemd/system/cups.service.d/unique-cert.conf <<'UNIT'
[Service]
ExecStartPre=/bin/sh -ec 'if ! test -e /etc/ssl/private/ssl-cert-snakeoil.key; then /usr/sbin/make-ssl-cert generate-default-snakeoil; fi'
UNIT
doc=usr/share/doc/accessimind-os
sed -i '1cAccessiMind OS 1.7.4 Secure Boot Preview 2' "$doc/NOTICE.txt"
sed -i 's/OpenEVV motoru ve IBM dil verileri dağıtıma eklenmemiştir./Bu sürüm IBM ECI motorunu, ses verilerini ve 11 eklenti dizinini içerir./' "$doc/NOTICE.txt"
grep -q "This preview includes IBM" "$doc/NOTICE.txt" || printf '\nThis preview includes IBM ECI and voice data and the 11 add-on directories in addons.txt. Third-party terms still apply. Inclusion does not grant additional redistribution rights.\n' >>"$doc/NOTICE.txt"
find etc/skel/.config/linda/addons -mindepth 1 -maxdepth 1 -type d -printf '%f\n' |LC_ALL=C sort >"$doc/addons.txt"
