# Tab USB

**Use an Android tablet as a second screen for Ubuntu over a USB cable.** Drag a window onto the tablet, tap to click and switch layouts with GNOME’s Super + P menu. No Wi-Fi or USB tethering is required.

[ภาษาไทย](README.md) · [Release 1.0.0](https://github.com/ToonRider1983/TabUSB/releases/tag/v1.0.0) · [Issues](https://github.com/ToonRider1983/TabUSB/issues) · [GPL-3.0-or-later](LICENSE)

## Why I built it

I already had a Galaxy Tab S6 Lite. I wanted to plug it into my laptop, put a reference document on the tablet and keep the laptop screen free for code. Several solutions I found offered software or drivers for macOS and Windows 11. Finding something that worked over USB with my Ubuntu Wayland desktop was harder. I built Tab USB for that setup and opened the source so other Linux users can reuse their tablets and help test more hardware.

## Compatibility

- The reference desktop is Ubuntu 26.10 with GNOME Shell **51**, Wayland, PipeWire and a systemd user session. Check with `gnome-shell --version` and `echo "$XDG_SESSION_TYPE"`. The extension uses GNOME internals. The package targets GNOME 51 only. KDE and X11 are unsupported.
- The viewer requires Android 11 (API 30) or newer and H.264 decoding. The reference tablet is the Samsung Galaxy Tab S6 Lite (SM-P610). Other models need testing.
- Use a data-capable USB cable and connect only one USB debugging device.

> **Save your work before testing.** On Mutter 51.0, disabling the virtual `Meta-*` display directly in Settings → Displays during streaming can crash the desktop session. Stop with **Super + P → Built-in Only** or launch **Tab USB** again. Keep the extension enabled while streaming.

## Install

1. Download [tab-usb_1.0.0_all.deb](https://github.com/ToonRider1983/TabUSB/releases/download/v1.0.0/tab-usb_1.0.0_all.deb) and [SHA256SUMS](https://github.com/ToonRider1983/TabUSB/releases/download/v1.0.0/SHA256SUMS) into the same directory. Open a terminal there and check for `OK` before installing. The package includes the [Android APK](https://github.com/ToonRider1983/TabUSB/releases/download/v1.0.0/TabUSB.apk).

   ```bash
   grep '  tab-usb_1.0.0_all.deb$' SHA256SUMS | sha256sum -c -
   sudo apt install ./tab-usb_1.0.0_all.deb
   ```

2. Save your work, sign out and sign back in. As your desktop user, enable the extension and check for `State: ACTIVE`.

   ```bash
   gnome-extensions enable tab-usb-native@toonprgmr
   LC_ALL=C gnome-extensions info tab-usb-native@toonprgmr
   ```

3. On Android, tap **Build number** seven times under About tablet → Software information, then turn on **USB debugging** in Developer options. Menu names vary. Connect and unlock the tablet. Run `adb devices -l` and approve the computer’s key only if you trust it. Run the command again and look for one USB entry marked `device` with `usb:` and `transport_id:`.
4. Install the viewer and wait for `Success`. Ubuntu starts it automatically. There is no Android launcher icon.

   ```bash
   adb -d install --no-incremental -r /usr/share/tab-usb/TabUSB.apk
   ```

[ADB](https://developer.android.com/tools/adb) lets the computer control the tablet. Tablet touches can also control your desktop. Use trusted devices at both ends. Disable USB debugging or revoke debugging authorizations when finished.

## Use the display

Put the tablet in landscape orientation. Search for **Tab USB** in Activities and launch it. With one laptop panel the service tries to place the tablet on the right at 125% scale. Drag a window across or use **Super + Shift + →** and **Super + Shift + ←**. Use one finger to left-click or drag.

Hold Super and press P repeatedly to cycle through the native menu. Release Super to confirm or press Esc to cancel. With only the built-in panel active and one USB debugging interface detected, the extension can also start the service from this menu.

| Mode | What happens |
| --- | --- |
| Join Displays | Extend the desktop to the tablet. |
| Mirror | Show the same content on both displays. Both must support 1600 × 900. |
| External Only | Use only the tablet. |
| Built-in Only | Stop streaming and return to the laptop display. |

After unplugging, locking the desktop or leaving the viewer, reconnect, unlock and launch Tab USB again.

Mutter creates a 1600 × 900 virtual monitor at 60 Hz. PipeWire feeds GStreamer, which probes Intel VA H.264 and falls back to x264 on the CPU. ADB reverse carries the stream to Android MediaCodec and returns touch events over USB. Tab USB opens no LAN video port. The 1600 × 960 stream includes 30 pixels of padding above and below for a 5:3 tablet. Touch mapping compensates for the padding. Other aspect ratios may stretch. Actual frame rate varies up to 60 fps. Audio, multitouch and pen pressure are unsupported.

## Build from source

Install JDK 21 and the [Android command-line tools](https://developer.android.com/studio#command-tools). Put `sdkmanager` on PATH, adjust `ANDROID_HOME` for your SDK and set `JAVA_HOME` to JDK 21 if you have several JDKs. Build as a regular user.

```bash
sudo apt install git openjdk-21-jdk-headless openssl zip dpkg
git clone --branch v1.0.0 https://github.com/ToonRider1983/TabUSB.git
cd TabUSB
export ANDROID_HOME="$HOME/Android/Sdk"
sdkmanager --sdk_root="$ANDROID_HOME" "platforms;android-36" "build-tools;36.0.0"
./build-deb.sh
(cd dist && sha256sum -c SHA256SUMS)
sudo apt install ./dist/tab-usb_1.0.0_all.deb
```

Continue at step 2 above. The build writes the package, APK and checksums under `dist/`. For the Android viewer alone, run `./build.sh` to produce `TabUSB.apk` at the project root.

The first build creates `local.p12` and `keypass` in `~/.local/share/tab-usb/` or `TABUSB_KEY_DIR`. Back them up privately. Never commit them. Android requires a matching signing key for updates. To switch between a local and release build with different keys, uninstall the old viewer first. This deletes its app data.

## Troubleshooting

- **No display** — Check the cable, **USB debugging**, the extension state and `adb devices -l` using Ubuntu’s ADB. Disconnect other ADB devices. Check the service and encoder with the commands below.
- **Missing extension** — Allow user extensions in the Extensions app and sign out and back in after installation or updates.
- **Migrating from a manual install** — Per-user files take precedence. Check `systemctl --user cat tab-usb.service` and `gnome-extensions info tab-usb-native@toonprgmr`. To use the package, stop streaming, disable the extension and move old copies of `~/.config/systemd/user/tab-usb.service`, `~/.local/share/applications/tab-usb.desktop` and `~/.local/share/gnome-shell/extensions/tab-usb-native@toonprgmr/` to a backup directory. Sign out and back in and enable the extension.
- **Slow video** — Check the graphics driver and CPU load if the log reports x264 fallback.
- **Mirror unavailable** — Check for a shared resolution with `gdctl show` or use Join Displays.

```bash
systemctl --user status tab-usb.service
journalctl --user -u tab-usb.service -n 30 --no-pager
gdctl show
```

## Test and contribute

With the [runtime dependencies](packaging/control) installed, run these commands from the source tree.

```bash
/usr/bin/python3 -m unittest discover -s tests -v
./tests/native-switch.sh
```

The second test requires GNOME Shell 51, WirePlumber, PipeWire, dbus-run-session and zip. It uses a private headless desktop, simulated USB detection and real PipeWire streaming. It checks window survival when returning from all three layouts and uses gdctl to emulate a disabled laptop panel for External Only. It does not exercise Android.

After building, run `./tests/package.sh` with `fakeroot` and `desktop-file-utils` to test installation and removal in a temporary directory. Developer probes are optional. `check.py` creates a temporary virtual display. `colorcheck.py` reads a tablet screenshot and may inject a tap when the test pattern matches. Use it only on your own test device.

For device tests, install `gir1.2-gtk-4.0` and run Tab USB as the only virtual display. Run `/usr/bin/python3 test_view.py` to test tapping or `/usr/bin/python3 test_motion.py` to sample Android frame presentation times. This measures frame pacing, excluding touch latency.

Pull requests and [test reports](https://github.com/ToonRider1983/TabUSB/issues) are welcome. Include tablet model, Android, Ubuntu and GNOME versions, GPU, display mode and steps to reproduce. Remove serial numbers, usernames and private details from logs before posting.

## Remove

```bash
systemctl --user stop tab-usb.service
gnome-extensions disable tab-usb-native@toonprgmr
sudo apt remove tab-usb
```

Remove Tab USB separately under Android Settings → Apps and disable USB debugging when no longer needed.

## License

Copyright © 2026 ToonRider1983 and Tab USB contributors. You may use, study, modify and redistribute Tab USB under the [GNU General Public License version 3 or, at your option, any later version](LICENSE) (`GPL-3.0-or-later`). When distributing binaries, provide the corresponding source as required by the license. Tab USB comes without warranty.
