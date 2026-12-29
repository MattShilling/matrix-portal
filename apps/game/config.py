WIDTH = 64
HEIGHT = 32
BORDER_COLOR = 0xFF00FF
CUBE_COLOR = 0xFFFFFF
BLUE_DOT_COLOR = 0x0000FF
PINK_DOT_COLOR = 0xFF55AA
CUBE_SIZE = 3

# 1px magenta border occupies x=0, x=63, y=0, y=31.
MIN_X = 1
MAX_X = WIDTH - 1 - CUBE_SIZE  # 60
MIN_Y = 1
MAX_Y = HEIGHT - 1 - CUBE_SIZE  # 28
START_Y = MAX_Y  # 28 (resting on bottom border)
P1_START_X = 19
P2_START_X = 42

# Input & loop timing
STICK_DEADZONE = 180
FRAME_INTERVAL = 0.02
MAX_DT = 0.05  # Bounds max step < CUBE_SIZE (3px) to prevent tunneling
DISCONNECT_BLINK_INTERVAL = 0.35

# Physics (pixels/sec and pixels/sec^2)
GRAVITY = 95.0
MAX_FALL_SPEED = 55.0   # 55.0 * 0.05 = 2.75 px < CUBE_SIZE
JUMP_SPEED = 42.0       # Single jump ~9.3px, double jump ~18.6px; 42.0 * 0.05 = 2.1 px < CUBE_SIZE
MAX_JUMPS = 2
MAX_RUN_SPEED = 30.0    # 30.0 * 0.05 = 1.5 px < CUBE_SIZE
GROUND_ACCEL = 110.0
GROUND_FRICTION = 95.0
AIR_ACCEL = 45.0
AIR_DRAG = 0.0          # Preserve launch velocity when coasting mid-air

# Float tolerance for touching-face AABB checks (important for CircuitPython float precision)
EPS = 1e-4

PLAYER_CONFIGS = (
    ("P1 (Blue)", P1_START_X, START_Y, BLUE_DOT_COLOR),
    ("P2 (Pink)", P2_START_X, START_Y, PINK_DOT_COLOR),
)
