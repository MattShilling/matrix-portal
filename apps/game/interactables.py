"""Pure-Python runtime state and update loop for switches and doors."""

from . import config
from .physics import _NO_WRAP_OFFSETS, _WRAP_OFFSETS, rects_overlap


class SwitchState:
    def __init__(self, placement):
        self.placement = placement
        self.id = placement.id
        self.mode = placement.mode
        self.duration = float(placement.timer) if placement.timer is not None else 0.0
        self.solid = placement.layer == "foreground"
        self.rects = placement.hit_rects
        self.active = False
        self.time_left = 0.0
        self.was_touching = False
        self.flash_left = 0.0
        self.tile_grid = None
        self.normal_palette = None
        self.flash_palette = None
        self.flashing = False


class DoorState:
    def __init__(self, placement):
        self.placement = placement
        self.switch_id = placement.switch_id
        self.solid_rects = placement.solid_rects
        self.open = False
        self.tile_grid = None


class InteractableState:
    def __init__(self, level):
        self.switches = [SwitchState(p) for p in level.switches]
        self.switches_by_id = {sw.id: sw for sw in self.switches}
        self.doors = [DoorState(p) for p in level.doors]
        self.static_solid_rects = level.static_solid_rects
        self.active_solid_rects = level.solid_rects


def player_overlaps_rects(player, rects, wrap_x=True):
    if not rects:
        return False
    size = config.CUBE_SIZE
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    px = player.x
    py = player.y
    for rx, ry, rw, rh in rects:
        for off in offsets:
            if rects_overlap(px, py, size, size, rx + off, ry, rw, rh):
                return True
    return False


def player_touches_rects(player, rects, wrap_x=True):
    if not rects:
        return False
    size = config.CUBE_SIZE
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    px = player.x
    py = player.y
    for rx, ry, rw, rh in rects:
        y_overlap = py < ry + rh - eps and py + size > ry + eps
        y_touch = abs((py + size) - ry) <= eps or abs((ry + rh) - py) <= eps
        for off in offsets:
            bx = rx + off
            x_overlap = px < bx + rw - eps and px + size > bx + eps
            x_touch = abs((px + size) - bx) <= eps or abs((bx + rw) - px) <= eps
            if (x_overlap and (y_overlap or y_touch)) or (y_overlap and x_touch):
                return True
    return False


def update_interactables(state, players, dt, wrap_x=True):
    p0, p1 = players[0], players[1]
    for sw in state.switches:
        prev_active = sw.active
        check = player_touches_rects if sw.solid else player_overlaps_rects
        touching = check(p0, sw.rects, wrap_x=wrap_x) or check(
            p1, sw.rects, wrap_x=wrap_x
        )
        entered = touching and not sw.was_touching
        sw.was_touching = touching

        if sw.mode == "toggle":
            if entered:
                sw.active = not sw.active
        else:
            if touching:
                sw.active = True
                sw.time_left = sw.duration
            elif sw.active:
                sw.time_left -= dt
                if sw.time_left <= 0.0:
                    sw.time_left = 0.0
                    sw.active = False

        if sw.active != prev_active:
            sw.flash_left = config.SWITCH_FLASH_DURATION
        elif sw.flash_left > 0.0:
            sw.flash_left = max(0.0, sw.flash_left - dt)

    doors_changed = False
    for door in state.doors:
        sw = state.switches_by_id.get(door.switch_id) if door.switch_id else None
        want_open = bool(sw.active) if sw is not None else False
        if want_open:
            new_open = True
        elif door.open and door.solid_rects:
            if player_overlaps_rects(
                p0, door.solid_rects, wrap_x=wrap_x
            ) or player_overlaps_rects(p1, door.solid_rects, wrap_x=wrap_x):
                new_open = True
            else:
                new_open = False
        else:
            new_open = False

        if new_open != door.open:
            door.open = new_open
            doors_changed = True

    if doors_changed:
        rects = list(state.static_solid_rects)
        for door in state.doors:
            if not door.open:
                rects.extend(door.solid_rects)
        state.active_solid_rects = tuple(rects)

    return doors_changed
