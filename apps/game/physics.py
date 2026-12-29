from . import config


def clamp(value, low, high):
    return max(low, min(high, value))


def approach(value, target, max_delta):
    if value < target:
        return min(value + max_delta, target)
    if value > target:
        return max(value - max_delta, target)
    return target


def squares_overlap(ax, ay, bx, by, size=config.CUBE_SIZE, eps=config.EPS):
    return (
        ax < bx + size - eps
        and ax + size > bx + eps
        and ay < by + size - eps
        and ay + size > by + eps
    )


def apply_horizontal_velocity(vx, move_x, grounded, dt):
    if grounded:
        if move_x != 0:
            return approach(vx, move_x * config.MAX_RUN_SPEED, config.GROUND_ACCEL * dt)
        return approach(vx, 0.0, config.GROUND_FRICTION * dt)
    if move_x != 0:
        return approach(vx, move_x * config.MAX_RUN_SPEED, config.AIR_ACCEL * dt)
    return approach(vx, 0.0, config.AIR_DRAG * dt)


def apply_horizontal_step(x, vx, y, other_x, other_y, dt):
    dx = vx * dt
    if dx == 0.0:
        return x, vx
    cand_x = x + dx
    if cand_x <= config.MIN_X:
        return float(config.MIN_X), 0.0
    if cand_x >= config.MAX_X:
        return float(config.MAX_X), 0.0
    if squares_overlap(cand_x, y, other_x, other_y):
        if dx > 0.0 and x + config.CUBE_SIZE <= other_x + config.EPS:
            return other_x - config.CUBE_SIZE, 0.0
        if dx < 0.0 and x >= other_x + config.CUBE_SIZE - config.EPS:
            return other_x + config.CUBE_SIZE, 0.0
        return x, 0.0
    return cand_x, vx


def apply_vertical_step(y, vy, x, other_x, other_y, dt):
    dy = vy * dt
    cand_y = y + dy
    if dy >= 0.0:
        if cand_y >= config.MAX_Y:
            return float(config.MAX_Y), 0.0, True
        if (
            squares_overlap(x, cand_y, other_x, other_y)
            and y + config.CUBE_SIZE <= other_y + config.EPS
        ):
            return other_y - config.CUBE_SIZE, 0.0, True
        return cand_y, vy, False
    if cand_y <= config.MIN_Y:
        return float(config.MIN_Y), 0.0, False
    if (
        squares_overlap(x, cand_y, other_x, other_y)
        and y >= other_y + config.CUBE_SIZE - config.EPS
    ):
        return other_y + config.CUBE_SIZE, 0.0, False
    return cand_y, vy, False


def step_player(player, other, move_x, jump_held, dt):
    jump_pressed = jump_held and not player.prev_jump_held
    player.prev_jump_held = jump_held
    if jump_pressed and player.jumps_left > 0:
        player.vy = -config.JUMP_SPEED
        player.jumps_left -= 1
        player.grounded = False

    player.vx = apply_horizontal_velocity(player.vx, move_x, player.grounded, dt)
    player.x, player.vx = apply_horizontal_step(
        player.x, player.vx, player.y, other.x, other.y, dt
    )

    player.vy = min(player.vy + config.GRAVITY * dt, config.MAX_FALL_SPEED)
    player.y, player.vy, player.grounded = apply_vertical_step(
        player.y, player.vy, player.x, other.x, other.y, dt
    )
    if player.grounded:
        player.jumps_left = config.MAX_JUMPS
