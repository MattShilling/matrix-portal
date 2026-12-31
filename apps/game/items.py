"""Pure-Python runtime state, carry/throw helpers, and physics for carriable items."""

import random

from . import config
from .physics import (
    _NO_WRAP_OFFSETS,
    _WRAP_OFFSETS,
    approach,
    compute_throw_velocity,
    rects_overlap,
    resolve_facing_dir,
)


def compute_ride_anchor(pixels, width, height):
    """Return (col_x, top_y) of the topmost non-transparent pixel nearest the middle column."""
    if width <= 0 or height <= 0:
        return 0, 0
    mid = width // 2
    for step in range(width):
        if step == 0:
            cols = (mid,)
        else:
            cols = (mid + step, mid - step)
        for col in cols:
            if 0 <= col < width:
                for row in range(height):
                    if pixels[row * width + col] != 0:
                        return col, row
    return mid, 0


class Item:
    def __init__(self, placement):
        self.placement = placement
        self.sprite = placement.sprite
        self.width = placement.sprite.width
        self.height = placement.sprite.height
        self.x = float(placement.x)
        self.y = float(placement.y)
        self.vx = 0.0
        self.vy = 0.0
        self.grounded = False
        self.id = placement.id
        self.layer = placement.layer
        self.render_in_fg = False
        self.carried_by = None
        self.ridden_by = None
        self.is_item = True
        self.is_rideable = placement.role == "rideable"
        self.is_monster = placement.role == "monster"
        self.activated = False
        self.entry_side = None
        self.is_alive = placement.role in ("alive", "rideable", "monster")
        self.sprite_facing = -1 if placement.facing == "left" else 1
        self.facing = self.sprite_facing
        self.flip_x = False
        self.max_health = (
            int(placement.health)
            if self.is_monster and placement.health is not None
            else (config.MONSTER_DEFAULT_HEALTH if self.is_monster else 0)
        )
        self.health = self.max_health
        self.thrown_armed = False
        self.flash_left = 0.0
        self.dying = False
        self.dead = False
        self.death_flash_timer = 0.0
        self.death_flash_on = False
        self.normal_palette = None
        self.flash_palette = None
        self.flashing = False
        self.ride_col_x, self.ride_top_y = (
            compute_ride_anchor(self.sprite.pixels, self.width, self.height)
            if self.is_rideable
            else (self.width // 2, 0)
        )
        if self.is_monster:
            self.alive_timer = random.uniform(
                config.MONSTER_JUMP_MIN_INTERVAL,
                config.MONSTER_JUMP_MAX_INTERVAL,
            )
        elif self.is_alive:
            self.alive_timer = random.uniform(
                config.ALIVE_BOUNCE_MIN_INTERVAL,
                config.ALIVE_BOUNCE_MAX_INTERVAL,
            )
        else:
            self.alive_timer = 0.0
        self.tile_grid = None
        self.wrap_sprite = None

    def rect(self):
        return (self.x, self.y, self.width, self.height)


def create_items(level):
    return [Item(p) for p in level.items]


def has_rect_solid_overlap(x, y, w, h, solid_rects, wrap_x=True):
    if not solid_rects:
        return False
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    eps = config.EPS
    for rx, ry, rw, rh in solid_rects:
        for off in offsets:
            if rects_overlap(x, y, w, h, rx + off, ry, rw, rh, eps):
                return True
    return False


def is_rect_grounded_at(x, y, w, h, solid_rects, wrap_x=True):
    if not solid_rects:
        return False
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    bottom = y + h
    for rx, ry, rw, _rh in solid_rects:
        if abs(bottom - ry) > eps:
            continue
        for off in offsets:
            bx = rx + off
            if x < bx + rw - eps and x + w > bx + eps:
                return True
    return False


def player_touches_item(player, item, wrap_x=True):
    size = config.CUBE_SIZE
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    px = player.x
    py = player.y
    iw = item.width
    ih = item.height
    iy = item.y
    y_overlap = py < iy + ih - eps and py + size > iy + eps
    y_touch = abs((py + size) - iy) <= eps or abs((iy + ih) - py) <= eps
    for off in offsets:
        ix = item.x + off
        x_overlap = px < ix + iw - eps and px + size > ix + eps
        x_touch = abs((px + size) - ix) <= eps or abs((ix + iw) - px) <= eps
        if (x_overlap and (y_overlap or y_touch)) or (y_overlap and x_touch):
            return True
    return False


def find_pickup_item(player, items, wrap_x=True):
    p_cx = player.x + config.CUBE_SIZE * 0.5
    best = None
    best_dist = None
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    for item in items:
        if (
            item.carried_by is not None
            or item.ridden_by is not None
            or item.dying
            or item.dead
        ):
            continue
        if not player_touches_item(player, item, wrap_x=wrap_x):
            continue
        base_cx = item.x + item.width * 0.5
        dist = None
        for off in offsets:
            cand = abs((base_cx + off) - p_cx)
            if dist is None or cand < dist:
                dist = cand
        if best is None or dist < best_dist:
            best = item
            best_dist = dist
    return best


def sync_item_to_carrier(item, carrier, wrap_x=True):
    x = carrier.x + (config.CUBE_SIZE - item.width) * 0.5
    if wrap_x:
        x %= config.WIDTH
    item.x = x
    item.y = carrier.y - item.height
    item.vx = carrier.vx
    item.vy = carrier.vy
    item.grounded = False


def sync_carried_items(items, wrap_x=True):
    for item in items:
        if item.carried_by is not None:
            sync_item_to_carrier(item, item.carried_by, wrap_x=wrap_x)


def _ride_position(item, wrap_x=True):
    col = (item.width - 1 - item.ride_col_x) if item.flip_x else item.ride_col_x
    rx = item.x + col - (config.CUBE_SIZE - 1) * 0.5
    if wrap_x:
        rx %= config.WIDTH
    ry = item.y + item.ride_top_y - config.CUBE_SIZE
    return rx, ry


def sync_rider_to_item(rider, item, wrap_x=True):
    rx, ry = _ride_position(item, wrap_x=wrap_x)
    rider.x = rx
    rider.y = ry
    rider.vx = item.vx
    rider.vy = item.vy
    rider.grounded = False
    rider.jumps_left = config.MAX_JUMPS


def sync_riders(items, wrap_x=True):
    for item in items:
        if item.ridden_by is not None:
            sync_rider_to_item(item.ridden_by, item, wrap_x=wrap_x)


def attach_ride(player, item, solid_rects=(), wrap_x=True):
    if (
        player.carrying is not None
        or player.carried_by is not None
        or player.riding is not None
        or item.carried_by is not None
        or item.ridden_by is not None
    ):
        return False
    rx, ry = _ride_position(item, wrap_x=wrap_x)
    if ry < float(config.MIN_Y) or has_rect_solid_overlap(
        rx, ry, config.CUBE_SIZE, config.CUBE_SIZE, solid_rects, wrap_x=wrap_x
    ):
        return False
    player.riding = item
    item.ridden_by = player
    sync_rider_to_item(player, item, wrap_x=wrap_x)
    return True


def detach_ride(player, item, solid_rects=(), wrap_x=True, prefer_dir=0):
    first_dir = resolve_facing_dir(prefer_dir, player.facing)
    player.riding = None
    item.ridden_by = None
    player.vx = 0.0
    player.vy = 0.0

    size = config.CUBE_SIZE
    cand_y = item.y + item.height - size
    max_x = float(config.WIDTH - size)
    for side in (first_dir, -first_dir):
        cand_x = item.x + item.width if side > 0 else item.x - size
        if wrap_x:
            cand_x %= config.WIDTH
        elif cand_x < 0.0 or cand_x > max_x:
            continue
        if not has_rect_solid_overlap(
            cand_x, cand_y, size, size, solid_rects, wrap_x=wrap_x
        ):
            player.x = cand_x
            player.y = cand_y
            player.grounded = is_rect_grounded_at(
                player.x, player.y, size, size, solid_rects, wrap_x=wrap_x
            )
            if player.grounded:
                player.jumps_left = config.MAX_JUMPS
            return True

    player.grounded = is_rect_grounded_at(
        player.x, player.y, size, size, solid_rects, wrap_x=wrap_x
    )
    if player.grounded:
        player.jumps_left = config.MAX_JUMPS
    return False


def place_ridden_mount_on_transition(player, mount, solid_rects=()):
    col = (mount.width - 1 - mount.ride_col_x) if mount.flip_x else mount.ride_col_x
    mount.x = player.x - col + (config.CUBE_SIZE - 1) * 0.5
    mount_y = player.y + config.CUBE_SIZE - mount.ride_top_y
    mount_y = max(float(config.MIN_Y), min(mount_y, float(config.HEIGHT - mount.height)))
    for _ in range(config.HEIGHT):
        min_ry = None
        for rx, ry, rw, rh in solid_rects:
            if rects_overlap(
                mount.x, mount_y, mount.width, mount.height, rx, ry, rw, rh, config.EPS
            ):
                if min_ry is None or ry < min_ry:
                    min_ry = ry
        if min_ry is None:
            break
        mount_y = float(min_ry - mount.height)
        if mount_y <= float(config.MIN_Y):
            mount_y = float(config.MIN_Y)
            break
    mount.y = mount_y
    mount.vy = 0.0
    mount.grounded = is_rect_grounded_at(
        mount.x, mount.y, mount.width, mount.height, solid_rects, wrap_x=False
    )
    sync_rider_to_item(player, mount, wrap_x=False)


def attach_item_carry(carrier, item, wrap_x=True):
    if (
        carrier.carrying is not None
        or carrier.carried_by is not None
        or item.carried_by is not None
    ):
        return False
    carrier.carrying = item
    item.carried_by = carrier
    sync_item_to_carrier(item, carrier, wrap_x=wrap_x)
    return True


def detach_item_carry(carrier, item, solid_rects=(), wrap_x=True, prefer_dir=0):
    first_dir = resolve_facing_dir(prefer_dir, carrier.facing)

    carrier.carrying = None
    item.carried_by = None

    cand_y = carrier.y + config.CUBE_SIZE - item.height
    max_x = float(config.WIDTH - item.width)
    for side in (first_dir, -first_dir):
        cand_x = (
            carrier.x + config.CUBE_SIZE if side > 0 else carrier.x - item.width
        )
        if wrap_x:
            cand_x %= config.WIDTH
        elif cand_x < 0.0 or cand_x > max_x:
            continue
        if not has_rect_solid_overlap(
            cand_x, cand_y, item.width, item.height, solid_rects, wrap_x=wrap_x
        ):
            item.x = cand_x
            item.y = cand_y
            item.vx = 0.0
            item.vy = 0.0
            item.grounded = is_rect_grounded_at(
                item.x, item.y, item.width, item.height, solid_rects, wrap_x=wrap_x
            )
            return True

    top_x = carrier.x + (config.CUBE_SIZE - item.width) * 0.5
    if wrap_x:
        top_x %= config.WIDTH
    elif top_x < 0.0:
        top_x = 0.0
    elif top_x > max_x:
        top_x = max_x
    item.x = top_x
    item.y = max(float(config.MIN_Y), carrier.y - item.height)
    item.vx = 0.0
    item.vy = 0.0
    item.grounded = False
    return False


def throw_item(carrier, item, dir_x=0, solid_rects=(), wrap_x=True):
    carrier.carrying = None
    item.carried_by = None

    start_x = carrier.x + (config.CUBE_SIZE - item.width) * 0.5
    if wrap_x:
        start_x %= config.WIDTH
    else:
        max_x = float(config.WIDTH - item.width)
        if start_x < 0.0:
            start_x = 0.0
        elif start_x > max_x:
            start_x = max_x

    start_y = max(float(config.MIN_Y), carrier.y - item.height)
    if has_rect_solid_overlap(
        start_x, start_y, item.width, item.height, solid_rects, wrap_x=wrap_x
    ):
        alt_y = carrier.y + config.CUBE_SIZE - item.height
        if not has_rect_solid_overlap(
            start_x, alt_y, item.width, item.height, solid_rects, wrap_x=wrap_x
        ):
            start_y = alt_y

    item.x = start_x
    item.y = start_y
    item.vx, item.vy = compute_throw_velocity(carrier, dir_x)
    item.grounded = False
    if item.is_monster:
        item.thrown_armed = True


def park_level_items(level_name, items, parked_items):
    """Detach display/placement refs on leaving a level; return carried/ridden items."""
    carried = []
    staying = []
    for item in items:
        item.tile_grid = None
        item.wrap_sprite = None
        item.placement = None
        if item.carried_by is not None or item.ridden_by is not None:
            carried.append(item)
        else:
            staying.append(item)
    parked_items[level_name] = staying
    return carried


def acquire_level_items(
    level, spawned_levels, parked_items, carried_items=(), level_key=None
):
    """Spawn a level's items at most once; otherwise restore parked items."""
    key = level_key if level_key is not None else level.name
    if key in spawned_levels:
        level_items = parked_items.pop(key, [])
    else:
        level_items = create_items(level)
        spawned_levels.add(key)
        migrated = parked_items.pop(key, None)
        if migrated:
            level_items = level_items + migrated
    if carried_items:
        level_items = level_items + list(carried_items)
    for item in level_items:
        if item.is_monster:
            item.activated = True
    return level_items


def park_migrating_monsters(items, game_levels, level_index, parked_items):
    """Move activated living monsters that exited a level edge into the adjacent level's parked items."""
    level_count = len(game_levels)
    if level_count <= 1:
        return False
    remaining = []
    moved = False
    for item in items:
        can_migrate = (
            item.is_monster
            and item.activated
            and not item.thrown_armed
            and item.ridden_by is None
            and item.carried_by is None
            and not item.dying
            and not item.dead
        )
        target_level = None
        if can_migrate and level_index > 0 and item.x + item.width <= 0.0:
            target_level = game_levels[(level_index - 1) % level_count]
            item.x = float(config.WIDTH - item.width)
            item.facing = -1
            item.vx = -config.MONSTER_MOVE_SPEED
            item.entry_side = "right"
        elif can_migrate and item.x >= float(config.WIDTH):
            target_level = game_levels[(level_index + 1) % level_count]
            item.x = 0.0
            item.facing = 1
            item.vx = config.MONSTER_MOVE_SPEED
            item.entry_side = "left"

        if target_level is not None:
            if item.tile_grid is not None:
                item.tile_grid.hidden = True
            if item.wrap_sprite is not None:
                item.wrap_sprite.hidden = True
            item.tile_grid = None
            item.wrap_sprite = None
            item.placement = None
            item.y = max(
                float(config.MIN_Y),
                min(item.y, float(config.HEIGHT - item.height)),
            )
            item.flip_x = item.facing != item.sprite_facing
            existing = parked_items.get(target_level)
            if existing is None:
                parked_items[target_level] = [item]
            else:
                existing.append(item)
            moved = True
        else:
            remaining.append(item)
    if moved:
        items[:] = remaining
    return moved


def resolve_migrated_item_entries(items, solid_rects):
    """Push migrated monsters inward past full-height/ceiling-attached blockers on entry."""
    for item in items:
        side = item.entry_side
        if side is None:
            continue
        item.entry_side = None
        w = item.width
        h = item.height
        max_x = float(config.WIDTH - w)
        x = max(0.0, min(item.x, max_x))
        y = max(float(config.MIN_Y), min(item.y, float(config.HEIGHT - h)))
        for _ in range(config.WIDTH):
            shift_x = None
            for rx, ry, rw, rh in solid_rects:
                if not rects_overlap(x, y, w, h, rx, ry, rw, rh, config.EPS):
                    continue
                if ry - h >= config.MIN_Y:
                    continue
                if side == "right":
                    cand = float(rx - w)
                    if shift_x is None or cand < shift_x:
                        shift_x = cand
                else:
                    cand = float(rx + rw)
                    if shift_x is None or cand > shift_x:
                        shift_x = cand
            if shift_x is None:
                break
            if shift_x < 0.0 or shift_x > max_x:
                x = max(0.0, min(shift_x, max_x))
                break
            x = shift_x
        item.x = x
        item.y = y


def _resolve_item_horiz(
    x, y, w, h, dx, solid_rects, wrap_x, allow_exit=False, allow_left_exit=True
):
    if dx == 0.0:
        return x, False
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    new_x = x + dx
    best_x = new_x
    hit = False
    if dx > 0.0:
        for rx, ry, rw, rh in solid_rects:
            if not (y < ry + rh - eps and y + h > ry + eps):
                continue
            for off in offsets:
                bx = rx + off
                if bx >= x + w - eps and bx < best_x + w:
                    best_x = bx - w
                    hit = True
        if not wrap_x and not allow_exit:
            max_x = float(config.WIDTH - w)
            if best_x > max_x:
                best_x = max_x
                hit = True
    else:
        for rx, ry, rw, rh in solid_rects:
            if not (y < ry + rh - eps and y + h > ry + eps):
                continue
            for off in offsets:
                br = rx + off + rw
                if br <= x + eps and br > best_x:
                    best_x = br
                    hit = True
        if not wrap_x and not allow_left_exit and best_x < 0.0:
            best_x = 0.0
            hit = True
    return best_x, hit


def _resolve_item_vert(x, y, w, h, dy, solid_rects, wrap_x):
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    new_y = y + dy
    best_y = new_y
    hit = False
    if dy >= 0.0:
        for rx, ry, rw, _rh in solid_rects:
            x_hit = False
            for off in offsets:
                bx = rx + off
                if x < bx + rw - eps and x + w > bx + eps:
                    x_hit = True
                    break
            if not x_hit:
                continue
            if ry >= y + h - eps and ry <= best_y + h + eps:
                cand = ry - h
                if not hit or cand < best_y:
                    best_y = cand
                    hit = True
        return best_y, hit, hit

    solid_hit = False
    min_y = float(config.MIN_Y)
    if best_y < min_y:
        best_y = min_y
        hit = True
    for rx, ry, rw, rh in solid_rects:
        x_hit = False
        for off in offsets:
            bx = rx + off
            if x < bx + rw - eps and x + w > bx + eps:
                x_hit = True
                break
        if not x_hit:
            continue
        bb = ry + rh
        if bb <= y + eps and bb >= best_y - eps:
            if not solid_hit or bb > best_y:
                best_y = bb
                hit = True
                solid_hit = True
    return best_y, hit, solid_hit


def update_items(items, dt, solid_rects=(), wrap_x=True, block_left_exit=False):
    for item in items:
        if item.carried_by is not None or item.dead:
            continue
        w = item.width
        h = item.height

        if item.dying:
            item.y -= config.MONSTER_DEATH_FLOAT_SPEED * dt
            item.death_flash_timer -= dt
            if item.death_flash_timer <= 0.0:
                item.death_flash_on = not item.death_flash_on
                item.death_flash_timer = config.MONSTER_DEATH_FLASH_INTERVAL
            if item.y + h <= 0.0:
                item.dead = True
                item.dying = False
            continue

        if item.flash_left > 0.0:
            item.flash_left = max(0.0, item.flash_left - dt)

        if item.grounded and not is_rect_grounded_at(
            item.x, item.y, w, h, solid_rects, wrap_x=wrap_x
        ):
            item.grounded = False

        if (
            item.is_alive
            and item.ridden_by is None
            and item.grounded
            and (not item.is_monster or item.activated)
        ):
            item.alive_timer -= dt
            if item.alive_timer <= 0.0:
                item.facing = -item.facing
                item.flip_x = item.facing != item.sprite_facing
                jump_vy = (
                    config.MONSTER_JUMP_VY
                    if item.is_monster
                    else config.ALIVE_BOUNCE_VY
                )
                item.vy = -jump_vy
                item.grounded = False
                if item.is_monster:
                    item.alive_timer = random.uniform(
                        config.MONSTER_JUMP_MIN_INTERVAL,
                        config.MONSTER_JUMP_MAX_INTERVAL,
                    )
                else:
                    item.alive_timer = random.uniform(
                        config.ALIVE_BOUNCE_MIN_INTERVAL,
                        config.ALIVE_BOUNCE_MAX_INTERVAL,
                    )

        if item.is_monster and item.activated and item.grounded and not item.thrown_armed:
            item.vx = item.facing * config.MONSTER_MOVE_SPEED
            item.flip_x = item.facing != item.sprite_facing
        elif item.grounded and item.ridden_by is None:
            item.vx = approach(item.vx, 0.0, config.ITEM_GROUND_FRICTION * dt)

        h_hit = False
        v_hit = False
        v_solid_hit = False
        dx = item.vx * dt
        if dx != 0.0:
            monster_can_roam = (
                item.is_monster and item.activated and not item.thrown_armed
            )
            item_allow_exit = item.ridden_by is not None or monster_can_roam
            item_allow_left_exit = (not block_left_exit) and item_allow_exit
            item.x, h_hit = _resolve_item_horiz(
                item.x,
                item.y,
                w,
                h,
                dx,
                solid_rects,
                wrap_x,
                allow_exit=item_allow_exit,
                allow_left_exit=item_allow_left_exit,
            )
            if h_hit:
                if item.ridden_by is not None:
                    item.vx = 0.0
                elif item.is_monster and not item.thrown_armed:
                    item.facing = -item.facing
                    item.flip_x = item.facing != item.sprite_facing
                    item.vx = item.facing * config.MONSTER_MOVE_SPEED
                else:
                    item.vx = -item.vx * config.ITEM_BOUNCE_X
                    if abs(item.vx) < 2.0:
                        item.vx = 0.0
            if wrap_x:
                item.x %= config.WIDTH

        if not item.grounded:
            item.vy = min(
                item.vy + config.GRAVITY * dt, config.MAX_FALL_SPEED
            )
            dy = item.vy * dt
            item.y, v_hit, v_solid_hit = _resolve_item_vert(
                item.x, item.y, w, h, dy, solid_rects, wrap_x
            )
            if v_hit:
                if dy >= 0.0:
                    if item.ridden_by is not None:
                        item.vy = 0.0
                        item.grounded = True
                    else:
                        rebound = item.vy * config.ITEM_BOUNCE_Y
                        if item.vy > 0.0 and rebound >= config.ITEM_BOUNCE_MIN_VY:
                            item.vy = -rebound
                            item.vx *= config.ITEM_BOUNCE_VX_DAMP
                            item.grounded = False
                        else:
                            item.vy = 0.0
                            item.grounded = True
                else:
                    item.vy = 0.0

        if item.is_monster and item.thrown_armed and (h_hit or v_solid_hit):
            item.thrown_armed = False
            item.health -= 1
            item.flash_left = config.SWITCH_FLASH_DURATION
            if item.health <= 0:
                item.dying = True
                item.vx = 0.0
                item.vy = -config.MONSTER_DEATH_FLOAT_SPEED
                item.grounded = False
                item.death_flash_timer = config.MONSTER_DEATH_FLASH_INTERVAL
                item.death_flash_on = True
