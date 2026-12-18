#!/bin/bash
# Build as an ordinary user. The package never installs software on a tablet.
set -euo pipefail
cd "$(dirname "$0")"
umask 022
./build.sh
mkdir -p dist
stage=$(mktemp -d build/deb.XXXXXXXX)
trap 'rm -rf -- "$stage"' EXIT
chmod 0755 "$stage"
version=$(awk '/^Version:/ {print $2}' packaging/control)
deb="tab-usb_${version}_all.deb"
ext=tab-usb-native@toonprgmr
install -Dm644 packaging/control "$stage/DEBIAN/control"
install -Dm755 toggle "$stage/usr/bin/tab-usb"
install -Dm644 tabusb.py monitor.py -t "$stage/usr/lib/tab-usb"
install -Dm644 tab-usb.service "$stage/usr/lib/systemd/user/tab-usb.service"
install -Dm644 tab-usb.desktop "$stage/usr/share/applications/tab-usb.desktop"
install -Dm644 "$ext"/{metadata.json,extension.js} -t "$stage/usr/share/gnome-shell/extensions/$ext"
install -Dm644 TabUSB.apk "$stage/usr/share/tab-usb/TabUSB.apk"
install -Dm644 README.md README.en.md -t "$stage/usr/share/doc/tab-usb"
{
    echo "Copyright (C) 2026 ToonRider1983 and Tab USB contributors"
    echo "License: GPL-3.0-or-later"
    echo "Source: https://github.com/ToonRider1983/TabUSB/tree/v$version"
    echo
    cat LICENSE
} > "$stage/usr/share/doc/tab-usb/copyright"
dpkg-deb --root-owner-group --build "$stage" "dist/$deb"
install -m644 TabUSB.apk dist/TabUSB.apk
(cd dist && sha256sum "$deb" TabUSB.apk > SHA256SUMS)
