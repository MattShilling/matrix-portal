WIDTH = 64
HEIGHT = 32
BIT_DEPTH = 4
CUBE_COLOR = 0xFFFFFF
BLUE_DOT_COLOR = 0x0000FF
PINK_DOT_COLOR = 0xFF55AA
CUBE_SIZE = 3

# Arena bounds (horizontal wraps across x=0/x=63; solid floor lives in level foreground)
MIN_Y = 0
DEFAULT_LEVEL = "forest"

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
    ("P1 (Blue)", BLUE_DOT_COLOR),
    ("P2 (Pink)", PINK_DOT_COLOR),
)
