# Game App (Two-Player Gravity Cube Jumper)

Connects up to two Bluetooth game controllers — such as an Xbox Wireless Controller (Model 1914) and a PS5 DualSense controller (Model CFI-ZCT1W) — to a 64×32 RGB LED matrix outlined with a 1-pixel magenta border.

- **Player 1 (first controller connected)**: 3×3 white square with a **blue** center dot (starts at bottom row `x=19, y=28`).
- **Player 2 (second controller connected)**: 3×3 white square with a **pink** center dot (starts at bottom row `x=42, y=28`).
- Extra controllers beyond two are ignored while both player slots are occupied.
- Gravity pulls both squares down onto the bottom border (`y=28`) or onto top of the other square. Both squares clamp to `x ∈ [1, 60]`, `y ∈ [1, 28]` and block each other from overlapping.
- Horizontal movement has ground momentum (acceleration and friction). Jumping carries your horizontal velocity through the air with zero air drag when coasting and light mid-air steering when holding Left/Right.
- Landing on the bottom border or standing on top of the other square counts as grounded and resets your double jump.
- Disconnecting a controller leaves its square visible and solid; gravity still pulls it down onto the floor or other square, and its center dot blinks between its player color and white until a controller reconnects into the open slot.

## Controls

- **D-pad Left/Right** or **Left Stick Left/Right**: Accelerate left or right. (D-pad takes priority when both are active.)
- **A (Xbox) / Cross (PS5)**: Jump and double jump (edge-triggered; release and press again for the second jump).

## Module Layout

| Module | Responsibility |
| --- | --- |
| `config.py` | Display dimensions, colors, arena bounds, physics tuning, timing, and `PLAYER_CONFIGS` |
| `players.py` | `Player` state class, `create_players`, `assign_slot`, and `release_slot` |
| `input.py` | Controller input reading (`read_player_input` for horizontal axis and A/Cross jump) |
| `physics.py` | Pure-Python gravity, momentum, velocity carryover, and AABB collision/stacking |
| `display.py` | `Graphics` setup, magenta border, shared 3×3 `Bitmap`, per-player `Palette`/`TileGrid`, and `sync_player` blinking/position updates |
| `__init__.py` | Thin `run()` loop wiring display, `Bluepad32`, frame `dt`, input, physics, blink timer, and visual sync |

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
- Subsequent power-ons reconnect automatically. Turning the controller off prints `Disconnected ...`; its square continues falling with gravity and blinks its center dot until a controller reconnects.

## Pairing the PS5 DualSense Controller (CFI-ZCT1W)

- Make sure the controller is powered off (hold **PS** for ~10 seconds if awake), then hold **Create** and **PS** together until the light bar blinks rapidly to enter Bluetooth pairing mode.
- **Multi-device pairing firmware note:** If the DualSense is updated to Sony's multi-device pairing firmware (using `face button + PS`), keep holding the button combo a few seconds longer than Sony's prompt until it connects (see Bluepad32 issue #183). If it still fails to pair while the Xbox controller is connected, power off the Xbox controller, pair the DualSense first while Bluepad32 is idle, then turn the Xbox controller back on.
- Once connected, the serial REPL prints `Connected P1 (Blue): idx=...` or `Connected P2 (Pink): idx=...`.
- Subsequent power-ons reconnect automatically. Turning the controller off prints `Disconnected ...`; its square continues falling with gravity and blinks its center dot until a controller reconnects.
