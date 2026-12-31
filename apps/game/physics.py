from . import config

_WRAP_OFFSETS = (0.0, -float(config.WIDTH), float(config.WIDTH))
_NO_WRAP_OFFSETS = (0.0,)


def clamp(value, low, high):
    return max(low, min(high, value))


def approach(value, target, max_delta):
    if value < target:
        return min(value + max_delta, target)
    if value > target:
        return max(value - max_delta, target)
    return target


def resolve_facing_dir(dir_x, facing):
    if dir_x > 0:
        return 1
    if dir_x < 0:
        return -1
    return 1 if facing >= 0 else -1


def compute_throw_velocity(carrier, dir_x=0):
    throw_dir = resolve_facing_dir(dir_x, carrier.facing)
    return (
        carrier.vx + throw_dir * config.THROW_BOOST_VX,
        carrier.vy - config.THROW_BOOST_VY,
    )


def rects_overlap(ax, ay, aw, ah, bx, by, bw, bh, eps=config.EPS):
    return (
        ax < bx + bw - eps
        and ax + aw > bx + eps
        and ay < by + bh - eps
        and ay + ah > by + eps
    )


def squares_overlap(ax, ay, bx, by, size=config.CUBE_SIZE, eps=config.EPS):
    return rects_overlap(ax, ay, size, size, bx, by, size, size, eps)


def apply_horizontal_velocity(vx, move_x, grounded, dt):
    if grounded:
        if move_x != 0:
            return approach(vx, move_x * config.MAX_RUN_SPEED, config.GROUND_ACCEL * dt)
        return approach(vx, 0.0, config.GROUND_FRICTION * dt)
    if move_x != 0:
        return approach(vx, move_x * config.MAX_RUN_SPEED, config.AIR_ACCEL * dt)
    return approach(vx, 0.0, config.AIR_DRAG * dt)


def _resolve_horiz_blocker(
    x, y, dx, size, eps, bx, by, bw, bh, best_x, blocked, offsets=_WRAP_OFFSETS
):
    for off in offsets:
        bx_s = bx + off
        if rects_overlap(best_x, y, size, size, bx_s, by, bw, bh, eps):
            if dx > 0.0 and x + size <= bx_s + eps:
                snap_x = bx_s - size
                if snap_x < best_x:
                    best_x = snap_x
                    blocked = True
            elif dx < 0.0 and x >= bx_s + bw - eps:
                snap_x = bx_s + bw
                if snap_x > best_x:
                    best_x = snap_x
                    blocked = True
    return best_x, blocked


def _resolve_horiz_box_dx(
    x, y, w, h, dx, eps, bx, by, bw, bh, best_dx, blocked, offsets=_WRAP_OFFSETS
):
    for off in offsets:
        bx_s = bx + off
        if rects_overlap(x + best_dx, y, w, h, bx_s, by, bw, bh, eps):
            if dx > 0.0 and x + w <= bx_s + eps:
                cand_dx = bx_s - (x + w)
                if cand_dx < best_dx:
                    best_dx = cand_dx
                    blocked = True
            elif dx < 0.0 and x >= bx_s + bw - eps:
                cand_dx = (bx_s + bw) - x
                if cand_dx > best_dx:
                    best_dx = cand_dx
                    blocked = True
    return best_dx, blocked


def apply_horizontal_step(
    x, vx, y, other_x, other_y, dt, solid_rects=(), wrap_x=True, extra_box=None
):
    dx = vx * dt
    if dx == 0.0:
        return (x % config.WIDTH if wrap_x else x), vx
    size = config.CUBE_SIZE
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    best_dx = dx
    blocked = False
    best_dx, blocked = _resolve_horiz_box_dx(
        x, y, size, size, dx, eps, other_x, other_y, size, size, best_dx, blocked, offsets
    )
    if extra_box is not None:
        ox, oy, ew, eh = extra_box
        ex = x + ox
        ey = y + oy
        for rx, ry, rw, rh in solid_rects:
            best_dx, blocked = _resolve_horiz_box_dx(
                x, y, size, size, dx, eps, rx, ry, rw, rh, best_dx, blocked, offsets
            )
            best_dx, blocked = _resolve_horiz_box_dx(
                ex, ey, ew, eh, dx, eps, rx, ry, rw, rh, best_dx, blocked, offsets
            )
    else:
        for rx, ry, rw, rh in solid_rects:
            best_dx, blocked = _resolve_horiz_box_dx(
                x, y, size, size, dx, eps, rx, ry, rw, rh, best_dx, blocked, offsets
            )
    best_x = x + best_dx
    out_x = best_x % config.WIDTH if wrap_x else best_x
    return out_x, (0.0 if blocked else vx)


