#!/usr/bin/python3
import os, secrets, signal, socket, struct, threading, subprocess, sys, tempfile, time, traceback
from monitor import Monitor, GLib, Gio
from systemd.daemon import notify as notify_systemd
from contextlib import closing
from functools import cache


APP = 'local.toonprgmr.tabusb'
# The panel and tablet must share a mode for GNOME's Mirror option.
W,H = 1600,900
BORDER = 30
EXTENSION = 'tab-usb-native@toonprgmr'

def check_switcher():
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    info, = bus.call_sync(
        'org.gnome.Shell', '/org/gnome/Shell', 'org.gnome.Shell.Extensions',
        'GetExtensionInfo', GLib.Variant('(s)', (EXTENSION,)), None,
        Gio.DBusCallFlags.NONE, 3000, None).unpack()
    marker = os.path.join(GLib.get_user_runtime_dir(), 'tab-usb')
    if info.get('state') != 1 or not os.path.isdir(marker):
        raise RuntimeError('Enable the Tab USB extension and use the launcher. กรุณาเปิดส่วนขยาย Tab USB แล้วเริ่มจากตัวเปิด Tab USB')


def run(*args, timeout=10):
    return subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                          text=True,timeout=timeout,check=True).stdout.strip()

def usb_transport(listing):
    """Select one authorized USB device, ignoring emulators and wireless ADB."""
    devices = []
    for line in listing.splitlines():
        fields = line.split()
        if len(fields) >= 3 and any(f.startswith('usb:') for f in fields[2:]):
            devices.append(fields)
    if len(devices) > 1:
        raise RuntimeError('Connect only one USB debugging device. โปรดเชื่อมต่ออุปกรณ์ USB debugging เพียงเครื่องเดียว')
    if devices and devices[0][1] == 'device':
        for field in devices[0][2:]:
            name, _, value = field.partition(':')
            if name == 'transport_id' and value.isdecimal():
                return value
    return None


# Pin all commands in this session to the same transport, even on reconnect.
@cache
def select_transport():
    for _ in range(12):
        transport = usb_transport(run('adb', 'devices', '-l'))
        if transport:
            return transport
        time.sleep(0.3)
    raise RuntimeError('Unlock the tablet and allow USB debugging. ปลดล็อกแท็บเล็ตแล้วอนุญาต USB debugging')


def adb(*args, timeout=10):
    return run('adb', '-t', select_transport(), *args, timeout=timeout)


def notify(msg):
    subprocess.run(['notify-send','-a','Tab USB','-i','video-display','Tab USB',msg])

def display(m):
    name='org.gnome.Mutter.DisplayConfig'
    return m.call(name,'/org/gnome/Mutter/DisplayConfig','GetCurrentState',interface=name)

def update_scale(m, connector):
    for logical in display(m)[2]:
        if any(s[0]==connector for s in logical[5]):
            m.scale=logical[2]
            print('Tab USB scale:',m.scale,flush=True)
            break
    return False

def layout(m, before, retries=0):
    second = None
    try:
        _, monitors, current, props = display(m)
        virtual=[s[0][0] for s in monitors if s[0][0].startswith('Meta-') and s[0] not in [p[0] for p in before[1]]]
        if (not virtual or not m.count) and retries < 35:
            GLib.timeout_add(200,layout,m,before,retries+1)
            return False
        if len(virtual) != 1 or not m.count:
            m.fail("สร้างจอเสริม Tab USB ไม่สำเร็จ")
            return False
        second=virtual[0]
        dbus='org.gnome.Mutter.DisplayConfig'
        m.conn.signal_subscribe(dbus,dbus,'MonitorsChanged','/org/gnome/Mutter/DisplayConfig',
                                None,0,lambda *_: GLib.idle_add(update_scale,m,second))
        update_scale(m,second)
        if len(before[2])!=1 or len(before[2][0][5])!=1:
            return False
        x,y,scale,transform,primary,outputs,opts=before[2][0]
        panel=outputs[0][0]
        if x==0 and y==0 and transform==0 and primary:
            run('gdctl','set','-L','-M',panel,'--primary','--scale',str(scale),
                '-L','-M',second,'--right-of',panel,'--scale','1.25')
            update_scale(m,second)
            print('Layout:',[(r[0],r[1],r[2],r[5][0][0]) for r in display(m)[2]],flush=True)
    except Exception as exc:
        if second is None:
            m.fail('อ่านข้อมูลจอเสริมไม่ได้')
        print('Kept default layout:',exc,getattr(exc,'stdout',''),flush=True)
    finally:
        # For starts from the native menu, apply the requested display mode
        # only after this initial layout has finished.
        if second is not None:
            notify_systemd('READY=1')
    return False

