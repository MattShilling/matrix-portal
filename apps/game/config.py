WIDTH = 64
HEIGHT = 32
BIT_DEPTH = 4
CUBE_COLOR = 0xFFFFFF
BLUE_DOT_COLOR = 0x0000FF
PINK_DOT_COLOR = 0xFF55AA
CUBE_SIZE = 3

# Arena bounds (solid floor lives in level foreground; horizontal wraps only for single-level games)
MIN_Y = 0
DEFAULT_GAME = "default"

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

# Heart FX (3x3 pink heart spawned on kiss action)
HEART_COLOR = PINK_DOT_COLOR
HEART_WIDTH = 3
HEART_HEIGHT = 3
HEART_RISE_SPEED = 14.0  # px/s
MAX_HEARTS = 4

# Interactive objects
SWITCH_FLASH_COLOR = 0xFFFFFF
SWITCH_FLASH_DURATION = 0.16  # seconds

# Carriable items (throw arc + gentle bounce + ground friction)
THROW_BOOST_VX = 22.0             # px/s horizontal boost added to carrier vx
THROW_BOOST_VY = 22.0             # px/s upward boost added to carrier vy
ITEM_BOUNCE_Y = 0.42              # vertical restitution on floor bounce
ITEM_BOUNCE_X = 0.45              # horizontal restitution on wall/edge bounce
ITEM_BOUNCE_MIN_VY = 10.0         # below this rebound speed, stop bouncing and ground
ITEM_BOUNCE_VX_DAMP = 0.72        # horizontal damping on each floor bounce
ITEM_GROUND_FRICTION = 70.0       # px/s^2 slide friction while grounded

# Alive objects (carriable items that flip_x and do a small hop at random intervals)
ALIVE_BOUNCE_MIN_INTERVAL = 1.2   # seconds
ALIVE_BOUNCE_MAX_INTERVAL = 3.5   # seconds
ALIVE_BOUNCE_VY = 20.0            # px/s upward hop (~2.1 px height)

# Monster objects (alive items that walk around, take throw damage, and open doors on death)
MONSTER_DEFAULT_HEALTH = 3
MONSTER_MOVE_SPEED = 22.0         # px/s horizontal patrol speed (22.0 * 0.05 = 1.1 px < CUBE_SIZE)
MONSTER_JUMP_VY = 52.0            # px/s upward jump (~14.2 px height; 52.0 * 0.05 = 2.6 px < CUBE_SIZE)
MONSTER_JUMP_MIN_INTERVAL = 0.6   # seconds between monster jumps
MONSTER_JUMP_MAX_INTERVAL = 1.6   # seconds between monster jumps
MONSTER_DEATH_FLOAT_SPEED = 18.0  # px/s upward float speed while dying
MONSTER_DEATH_FLASH_INTERVAL = 0.06  # seconds per rapid flash toggle


PLAYER_CONFIGS = (
    ("P1 (Blue)", BLUE_DOT_COLOR),
    ("P2 (Pink)", PINK_DOT_COLOR),
)