def _resolve_vert_down(x, y, size, eps, bx, by, bw, bh, best_y, hit, offsets=_WRAP_OFFSETS):
    for off in offsets:
        if (
            rects_overlap(x, best_y, size, size, bx + off, by, bw, bh, eps)
            and y + size <= by + eps
        ):
            snap_y = by - size
            if snap_y <= best_y:
                best_y = snap_y
                hit = True
    return best_y, hit


def _resolve_vert_up(x, y, size, eps, bx, by, bw, bh, best_y, hit, offsets=_WRAP_OFFSETS):
    for off in offsets:
        if (
            rects_overlap(x, best_y, size, size, bx + off, by, bw, bh, eps)
            and y >= by + bh - eps
        ):
            snap_y = by + bh
            if snap_y > best_y:
                best_y = snap_y
                hit = True
    return best_y, hit


def _resolve_vert_box_down_dy(
    x, y, w, h, eps, bx, by, bw, bh, best_dy, hit, offsets=_WRAP_OFFSETS
):
    for off in offsets:
        if (
            rects_overlap(x, y + best_dy, w, h, bx + off, by, bw, bh, eps)
            and y + h <= by + eps
        ):
            cand_dy = by - (y + h)
            if cand_dy <= best_dy:
                best_dy = cand_dy
                hit = True
    return best_dy, hit


def _resolve_vert_box_up_dy(
    x, y, w, h, eps, bx, by, bw, bh, best_dy, hit, offsets=_WRAP_OFFSETS
):
    for off in offsets:
        if (
            rects_overlap(x, y + best_dy, w, h, bx + off, by, bw, bh, eps)
            and y >= by + bh - eps
        ):
            cand_dy = (by + bh) - y
            if cand_dy > best_dy:
                best_dy = cand_dy
                hit = True
    return best_dy, hit


def apply_vertical_step(
    y, vy, x, other_x, other_y, dt, solid_rects=(), wrap_x=True, extra_box=None
):
    dy = vy * dt
    best_dy = dy
    size = config.CUBE_SIZE
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    hit = False
    if dy >= 0.0:
        best_dy, hit = _resolve_vert_box_down_dy(
            x, y, size, size, eps, other_x, other_y, size, size, best_dy, hit, offsets
        )
        if extra_box is not None:
            ox, oy, ew, eh = extra_box
            ex = x + ox
            ey = y + oy
            for rx, ry, rw, rh in solid_rects:
                best_dy, hit = _resolve_vert_box_down_dy(
                    x, y, size, size, eps, rx, ry, rw, rh, best_dy, hit, offsets
                )
                best_dy, hit = _resolve_vert_box_down_dy(
                    ex, ey, ew, eh, eps, rx, ry, rw, rh, best_dy, hit, offsets
                )
        else:
            for rx, ry, rw, rh in solid_rects:
                best_dy, hit = _resolve_vert_box_down_dy(
                    x, y, size, size, eps, rx, ry, rw, rh, best_dy, hit, offsets
                )
        best_y = y + best_dy
        return (best_y, 0.0, True) if hit else (best_y, vy, False)

    top_y = min(y, y + extra_box[1]) if extra_box is not None else y
    if top_y + best_dy <= config.MIN_Y:
        best_dy = float(config.MIN_Y) - top_y
        hit = True
    best_dy, hit = _resolve_vert_box_up_dy(
        x, y, size, size, eps, other_x, other_y, size, size, best_dy, hit, offsets
    )
    if extra_box is not None:
        ox, oy, ew, eh = extra_box
        ex = x + ox
        ey = y + oy
        for rx, ry, rw, rh in solid_rects:
            best_dy, hit = _resolve_vert_box_up_dy(
                x, y, size, size, eps, rx, ry, rw, rh, best_dy, hit, offsets
            )
            best_dy, hit = _resolve_vert_box_up_dy(
                ex, ey, ew, eh, eps, rx, ry, rw, rh, best_dy, hit, offsets
            )
    else:
        for rx, ry, rw, rh in solid_rects:
            best_dy, hit = _resolve_vert_box_up_dy(
                x, y, size, size, eps, rx, ry, rw, rh, best_dy, hit, offsets
            )
    best_y = y + best_dy
    return (best_y, 0.0, False) if hit else (best_y, vy, False)


