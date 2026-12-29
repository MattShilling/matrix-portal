from bluepad32.gamepad import DPAD_LEFT, DPAD_RIGHT

from . import config


def read_player_input(gp):
    move_x = 0
    dpad = gp.dpad
    if dpad & DPAD_LEFT:
        move_x = -1
    elif dpad & DPAD_RIGHT:
        move_x = 1

    if move_x == 0:
        axis_x = gp.axis_x
        if axis_x < -config.STICK_DEADZONE:
            move_x = -1
        elif axis_x > config.STICK_DEADZONE:
            move_x = 1

    jump_held = bool(gp.button_a)
    b_held = bool(gp.button_b)
    x_held = bool(gp.button_x)
    y_held = bool(gp.button_y)
    return move_x, jump_held, b_held, x_held, y_held
