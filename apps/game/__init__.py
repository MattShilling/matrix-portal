import time

import board
import busio
import displayio
from adafruit_display_shapes.rect import Rect
from adafruit_matrixportal.graphics import Graphics
from bluepad32.bluepad32 import Bluepad32
from bluepad32.gamepad import DPAD_DOWN, DPAD_LEFT, DPAD_RIGHT, DPAD_UP
from digitalio import DigitalInOut

WIDTH = 64
HEIGHT = 32
BORDER_COLOR = 0xFF00FF
CUBE_COLOR = 0xFFFFFF
BLUE_DOT_COLOR = 0x0000FF
PINK_DOT_COLOR = 0xFF55AA
CUBE_SIZE = 3

# 1px magenta border occupies x=0, x=63, y=0, y=31.
MIN_X = 1
MAX_X = WIDTH - 1 - CUBE_SIZE  # 60
MIN_Y = 1
MAX_Y = HEIGHT - 1 - CUBE_SIZE  # 28
START_Y = (HEIGHT - CUBE_SIZE) // 2  # 14
P1_START_X = 19
P2_START_X = 42

STICK_DEADZONE = 180
FRAME_INTERVAL = 0.05


def clamp(value, low, high):
    return max(low, min(high, value))


def squares_overlap(ax, ay, bx, by, size=CUBE_SIZE):
    return ax < bx + size and ax + size > bx and ay < by + size and ay + size > by


def move_square(x, y, dx, dy, other_x, other_y):
    if dx:
        cand_x = clamp(x + dx, MIN_X, MAX_X)
        if not squares_overlap(cand_x, y, other_x, other_y):
            x = cand_x
    if dy:
        cand_y = clamp(y + dy, MIN_Y, MAX_Y)
        if not squares_overlap(x, cand_y, other_x, other_y):
            y = cand_y
    return x, y


def assign_slot(players, gp):
    for player in players:
        if player["gamepad"] is gp:
            return None
    for player in players:
        if player["gamepad"] is None:
            player["gamepad"] = gp
            return player
    return None


def release_slot(players, gp):
    for player in players:
        if player["gamepad"] is gp:
            player["gamepad"] = None
            return player
    return None


def make_player_sprite(bitmap, start_x, start_y, dot_color):
    palette = displayio.Palette(2)
    palette[0] = CUBE_COLOR
    palette[1] = dot_color
    return displayio.TileGrid(bitmap, pixel_shader=palette, x=start_x, y=start_y)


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

    square_bitmap = displayio.Bitmap(CUBE_SIZE, CUBE_SIZE, 2)
    square_bitmap[1, 1] = 1

    border = Rect(0, 0, WIDTH, HEIGHT, outline=BORDER_COLOR)
    players = [
        {
            "name": "P1 (Blue)",
            "gamepad": None,
            "sprite": make_player_sprite(
                square_bitmap, P1_START_X, START_Y, BLUE_DOT_COLOR
            ),
        },
        {
            "name": "P2 (Pink)",
            "gamepad": None,
            "sprite": make_player_sprite(
                square_bitmap, P2_START_X, START_Y, PINK_DOT_COLOR
            ),
        },
    ]
    graphics.splash.append(border)
    graphics.splash.append(players[0]["sprite"])
    graphics.splash.append(players[1]["sprite"])

    spi = busio.SPI(board.SCK, board.MOSI, board.MISO)
    bp32 = Bluepad32(
        spi,
        DigitalInOut(board.ESP_CS),
        DigitalInOut(board.ESP_BUSY),
        DigitalInOut(board.ESP_RESET),
        debug=0,
    )

    def on_connect(gp):
        slot = assign_slot(players, gp)
        if slot is not None:
            print("Connected", slot["name"] + ": idx=" + str(gp._idx))
        else:
            print("Ignored extra controller (slots full): idx=" + str(gp._idx))

    def on_disconnect(gp):
        slot = release_slot(players, gp)
        if slot is not None:
            print("Disconnected", slot["name"] + ": idx=" + str(gp._idx))

    bp32.setup_callbacks(on_connect, on_disconnect)
    print("Bluepad32 firmware:", bp32.firmware_version)

    while True:
        bp32.update()
        for i in (0, 1):
            gp = players[i]["gamepad"]
            if gp is None:
                continue
            dx, dy = read_delta(gp)
            if not (dx or dy):
                continue
            sprite = players[i]["sprite"]
            other = players[1 - i]["sprite"]
            new_x, new_y = move_square(sprite.x, sprite.y, dx, dy, other.x, other.y)
            if new_x != sprite.x:
                sprite.x = new_x
            if new_y != sprite.y:
                sprite.y = new_y
        time.sleep(FRAME_INTERVAL)