def resolve_safe_y(x, target_y, solid_rects=()):
    size = config.CUBE_SIZE
    eps = config.EPS
    y = clamp(float(target_y), float(config.MIN_Y), float(config.HEIGHT - size))
    for _ in range(config.HEIGHT):
        min_ry = None
        for rx, ry, rw, rh in solid_rects:
            if rects_overlap(x, y, size, size, rx, ry, rw, rh, eps):
                if min_ry is None or ry < min_ry:
                    min_ry = ry
        if min_ry is None:
            return y
        y = float(min_ry - size)
        if y < config.MIN_Y:
            return float(config.MIN_Y)
    return clamp(y, float(config.MIN_Y), float(config.HEIGHT - size))


def is_grounded_at(x, y, solid_rects=(), other_x=None, other_y=None, wrap_x=True):
    size = config.CUBE_SIZE
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    bottom = y + size
    if other_x is not None and other_y is not None:
        if abs(bottom - other_y) <= eps:
            for off in offsets:
                bx = other_x + off
                if x < bx + size - eps and x + size > bx + eps:
                    return True
    for rx, ry, rw, _rh in solid_rects:
        if abs(bottom - ry) <= eps:
            for off in offsets:
                bx = rx + off
                if x < bx + rw - eps and x + size > bx + eps:
                    return True
    return False


def has_solid_overlap(x, y, solid_rects, wrap_x=True):
    size = config.CUBE_SIZE
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    for rx, ry, rw, rh in solid_rects:
        for off in offsets:
            if rects_overlap(x, y, size, size, rx + off, ry, rw, rh, eps):
                return True
    return False


def is_standing_on_player(player, other, wrap_x=True):
    return is_grounded_at(
        player.x, player.y, (), other_x=other.x, other_y=other.y, wrap_x=wrap_x
    )


def are_players_touching(a, b, wrap_x=True):
    size = config.CUBE_SIZE
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS
    y_overlap = a.y < b.y + size - eps and a.y + size > b.y + eps
    y_touch = abs((a.y + size) - b.y) <= eps or abs((b.y + size) - a.y) <= eps
    for off in offsets:
        bx = b.x + off
        x_overlap = a.x < bx + size - eps and a.x + size > bx + eps
        x_touch = abs((a.x + size) - bx) <= eps or abs((bx + size) - a.x) <= eps
        if (x_overlap and (y_overlap or y_touch)) or (y_overlap and x_touch):
            return True
    return False


def _step_carry_pair(carrier, carried, move_x, jump_pressed, dt, solid_rects, wrap_x):
    size = config.CUBE_SIZE
    eps = config.EPS
    offsets = _WRAP_OFFSETS if wrap_x else _NO_WRAP_OFFSETS

    if jump_pressed and carrier.jumps_left > 0:
        carrier.vy = -config.JUMP_SPEED
        carrier.jumps_left -= 1
        carrier.grounded = False

    carrier.vx = apply_horizontal_velocity(carrier.vx, move_x, carrier.grounded, dt)
    dx = carrier.vx * dt
    if dx != 0.0:
        best_x = carrier.x + dx
        blocked = False
        for rx, ry, rw, rh in solid_rects:
            best_x, blocked = _resolve_horiz_blocker(
                carrier.x, carrier.y, dx, size, eps, rx, ry, rw, rh, best_x, blocked, offsets
            )
            best_x, blocked = _resolve_horiz_blocker(
                carrier.x,
                carrier.y - size,
                dx,
                size,
                eps,
                rx,
                ry,
                rw,
                rh,
                best_x,
                blocked,
                offsets,
            )
        carrier.x = best_x % config.WIDTH if wrap_x else best_x
        if blocked:
            carrier.vx = 0.0
    elif wrap_x:
        carrier.x %= config.WIDTH

    carried.x = carrier.x
    carried.vx = carrier.vx

    if not wrap_x:
        if carrier.x >= float(config.WIDTH):
            return 1
        if carrier.x + size <= 0.0:
            return -1

    carrier.vy = min(carrier.vy + config.GRAVITY * dt, config.MAX_FALL_SPEED)
    dy = carrier.vy * dt
    hit = False
    if dy >= 0.0:
        best_y = carrier.y + dy
        for rx, ry, rw, rh in solid_rects:
            best_y, hit = _resolve_vert_down(
                carrier.x, carrier.y, size, eps, rx, ry, rw, rh, best_y, hit, offsets
            )
        carrier.y = best_y
        if hit:
            carrier.vy = 0.0
            carrier.grounded = True
            carrier.jumps_left = config.MAX_JUMPS
        else:
            carrier.grounded = False
    else:
        carried_top = carrier.y - size
        best_y = carried_top + dy
        if best_y <= config.MIN_Y:
            best_y = float(config.MIN_Y)
            hit = True
        for rx, ry, rw, rh in solid_rects:
            best_y, hit = _resolve_vert_up(
                carrier.x, carried_top, size, eps, rx, ry, rw, rh, best_y, hit, offsets
            )
        carrier.y = best_y + size
        if hit:
            carrier.vy = 0.0
        carrier.grounded = False

    carried.x = carrier.x
    carried.y = carrier.y - size
    carried.vx = carrier.vx
    carried.vy = carrier.vy
    carried.grounded = False
    return 0


