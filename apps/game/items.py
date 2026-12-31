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
        self.carried_by = None
        self.is_item = True
        self.is_alive = placement.role == "alive"
        self.flip_x = False
        self.alive_timer = (
            random.uniform(
                config.ALIVE_BOUNCE_MIN_INTERVAL,
                config.ALIVE_BOUNCE_MAX_INTERVAL,
            )
            if self.is_alive
            else 0.0
        )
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
        if item.carried_by is not None:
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


def park_level_items(level_name, items, parked_items):
    """Detach display/placement refs on leaving a level; return carried items."""
    carried = []
    staying = []
    for item in items:
        item.tile_grid = None
        item.wrap_sprite = None
        item.placement = None
        if item.carried_by is not None:
            carried.append(item)
        else:
            staying.append(item)
    parked_items[level_name] = staying
    return carried


def acquire_level_items(level, spawned_levels, parked_items, carried_items=()):
    """Spawn a level's items at most once; otherwise restore parked items."""
    if level.name in spawned_levels:
        level_items = parked_items.pop(level.name, [])
    else:
        level_items = create_items(level)
        spawned_levels.add(level.name)
    if carried_items:
        level_items = level_items + list(carried_items)
    return level_items


def _resolve_item_horiz(x, y, w, h, dx, solid_rects, wrap_x):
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
        if not wrap_x:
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
        if not wrap_x and best_x < 0.0:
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
        return best_y, hit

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
            if not hit or bb > best_y:
                best_y = bb
                hit = True
    return best_y, hit


def update_items(items, dt, solid_rects=(), wrap_x=True):
    for item in items:
        if item.carried_by is not None:
            continue
        w = item.width
        h = item.height

        if item.grounded and not is_rect_grounded_at(
            item.x, item.y, w, h, solid_rects, wrap_x=wrap_x
        ):
            item.grounded = False

        if item.is_alive and item.grounded:
            item.alive_timer -= dt
            if item.alive_timer <= 0.0:
                item.flip_x = not item.flip_x
                item.vy = -config.ALIVE_BOUNCE_VY
                item.grounded = False
                item.alive_timer = random.uniform(
                    config.ALIVE_BOUNCE_MIN_INTERVAL,
                    config.ALIVE_BOUNCE_MAX_INTERVAL,
                )

        if item.grounded:
            item.vx = approach(item.vx, 0.0, config.ITEM_GROUND_FRICTION * dt)
        dx = item.vx * dt
        if dx != 0.0:
            item.x, h_hit = _resolve_item_horiz(
                item.x, item.y, w, h, dx, solid_rects, wrap_x
            )
            if h_hit:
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
            item.y, v_hit = _resolve_item_vert(
                item.x, item.y, w, h, dy, solid_rects, wrap_x
            )
            if v_hit:
                if dy >= 0.0:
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
