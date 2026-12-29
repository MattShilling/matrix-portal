from . import config

_WRAP_OFFSETS = (0.0, -float(config.WIDTH), float(config.WIDTH))


def clamp(value, low, high):
    return max(low, min(high, value))


def approach(value, target, max_delta):
    if value < target:
        return min(value + max_delta, target)
    if value > target:
        return max(value - max_delta, target)
    return target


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


def _resolve_horiz_blocker(x, y, dx, size, eps, bx, by, bw, bh, best_x, blocked):
    for off in _WRAP_OFFSETS:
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


def apply_horizontal_step(x, vx, y, other_x, other_y, dt, solid_rects=()):
    dx = vx * dt
    if dx == 0.0:
        return x % config.WIDTH, vx
    size = config.CUBE_SIZE
    eps = config.EPS
    best_x = x + dx
    blocked = False
    best_x, blocked = _resolve_horiz_blocker(
        x, y, dx, size, eps, other_x, other_y, size, size, best_x, blocked
    )
    for rx, ry, rw, rh in solid_rects:
        best_x, blocked = _resolve_horiz_blocker(
            x, y, dx, size, eps, rx, ry, rw, rh, best_x, blocked
        )
    return best_x % config.WIDTH, (0.0 if blocked else vx)


def _resolve_vert_down(x, y, size, eps, bx, by, bw, bh, best_y, hit):
    for off in _WRAP_OFFSETS:
        if (
            rects_overlap(x, best_y, size, size, bx + off, by, bw, bh, eps)
            and y + size <= by + eps
        ):
            snap_y = by - size
            if snap_y <= best_y:
                best_y = snap_y
                hit = True
    return best_y, hit


def _resolve_vert_up(x, y, size, eps, bx, by, bw, bh, best_y, hit):
    for off in _WRAP_OFFSETS:
        if (
            rects_overlap(x, best_y, size, size, bx + off, by, bw, bh, eps)
            and y >= by + bh - eps
        ):
            snap_y = by + bh
            if snap_y > best_y:
                best_y = snap_y
                hit = True
    return best_y, hit


def apply_vertical_step(y, vy, x, other_x, other_y, dt, solid_rects=()):
    dy = vy * dt
    best_y = y + dy
    size = config.CUBE_SIZE
    eps = config.EPS
    hit = False
    if dy >= 0.0:
        best_y, hit = _resolve_vert_down(
            x, y, size, eps, other_x, other_y, size, size, best_y, hit
        )
        for rx, ry, rw, rh in solid_rects:
            best_y, hit = _resolve_vert_down(
                x, y, size, eps, rx, ry, rw, rh, best_y, hit
            )
        return (best_y, 0.0, True) if hit else (best_y, vy, False)

    if best_y <= config.MIN_Y:
        best_y = float(config.MIN_Y)
        hit = True
    best_y, hit = _resolve_vert_up(
        x, y, size, eps, other_x, other_y, size, size, best_y, hit
    )
    for rx, ry, rw, rh in solid_rects:
        best_y, hit = _resolve_vert_up(
            x, y, size, eps, rx, ry, rw, rh, best_y, hit
        )
    return (best_y, 0.0, False) if hit else (best_y, vy, False)


def step_player(player, other, move_x, jump_held, dt, solid_rects=()):
    jump_pressed = jump_held and not player.prev_jump_held
    player.prev_jump_held = jump_held
    if jump_pressed and player.jumps_left > 0:
        player.vy = -config.JUMP_SPEED
        player.jumps_left -= 1
        player.grounded = False

    player.vx = apply_horizontal_velocity(player.vx, move_x, player.grounded, dt)
    player.x, player.vx = apply_horizontal_step(
        player.x, player.vx, player.y, other.x, other.y, dt, solid_rects
    )

    player.vy = min(player.vy + config.GRAVITY * dt, config.MAX_FALL_SPEED)
    player.y, player.vy, player.grounded = apply_vertical_step(
        player.y, player.vy, player.x, other.x, other.y, dt, solid_rects
    )
    if player.grounded:
        player.jumps_left = config.MAX_JUMPS