def step_players(players, inputs, dt, solid_rects=(), wrap_x=True):
    p0, p1 = players[0], players[1]
    jump_pressed = [False, False]
    for i in (0, 1):
        jump_held = inputs[i][1]
        jump_pressed[i] = jump_held and not players[i].prev_jump_held
        players[i].prev_jump_held = jump_held

    if p0.carrying is not None and not getattr(p0.carrying, "is_item", False):
        transition = _step_carry_pair(
            p0, p0.carrying, inputs[0][0], jump_pressed[0], dt, solid_rects, wrap_x
        )
        return (transition, p0) if transition != 0 else (0, None)
    if p1.carrying is not None and not getattr(p1.carrying, "is_item", False):
        transition = _step_carry_pair(
            p1, p1.carrying, inputs[1][0], jump_pressed[1], dt, solid_rects, wrap_x
        )
        return (transition, p1) if transition != 0 else (0, None)

    on_other = (
        is_standing_on_player(p0, p1, wrap_x=wrap_x),
        is_standing_on_player(p1, p0, wrap_x=wrap_x),
    )

    for i in (0, 1):
        player = players[i]
        other = players[1 - i]
        if jump_pressed[i] and player.riding is not None:
            mount = player.riding
            if mount.grounded:
                mount.vy = -config.JUMP_SPEED
                mount.grounded = False
        elif jump_pressed[i] and not on_other[i] and player.jumps_left > 0:
            player.vy = -config.JUMP_SPEED
            player.jumps_left -= 1
            player.grounded = False
            if on_other[1 - i]:
                other.vy = -config.JUMP_SPEED
                other.grounded = False

    size = config.CUBE_SIZE
    for i in (0, 1):
        player = players[i]
        if player.riding is not None:
            mount = player.riding
            move_x = inputs[i][0]
            mount.vx = apply_horizontal_velocity(mount.vx, move_x, mount.grounded, dt)
            if move_x > 0:
                mount.facing = 1
                mount.flip_x = mount.facing != mount.sprite_facing
            elif move_x < 0:
                mount.facing = -1
                mount.flip_x = mount.facing != mount.sprite_facing
            continue
        other = players[1 - i]
        move_x = inputs[i][0]
        carried = player.carrying
        extra_box = (
            ((size - carried.width) * 0.5, -carried.height, carried.width, carried.height)
            if carried is not None and getattr(carried, "is_item", False)
            else None
        )
        player.vx = apply_horizontal_velocity(player.vx, move_x, player.grounded, dt)
        player.x, player.vx = apply_horizontal_step(
            player.x,
            player.vx,
            player.y,
            other.x,
            other.y,
            dt,
            solid_rects,
            wrap_x=wrap_x,
            extra_box=extra_box,
        )
        if not wrap_x:
            if player.x >= float(config.WIDTH):
                return 1, player
            if player.x + size <= 0.0:
                return -1, player

    if p0.riding is None:
        p0.vy = min(p0.vy + config.GRAVITY * dt, config.MAX_FALL_SPEED)
    if p1.riding is None:
        p1.vy = min(p1.vy + config.GRAVITY * dt, config.MAX_FALL_SPEED)

    if on_other[1]:
        order = (1, 0) if p0.vy < 0.0 else (0, 1)
    elif on_other[0]:
        order = (0, 1) if p1.vy < 0.0 else (1, 0)
    else:
        order = (0, 1)

    for i in order:
        player = players[i]
        if player.riding is not None:
            continue
        other = players[1 - i]
        carried = player.carrying
        extra_box = (
            ((size - carried.width) * 0.5, -carried.height, carried.width, carried.height)
            if carried is not None and getattr(carried, "is_item", False)
            else None
        )
        player.y, player.vy, player.grounded = apply_vertical_step(
            player.y,
            player.vy,
            player.x,
            other.x,
            other.y,
            dt,
            solid_rects,
            wrap_x=wrap_x,
            extra_box=extra_box,
        )

    for i in (0, 1):
        player = players[i]
        if player.riding is not None:
            continue
        other = players[1 - i]
        if player.grounded and not is_standing_on_player(player, other, wrap_x=wrap_x):
            player.jumps_left = config.MAX_JUMPS

    return 0, None
