import unittest
from unittest.mock import patch

import tabusb

USB = 'example device usb:1-3 model:Tablet transport_id:5'
WIFI = '192.0.2.1:5555 device model:Tablet transport_id:7'
EMULATOR = 'emulator-5554 device model:Emulator transport_id:8'


class DeviceSelection(unittest.TestCase):
    def test_only_physical_usb(self):
        listing = '\n'.join(['List of devices attached', WIFI, USB, EMULATOR])
        self.assertEqual(tabusb.usb_transport(listing), '5')

    def test_no_usable_transport(self):
        for row in ['', WIFI, EMULATOR, USB.replace('device', 'unauthorized'),
                    USB.replace('device', 'offline'), 'example device usb:1-3']:
            with self.subTest(row=row):
                self.assertIsNone(tabusb.usb_transport(row))

    def test_ambiguous(self):
        with self.assertRaises(RuntimeError):
            tabusb.usb_transport(USB + '\nsecond device usb:2-1 transport_id:6')

    @patch('tabusb.run', side_effect=[USB, 'device', 'device'])
    def test_commands_stay_on_first_transport(self, run):
        self.addCleanup(tabusb.select_transport.cache_clear)
        for _ in range(2):
            self.assertEqual(tabusb.adb('get-state'), 'device')
            run.assert_called_with('adb', '-t', '5', 'get-state', timeout=10)
        self.assertEqual(run.call_count, 3)
