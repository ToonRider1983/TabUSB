#!/bin/bash
# Exercise the real GNOME Shell switcher with a private D-Bus, Wayland and PipeWire.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$(mktemp -d)
trap 'rm -rf -- "$root"' EXIT
export HOME=$root XDG_RUNTIME_DIR=$root XDG_CONFIG_HOME=$root/config XDG_CACHE_HOME=$root/cache XDG_DATA_HOME=$root/data GSETTINGS_BACKEND=memory
unset WAYLAND_DISPLAY DISPLAY XDG_SESSION_ID DBUS_SESSION_BUS_ADDRESS PIPEWIRE_REMOTE GNOME_SHELL_SESSION_MODE
export TABUSB_TEST_DIR="$PWD"
ulimit -c 0
# Use a private streaming process in place of the host systemd unit.
sed "s|'/usr/bin/systemctl'|'/usr/bin/python3', '$root/test-service.py'|g" tab-usb-native@toonprgmr/extension.js > "$root/extension.js"
cp tests/stream_service.py "$root/test-service.py"
zip -jq "$root/test.zip" tab-usb-native@toonprgmr/metadata.json "$root/extension.js"
cat > "$root/shell" <<'WRAP'
#!/bin/bash
exec "${@/1280x720/${TEST_PANEL:-1600x900}}"
WRAP
chmod +x "$root/shell"
timeout 50 dbus-run-session -- bash -eu -c '
pipewire >"$HOME/pipewire.log" 2>&1 & pipe=$!
wireplumber >"$HOME/wp.log" 2>&1 & wire=$!
trap "kill $pipe $wire 2>/dev/null || true" EXIT
gnome-shell-test-tool --headless --disable-animations --wrap "$HOME/shell" --extension "$HOME/test.zip" "$TABUSB_TEST_DIR/tests/native-switch.js"
' > "$root/test.log" 2>&1 || { grep -E 'TABTEST|Traceback|Error:|test-service.py|Script failed|native-switch.js:|Tab USB:|Video frames|JS ERROR|Failed to switch|CRITICAL' "$root/test.log" | tail -40; exit 1; }
grep -E 'TABTEST|Tab USB:|Video frames|JS ERROR|Failed to switch' "$root/test.log"
grep -q 'TABTEST COMPLETE' "$root/test.log"
