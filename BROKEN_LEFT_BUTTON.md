# X4 Classic firmware for a broken bottom-left button

This is for people whose Xteink X4 Classic bottom-left (select) front button is broken. Without that button, the normal CrossPoint software cannot be remapped from the on-device settings. This build lets the left side button do that broken button's job, so the reader can be used again without that menu.

It is unofficial and not affiliated with CrossPoint Reader or Xteink. The build is based on CrossPoint 2.1.0 and is only for the Xteink X4 Classic. Do not flash it on any other device.

## What changes

The left side button does the broken bottom-left button's job, including hold-to-repeat.

While reading, the side buttons still turn pages the same way as official CrossPoint. The bottom-right front button still turns pages as well.

The other buttons stay on their official roles: Back, Confirm, bottom-right, the right side button, Power, and Reset.

Because the left side button is now the Left stand-in, it no longer acts as Up. Screens that only listen for Up, such as keyboard row-up or the front-button remap reset shortcut, no longer have that side key.

The change is built into the firmware. A `settings.json` front-button remap cannot take Left away from the left side button.

## Flash this firmware

Books and settings on the SD card stay in place. Flashing replaces the firmware only.

1. Download `firmware.bin` from this fork's release.
2. Connect the X4 Classic over USB-C and wake it.
3. Open https://crosspointreader.com/#flash-tools, choose the X4 Classic if it is listed, then use the custom firmware / Custom `.bin` option and upload `firmware.bin`.

Or flash from a terminal after installing [esptool](https://github.com/espressif/esptool):

```bash
esptool --port COMx write-flash 0x10000 firmware.bin
```

On Linux or macOS, replace `COMx` with the device port, for example `/dev/ttyACM0`. The X4 Classic is an ESP32-S3. If esptool does not detect the chip, add `--chip esp32s3`.

## Revert to official CrossPoint

Flash the official X4 Classic image the same way:

- Official release: https://github.com/crosspoint-reader/crosspoint-reader/releases/tag/2.1.0
- Official file: `crosspoint-2.1.0-x4c.bin`
- Web flasher: https://crosspointreader.com/#flash-tools

SD card books and settings stay in place when you revert.

## Credit and license

CrossPoint Reader is by the CrossPoint Reader community: https://github.com/crosspoint-reader/crosspoint-reader

This fork keeps the upstream [MIT license](LICENSE) and copyright notice.
