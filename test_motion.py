"""Scroll a test card on Tab USB and sample Android presentation timestamps."""
import collections
import shlex
import statistics
import threading
import time

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib
from tabusb import adb, APP


def measure(app, layer):
    try:
        stamps = set()
        # Android keeps a short rolling history. Discard startup and merge overlaps.
        for index in range(9):
            time.sleep(1)
            lines = adb("shell", "dumpsys SurfaceFlinger --latency " + shlex.quote(layer)).splitlines()
            vsync = int(lines[0])
            for row in lines[1:]:
                if row.strip():
                    present = int(row.split()[1])
                    if 0 < present < 2**63 - 1:
                        stamps.add(present)
            if index == 0:
                start = max(stamps)
        times = sorted(t for t in stamps if t >= start)
        gaps = [b - a for a, b in zip(times, times[1:])]
        if len(gaps) < 2:
            raise RuntimeError("No continuous video on the tablet")
        p95 = statistics.quantiles(gaps, n=100)[94]
        intervals = collections.Counter(round(gap / vsync) for gap in gaps)
        print(f"Tablet: {1e9 / statistics.mean(gaps):.2f} fps over {sum(gaps) / 1e9:.2f}s, "
              f"p95 {p95 / 1e6:.1f} ms, longest {max(gaps) / 1e6:.1f} ms, "
              f"refresh intervals {dict(intervals)}")
    finally:
        GLib.idle_add(app.quit)


def motion(app, screen, layer):
    window = Gtk.ApplicationWindow(application=app)
    css = Gtk.CssProvider()
    css.load_from_data(b"""
        window {background:#112035; color:#f1f6fa;}
        label {font: 22px Sans;}
        .card {background:#186957; border-radius:18px; padding:24px;}
    """)
    Gtk.StyleContext.add_provider_for_display(window.get_display(), css, 800)
    stage = Gtk.Fixed()
    stage.put(Gtk.Label(label="Tab USB   /   Motion test"), 64, 56)
    card = Gtk.Label(label="Galaxy Tab S6 Lite")
    card.add_css_class("card")
    stage.put(card, 30, 128)
    listing = Gtk.Label(label="\n".join(
        f"    {i:02}        Ubuntu     •     Galaxy Tab S6 Lite      /      USB display         ━━━━━━━━━━━━━"
        for i in range(1, 60)))
    rows = Gtk.Fixed()
    rows.put(listing, 40, 0)
    clip = Gtk.Overlay()
    clip.set_overflow(Gtk.Overflow.HIDDEN)
    clip.set_size_request(1240, 480)
    clip.set_child(Gtk.Box())
    clip.add_overlay(rows)
    stage.put(clip, 0, 248)
    start = None

    def tick(widget, clock):
        nonlocal start
        now = clock.get_frame_time() / 1e6
        if start is None:
            start = now
        elapsed = now - start
        stage.move(card, 30 + 900 * (1 - abs(elapsed % 2 - 1)), 128)
        rows.move(listing, 40, -((elapsed * 360) % 960))
        return True

    stage.add_tick_callback(tick)
    overlay = Gtk.Overlay()
    overlay.set_child(Gtk.Box())
    overlay.add_overlay(stage)
    window.set_child(overlay)
    window.fullscreen_on_monitor(screen)
    window.present()
    threading.Thread(target=measure, args=(app, layer), daemon=True).start()
    GLib.timeout_add_seconds(16, app.quit)


if __name__ == "__main__":
    screens = [s for s in Gdk.Display.get_default().get_monitors()
               if (s.get_connector() or "").startswith("Meta-")]
    layers = [s for s in adb("shell", "dumpsys SurfaceFlinger --list").splitlines()
              if s.startswith("SurfaceView[" + APP + "/") and "(BLAST)" in s]
    if len(screens) != 1 or len(layers) != 1:
        raise SystemExit("Open Tab USB as the only virtual display first.")
    app = Gtk.Application(application_id="local.tabusb.Motion")
    app.connect("activate", motion, screens[0], layers[0])
    app.run(None)
