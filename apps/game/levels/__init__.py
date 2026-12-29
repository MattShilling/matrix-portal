"""Pure-Python level abstraction and JSON level loader."""

import json

from ..sprites import SPRITES_DIR, load_sprite, solid_rects_from_pixels

LEVELS_DIR = SPRITES_DIR.rsplit("/", 1)[0] + "/levels"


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


def _is_int(value):
    """Return True for integers excluding booleans."""
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_sprite_name(name, path):
    """Validate that a sprite reference is a plain basename."""
    if (
        not isinstance(name, str)
        or not name
        or "/" in name
        or "\\" in name
        or ".." in name
    ):
        raise ValueError("Invalid sprite name %r in %s" % (name, path))
    return name


def _get_cached_sprite(name, sprite_cache, path):
    """Validate and load a sprite once per level so placements share SpriteDef identity."""
    _validate_sprite_name(name, path)
    if name not in sprite_cache:
        sprite_cache[name] = load_sprite(name)
    return sprite_cache[name]


def _parse_placements(raw_list, field_name, sprite_cache, path):
    """Parse an ordered list of sprite placement dicts."""
    if not isinstance(raw_list, list):
        raise ValueError("Level field %r must be a list in %s" % (field_name, path))
    placements = []
    for idx, entry in enumerate(raw_list):
        if not isinstance(entry, dict):
            raise ValueError(
                "Level %s[%d] must be an object in %s" % (field_name, idx, path)
            )
        if "sprite" not in entry or "x" not in entry or "y" not in entry:
            raise ValueError(
                "Level %s[%d] must contain sprite, x, and y in %s"
                % (field_name, idx, path)
            )
        x = entry["x"]
        y = entry["y"]
        if not _is_int(x) or not _is_int(y):
            raise ValueError(
                "Level %s[%d] coordinates must be integers in %s"
                % (field_name, idx, path)
            )
        sprite = _get_cached_sprite(entry["sprite"], sprite_cache, path)
        placements.append(SpritePlacement(sprite, x, y))
    return placements


def _parse_spawn_points(raw_list, path):
    """Parse player spawn points (minimum 2 [x, y] integer pairs)."""
    if not isinstance(raw_list, list) or len(raw_list) < 2:
        raise ValueError(
            "Level field 'spawn_points' must be a list of at least 2 [x, y] pairs in %s"
            % path
        )
    spawns = []
    for idx, pair in enumerate(raw_list):
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(
                "Level spawn_points[%d] must be a [x, y] pair in %s" % (idx, path)
            )
        x, y = pair
        if not _is_int(x) or not _is_int(y):
            raise ValueError(
                "Level spawn_points[%d] coordinates must be integers in %s"
                % (idx, path)
            )
        spawns.append((x, y))
    return tuple(spawns)


def load_level_file(path):
    """Load and validate a JSON level file into a Level instance."""
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict):
        raise ValueError("Level JSON root must be an object in %s" % path)
    for field in ("name", "sky", "background", "foreground", "spawn_points"):
        if field not in data:
            raise ValueError("Missing required level field %r in %s" % (field, path))

    name = data["name"]
    if not isinstance(name, str) or not name:
        raise ValueError("Level field 'name' must be a non-empty string in %s" % path)

    sprite_cache = {}
    sky = _get_cached_sprite(data["sky"], sprite_cache, path)
    background = _parse_placements(data["background"], "background", sprite_cache, path)
    foreground = _parse_placements(data["foreground"], "foreground", sprite_cache, path)
    spawn_points = _parse_spawn_points(data["spawn_points"], path)
    return Level(name, sky, background, foreground, spawn_points)


def validate_level_name(name, path=None):
    """Validate that a level reference is a plain basename without .json."""
    if (
        not isinstance(name, str)
        or not name
        or "/" in name
        or "\\" in name
        or ".." in name
        or name.endswith(".json")
    ):
        if path is not None:
            raise ValueError("Invalid level name %r in %s" % (name, path))
        raise ValueError("Invalid level name: %r" % (name,))
    return name


def get_level(name):
    """Load and return the JSON Level matching name from LEVELS_DIR."""
    validate_level_name(name)
    return load_level_file(LEVELS_DIR + "/" + name + ".json")
