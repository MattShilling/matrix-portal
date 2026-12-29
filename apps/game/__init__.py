import time

import board
import busio
from adafruit_display_shapes.rect import Rect
from adafruit_matrixportal.graphics import Graphics
from bluepad32.bluepad32 import Bluepad32
from bluepad32.gamepad import DPAD_DOWN, DPAD_LEFT, DPAD_RIGHT, DPAD_UP
from digitalio import DigitalInOut

WIDTH = 64
HEIGHT = 32
BORDER_COLOR = 0xFF00FF
CUBE_COLOR = 0xFFFFFF
CUBE_SIZE = 3

# 1px magenta border occupies x=0, x=63, y=0, y=31.
MIN_X = 1
MAX_X = WIDTH - 1 - CUBE_SIZE  # 60
MIN_Y = 1
MAX_Y = HEIGHT - 1 - CUBE_SIZE  # 28

STICK_DEADZONE = 180
FRAME_INTERVAL = 0.05


def clamp(value, low, high):
    return max(low, min(high, value))


def read_delta(gp):
    dx = 0
    dy = 0
    dpad = gp.dpad

    if dpad & DPAD_LEFT:
        dx = -1
    elif dpad & DPAD_RIGHT:
        dx = 1

    if dpad & DPAD_UP:
        dy = -1
    elif dpad & DPAD_DOWN:
        dy = 1

    if dx == 0:
        if gp.axis_x < -STICK_DEADZONE:
            dx = -1
        elif gp.axis_x > STICK_DEADZONE:
            dx = 1

    if dy == 0:
        if gp.axis_y < -STICK_DEADZONE:
            dy = -1
        elif gp.axis_y > STICK_DEADZONE:
            dy = 1

    return dx, dy


def run():
    graphics = Graphics(
        bit_depth=2,
        width=WIDTH,
        height=HEIGHT,
        alt_addr_pins=None,
        color_order="RGB",
        serpentine=True,
        tile_rows=1,
        rotation=0,
        debug=False,
    )

    start_x = (WIDTH - CUBE_SIZE) // 2
    start_y = (HEIGHT - CUBE_SIZE) // 2

    border = Rect(0, 0, WIDTH, HEIGHT, outline=BORDER_COLOR)
    cube = Rect(start_x, start_y, CUBE_SIZE, CUBE_SIZE, fill=CUBE_COLOR)
    graphics.splash.append(border)
    graphics.splash.append(cube)

    spi = busio.SPI(board.SCK, board.MOSI, board.MISO)
    bp32 = Bluepad32(
        spi,
        DigitalInOut(board.ESP_CS),
        DigitalInOut(board.ESP_BUSY),
        DigitalInOut(board.ESP_RESET),
        debug=0,
    )

    state = {"gamepad": None}

    def on_connect(gp):
        state["gamepad"] = gp
        print("Connected:", gp)

    def on_disconnect(gp):
        if state["gamepad"] is gp:
            state["gamepad"] = None
        print("Disconnected:", gp)

    bp32.setup_callbacks(on_connect, on_disconnect)
    print("Bluepad32 firmware:", bp32.firmware_version)

    while True:
        bp32.update()
        gp = state["gamepad"]
        if gp is not None:
            dx, dy = read_delta(gp)
            if dx:
                cube.x = clamp(cube.x + dx, MIN_X, MAX_X)
            if dy:
                cube.y = clamp(cube.y + dy, MIN_Y, MAX_Y)
        time.sleep(FRAME_INTERVAL)
