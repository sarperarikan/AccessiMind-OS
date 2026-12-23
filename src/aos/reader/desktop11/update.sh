#!/bin/bash
# AccessiMind OS with the pinned Reader runtime only. Do not replace existing reader files.
set -euo pipefail
cd "$(dirname "$0")"
r=$(realpath -e "${2:-/}")
test "$(id -u)" = 0
grep -Fxq accessimind-os-1 "$r/etc/accessimind-release"
d="${r%/}/nix/store/8q5qaqdy607fkkcrbg2kp6xxn6sj8b70-linda-2026.3.1/share/linda/globalPlugins"
[[ $(realpath -e "$d") == "$d" ]]
echo "6b20702f45502eb2f1835bd5ee0feaaa2cfae92f5fd94c94f930e37173a78cb8  $d/accessimind_panels.py" | sha256sum -c --quiet -
sha256sum -c --quiet SHA256SUMS
files=(am_desktop.py am_qt.py am_nemo.py)
for f in "${files[@]}";do
 if [[ -L "$d/$f" ]] || { [[ -e "$d/$f" ]] && ! cmp -s "$f" "$d/$f"; };then echo "Conflict / Çakışma: $f" >&2; exit 1;fi
 test ! -L "$d/$f"
done
case ${1:-check} in
 check) echo "Compatible / Uyumlu";;
 install)
    added=()
    rollback() { for f in "${added[@]}";do cmp -s "$f" "$d/$f" && unlink "$d/$f";done; }
    trap rollback ERR
    for f in "${files[@]}";do
      if [[ ! -e "$d/$f" ]];then
        tmp=$(mktemp "$d/.reader11.XXXXXXXX")
        install -m644 "$f" "$tmp"
        ln -T "$tmp" "$d/$f"
        added+=("$f")
        unlink "$tmp"
      fi
      cmp -s "$f" "$d/$f"
    done
    trap - ERR
    echo "AccessiMind OS Reader 1.1 OK";;
 remove)
    for f in "${files[@]}";do if [[ -f "$d/$f" ]];then unlink "$d/$f";fi;done;;
 *) echo "bash update.sh check|install|remove [root]";exit 2;;
esac
