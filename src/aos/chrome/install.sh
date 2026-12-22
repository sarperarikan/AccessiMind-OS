#!/bin/bash
# Google Chrome is downloaded from Google on the end user's machine.
set -euo pipefail
test "$(id -u)" = 0
test "$(cat /etc/accessimind-release)" = accessimind-os-1
test "$(dpkg --print-architecture)" = amd64
export LC_ALL=C DEBIAN_FRONTEND=noninteractive
if ! dpkg-query -W -f='${db:Status-Status}' google-chrome-stable 2>/dev/null | grep -qx installed; then
key=EB4C1BFD4F042F6DDDCCEC917721F63BD38B4796
mkdir -p /etc/apt/keyrings
work=$(mktemp -d)
curl -fsSL https://dl.google.com/linux/linux_signing_key.pub -o "$work/key"
gpg --homedir "$work" --batch --import "$work/key"
gpg --homedir "$work" --export "$key" >"$work/keyring"
test -s "$work/keyring"
install -m644 "$work/keyring" /etc/apt/keyrings/accessimind-chrome.gpg
echo 'deb [arch=amd64 signed-by=/etc/apt/keyrings/accessimind-chrome.gpg] https://dl.google.com/linux/chrome/deb/ stable main' >/etc/apt/sources.list.d/accessimind-chrome.list
test -f /etc/default/google-chrome || printf 'repo_add_once="false"\nrepo_reenable_on_distupgrade="false"\n' >/etc/default/google-chrome

apt-get -o Acquire::Retries=2 -o APT::Update::Error-Mode=any update
apt-get install --no-install-recommends -y google-chrome-stable </dev/null
fi
mkdir -p /usr/local/share/applications
cat >/usr/bin/accessimind-chrome <<'WRAPPER'
#!/bin/sh
set -eu
export ACCESSIBILITY_ENABLED=1 NO_AT_BRIDGE=0
case "${LC_ALL:-${LC_MESSAGES:-${LANG:-}}}" in
    en*) lang=en-US ;;
    tr*) lang=tr ;;
    *) lang=en-US ;;
esac
exec /usr/bin/google-chrome-stable --force-renderer-accessibility --ozone-platform=x11 --lang="$lang" --no-first-run --no-default-browser-check "$@"
WRAPPER
chmod 755 /usr/bin/accessimind-chrome
for id in google-chrome com.google.Chrome; do
    entry=/usr/share/applications/$id.desktop
    if test -f "$entry"; then
        sed 's|^Exec=/usr/bin/google-chrome-stable|Exec=/usr/bin/accessimind-chrome|' "$entry" >"/usr/local/share/applications/$id.desktop"
    fi
done
if command -v update-desktop-database >/dev/null; then update-desktop-database /usr/local/share/applications; fi
cat >/usr/share/glib-2.0/schemas/95_accessimind_chrome.gschema.override <<'KEYS'
[org.mate.Marco.global-keybindings]
run-command-12='<Alt><Mod4>c'
[org.mate.Marco.keybinding-commands]
command-12='accessimind-chrome'
KEYS
glib-compile-schemas --strict /usr/share/glib-2.0/schemas
google-chrome-stable --version
