import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GUdev from 'gi://GUdev';
import Meta from 'gi://Meta';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {sleep, createTestWindow, waitTestWindows, destroyTestWindows} from 'resource:///org/gnome/shell/ui/scripting.js';
import {SwitchMonitorPopup} from 'resource:///org/gnome/shell/ui/switchMonitor.js';

function check(ok, detail) {
    if (!ok)
        throw new Error('TABTEST failed ' + detail);
    console.log('TABTEST PASS ' + detail);
}

async function select(keyboard, mode) {
    const key = async (code, down) => {
        keyboard.notify_key(GLib.get_monotonic_time(), code,
            down ? Clutter.KeyState.PRESSED : Clutter.KeyState.RELEASED);
        await sleep(80);
    };
    await key(125, true); // Super
    await key(25, true); // P
    await key(25, false);
    await sleep(250);
    const popup = Main.uiGroup.get_children().find(w => w instanceof SwitchMonitorPopup);
    check(popup && popup._items.length === 4, 'standard Super+P menu');
    for (let n = 0; n < 4 && popup._items[popup._selectedIndex].configType !== mode; n++) {
        await key(106, true); // right arrow
        await key(106, false);
    }
    check(popup._items[popup._selectedIndex].configType === mode,
        'select ' + popup._items[popup._selectedIndex].label);
    await key(125, false);
    await sleep(600);
}

export async function run() {
    const root = GLib.get_user_runtime_dir();
    check(root.startsWith('/tmp/tmp.') && root === GLib.get_home_dir() &&
        GLib.getenv('TABUSB_TEST_DIR'), 'private test desktop');
    await sleep(1800);
    const ext = Main.extensionManager.lookup('tab-usb-native@toonprgmr');
    check(ext?.state === 1 && ext?.stateObj?._injections, 'extension loaded');
    const manager = global.backend.get_monitor_manager();
    const modes = Meta.MonitorSwitchConfigType;
    // Headless Mutter models the laptop panel as a persistent virtual display.
    Object.defineProperty(manager, 'has_builtin_panel', {get: () => true, configurable: true});
    Meta.Monitor.prototype.is_builtin = function () {
        return this.get_connector() === 'Meta-0';
    };
    const query = GUdev.Client.prototype.query_by_subsystem;
    GUdev.Client.prototype.query_by_subsystem = function (name) {
        if (name !== 'usb')
            return query.call(this, name);
        return [{get_property: key => key === 'ID_USB_INTERFACES' ? ':060101:ff4201:' : null}];
    };
    const keyboard = global.stage.context.get_backend().get_default_seat().create_virtual_device(
        Clutter.InputDeviceType.KEYBOARD_DEVICE);
    Main.overview.hide();
    await createTestWindow({width: 300, height: 200});
    await waitTestWindows();
    await sleep(400);
    const windows = global.get_window_actors().map(w => w.meta_window);
    check(windows.length > 0, 'window open');
    for (const mode of [modes.ALL_LINEAR, modes.ALL_MIRROR, modes.EXTERNAL]) {
        await select(keyboard, mode);
        for (let n = 0; n < 120 && ext.stateObj._starting; n++)
            await sleep(100);
        check(manager.get_monitors().length === 2, 'live virtual screen');
        await sleep(450);
        const layout = () => manager.get_logical_monitors().map(
            l => l.get_monitors().map(m => m.get_connector()).join('+')).join(',');
        if (mode === modes.EXTERNAL && layout() !== 'Meta-1') {
            // Mutter's C backend sees two external outputs. Leave only the
            // tablet active to reproduce the laptop-off layout.
            const cmd = Gio.Subprocess.new(['gdctl', 'set', '-L', '-M', 'Meta-1', '--primary'],
                Gio.SubprocessFlags.NONE);
            await new Promise((resolve, reject) => cmd.wait_check_async(null, (p, r) => {
                try {
                    resolve(p.wait_check_finish(r));
                } catch (e) {
                    reject(e);
                }
            }));
            await sleep(500);
        }
        const expected = {
            [modes.ALL_LINEAR]: ['Meta-0,Meta-1', 'Meta-1,Meta-0'],
            [modes.ALL_MIRROR]: ['Meta-0+Meta-1', 'Meta-1+Meta-0'],
            [modes.EXTERNAL]: ['Meta-1'],
        };
        check(expected[mode].includes(layout()), 'layout ' + layout());
        await select(keyboard, modes.BUILTIN);
        for (let n = 0; n < 60 && ext.stateObj._stopping; n++)
            await sleep(100);
        check(layout() === 'Meta-0' && !GLib.file_test(root + '/tab-usb', GLib.FileTest.IS_DIR),
            'returned to one display');
        check(windows.every(w => global.get_window_actors().some(actor => actor.meta_window === w)),
            'original windows survived');
    }
    await destroyTestWindows();
    console.log('TABTEST COMPLETE');
}
