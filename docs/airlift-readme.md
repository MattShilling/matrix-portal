# AirLift ESP32 Firmware (Bluepad32 vs `nina-fw`)

## Why the AirLift firmware was replaced

Stock CircuitPython 9.1.4 on the Adafruit Matrix Portal M4 communicates with the onboard AirLift ESP32 over `devices/ble_hci` using Adafruit's `nina-fw`. In this build, BLE central/host operations required for an Xbox Wireless Controller (Model 1914) are unimplemented or broken (`start_scan()`, `stop_scan()`, `connect()`, and `erase_bonding()` raise `NotImplementedError`, `discover_remote_services()` returns empty, and `pair()` hangs).

Flashing **Bluepad32** turns the AirLift ESP32 into a standalone Bluetooth HID host supporting Xbox Wireless Controller Model 1914 (BLE, Xbox firmware v5.15+).

> **Tradeoff:** Bluepad32 replaces `nina-fw`, so **Wi-Fi is disabled** while Bluepad32 is flashed (`old_proj_backup.py` will not work until `nina-fw` is reflashed).

## What is flashed & firmware source

- **Firmware:** Bluepad32 for AirLift `v4.2.0`
- **Source release:** https://github.com/ricardoquesada/bluepad32/releases/tag/4.2.0
- **Download asset:** `https://github.com/ricardoquesada/bluepad32/releases/download/4.2.0/bluepad32-airlift-v4.2.0.tar.gz`
- **Upstream GitLab mirror:** https://gitlab.com/ricardoquesada/bluepad32/-/releases/4.2.0
- **Image file in archive:** `bluepad32-airlift-full-v4.2.0.bin` (single combined image, flashed at offset `0x0000`; note the archive's own `README.md` uses the generic name `bluepad32-airlift-full.bin`).
- **Companion CircuitPython library:** https://github.com/ricardoquesada/bluepad32-circuitpython (`bluepad32/` copied to `CIRCUITPY/lib/bluepad32/`).

## Prerequisites (macOS)

Neither `esptool` nor `picocom` is installed by default on macOS.

### 1. Install `esptool` in a temporary Python virtualenv

```sh
python3 -m venv /tmp/esp-venv
/tmp/esp-venv/bin/pip install --upgrade pip esptool
/tmp/esp-venv/bin/esptool.py version
```

Remove `/tmp/esp-venv` after flashing and verification if you no longer need it:

```sh
rm -rf /tmp/esp-venv
```

### 2. Install `picocom` for serial REPL monitoring

```sh
brew install picocom
```

To connect to the CircuitPython REPL later:

```sh
picocom -b 115200 /dev/cu.usbmodem*
```

- Soft-reload `code.py`: `Ctrl-D`
- Exit `picocom`: `Ctrl-A` then `Ctrl-X`

## Flashing Bluepad32 onto the Matrix Portal M4 AirLift ESP32

1. **Back up `CIRCUITPY`** before flashing:
   ```sh
   BACKUP_DIR="$HOME/matrixportal-backup-$(date +%Y%m%d)"
   mkdir -p "$BACKUP_DIR"
   rsync -a --exclude='._*' --exclude='.fseventsd' --exclude='.Spotlight-V100' --exclude='.Trashes' /Volumes/CIRCUITPY/ "$BACKUP_DIR/"
   ```
2. **Download required files:**
   ```sh
   mkdir -p /tmp/airlift-flash
   curl -fSL -o /tmp/airlift-flash/MatrixPortal_M4_ESP32_Passthrough_TinyUSB_2023_07_30.uf2 \
     'https://cdn-learn.adafruit.com/assets/assets/000/123/156/original/MatrixPortal_M4_ESP32_Passthrough_TinyUSB_2023_07_30.uf2?1690759438'
   curl -fSL -o /tmp/airlift-flash/bluepad32-airlift-v4.2.0.tar.gz \
     'https://github.com/ricardoquesada/bluepad32/releases/download/4.2.0/bluepad32-airlift-v4.2.0.tar.gz'
   curl -fSL -o /tmp/airlift-flash/adafruit-circuitpython-matrixportal_m4-en_US-9.1.4.uf2 \
     'https://downloads.circuitpython.org/bin/matrixportal_m4/en_US/adafruit-circuitpython-matrixportal_m4-en_US-9.1.4.uf2'
   mkdir -p /tmp/airlift-flash/bp32-airlift
   tar -xzf /tmp/airlift-flash/bluepad32-airlift-v4.2.0.tar.gz -C /tmp/airlift-flash/bp32-airlift
   ```
3. **Enter bootloader and flash ESP32 passthrough UF2:**
   - Double-press the **Reset** button on the Matrix Portal M4 until the `MATRIXBOOT` drive mounts and the onboard LED stays green.
   - Copy the passthrough UF2 to `MATRIXBOOT`:
     ```sh
     cp /tmp/airlift-flash/MatrixPortal_M4_ESP32_Passthrough_TinyUSB_2023_07_30.uf2 /Volumes/MATRIXBOOT/
     ```
   - Wait for the board to reboot and re-enumerate as a serial port, then locate it:
     ```sh
     ls /dev/cu.usbmodem*
     ```
4. **Flash Bluepad32 v4.2.0 to the AirLift ESP32 at offset `0x0000`:**
   ```sh
   export ESPPORT=/dev/cu.usbmodem*   # replace with the exact port shown above if multiple match
   /tmp/esp-venv/bin/esptool.py --port "$ESPPORT" --baud 115200 --before no_reset \
     write_flash 0x0000 /tmp/airlift-flash/bp32-airlift/bluepad32-airlift-v4.2.0/bluepad32-airlift-full-v4.2.0.bin
   ```
5. **Restore CircuitPython 9.1.4:**
   - Double-press **Reset** again so `MATRIXBOOT` mounts.
   - Copy the CircuitPython UF2 back onto `MATRIXBOOT`:
     ```sh
     cp /tmp/airlift-flash/adafruit-circuitpython-matrixportal_m4-en_US-9.1.4.uf2 /Volumes/MATRIXBOOT/
     ```
   - Confirm `/Volumes/CIRCUITPY` remounts with your files intact (restore from `$BACKUP_DIR` only if anything is missing).
6. **Verify via `picocom`:**
   ```sh
   picocom -b 115200 /dev/cu.usbmodem*
   ```
   Press `Ctrl-D` to soft-reload. Confirm serial output prints:
   ```text
   Bluepad32 firmware: Bluepad32 for AirLift v4.2.0
   ```
   Exit with `Ctrl-A` then `Ctrl-X`.
7. **Clean up temporary files:**
   ```sh
   rm -rf /tmp/airlift-flash /tmp/esp-venv
   ```

## Reverting back to stock `nina-fw` (restore Wi-Fi)

1. Double-press **Reset** to enter `MATRIXBOOT` and flash `MatrixPortal_M4_ESP32_Passthrough_TinyUSB_2023_07_30.uf2` (Step 3 above).
2. Download the ESP32 `nina-fw` binary from https://github.com/adafruit/nina-fw/releases/latest:
   - Choose **`NINA_ADAFRUIT-esp32-3.4.0.bin`** (or the latest `NINA_ADAFRUIT-esp32-*.bin` asset).
   - Do **not** flash `fruitjam_c6` or `metro_p4_c6` binaries.
3. Flash `nina-fw` at offset `0x0`:
   - **CLI (`esptool` in a temp venv):**
     ```sh
     python3 -m venv /tmp/esp-venv && /tmp/esp-venv/bin/pip install esptool
     export ESPPORT=/dev/cu.usbmodem*
     /tmp/esp-venv/bin/esptool.py --port "$ESPPORT" --before no_reset --baud 115200 \
       write_flash 0x0 NINA_ADAFRUIT-esp32-3.4.0.bin
     rm -rf /tmp/esp-venv
     ```
   - **Browser alternative:** Open https://adafruit.github.io/Adafruit_WebSerial_ESPTool/ in Chrome or Edge, enable **No reset for Passthrough updates**, connect to the serial port, and flash `NINA_ADAFRUIT-esp32-3.4.0.bin` at offset `0x0`.
4. Double-press **Reset** to re-enter `MATRIXBOOT` and copy `adafruit-circuitpython-matrixportal_m4-en_US-9.1.4.uf2` back onto `MATRIXBOOT`.
5. Verify Wi-Fi works by restoring or running `matrix-portal/old_proj_backup.py`.

## References

- [Bluepad32 for AirLift documentation](https://bluepad32.readthedocs.io/en/latest/plat_airlift/)
- [Adafruit: Upgrade All-in-One ESP32 AirLift Firmware](https://learn.adafruit.com/upgrading-esp32-firmware/upgrade-all-in-one-esp32-airlift-firmware)
- [Adafruit `nina-fw` releases](https://github.com/adafruit/nina-fw/releases/latest)
