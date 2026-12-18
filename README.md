# Tab USB

**ใช้แท็บเล็ต Android เป็นจอเสริมบน Ubuntu ผ่านสาย USB** ลากหน้าต่างไปอีกจอ แตะเพื่อคลิก และสลับโหมดด้วยเมนู Super + P ของ GNOME ได้โดยไม่ต้องใช้ Wi-Fi

[English](README.en.md) · [ดาวน์โหลดรุ่น 1.0.0](https://github.com/ToonRider1983/TabUSB/releases/tag/v1.0.0) · [แจ้งปัญหา](https://github.com/ToonRider1983/TabUSB/issues) · [GPL-3.0-or-later](LICENSE)

## ที่มาของโปรเจ็กต์

ผมมี Galaxy Tab S6 Lite อยู่แล้ว และอยากเสียบสาย USB เข้ากับโน้ตบุ๊กเพื่อใช้แท็บเล็ตเป็นจอที่สอง เวลาทำงานผมจะได้เปิดเอกสารอ้างอิงไว้บนแท็บเล็ต แล้วใช้จอโน้ตบุ๊กเขียนโค้ดได้เต็มพื้นที่

ตอนมองหาวิธีทำ ผมพบว่าตัวเลือกหลายตัวที่น่าสนใจมีซอฟต์แวร์หรือไดรเวอร์สำหรับ macOS และ Windows 11 แต่พอมาใช้ Linux โดยเฉพาะ Ubuntu บน Wayland ผมกลับหาวิธีที่เข้ากับเครื่องของผมและใช้งานผ่านสาย USB ได้อย่างที่ต้องการได้ยาก จึงเริ่มพัฒนา Tab USB ขึ้นมาใช้เอง

ผมเปิดซอร์สโปรเจ็กต์นี้เพื่อให้คนที่มีแท็บเล็ตอยู่แล้วนำไปใช้ต่อได้ และอยากชวนผู้ใช้ Linux ช่วยกันทดสอบกับอุปกรณ์รุ่นอื่น ๆ เพื่อให้เรารู้ว่าแต่ละเครื่องใช้งานได้แค่ไหนและควรปรับอะไรบ้าง

## ก่อนติดตั้ง

| ส่วนประกอบ | สิ่งที่ต้องใช้ |
| --- | --- |
| คอมพิวเตอร์ | Ubuntu 26.10, GNOME Shell **51** บน **Wayland**, PipeWire และ systemd สำหรับผู้ใช้ |
| แท็บเล็ต | Android 11 ขึ้นไป (API 30+) พร้อมตัวถอดรหัส H.264 รุ่นอ้างอิงคือ Samsung Galaxy Tab S6 Lite รุ่น SM-P610 |
| การเชื่อมต่อ | สาย USB ที่ส่งข้อมูลได้ และอุปกรณ์ที่เปิด USB debugging เพียงเครื่องเดียว |

รุ่นนี้ใช้ API ของ GNOME Shell และ Mutter โดยตรง แพ็กเกจจำกัดไว้ที่ GNOME 51 ยังไม่รองรับ X11, KDE หรือ GNOME รุ่นอื่น และยังไม่ได้ยืนยันกับแท็บเล็ตทุกรุ่น ตรวจเครื่องก่อนติดตั้งด้วยคำสั่งนี้

```bash
gnome-shell --version
echo "$XDG_SESSION_TYPE"
```

> **ข้อควรระวังสำหรับ Mutter 51.0** ให้หยุดส่งภาพด้วย **Super + P → Built-in Only** หรือเปิด **Tab USB** ซ้ำ หลีกเลี่ยงการปิดจอ `Meta-*` โดยตรงใน Settings → Displays ระหว่างส่งภาพ เพราะเคยพบว่า GNOME ปิดเซสชันและทำให้งานที่ยังไม่บันทึกสูญหายได้ บันทึกงานก่อนลองครั้งแรก

## ติดตั้งจากไฟล์สำเร็จรูป

### 1. ติดตั้งบน Ubuntu

ดาวน์โหลด [tab-usb_1.0.0_all.deb](https://github.com/ToonRider1983/TabUSB/releases/download/v1.0.0/tab-usb_1.0.0_all.deb) และ [SHA256SUMS](https://github.com/ToonRider1983/TabUSB/releases/download/v1.0.0/SHA256SUMS) จากรุ่นเดียวกัน เปิด Terminal ในโฟลเดอร์ที่ดาวน์โหลด แล้วตรวจว่าได้ผล `OK` ก่อนติดตั้ง ไฟล์ .deb รวมแอป Android ไว้แล้ว

```bash
grep '  tab-usb_1.0.0_all.deb$' SHA256SUMS | sha256sum -c -
sudo apt install ./tab-usb_1.0.0_all.deb
```

บันทึกงาน ออกจากระบบแล้วเข้าสู่ระบบอีกครั้งเพื่อให้ GNOME พบส่วนขยาย จากนั้นรันใน Terminal ด้วยบัญชีปกติ

```bash
gnome-extensions enable tab-usb-native@toonprgmr
LC_ALL=C gnome-extensions info tab-usb-native@toonprgmr
```

ตรวจว่าขึ้น `State: ACTIVE` ก่อนเริ่ม หากเคยติดตั้งเองในโฮม ให้ดูหัวข้อแก้ปัญหาด้านล่าง

### 2. ติดตั้งแอปบนแท็บเล็ต

1. ไปที่ Settings → About tablet → Software information แล้วแตะ Build number 7 ครั้งเพื่อเปิด Developer options ชื่อเมนูอาจต่างกันในแต่ละรุ่น
2. เปิด **USB debugging** เสียบสาย ปลดล็อกหน้าจอ แล้วรัน `adb devices -l` หากขึ้น `unauthorized` ให้ตรวจลายนิ้วมือกุญแจบนแท็บเล็ตและกด Allow เฉพาะคอมพิวเตอร์ที่เชื่อถือได้
3. รันอีกครั้ง ตรวจว่ามีอุปกรณ์ USB เครื่องเดียวที่ขึ้น `device` พร้อม `usb:` และ `transport_id:` แล้วติดตั้งแอป

```bash
adb -d install --no-incremental -r /usr/share/tab-usb/TabUSB.apk
```

เมื่อขึ้น `Success` ก็พร้อมใช้งาน ตัวส่งบน Ubuntu จะเปิดแอปให้เอง จึงไม่มีไอคอนสำหรับเปิดแอปจากหน้า Home ของ Android หากต้องการไฟล์แยก มี [TabUSB.apk](https://github.com/ToonRider1983/TabUSB/releases/download/v1.0.0/TabUSB.apk) ใน Release เดียวกัน

**ความเป็นส่วนตัว** ADB ให้คอมพิวเตอร์สั่งงานแท็บเล็ตได้ และ Tab USB รับการสัมผัสจากแท็บเล็ตมาควบคุมเดสก์ท็อป ใช้กับอุปกรณ์ที่เชื่อถือได้ทั้งสองฝั่ง ปิด USB debugging หรือเพิกถอนการอนุญาตเมื่อเลิกใช้ อ่านเพิ่มเติมใน [คู่มือ Android Debug Bridge](https://developer.android.com/tools/adb)

## วิธีใช้งาน

วางแท็บเล็ตแนวนอนทางขวา กด Super แล้วค้นหา **Tab USB** กด Enter เพื่อเริ่ม จากจอโน้ตบุ๊กเดี่ยวโปรแกรมจะพยายามวางจอเสริมทางขวาที่สเกล 125% ลากหน้าต่างข้ามขอบจอ หรือกด **Super + Shift + →** เพื่อย้ายไปแท็บเล็ตและ **Super + Shift + ←** เพื่อย้ายกลับ แตะหนึ่งนิ้วเพื่อคลิกซ้ายหรือลาก

กด **Super + P** แล้วกด P ซ้ำหรือลูกศรเพื่อเลือก ปล่อย Super เพื่อยืนยัน หรือกด Esc เพื่อยกเลิก

| โหมด | ผลลัพธ์ |
| --- | --- |
| Join Displays | ขยายพื้นที่เดสก์ท็อปไปยังแท็บเล็ต |
| Mirror | แสดงภาพเดียวกัน ต้องมีโหมด 1600 × 900 ร่วมกัน |
| External Only | ใช้แท็บเล็ตเป็นจอเดียว |
| Built-in Only | หยุดสตรีมและกลับมาใช้จอโน้ตบุ๊ก |

เมื่อมีเพียงจอในตัวและตรวจพบอุปกรณ์ USB debugging หนึ่งเครื่อง ส่วนขยายสามารถเริ่มจอเสริมจากเมนูนี้ได้เลย หากถอดสาย ล็อกคอมพิวเตอร์ หรือออกจากแอป ให้เสียบสาย ปลดล็อกแล้วเปิด **Tab USB** อีกครั้ง

### ภาพและการสัมผัสทำงานอย่างไร

Mutter สร้างจอเสมือน 1600 × 900 ที่ 60 Hz แล้วส่งภาพผ่าน PipeWire ไปยัง GStreamer เพื่อเข้ารหัส H.264 โปรแกรมลองใช้ Intel VA ก่อน หากใช้ไม่ได้จะใช้ x264 บน CPU ภาพส่งผ่าน ADB reverse บน USB ไปยัง MediaCodec ของ Android โดยไม่เปิดพอร์ตวิดีโอบน LAN การสัมผัสส่งกลับทางสายเดียวกัน

วิดีโอขนาด 1600 × 960 มีขอบดำบนและล่างด้านละ 30 พิกเซลเพื่อให้พอดีกับจอ 5:3 ระบบหักขอบออกเมื่อแปลงพิกัดสัมผัส จอสัดส่วนอื่นอาจเห็นภาพยืด อัตราเฟรมจริงขึ้นกับอุปกรณ์และภาระงาน สูงสุด 60 fps ยังไม่มีเสียง มัลติทัช หรือแรงกดปากกา

## บิลด์จากซอร์ส

ใช้ JDK 21 และ [Android SDK Command-line Tools](https://developer.android.com/studio#command-tools) พร้อม `sdkmanager` ใน PATH ตั้ง `ANDROID_HOME` ให้ตรงกับที่ติดตั้ง SDK หากติดตั้ง JDK หลายรุ่น ให้ตั้ง `JAVA_HOME` ไปที่ JDK 21 บิลด์ด้วยบัญชีปกติ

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

จากนั้นออกจากระบบแล้วเข้าสู่ระบบ เปิดส่วนขยายและติดตั้ง APK ตามขั้นตอนด้านบน สคริปต์สร้างทั้ง .deb, TabUSB.apk และ SHA256SUMS ใน `dist/` หากต้องการเฉพาะแอป Android รัน `./build.sh` จะได้ `TabUSB.apk` ที่รากโปรเจ็กต์

การบิลด์ครั้งแรกสร้างกุญแจลงนามใน `~/.local/share/tab-usb/` หรือไดเรกทอรีที่ระบุด้วย `TABUSB_KEY_DIR` สำรอง `local.p12` และ `keypass` เป็นความลับ อย่าใส่ใน Git เมื่อติดตั้ง APK ที่ใช้กุญแจคนละชุด Android จะปฏิเสธการอัปเดต ให้เลือกใช้กุญแจเดิม หรือถอนแอปเดิมบนแท็บเล็ตก่อนเปลี่ยนแหล่งติดตั้ง การถอนแอปจะลบข้อมูลของแอปนั้น

## ตรวจสอบและแก้ปัญหา

```bash
systemctl --user status tab-usb.service
journalctl --user -u tab-usb.service -n 30 --no-pager
gdctl show
systemctl --user stop tab-usb.service
```

คำสั่งสุดท้ายใช้หยุดจอเสริมเมื่อต้องการ

- **เปิดไม่ได้** ตรวจสายส่งข้อมูล ปลดล็อกแท็บเล็ตและตรวจ `adb devices -l` ถอดอุปกรณ์ ADB อื่นออก ตรวจว่าใช้ ADB จากแพ็กเกจ Ubuntu และเปิดส่วนขยายแล้ว
- **ส่วนขยายไม่ทำงาน** ตรวจว่าเปิดใช้งานส่วนขยายของผู้ใช้ในแอป Extensions และเข้าสู่ระบบใหม่หลังติดตั้งหรืออัปเดต
- **เคยติดตั้งแบบเดิม** ไฟล์ส่วนตัวอาจทับไฟล์ของ .deb ตรวจด้วย `systemctl --user cat tab-usb.service` และ `gnome-extensions info tab-usb-native@toonprgmr` หากต้องการย้ายมาใช้แพ็กเกจ ให้หยุดบริการ ปิดส่วนขยาย แล้วย้ายสำเนาเดิมของ `~/.config/systemd/user/tab-usb.service`, `~/.local/share/applications/tab-usb.desktop` และ `~/.local/share/gnome-shell/extensions/tab-usb-native@toonprgmr/` ไปเก็บสำรองก่อนเข้าสู่ระบบใหม่และเปิดส่วนขยายอีกครั้ง
- **ภาพกระตุก** ดูบันทึกว่าใช้ Intel VA หรือ x264 ตรวจไดรเวอร์กราฟิกและลดภาระ CPU หากใช้ x264
- **Mirror ไม่ได้** ตรวจโหมดที่รองรับด้วย `gdctl show` หากไม่มีความละเอียดร่วม ให้ใช้ Join Displays

## ทดสอบและร่วมพัฒนา

หลังติดตั้ง dependencies ตาม [packaging/control](packaging/control) รันจากโฟลเดอร์ซอร์ส

```bash
/usr/bin/python3 -m unittest discover -s tests -v
./tests/native-switch.sh
```

การทดสอบที่สองต้องมี GNOME Shell 51, WirePlumber, PipeWire, dbus-run-session และ zip ใช้เซสชันแยก จำลองการเสียบ USB และใช้สตรีมจริงในเครื่องเพื่อตรวจว่าหน้าต่างยังอยู่หลังกลับจากทั้งสามโหมด ในโหมด External Only ใช้ gdctl ช่วยจำลองจอในตัวที่ดับลง การทดสอบนี้ไม่ส่งภาพไป Android

หลังบิลด์ ตรวจการติดตั้งและถอนแพ็กเกจในไดเรกทอรีชั่วคราวด้วย `./tests/package.sh` ต้องมี `fakeroot` และ `desktop-file-utils` เครื่องมือนักพัฒนา `check.py` จะสร้างจอเสมือนชั่วคราว ส่วน `colorcheck.py` จะอ่านภาพหน้าจอแท็บเล็ตและอาจจำลองการแตะเมื่อพบภาพทดสอบ ใช้เฉพาะขณะทดสอบกับอุปกรณ์ของคุณเอง

สำหรับเครื่องจริง ให้เปิด Tab USB เป็นจอเสมือนเพียงจอเดียวแล้วรัน `/usr/bin/python3 test_view.py` เพื่อทดสอบการแตะ หรือ `/usr/bin/python3 test_motion.py` เพื่อวัดจังหวะการแสดงเฟรมของ Android ทั้งคู่ต้องใช้ GTK 4 ผ่าน `gir1.2-gtk-4.0` ผลวัดเฟรมไม่รวมเวลาแฝงของการสัมผัส

ยินดีรับ Pull Request และรายงานผลที่ [Issues](https://github.com/ToonRider1983/TabUSB/issues) กรุณาระบุรุ่นแท็บเล็ต เวอร์ชัน Android, Ubuntu, GNOME, GPU โหมดที่ใช้ และขั้นตอนที่ทำให้เกิดปัญหา ลบหมายเลขเครื่อง ชื่อผู้ใช้ และข้อมูลส่วนตัวจากบันทึกก่อนโพสต์

## ถอนการติดตั้ง

```bash
systemctl --user stop tab-usb.service
gnome-extensions disable tab-usb-native@toonprgmr
sudo apt remove tab-usb
```

ถอน Tab USB แยกที่ Settings → Apps บน Android แล้วปิด USB debugging หากไม่ใช้ต่อ

## สัญญาอนุญาต

Copyright © 2026 ToonRider1983 และผู้ร่วมพัฒนา Tab USB เผยแพร่ภายใต้ [GNU GPL เวอร์ชัน 3 หรือรุ่นใหม่กว่าตามที่คุณเลือก](LICENSE) (`GPL-3.0-or-later`) คุณใช้ ศึกษา แก้ไข และแจกจ่ายได้ตามเงื่อนไขของสัญญาอนุญาต เมื่อแจกจ่ายไบนารีต้องจัดให้ผู้รับเข้าถึงซอร์สที่ตรงกับรุ่นนั้นตามข้อกำหนดของ GPL ซอฟต์แวร์นี้ไม่มีการรับประกัน
