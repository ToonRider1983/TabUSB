#!/bin/bash
# Exercise dpkg in a temporary root with the host's dependency records only.
set -euo pipefail
cd "$(dirname "$0")/.."
version=$(awk '/^Version:/ {print $2}' packaging/control)
deb="dist/tab-usb_${version}_all.deb"
(cd dist && sha256sum -c SHA256SUMS)
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
mkdir -p "$root/var/lib/dpkg"/{info,updates,triggers}
awk 'BEGIN {RS=""; ORS="\n\n"} /^Package: / && !/^Package: tab-usb\n/ {print}' \
    /var/lib/dpkg/status > "$root/var/lib/dpkg/status"
fakeroot dpkg --root="$root" --no-triggers --install "$deb" 2>"$root/log" || {
    tail -25 "$root/log" >&2
    exit 1
}
test -x "$root/usr/bin/tab-usb"
desktop-file-validate "$root/usr/share/applications/tab-usb.desktop"
systemd-analyze --user verify "$root/usr/lib/systemd/user/tab-usb.service"
cmp dist/TabUSB.apk "$root/usr/share/tab-usb/TabUSB.apk"
cmp tab-usb-native@toonprgmr/extension.js "$root/usr/share/gnome-shell/extensions/tab-usb-native@toonprgmr/extension.js"
(cd "$root/usr/lib/tab-usb" && /usr/bin/python3 -B -c 'import tabusb')
fakeroot dpkg --root="$root" --no-triggers --purge tab-usb 2>"$root/log" || {
    tail -25 "$root/log" >&2
    exit 1
}
test ! -e "$root/usr/bin/tab-usb"
test ! -e "$root/usr/share/tab-usb/TabUSB.apk"
echo 'Package installation and removal passed.'
