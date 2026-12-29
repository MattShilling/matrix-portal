"""Twilight forest level definition."""

from . import Level, SpritePlacement
from ..sprites import load_sprite

# Load each unique BMP once so repeated placements share SpriteDef identity.
SKY = load_sprite("sky_forest.bmp")
TALL_TREE = load_sprite("tall_tree.bmp")
PINE_TREE = load_sprite("pine_tree.bmp")
SMALL_PINE = load_sprite("small_pine.bmp")
GRASS_TUFT_WIDE = load_sprite("grass_tuft_wide.bmp")
GRASS_TUFT_SMALL = load_sprite("grass_tuft_small.bmp")
HILL_RIGHT = load_sprite("hill_right.bmp")
FOREST_FLOOR = load_sprite("forest_floor.bmp")

# Non-solid background layer: players move in front of these sprites.
BACKGROUND = (
    SpritePlacement(TALL_TREE, 2, 13),
    SpritePlacement(SMALL_PINE, 15, 19),
    SpritePlacement(PINE_TREE, 24, 16),
    SpritePlacement(TALL_TREE, 49, 13),
    SpritePlacement(GRASS_TUFT_WIDE, 0, 28),
    SpritePlacement(GRASS_TUFT_WIDE, 12, 28),
    SpritePlacement(GRASS_TUFT_WIDE, 22, 28),
    SpritePlacement(GRASS_TUFT_WIDE, 32, 28),
    SpritePlacement(GRASS_TUFT_SMALL, 6, 29),
    SpritePlacement(GRASS_TUFT_SMALL, 18, 29),
    SpritePlacement(GRASS_TUFT_SMALL, 29, 29),
    SpritePlacement(GRASS_TUFT_SMALL, 61, 29),
    SpritePlacement(GRASS_TUFT_SMALL, 48, 21),
)

# Solid foreground layer: players collide with and stand on these sprites.
FOREGROUND = (
    SpritePlacement(HILL_RIGHT, 37, 23),
    SpritePlacement(FOREST_FLOOR, 0, 31),
)

SPAWN_POINTS = (
    (10, 28),
    (27, 28),
)

FOREST_LEVEL = Level(
    "forest",
    SKY,
    BACKGROUND,
    FOREGROUND,
    SPAWN_POINTS,
)
