# Game App (Two-Player Forest Cube Jumper)

Connects up to two Bluetooth game controllers — such as an Xbox Wireless Controller (Model 1914) and a PS5 DualSense controller (Model CFI-ZCT1W) — to a 64×32 RGB LED matrix set in a **twilight forest level** (`bit_depth=4`).

- **Player 1 (first controller connected)**: 3×3 white square with a **blue** center dot (spawns on flat grass at `x=10, y=28`).
- **Player 2 (second controller connected)**: 3×3 white square with a **pink** center dot (spawns on flat grass at `x=27, y=28`).
- Extra controllers beyond two are ignored while both player slots are occupied.
- **Two-layer level system**:
  - **Background layer** (non-solid): trees and grass tufts; player squares move freely in front of them.
  - **Foreground layer** (solid): 1-pixel green floor at `y=31` and a 3-terrace hill on the right (`x=37..60, y=23..30`); squares stop against the hill side and stand on each terrace. Collision rectangles are generated automatically from foreground sprite pixels.
- **Horizontal screen wrap**: moving off the left or right edge wraps smoothly across `x=0` / `x=63` (rendered with a wrap ghost sprite). Top ceiling clamps at `y=0`.
- Horizontal movement has ground momentum (acceleration and friction). Jumping carries your horizontal velocity through the air with zero air drag when coasting and light mid-air steering when holding Left/Right.
- Landing on the green floor, a hill terrace, or top of the other square counts as grounded and resets your double jump.
- Disconnecting a controller leaves its square visible and solid; gravity still pulls it down onto the floor, hill, or other square, and its center dot blinks between its player color and white until a controller reconnects into the open slot.

## Controls

- **D-pad Left/Right** or **Left Stick Left/Right**: Accelerate left or right. (D-pad takes priority when both are active.)
- **A (Xbox) / Cross (PS5)**: Jump and double jump (edge-triggered; release and press again for the second jump).

## Module Layout

| Module | Responsibility |
| --- | --- |
| `config.py` | Display dimensions, `BIT_DEPTH`, player colors, ceiling/default level, physics tuning, timing, and `PLAYER_CONFIGS` |
| `sprites.py` | Pure-Python `SpriteDef`, `solid_rects_from_rows`, `FOREST_PALETTE`, and pixel-art forest sprites |
| `levels/__init__.py` | Pure-Python `SpritePlacement`, `Level`, `LEVELS` registry, and `get_level` |
| `levels/forest.py` | Twilight forest sky gradient, stars, background trees/grass, foreground floor/hill, and player spawn points |
| `players.py` | `Player` state class (with wrap ghost sprite), `create_players`, `assign_slot`, and `release_slot` |
| `input.py` | Controller input reading (`read_player_input` for horizontal axis and A/Cross jump) |
| `physics.py` | Pure-Python gravity, momentum, velocity carryover, horizontal wrap, and solid-rect/player AABB collision |
| `display.py` | 4-layer `displayio` scene (`sky`, `bg_group`, `player_group`, `fg_group`), cached sprite bitmaps, and `sync_player` |
| `__init__.py` | Thin `run()` loop wiring default level, display, `Bluepad32`, frame `dt`, input, physics, blink timer, and visual sync |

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
