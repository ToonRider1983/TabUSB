import gi, signal
gi.require_version('Gst', '1.0')
from gi.repository import Gio, GLib, Gst
Gst.init(None)
V = GLib.Variant
SC = 'org.gnome.Mutter.ScreenCast'
RD = 'org.gnome.Mutter.RemoteDesktop'

INTEL_H264 = (
    'vapostproc add-borders=true ! video/x-raw(memory:VAMemory),format=NV12,colorimetry=bt709,'
    'width={width},height={output_height},pixel-aspect-ratio=1/1 ! '
    'vah264lpenc ref-frames=1 b-frames=0 key-int-max=120 qpi=22 qpp=23 cabac=false dct8x8=false ! '
    'video/x-h264,stream-format=byte-stream,alignment=au,profile=constrained-baseline'
)
SOFTWARE_H264 = (
    'videoconvert n-threads=3 ! video/x-raw,format=I420,colorimetry=bt709 ! '
    'x264enc tune=zerolatency speed-preset=ultrafast threads=4 bitrate=24000 vbv-buf-capacity=120 '
    'key-int-max=120 byte-stream=true bframes=0 ! '
    'video/x-h264,stream-format=byte-stream,alignment=au,profile=baseline'
)


def choose_encoder(width, height, border=0):
    intel = INTEL_H264.format(width=width, output_height=height + 2 * border)
    # Check VA access with a synthetic frame before opening the virtual display.
    probe = None
    try:
        probe = Gst.parse_launch(
            f'videotestsrc num-buffers=1 pattern=black ! '
            f'video/x-raw,format=BGRx,width={width},height={height},framerate=60/1 ! '
            f'{intel} ! fakesink sync=false')
        probe.set_state(Gst.State.PLAYING)
        msg = probe.get_bus().timed_pop_filtered(
            2 * Gst.SECOND, Gst.MessageType.EOS | Gst.MessageType.ERROR)
        if msg and msg.type == Gst.MessageType.EOS:
            print('Tab USB: Intel VA H.264, 60 Hz', flush=True)
            return intel
        print('VA test:', msg.parse_error() if msg else 'timeout', flush=True)
    except GLib.Error as exc:
        print('VA test:', exc, flush=True)
    finally:
        if probe:
            probe.set_state(Gst.State.NULL)
    print('Tab USB: x264 fallback, 60 Hz', flush=True)
    padding = f'videobox top=-{border} bottom=-{border} ! ' if border else ''
    return padding + SOFTWARE_H264


class Monitor:
    def __init__(self, width, height, deliver, border=0):
        self.border = border
        self.w, self.h, self.deliver = width, height, deliver
        self.conn = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.loop = GLib.MainLoop()
        self.pipe = self.error = self.remote = None
        self.pressed = False
        self.count = 0
        self.scale = 1.0

    def call(self, name, path, method, args=None, interface=None):
        return self.conn.call_sync(name, path, interface or name+'.Session', method,
                                   args, None, 0, 4000, None).unpack()

    def session(self, name, args=None):
        path, = self.call(name, '/'+name.replace('.', '/'), 'CreateSession', args, name)
        self.conn.signal_subscribe(name, name+'.Session', 'Closed', path, None, 0,
                                   lambda *_: self.loop.quit())
        return path

    def start(self):
        self.encoder = choose_encoder(self.w, self.h, self.border)
        self.remote = self.session(RD)
        sid, = self.call(RD, self.remote, 'Get', V('(ss)',(RD+'.Session','SessionId')),
                         'org.freedesktop.DBus.Properties')
        self.cast = self.session(SC, V('(a{sv})',({'remote-desktop-session-id': V('s',sid)},)))
        self.stream, = self.call(SC, self.cast, 'RecordVirtual',
                                  V('(a{sv})',({'cursor-mode':V('u',1)},)))
        self.conn.signal_subscribe(SC, SC+'.Stream','PipeWireStreamAdded', self.stream,
                                   None, 0, self.on_node)
        self.call(RD, self.remote, 'Start')
        GLib.timeout_add_seconds(10, self.check)
        for sig in (signal.SIGINT,signal.SIGTERM):
            GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, sig, self.loop.quit)
        self.loop.run()
        if self.error:
            raise RuntimeError(self.error)

    def check(self):
        if not self.count:
            self.fail('No video from GNOME')
        return False

    def fail(self, error):
        self.error = str(error)
        self.loop.quit()

    def on_node(self, conn, sender, obj, interface, name, params):
        node, = params.unpack()
        try:
            # Use the system clock. PipeWire clock pacing delivered frames in bursts
            # on this virtual monitor. Keep only the newest unencoded frame if busy.
            self.pipe = Gst.parse_launch(
                f'pipewiresrc path={node} provide-clock=false keepalive-time=100 ! '
                f'video/x-raw,width={self.w},height={self.h},format=BGRx,pixel-aspect-ratio=1/1,framerate=0/1,max-framerate=60/1 ! '
                'queue max-size-buffers=1 max-size-bytes=0 max-size-time=0 leaky=downstream ! '
                f'{self.encoder} ! '
                'appsink name=out emit-signals=true sync=false enable-last-sample=false')
            self.pipe.get_by_name('out').connect('new-sample', self.sample)
            bus = self.pipe.get_bus()
            bus.add_signal_watch()
            bus.connect('message::error', lambda b,m: self.fail(m.parse_error()))
            bus.connect('message::eos', lambda *_: self.loop.quit())
            self.pipe.set_state(Gst.State.PLAYING)
        except Exception as exc:
            self.fail(exc)

    def sample(self, sink):
        sample = sink.emit('pull-sample')
        buf = sample.get_buffer()
        try:
            self.deliver(buf.extract_dup(0,buf.get_size()))
            self.count += 1
            return Gst.FlowReturn.OK
        except Exception as exc:
            GLib.idle_add(self.fail, exc)
            return Gst.FlowReturn.ERROR

    def stop(self):
        if self.pipe:
            self.pipe.set_state(Gst.State.NULL)
        if self.remote:
            try:
                if self.pressed:
                    self.call(RD,self.remote,'NotifyPointerButton',V('(ib)',(272,False)))
                self.call(RD,self.remote,'Stop')
            except GLib.Error:
                pass
        print('Video frames:',self.count,flush=True)

    def pointer(self, action, x, y):
        if not self.count or not (action == 1 or self.pressed):
            return False
        try:
            if self.border:
                # Incoming coordinates span the padded Android video surface.
                row = y * (self.h + 2 * self.border - 1) / 65535 - self.border
                if action == 1 and not 0 <= row < self.h:
                    return False
                y = min(65535, max(0, row * 65535 / (self.h - 1)))
            point=(self.stream, x*(self.w/self.scale-1)/65535, y*(self.h/self.scale-1)/65535)
            self.call(RD,self.remote,'NotifyPointerMotionAbsolute',V('(sdd)',point))
            if action in (1,3):
                self.pressed = action==1
                self.call(RD,self.remote,'NotifyPointerButton',V('(ib)',(272,self.pressed)))
        except GLib.Error as e:
            print('Touch error:',e,flush=True)
        return False
