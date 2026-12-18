#!/bin/bash
# Build the Android viewer without Gradle. Never put the signing key in the APK.
set -euo pipefail
cd "$(dirname "$0")"
umask 077
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/Android/Sdk}}"
tools="$sdk/build-tools/36.0.0"
jar="$sdk/platforms/android-36/android.jar"
if [[ ! -r "$jar" || ! -x "$tools/d8" ]]; then
    echo 'Install Android SDK packages platforms;android-36 and build-tools;36.0.0 and set ANDROID_HOME.' >&2
    exit 1
fi
if [[ -n "${JAVA_HOME:-}" ]]; then
    export PATH="$JAVA_HOME/bin:$PATH"
fi
keydir="${TABUSB_KEY_DIR:-$HOME/.local/share/tab-usb}"
mkdir -p "$keydir" build
work=$(mktemp -d build/apk.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
if [[ ! -e "$keydir/local.p12" && ! -e "$keydir/keypass" ]]; then
    openssl rand -hex 24 >"$keydir/keypass"
    keytool -genkeypair -keystore "$keydir/local.p12" -storetype PKCS12 \
        -storepass:file "$keydir/keypass" -keyalg RSA -keysize 3072 \
        -alias tabusb -validity 7300 -dname 'CN=Tab USB Local'
fi
javac -source 8 -target 8 -Xlint:-options -bootclasspath "$jar:$tools/core-lambda-stubs.jar" -d "$work" Viewer.java
"$tools/d8" --min-api 30 --lib "$jar" --output "$work" "$work"/local/toonprgmr/tabusb/*.class
"$tools/aapt2" link -I "$jar" --manifest AndroidManifest.xml -o "$work/base.apk"
(cd "$work" && zip -q base.apk classes.dex)
"$tools/zipalign" -f 4 "$work/base.apk" "$work/aligned.apk"
"$tools/apksigner" sign --ks "$keydir/local.p12" --ks-pass "file:$keydir/keypass" \
    --out "$work/TabUSB.apk" "$work/aligned.apk"
"$tools/apksigner" verify "$work/TabUSB.apk"
"$tools/aapt" dump permissions "$work/TabUSB.apk"
mv "$work/TabUSB.apk" TabUSB.apk
if [[ -f "$work/TabUSB.apk.idsig" ]]; then
    mv "$work/TabUSB.apk.idsig" TabUSB.apk.idsig
fi
