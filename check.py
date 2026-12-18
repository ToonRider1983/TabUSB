from monitor import Monitor, GLib
import subprocess
def inspect():
    subprocess.run(['gdctl','show'])
    m.loop.quit()
def receive(data):
    if not m.count:
        print('First frame',len(data),data[:28].hex(), flush=True)
m=Monitor(1600,960,receive)
GLib.timeout_add(3500, inspect)
try:
    m.start()
finally:
    m.stop()
