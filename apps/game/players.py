from . import config
from .physics import (
    compute_throw_velocity,
    has_solid_overlap,
    is_grounded_at,
    rects_overlap,
    resolve_entry_x,
    resolve_facing_dir,
    resolve_safe_y,
)


class Player:
    def __init__(self, name, start_x, start_y, dot_color):
        self.name = name
        self.dot_color = dot_color
        self.gamepad = None
        self.sprite = None
        self.wrap_sprite = None
        self.palette = None
        self.dot_visible = True
        self.x = float(start_x)
        self.y = float(start_y)
        self.vx = 0.0
        self.vy = 0.0
        self.grounded = True
        self.jumps_left = config.MAX_JUMPS
        self.prev_jump_held = False
        self.prev_b_held = False
        self.prev_x_held = False
        self.prev_y_held = False
        self.is_item = False
        self.facing = 1
        self.carrying = None
        self.carried_by = None
        self.riding = None


def create_players(spawn_points, configs=None):
    cfgs = configs or config.PLAYER_CONFIGS
    return [
        Player(name, sx, sy, dot_color)
        for (name, dot_color), (sx, sy) in zip(cfgs, spawn_points)
    ]


def assign_slot(players, gp):
    for player in players:
        if player.gamepad is gp:
            return None
    for player in players:
        if player.gamepad is None:
            player.gamepad = gp
            return player
    return None


def release_slot(players, gp):
    for player in players:
        if player.gamepad is gp:
            player.gamepad = None
            player.prev_jump_held = False
            player.prev_b_held = False
            player.prev_x_held = False
            player.prev_y_held = False
            return player
    return None


def attach_carry(carrier, carried, solid_rects=(), wrap_x=True):
    if (
        carrier.carrying is not None
        or carrier.carried_by is not None
        or carried.carrying is not None
        or carried.carried_by is not None
    ):
        return False
    top_y = carrier.y - config.CUBE_SIZE
    if top_y < float(config.MIN_Y) or has_solid_overlap(
        carrier.x, top_y, solid_rects, wrap_x=wrap_x
    ):
        return False
    carried.x = carrier.x
    carried.y = top_y
    carried.vx = carrier.vx
    carried.vy = carrier.vy
    carried.grounded = False
    carrier.carrying = carried
    carried.carried_by = carrier
    return True


def detach_carry(carrier, carried, solid_rects=(), wrap_x=True, prefer_dir=0):
    first_dir = resolve_facing_dir(prefer_dir, carrier.facing)

    carrier.carrying = None
    carried.carried_by = None

    size = config.CUBE_SIZE
    max_x = float(config.WIDTH - size)
    for side in (first_dir, -first_dir):
        cand_x = carrier.x + side * size
        if wrap_x:
            cand_x %= config.WIDTH
        elif cand_x < 0.0 or cand_x > max_x:
            continue
        if not has_solid_overlap(cand_x, carrier.y, solid_rects, wrap_x=wrap_x):
            carried.x = cand_x
            carried.y = carrier.y
            carried.vx = 0.0
            carried.vy = 0.0
            carried.grounded = is_grounded_at(
                carried.x,
                carried.y,
                solid_rects,
                other_x=carrier.x,
                other_y=carrier.y,
                wrap_x=wrap_x,
            )
            if carried.grounded:
                carried.jumps_left = config.MAX_JUMPS
            return True

    carried.grounded = is_grounded_at(
        carried.x,
        carried.y,
        solid_rects,
        other_x=carrier.x,
        other_y=carrier.y,
        wrap_x=wrap_x,
    )
    return False


def throw_player(carrier, carried, dir_x=0):
    carrier.carrying = None
    carried.carried_by = None
    carried.x = carrier.x
    carried.y = max(float(config.MIN_Y), carrier.y - config.CUBE_SIZE)
    carried.vx, carried.vy = compute_throw_velocity(carrier, dir_x)
    carried.grounded = False


def place_players_on_transition(initiator, other, direction, solid_rects=()):
    size = config.CUBE_SIZE
    eps = config.EPS
    raw_entry_x = 0.0 if direction > 0 else float(config.WIDTH - size)
    entry_x = resolve_entry_x(raw_entry_x, initiator.y, direction, solid_rects)
    init_y = resolve_safe_y(entry_x, initiator.y, solid_rects)

    if init_y < float(config.MIN_Y + size):
        shifted_y = float(config.MIN_Y + size)
        blocked = False
        for rx, ry, rw, rh in solid_rects:
            if rects_overlap(entry_x, shifted_y, size, size, rx, ry, rw, rh, eps):
                blocked = True
                break
        if not blocked:
            init_y = shifted_y
            other_x = entry_x
            other_y = float(config.MIN_Y)
        else:
            other_x = entry_x + (size if direction > 0 else -size)
            other_y = resolve_safe_y(other_x, init_y, solid_rects)
    else:
        other_x = entry_x
        other_y = resolve_safe_y(other_x, init_y - size, solid_rects)

    initiator.x = entry_x
    initiator.y = init_y
    initiator.vy = 0.0
    initiator.grounded = is_grounded_at(
        initiator.x, initiator.y, solid_rects, wrap_x=False
    )
    if initiator.grounded:
        initiator.jumps_left = config.MAX_JUMPS

    if other_x != entry_x or other_y != init_y - size:
        if initiator.carrying is other:
            initiator.carrying = None
            other.carried_by = None
        if other.carrying is initiator:
            other.carrying = None
            initiator.carried_by = None
        other.vx = 0.0
    else:
        other.vx = initiator.vx if other.carried_by is initiator else 0.0

    other.x = other_x
    other.y = other_y
    other.vy = 0.0
    if other.carried_by is initiator:
        other.grounded = False
    else:
        other.grounded = is_grounded_at(
            other.x,
            other.y,
            solid_rects,
            other_x=initiator.x,
            other_y=initiator.y,
            wrap_x=False,
        )
    other.jumps_left = config.MAX_JUMPS
