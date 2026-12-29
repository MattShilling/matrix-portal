# Game App (Xbox Controller Cube Mover)

Connects to an Xbox Wireless Controller (Model 1914) over Bluetooth and moves a filled white 3×3 cube inside a 64×32 RGB LED matrix outlined with a 1-pixel magenta border. The cube is clamped to `x ∈ [1, 60]`, `y ∈ [1, 28]` so it cannot overlap or cross the border.

## Controls

- **D-pad** or **Left Stick**: Move the 3×3 white cube up, down, left, or right. (D-pad takes priority per axis when both are active.)

## Dependencies

- **`bluepad32`** (installed at `CIRCUITPY/lib/bluepad32/`):
  - Source repository: https://github.com/ricardoquesada/bluepad32-circuitpython
  - Install by copying the `bluepad32/` directory (`bluepad32.py` and `gamepad.py`) from that repository into `/Volumes/CIRCUITPY/lib/bluepad32/` (on macOS, prefix `cp` with `COPYFILE_DISABLE=1` to avoid extra `._*` AppleDouble files), or install via `circup install bluepad32`.
- **`adafruit_esp32spi`**: Frozen into the Matrix Portal M4 CircuitPython 9.1.4 firmware (no separate install needed).
- **`adafruit_matrixportal`** and **`adafruit_display_shapes`**: Installed in `CIRCUITPY/lib/`.

## AirLift ESP32 Firmware & Serial REPL

This app requires **Bluepad32** firmware flashed onto the onboard AirLift ESP32 co-processor instead of Adafruit's stock `nina-fw`. See [`../../docs/airlift-readme.md`](../../docs/airlift-readme.md) for:

- Why `nina-fw` was replaced (and how to revert to restore Wi-Fi)
- Installing `esptool` in a temporary Python virtualenv and flashing Bluepad32
- Installing and using `picocom` (`picocom -b 115200 /dev/cu.usbmodem*`) to monitor the CircuitPython serial REPL

## Pairing the Xbox Controller (Model 1914)

- Xbox Wireless Controller Model 1914 requires **Xbox firmware v5.15+** for BLE support. If it does not connect, update it using the Xbox Accessories app on Windows or an Xbox console.
- Turn the controller on, then hold the **Pair** button for 3 seconds until the Xbox logo flashes rapidly. Once connected, the serial REPL prints `Connected: ...`.
- Subsequent power-ons reconnect automatically. Turning the controller off prints `Disconnected: ...` and leaves the cube at its last position.
