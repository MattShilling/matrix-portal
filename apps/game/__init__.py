import time

import board
import busio
from bluepad32.bluepad32 import Bluepad32
from digitalio import DigitalInOut

from . import config
from .display import setup_display, sync_player
from .input import read_player_input
from .levels import get_level
from .physics import step_player
from .players import assign_slot, create_players, release_slot


def run():
    level = get_level(config.DEFAULT_LEVEL)
    players = create_players(level.spawn_points)
    setup_display(players, level)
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
            print("Connected", slot.name + ": idx=" + str(gp._idx))
        else:
            print("Ignored extra controller (slots full): idx=" + str(gp._idx))

    def on_disconnect(gp):
        slot = release_slot(players, gp)
        if slot is not None:
            print("Disconnected", slot.name + ": idx=" + str(gp._idx))

    bp32.setup_callbacks(on_connect, on_disconnect)
    print("Bluepad32 firmware:", bp32.firmware_version)

    blink_period = 2.0 * config.DISCONNECT_BLINK_INTERVAL
    blink_elapsed = 0.0
    last_time = time.monotonic()

    while True:
        now = time.monotonic()
        dt = now - last_time
        last_time = now
        if dt < 0.0:
            dt = 0.0
        elif dt > config.MAX_DT:
            dt = config.MAX_DT

        blink_elapsed = (blink_elapsed + dt) % blink_period
        disconnected_dot_on = blink_elapsed < config.DISCONNECT_BLINK_INTERVAL

        bp32.update()
        for i in (0, 1):
            player = players[i]
            other = players[1 - i]
            if player.gamepad is not None:
                move_x, jump_held = read_player_input(player.gamepad)
            else:
                move_x = 0
                jump_held = False
            step_player(player, other, move_x, jump_held, dt, level.solid_rects)
            dot_on = player.gamepad is not None or disconnected_dot_on
            sync_player(player, dot_on)

        time.sleep(config.FRAME_INTERVAL)