def read_touch(m, conn):
    try:
        with conn.makefile('rb') as f:
            while packet:=f.read(5):
                if len(packet)!=5: break
                action,x,y=struct.unpack('!BHH',packet)
                if action in (1,2,3):
                    GLib.idle_add(m.pointer,action,x,y)
    except OSError:
        pass
    finally:
        GLib.idle_add(m.loop.quit)

def stream(conn):
    check_switcher()
    conn.sendall(struct.pack('!II',W,H + 2*BORDER))
    def deliver(data):
        conn.sendall(struct.pack('!I',len(data))+data)
    m=Monitor(W,H,deliver,border=BORDER)
    before=display(m)
    m.conn.signal_subscribe('org.gnome.ScreenSaver','org.gnome.ScreenSaver','ActiveChanged',
                            '/org/gnome/ScreenSaver',None,0,
                            lambda *args: m.loop.quit() if args[4].unpack()[0] else None)
    threading.Thread(target=read_touch,args=(m,conn),daemon=True).start()
    GLib.timeout_add(600,layout,m,before)
    try:
        m.start()
    finally:
        try: conn.shutdown(socket.SHUT_RDWR)
        except OSError: pass
        m.stop()

def main():
    check_switcher()
    if 'showing=true' in adb('shell','dumpsys window policy | grep " showing=" || true'):
        raise RuntimeError('Unlock the tablet and retry. ปลดล็อกแท็บเล็ตแล้วเปิด Tab USB อีกครั้ง')
    if not adb('shell','pm path '+APP+' || true').startswith('package:'):
        raise RuntimeError('Install the Tab USB APK first. กรุณาติดตั้งแอป Tab USB บนแท็บเล็ตตาม README')
    ticket=secrets.token_hex(24)
    name='tabusb_'+secrets.token_hex(12)
    remote='localabstract:'+name
    with tempfile.TemporaryDirectory(dir=os.environ['XDG_RUNTIME_DIR']) as tmp, socket.socket(socket.AF_UNIX) as server:
        path=tmp+'/viewer'
        server.bind(path)
        server.listen(1)
        server.settimeout(12)
        adb('reverse','--no-rebind',remote,'localfilesystem:'+path)
        def cancel(*_):
            raise SystemExit(0)
        signal.signal(signal.SIGTERM, cancel)
        try:
            result=adb('shell','am','start','-S','-n',APP+'/.Viewer','--es','socket',name,'--es','ticket',ticket)
            if 'Error' in result: raise RuntimeError('Cannot start the Android viewer. เปิด Tab USB บนแท็บเล็ตไม่ได้')
            with closing(server.accept()[0]) as conn:
                conn.settimeout(4)
                if not secrets.compare_digest(conn.recv(48,socket.MSG_WAITALL),ticket.encode()):
                    raise RuntimeError('Invalid viewer')
                server.close()
                conn.settimeout(None)
                stream(conn)
        finally:
            try: adb('reverse','--remove',remote,timeout=3)
            except Exception: pass

if __name__=='__main__':
    try:
        main()
    except Exception as e:
        traceback.print_exc()
        if isinstance(e,RuntimeError): notify(str(e))
        else: notify('Connection failed. Check USB and unlock the tablet. โปรดตรวจสาย USB และปลดล็อกแท็บเล็ต')
        sys.exit(1)
