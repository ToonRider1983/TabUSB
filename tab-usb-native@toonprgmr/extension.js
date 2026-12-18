import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GUdev from 'gi://GUdev';
import Meta from 'gi://Meta';
import {Extension, InjectionManager} from 'resource:///org/gnome/shell/extensions/extension.js';
import {SwitchMonitorPopup} from 'resource:///org/gnome/shell/ui/switchMonitor.js';
import {SwitcherPopup} from 'resource:///org/gnome/shell/ui/switcherPopup.js';

// systemd owns this directory for the lifetime of tab-usb.service.
function tabRunning() {
    const path = GLib.build_filenamev([GLib.get_user_runtime_dir(), 'tab-usb']);
    return GLib.file_test(path, GLib.FileTest.IS_DIR);
}

// Look for the Android debugging interface. Leave GNOME in charge of physical displays.
function tabletAvailable() {
    const monitors = global.backend.get_monitor_manager().get_monitors();
    if (monitors.length !== 1 || !monitors[0].is_builtin() || !monitors[0].is_active())
        return false;

    return GUdev.Client.new(['usb/usb_device']).query_by_subsystem('usb')
        .filter(device => device.get_property('ID_USB_INTERFACES')?.includes(':ff4201:')).length === 1;
}

export default class TabUSB extends Extension {
    enable() {
        this._injections = new InjectionManager();
        const extension = this;
        // With the stream off Mutter sees a single panel. Use the original
        // widget and all of its keyboard, pointer and cancellation handlers.
        this._injections.overrideMethod(SwitchMonitorPopup.prototype, 'show',
            original => function (...args) {
                if (!tabRunning() && tabletAvailable()) {
                    this._tabUSBStandby = true;
                    return SwitcherPopup.prototype.show.apply(this, args);
                }
                return original.apply(this, args);
            });
        this._injections.overrideMethod(SwitchMonitorPopup.prototype, '_finish',
            original => function (...args) {
                const mode = this._items[this._selectedIndex]?.configType;
                if (this._tabUSBStandby) {
                    SwitcherPopup.prototype._finish.apply(this, args);
                    if (mode !== Meta.MonitorSwitchConfigType.BUILTIN &&
                        !tabRunning() && tabletAvailable())
                        extension._startTab(mode);
                    return;
                }
                if (mode !== Meta.MonitorSwitchConfigType.BUILTIN || !tabRunning())
                    return original.apply(this, args);

                // Close GNOME's own switcher. Mutter 51 can crash if it disables
                // a RecordVirtual output before its screencast has stopped.
                SwitcherPopup.prototype._finish.apply(this, args);
                extension._stopTab();
            });
    }

    _startTab(mode) {
        if (this._starting || this._stopping)
            return;
        try {
            const job = Gio.Subprocess.new(
                ['/usr/bin/systemctl', '--user', 'start', 'tab-usb.service'],
                Gio.SubprocessFlags.NONE);
            this._starting = job;
            job.wait_check_async(null, (proc, result) => {
                if (this._starting !== proc)
                    return;
                this._starting = null;
                try {
                    proc.wait_check_finish(result);
                    // Type=notify signals that the first frame and initial
                    // side-by-side layout are ready. Avoid changing new outputs.
                    const manager = global.backend.get_monitor_manager();
                    const screens = manager.get_monitors();
                    if (mode !== Meta.MonitorSwitchConfigType.ALL_LINEAR && tabRunning() &&
                        screens.length === 2 && screens.some(m => m.is_builtin()) &&
                        screens.some(m => m.is_virtual() && m.is_active()))
                        manager.switch_config(mode);
                } catch (error) {
                    console.error('Tab USB: could not start display', error);
                }
            });
        } catch (error) {
            console.error('Tab USB: could not start the display service', error);
        }
    }

    _stopTab() {
        if (this._stopping)
            return;
        try {
            const job = Gio.Subprocess.new(
                ['/usr/bin/systemctl', '--user', 'stop', 'tab-usb.service'],
                Gio.SubprocessFlags.NONE);
            this._stopping = job;
            job.wait_check_async(null, (proc, result) => {
                if (this._stopping !== proc)
                    return;
                this._stopping = null;
                try {
                    proc.wait_check_finish(result);
                    const manager = global.backend.get_monitor_manager();
                    const monitors = manager.get_monitors();
                    // With just the laptop left, removal already did everything.
                    // Only apply the native mode if a physical display remains.
                    if (!tabRunning() && !monitors.some(m => m.is_virtual()) &&
                        monitors.some(m => m.is_builtin()) &&
                        monitors.some(m => !m.is_builtin() && m.is_active()))
                        manager.switch_config(Meta.MonitorSwitchConfigType.BUILTIN);
                } catch (error) {
                    console.error('Tab USB: failed to finish switching displays', error);
                }
            });
        } catch (error) {
            console.error('Tab USB: could not stop the display service', error);
        }
    }

    disable() {
        this._injections.clear();
        this._injections = null;
        this._starting = null;
        this._stopping = null;
    }
}
