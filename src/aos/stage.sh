#!/bin/bash
set -euo pipefail
src=$(cd "$(dirname "$0")" && pwd)
R=$(realpath "$1")
test "$R" != /
test -f "$R/etc/debian_version"
B=$PWD
bundle=${READER:-/var/tmp/aos-reader}
app=$(cat "$bundle/app")
pulse=$(cat "$bundle/pulse")
[[ $app = /nix/store/*-linda-* && $pulse = /nix/store/*-libpulseaudio-* ]]
test -f ready.reader
cp -al image/nix "$R/"
test -x "$R$app/bin/linda"
test -e "$R$pulse/lib/libpulse.so.0"
install -Dm644 "$bundle/accessimind_panels.py" "$R$app/share/linda/globalPlugins/accessimind_panels.py"
install -Dm644 "$src/reader/am_selection.py" "$R$app/share/linda/globalPlugins/am_selection.py"
cat >"$R/usr/bin/accessimind-reader" <<END
#!/bin/sh
export LINDA_AUDIO_SINK=pulse
export LINDA_PULSE_LIB=$pulse/lib/libpulse.so.0
exec $app/bin/linda "\$@"
END
chmod 755 "$R/usr/bin/accessimind-reader"
install -Dm755 "$src/common/accessimind-session" "$R/usr/bin/accessimind-session"
install -Dm644 "$src/common/nvda.ini" "$R/etc/skel/.config/linda/nvda.ini"
install -Dm644 "$src/common/AccessiMind-OS.txt" "$R/etc/skel/Desktop/AccessiMind-OS.txt"
install -Dm644 "$src/common/nvda.ini" "$R/etc/accessimind-reader/greeter/nvda.ini"
cat >"$R/etc/os-release.new" <<END
PRETTY_NAME="AccessiMind OS 1.7.6"
NAME="AccessiMind OS"
ID=accessimind
ID_LIKE=debian
VERSION_ID="1.7.6"
VERSION_CODENAME=trixie
END
mv -T "$R/etc/os-release.new" "$R/etc/os-release"
echo accessimind-os-1 >"$R/etc/accessimind-release"
echo 'AccessiMind OS 1.7.6' >"$R/etc/issue"
cat >"$R/etc/apt/sources.list" <<END
deb https://deb.debian.org/debian trixie main
deb-src https://deb.debian.org/debian trixie main
deb https://deb.debian.org/debian trixie-updates main
deb https://deb.debian.org/debian-security trixie-security main
END
if [[ "$2" == native ]]; then
    sed -i 's/ main$/ main non-free-firmware/' "$R/etc/apt/sources.list"
fi
bash "$src/desktop/taskbar-install.sh" "$R"
doc="$R/usr/share/doc/accessimind-os"
mkdir -p "$doc"
cp "$bundle"/{linda-source.tar.gz,copying.txt,PROVENANCE.txt,paths} "$src/common/NOTICE.txt" "$doc/"
chroot "$R" dpkg-query -W -f='${binary:Package}\t${Version}\t${source:Package}\t${source:Version}\n' >"$doc/packages.tsv"
python3 "$src/sources.py" "$doc" "$B/Sources"
if grep -Ei '^(coco-patcher|ubuntu-mate|.*:.*ubuntu)' "$doc/packages.tsv"; then exit 4; fi
install -Dm755 "$src/chrome/install.sh" "$R/usr/local/sbin/accessimind-install-chrome"
install -Dm644 "$src/chrome/README.md" "$doc/Chrome.md"
case "$2" in
app)
    bash "$src/access/access-install.sh" "$R" --wsl
    install -Dm755 "$src/panel/am-share" "$R/usr/local/sbin/am-share"
    install -Dm755 "$src/panel/am-drive" "$R/usr/local/sbin/am-drive"
    for tool in am-broker am-desktop am-key am-stop; do install -Dm755 "$src/panel/session/$tool" "$R/usr/local/bin/$tool";done
    mkdir -p "$R/mnt/Shared" "$R/mnt/Windows"
    cat >"$R/etc/wsl.conf" <<END
[automount]
enabled=false
mountFsTab=false
[interop]
enabled=false
appendWindowsPath=false
[user]
default=reader
[boot]
systemd=false
END
    chroot "$R" useradd -m -U -u 1000 -s /bin/bash -K HOME_MODE=0700 reader
    for name in Shared Windows; do
       ln -s "/mnt/$name" "$R/home/reader/Desktop/$name"
       ln -s "/mnt/$name" "$R/home/reader/$name"
    done
    cp "$doc"/{copying.txt,PROVENANCE.txt,NOTICE.txt,paths,packages.tsv,debian-sources.tsv} "$src/../AccessiMind OS/Legal/"
    ;;
native)
    install -Dm644 "$src/chrome/install.desktop" "$R/usr/share/applications/accessimind-install-chrome.desktop"
    ;;
*) exit 2;;
esac
bash "$src/office/setup.sh" "$R"
bash "$src/store/setup.sh" "$R"
# Include the standalone Reader commands in both fresh native and WSL images.
readerModules="$src/../reader-standalone"
(cd "$readerModules" && sha256sum --strict -c BUILD-SHA256SUMS)
install -m644 "$readerModules"/globalPlugins/am_*.py "$R$app/share/linda/globalPlugins/"
python3 -B "$readerModules/core/integrate.py" "$R$app/share/linda"
if [[ "$2" = native ]];then
    install -Dm644 "$readerModules/71-accessimind-touchpad.rules" "$R/usr/lib/udev/rules.d/71-accessimind-touchpad.rules"
fi
install -d "$R/usr/share/doc/accessimind-reader"
install -m644 "$readerModules"/docs/usage-*.md "$R/usr/share/doc/accessimind-reader/"

bash "$src/ai/setup.sh" "$R"
bash "$src/opendive/setup.sh" "$R"
# Do not ship build-machine state or DNS configuration.
for file in etc/resolv.conf etc/machine-id var/lib/dbus/machine-id var/lib/systemd/random-seed;do
    if test -f "$R/$file" || test -L "$R/$file";then unlink "$R/$file";fi
done
ln -s /etc/machine-id "$R/var/lib/dbus/machine-id"
if test "$2" = native; then touch "$R/etc/machine-id"; fi
find "$R/var/log" -type f -exec truncate -s 0 {} +
find "$R/var/lib/apt/lists" -type f -delete
