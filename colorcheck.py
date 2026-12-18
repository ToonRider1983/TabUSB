import subprocess,io
from PIL import Image
# Require a single USB device and ignore wireless ADB connections.
def on_tab(*args):
    return subprocess.check_output(['adb','-d',*args],timeout=12)
if b'local.toonprgmr.tabusb' not in on_tab('shell','dumpsys window | grep mCurrentFocus'): raise SystemExit("viewer inactive")
im=Image.open(io.BytesIO(on_tab('exec-out','screencap','-p'))).convert("RGB")
print(im.size, im.resize((20,12)).getpixel((5,3)),im.resize((20,12)).getpixel((15,9)))
r,g,b=im.resize((20,12)).getpixel((5,3))
if abs(r-22)+abs(g-52)+abs(b-82)<22 and im.size==(2000,1200):
    on_tab('shell','input tap 1000 600')
