from . import config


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
            return player
    return None
