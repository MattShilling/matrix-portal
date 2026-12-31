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
    sync_items,
    sync_player,
    update_hearts,
)
from .games import get_game
from .input import read_player_input
from .interactables import (
    InteractableState,
    apply_parked_toggles,
    park_level_toggles,
    rect_touches_rects,
    update_interactables,
)
from .items import (
    acquire_level_items,
    attach_item_carry,
    attach_ride,
    detach_item_carry,
    detach_ride,
    find_pickup_item,
    park_level_items,
    park_migrating_monsters,
    place_ridden_mount_on_transition,
    resolve_migrated_item_entries,
    sync_carried_items,
    sync_riders,
    throw_item,
    update_items,
)
from .levels import get_level
from .physics import are_players_touching, step_players
from .players import (
    assign_slot,
    attach_carry,
    create_players,
    detach_carry,
    place_players_on_transition,
    release_slot,
    throw_player,
)


def run():
    game = get_game(config.DEFAULT_GAME)
    level_count = len(game.levels)
    wrap_x = level_count == 1
    level_index = 0
    level_key = game.levels[level_index]
    level = get_level(level_key)
    players = create_players(level.spawn_points)
    interactables = InteractableState(level)
    spawned_levels = set()
    parked_items = {}
    parked_toggles = {}
    defeated_monster_ids = set()
    items = acquire_level_items(
        level, spawned_levels, parked_items, level_key=level_key
    )
    graphics, hearts = setup_display(
        players, level, wrap_x=wrap_x, interactables=interactables, items=items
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
        y_pressed = [False, False]
        for i in (0, 1):
            player = players[i]
            if player.gamepad is not None:
                mx, jh, bh, xh, yh = read_player_input(player.gamepad)
            else:
                mx = 0
                jh = False
                bh = False
                xh = False
                yh = False
            if mx != 0:
                player.facing = mx
            move_x[i] = mx
            jump_held[i] = jh
            b_pressed[i] = bh and not player.prev_b_held
            x_pressed[i] = xh and not player.prev_x_held
            y_pressed[i] = yh and not player.prev_y_held
            player.prev_b_held = bh
            player.prev_x_held = xh
            player.prev_y_held = yh

        solid_rects = interactables.active_solid_rects

        handled_b = [False, False]
        for i in (0, 1):
            player = players[i]
            if not y_pressed[i] or player.carrying is None:
                continue
            carried = player.carrying
            if getattr(carried, "is_item", False):
                throw_item(
                    player,
                    carried,
                    dir_x=move_x[i],
                    solid_rects=solid_rects,
                    wrap_x=wrap_x,
                )
            else:
                other_idx = 0 if carried is players[0] else 1
                throw_player(player, carried, dir_x=move_x[i])
                handled_b[other_idx] = True
            b_pressed[i] = False
        for i in (0, 1):
            if not b_pressed[i] or handled_b[i]:
                continue
            player = players[i]
            if player.carrying is not None:
                carried = player.carrying
                if getattr(carried, "is_item", False):
                    detach_item_carry(
                        player,
                        carried,
                        solid_rects,
                        wrap_x=wrap_x,
                        prefer_dir=move_x[i],
                    )
                else:
                    other_idx = 0 if carried is players[0] else 1
                    detach_carry(
                        player,
                        carried,
                        solid_rects,
                        wrap_x=wrap_x,
                        prefer_dir=move_x[i],
                    )
                    handled_b[other_idx] = True
                handled_b[i] = True
            elif player.riding is not None:
                detach_ride(
                    player,
                    player.riding,
                    solid_rects,
                    wrap_x=wrap_x,
                    prefer_dir=move_x[i],
                )
                handled_b[i] = True
            elif player.carried_by is not None:
                carrier = player.carried_by
                carrier_idx = 0 if carrier is players[0] else 1
                detach_carry(
                    carrier,
                    player,
                    solid_rects,
                    wrap_x=wrap_x,
                    prefer_dir=move_x[carrier_idx],
                )
                handled_b[i] = True
                handled_b[carrier_idx] = True

        for i in (0, 1):
            if not b_pressed[i] or handled_b[i]:
                continue
            player = players[i]
            if (
                player.carrying is not None
                or player.carried_by is not None
                or player.riding is not None
            ):
                continue
            item = find_pickup_item(player, items, wrap_x=wrap_x)
            if item is not None:
                if item.is_rideable:
                    attach_ride(player, item, solid_rects, wrap_x=wrap_x)
                else:
                    attach_item_carry(player, item, wrap_x=wrap_x)
                continue
            other = players[1 - i]
            if (
                are_players_touching(player, other, wrap_x=wrap_x)
                and other.carrying is None
                and other.carried_by is None
            ):
                attach_carry(player, other, solid_rects, wrap_x=wrap_x)
        for i in (0, 1):
            if not x_pressed[i]:
                continue
            player = players[i]
            other = players[1 - i]
            if are_players_touching(player, other, wrap_x=wrap_x):
                spawn_heart(hearts, player, other, wrap_x=wrap_x)
                continue
            for item in items:
                if (
                    item.is_alive
                    and not item.is_monster
                    and not item.dying
                    and not item.dead
                    and rect_touches_rects(
                        player.x,
                        player.y,
                        config.CUBE_SIZE,
                        config.CUBE_SIZE,
                        ((item.x, item.y, item.width, item.height),),
                        wrap_x=wrap_x,
                    )
                ):
                    spawn_heart(hearts, player, item, wrap_x=wrap_x)
                    break

        block_left_exit = (not wrap_x) and (level_index == 0)
        transition, initiator = step_players(
            players,
            ((move_x[0], jump_held[0]), (move_x[1], jump_held[1])),
            dt,
            solid_rects,
            wrap_x=wrap_x,
            block_left_exit=block_left_exit,
        )
        if transition == 0:
            sync_carried_items(items, wrap_x=wrap_x)
            update_items(
                items,
                dt,
                solid_rects=solid_rects,
                wrap_x=wrap_x,
                block_left_exit=block_left_exit,
            )
            if not wrap_x:
                park_migrating_monsters(items, game.levels, level_index, parked_items)
            sync_riders(items, wrap_x=wrap_x)
            if not wrap_x:
                for p in players:
                    if p.riding is not None:
                        if p.x >= float(config.WIDTH):
                            transition, initiator = 1, p
                            break
                        if not block_left_exit and p.x + config.CUBE_SIZE <= 0.0:
                            transition, initiator = -1, p
                            break
        if transition != 0:
            park_level_toggles(level_key, interactables, parked_toggles)
            defeated_monster_ids.update(interactables.activated_monster_ids)
            carried_items = park_level_items(level_key, items, parked_items)
            level_index = (level_index + transition) % level_count
            level_key = game.levels[level_index]
            level = None
            interactables = None
            items = None
            gc.collect()
            level = get_level(level_key)
            interactables = InteractableState(level)
            apply_parked_toggles(level_key, interactables, parked_toggles)
            interactables.activated_monster_ids.update(defeated_monster_ids)
            items = acquire_level_items(
                level,
                spawned_levels,
                parked_items,
                carried_items,
                level_key=level_key,
            )
            resolve_migrated_item_entries(items, interactables.active_solid_rects)
            other = players[1] if initiator is players[0] else players[0]
            place_players_on_transition(
                initiator, other, transition, interactables.active_solid_rects
            )
            for p in (initiator, other):
                if p.riding is not None:
                    place_ridden_mount_on_transition(
                        p, p.riding, interactables.active_solid_rects
                    )
            sync_carried_items(items, wrap_x=wrap_x)
            sync_riders(items, wrap_x=wrap_x)
            load_level_display(
                graphics,
                level,
                interactables=interactables,
                items=items,
                wrap_x=wrap_x,
            )
            clear_hearts(hearts)
            sync_interactables(interactables)
            sync_items(graphics, items, wrap_x=wrap_x)
            for j in (0, 1):
                pj = players[j]
                sync_player(
                    pj,
                    pj.gamepad is not None or disconnected_dot_on,
                    wrap_x=wrap_x,
                )
            print("Level:", level.name)
        else:
            update_interactables(
                interactables, players, dt, wrap_x=wrap_x, items=items
            )
            sync_interactables(interactables)
            sync_items(graphics, items, wrap_x=wrap_x)
            update_hearts(hearts, dt)
            for j in (0, 1):
                pj = players[j]
                sync_player(
                    pj,
                    pj.gamepad is not None or disconnected_dot_on,
                    wrap_x=wrap_x,
                )
        time.sleep(config.FRAME_INTERVAL)
