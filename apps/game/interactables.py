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
        self.activated_monster_ids = set()
        self.static_solid_rects = level.static_solid_rects
        self.active_solid_rects = level.solid_rects

def _rebuild_active_solid_rects(state):
    rects = list(state.static_solid_rects)
    for door in state.doors:
        if not door.open:
            rects.extend(door.solid_rects)
    state.active_solid_rects = tuple(rects)


def park_level_toggles(level_name, interactables, parked_toggles):
    """Save active toggle switch IDs for a level without retaining display/placement refs."""
    if interactables is None:
        return
    active_ids = {
        sw.id
        for sw in interactables.switches
        if sw.mode == "toggle" and sw.id and sw.active
    }
    if active_ids:
        parked_toggles[level_name] = active_ids
    else:
        parked_toggles.pop(level_name, None)


def apply_parked_toggles(level_name, interactables, parked_toggles):
    """Restore saved toggle switch states and open linked doors on entering a level."""
    active_ids = parked_toggles.get(level_name)
    if not active_ids:
        return False
    for sw in interactables.switches:
        if sw.mode == "toggle" and sw.id in active_ids:
            sw.active = True
    doors_changed = False
    for door in interactables.doors:
        sw = interactables.switches_by_id.get(door.switch_id) if door.switch_id else None
        if sw is not None and sw.mode == "toggle" and sw.active and not door.open:
            door.open = True
            doors_changed = True
    if doors_changed:
        _rebuild_active_solid_rects(interactables)
    return doors_changed


def rect_overlaps_rects(ax, ay, aw, ah, rects, wrap_x=True):
    if not rects:
        return False
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    for rx, ry, rw, rh in rects:
        for off in offsets:
            if rects_overlap(ax, ay, aw, ah, rx + off, ry, rw, rh):
                return True
    return False


def rect_touches_rects(ax, ay, aw, ah, rects, wrap_x=True):
    if not rects:
        return False
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    for rx, ry, rw, rh in rects:
        y_overlap = ay < ry + rh - eps and ay + ah > ry + eps
        y_touch = abs((ay + ah) - ry) <= eps or abs((ry + rh) - ay) <= eps
        for off in offsets:
            bx = rx + off
            x_overlap = ax < bx + rw - eps and ax + aw > bx + eps
            x_touch = abs((ax + aw) - bx) <= eps or abs((bx + rw) - ax) <= eps
            if (x_overlap and (y_overlap or y_touch)) or (y_overlap and x_touch):
                return True
    return False


def player_overlaps_rects(player, rects, wrap_x=True):
    size = config.CUBE_SIZE
    return rect_overlaps_rects(player.x, player.y, size, size, rects, wrap_x=wrap_x)


def player_touches_rects(player, rects, wrap_x=True):
    size = config.CUBE_SIZE
    return rect_touches_rects(player.x, player.y, size, size, rects, wrap_x=wrap_x)


def update_interactables(state, players, dt, wrap_x=True, items=()):
    p0, p1 = players[0], players[1]
    for sw in state.switches:
        prev_active = sw.active
        check = player_touches_rects if sw.solid else player_overlaps_rects
        touching = check(p0, sw.rects, wrap_x=wrap_x) or check(
            p1, sw.rects, wrap_x=wrap_x
        )
        if not touching and items:
            r_check = rect_touches_rects if sw.solid else rect_overlaps_rects
            for item in items:
                if item.dead:
                    continue
                if r_check(
                    item.x, item.y, item.width, item.height, sw.rects, wrap_x=wrap_x
                ):
                    touching = True
                    break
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

    for item in items:
        if item.is_monster and item.id and (item.dying or item.dead):
            state.activated_monster_ids.add(item.id)

    doors_changed = False
    for door in state.doors:
        sw = state.switches_by_id.get(door.switch_id) if door.switch_id else None
        want_open = (bool(sw.active) if sw is not None else False) or (
            door.switch_id in state.activated_monster_ids
        )
        if want_open:
            new_open = True
        elif door.open and door.solid_rects:
            if player_overlaps_rects(
                p0, door.solid_rects, wrap_x=wrap_x
            ) or player_overlaps_rects(p1, door.solid_rects, wrap_x=wrap_x):
                new_open = True
            else:
                new_open = any(
                    not item.dead
                    and item.carried_by is None
                    and rect_overlaps_rects(
                        item.x,
                        item.y,
                        item.width,
                        item.height,
                        door.solid_rects,
                        wrap_x=wrap_x,
                    )
                    for item in items
                )
        else:
            new_open = False

        if new_open != door.open:
            door.open = new_open
            doors_changed = True

    if doors_changed:
        _rebuild_active_solid_rects(state)

    return doors_changed
