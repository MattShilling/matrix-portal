"""Twilight forest level definition."""

from . import Level, SpritePlacement
from ..sprites import (
    FOREST_FLOOR,
    FOREST_PALETTE,
    GRASS_TUFT_SMALL,
    GRASS_TUFT_WIDE,
    HILL_RIGHT,
    PINE_TREE,
    SMALL_PINE,
    TALL_TREE,
)

SKY_BANDS = (
    (0, 14, 0x000011),   # deep night indigo
    (14, 24, 0x001122),  # midnight blue-teal
    (24, 31, 0x111133),  # twilight horizon glow
)

STARS = (
    (7, 3, 0x8888AA),
    (18, 5, 0x556688),
    (34, 2, 0x8888AA),
    (44, 6, 0x556688),
    (58, 4, 0x8888AA),
)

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
    FOREST_PALETTE,
    SKY_BANDS,
    STARS,
    BACKGROUND,
    FOREGROUND,
    SPAWN_POINTS,
)
