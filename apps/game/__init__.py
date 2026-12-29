import gc
import time

import board
import busio
from bluepad32.bluepad32 import Bluepad32
from digitalio import DigitalInOut

from . import config
from .display import (
    clear_hearts,
    load_level_display,
    setup_display,
    spawn_heart,
    sync_interactables,
    sync_player,
    update_hearts,
)
from .games import get_game
from .input import read_player_input
from .interactables import InteractableState, update_interactables
from .levels import get_level
from .physics import are_players_touching, step_players
from .players import (
    assign_slot,
    attach_carry,
    create_players,
    detach_carry,
    place_players_on_transition,
    release_slot,
)


def run():
    game = get_game(config.DEFAULT_GAME)
    level_count = len(game.levels)
    wrap_x = level_count == 1
    level_index = 0
    level = get_level(game.levels[level_index])
    players = create_players(level.spawn_points)
    interactables = InteractableState(level)
    graphics, hearts = setup_display(
        players, level, wrap_x=wrap_x, interactables=interactables
    )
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
        move_x = [0, 0]
        jump_held = [False, False]
        b_pressed = [False, False]
        x_pressed = [False, False]
        for i in (0, 1):
            player = players[i]
            if player.gamepad is not None:
                mx, jh, bh, xh = read_player_input(player.gamepad)
            else:
                mx = 0
                jh = False
                bh = False
                xh = False
            move_x[i] = mx
            jump_held[i] = jh
            b_pressed[i] = bh and not player.prev_b_held
            x_pressed[i] = xh and not player.prev_x_held
            player.prev_b_held = bh
            player.prev_x_held = xh

        solid_rects = interactables.active_solid_rects

        if players[0].carrying is not None or players[1].carrying is not None:
            if b_pressed[0] or b_pressed[1]:
                carrier_idx = 0 if players[0].carrying is not None else 1
                carrier = players[carrier_idx]
                detach_carry(
                    carrier,
                    carrier.carrying,
                    solid_rects,
                    wrap_x=wrap_x,
                    prefer_dir=move_x[carrier_idx],
                )
        else:
            for i in (0, 1):
                if b_pressed[i] and are_players_touching(
                    players[i], players[1 - i], wrap_x=wrap_x
                ):
                    attach_carry(
                        players[i], players[1 - i], solid_rects, wrap_x=wrap_x
                    )
                    break

        for i in (0, 1):
            if x_pressed[i] and are_players_touching(
                players[i], players[1 - i], wrap_x=wrap_x
            ):
                spawn_heart(hearts, players[i], players[1 - i], wrap_x=wrap_x)

        transition, initiator = step_players(
            players,
            ((move_x[0], jump_held[0]), (move_x[1], jump_held[1])),
            dt,
            solid_rects,
            wrap_x=wrap_x,
        )
        if transition != 0:
            level_index = (level_index + transition) % level_count
            next_name = game.levels[level_index]
            level = None
            interactables = None
            gc.collect()
            level = get_level(next_name)
            interactables = InteractableState(level)
            load_level_display(graphics, level, interactables=interactables)
            clear_hearts(hearts)
            other = players[1] if initiator is players[0] else players[0]
            place_players_on_transition(
                initiator, other, transition, interactables.active_solid_rects
            )
            sync_interactables(interactables)
            for j in (0, 1):
                pj = players[j]
                sync_player(
                    pj,
                    pj.gamepad is not None or disconnected_dot_on,
                    wrap_x=wrap_x,
                )
            print("Level:", level.name)
        else:
            update_interactables(interactables, players, dt, wrap_x=wrap_x)
            sync_interactables(interactables)
            update_hearts(hearts, dt)
            for j in (0, 1):
                pj = players[j]
                sync_player(
                    pj,
                    pj.gamepad is not None or disconnected_dot_on,
                    wrap_x=wrap_x,
                )

        time.sleep(config.FRAME_INTERVAL)
