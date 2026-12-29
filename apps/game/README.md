# Game App (Two-Player Cube Mover)

Connects up to two Bluetooth game controllers — such as an Xbox Wireless Controller (Model 1914) and a PS5 DualSense controller (Model CFI-ZCT1W) — to a 64×32 RGB LED matrix outlined with a 1-pixel magenta border.

- **Player 1 (first controller connected)**: 3×3 white square with a **blue** center dot (starts at `x=19, y=14`).
- **Player 2 (second controller connected)**: 3×3 white square with a **pink** center dot (starts at `x=42, y=14`).
- Extra controllers beyond two are ignored while both player slots are occupied.
- Both squares clamp to `x ∈ [1, 60]`, `y ∈ [1, 28]` and block each other from overlapping (side-by-side and corner touching are allowed; diagonal pushes slide along the unblocked axis).
- Disconnecting a controller leaves its square visible and solid at its last position until a controller reconnects into the open slot.

## Controls

- **D-pad** or **Left Stick**: Move your 3×3 square up, down, left, or right. (D-pad takes priority per axis when both are active.)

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
- Turn the controller on, then hold the **Pair** button for 3 seconds until the Xbox logo flashes rapidly. Once connected, the serial REPL prints `Connected P1 (Blue): idx=...` or `Connected P2 (Pink): idx=...`.
- Subsequent power-ons reconnect automatically. Turning the controller off prints `Disconnected ...` and leaves its square at its last position.

## Pairing the PS5 DualSense Controller (CFI-ZCT1W)

- Make sure the controller is powered off (hold **PS** for ~10 seconds if awake), then hold **Create** and **PS** together until the light bar blinks rapidly to enter Bluetooth pairing mode.
- **Multi-device pairing firmware note:** If the DualSense is updated to Sony's multi-device pairing firmware (using `face button + PS`), keep holding the button combo a few seconds longer than Sony's prompt until it connects (see Bluepad32 issue #183). If it still fails to pair while the Xbox controller is connected, power off the Xbox controller, pair the DualSense first while Bluepad32 is idle, then turn the Xbox controller back on.
- Once connected, the serial REPL prints `Connected P1 (Blue): idx=...` or `Connected P2 (Pink): idx=...`.
- Subsequent power-ons reconnect automatically. Turning the controller off prints `Disconnected ...` and leaves its square at its last position.
