"""Pure-Python level abstraction and registry."""

from ..sprites import solid_rects_from_pixels


class SpritePlacement:
    """Positions a SpriteDef at integer display coordinates (x, y)."""

    def __init__(self, sprite, x, y):
        self.sprite = sprite
        self.x = x
        self.y = y


class Level:
    """Two-layer level: non-solid background sprites and solid foreground sprites."""

    def __init__(
        self,
        name,
        sky,
        background,
        foreground,
        spawn_points,
    ):
        self.name = name
        self.sky = sky
        self.background = tuple(background)
        self.foreground = tuple(foreground)
        self.spawn_points = tuple(spawn_points)
        rects = []
        for placement in self.foreground:
            rects.extend(
                solid_rects_from_pixels(
                    placement.sprite.pixels,
                    placement.sprite.width,
                    placement.sprite.height,
                    placement.x,
                    placement.y,
                )
            )
        self.solid_rects = tuple(rects)


from .forest import FOREST_LEVEL  # noqa: E402

LEVELS = {
    FOREST_LEVEL.name: FOREST_LEVEL,
}


def get_level(name):
    """Return the registered Level matching name."""
    return LEVELS[name]
