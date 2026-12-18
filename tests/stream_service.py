"""Private GNOME test double for systemctl, with a real PipeWire stream."""
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time

home = Path.home()
assert str(home).startswith('/tmp/tmp.') and str(home) == os.environ['XDG_RUNTIME_DIR']
assert os.environ.get('TABUSB_TEST_DIR')
directory = home / 'tab-usb'
pid_file = directory / 'stream'
ready = home / 'test-notify'

if sys.argv[1:] == ['stream']:
    sys.path.insert(0, os.environ['TABUSB_TEST_DIR'])
    from tabusb import Monitor, W, H, BORDER, GLib, check_switcher, layout, display
    check_switcher()
    monitor = Monitor(W, H, lambda _: None, border=BORDER)
    GLib.timeout_add(600, layout, monitor, display(monitor))
    try:
        monitor.start()
    finally:
        monitor.stop()
        pid_file.unlink(missing_ok=True)
elif sys.argv[1:] == ['--user', 'start', 'tab-usb.service']:
    directory.mkdir(mode=0o700)
    with socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as server:
        server.bind(str(ready))
        server.settimeout(10)
        os.environ['NOTIFY_SOCKET'] = str(ready)
        stream = subprocess.Popen([sys.executable, __file__, 'stream'])
        pid_file.write_text(str(stream.pid))
        assert server.recv(128) == b'READY=1'
    ready.unlink()
elif sys.argv[1:] == ['--user', 'stop', 'tab-usb.service']:
    pid = int(pid_file.read_text())
    assert os.fsencode(__file__) in Path(f'/proc/{pid}/cmdline').read_bytes().split(b'\0')
    os.kill(pid, signal.SIGTERM)
    for _ in range(60):
        if not pid_file.exists():
            break
        time.sleep(.05)
    directory.rmdir()
else:
    raise ValueError(sys.argv)
