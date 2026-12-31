"""Pure-Python level abstraction and JSON level loader."""

import json

from .. import config
from ..sprites import SPRITES_DIR, load_sprite, solid_rects_from_pixels

LEVELS_DIR = SPRITES_DIR.rsplit("/", 1)[0] + "/levels"


class SpritePlacement:
    """Positions a SpriteDef at integer display coordinates (x, y)."""

    def __init__(
        self,
        sprite,
        x,
        y,
        role=None,
        obj_id=None,
        mode=None,
        timer=None,
        switch_id=None,
        facing=None,
        health=None,
        layer="background",
    ):
        self.sprite = sprite
        self.x = x
        self.y = y
        self.role = role
        self.id = obj_id
        self.mode = mode
        self.timer = timer
        self.switch_id = switch_id
        self.facing = facing
        self.health = health
        self.layer = layer
        if role in ("item", "alive", "rideable", "monster"):
            self.hit_rects = ((x, y, sprite.width, sprite.height),)
            self.solid_rects = ()
        else:
            if role is not None or layer == "foreground":
                self.hit_rects = tuple(
                    solid_rects_from_pixels(
                        sprite.pixels, sprite.width, sprite.height, x, y
                    )
                )
            else:
                self.hit_rects = ()
            self.solid_rects = self.hit_rects if layer == "foreground" else ()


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
        all_rects = []
        static_rects = []
        for placement in self.foreground:
            if placement.role in ("item", "alive", "rideable", "monster"):
                continue
            all_rects.extend(placement.solid_rects)
            if placement.role != "door":
                static_rects.extend(placement.solid_rects)
        self.solid_rects = tuple(all_rects)
        self.static_solid_rects = tuple(static_rects)
        combined = self.background + self.foreground
        self.switches = tuple(p for p in combined if p.role == "switch")
        self.doors = tuple(p for p in combined if p.role == "door")
        self.items = tuple(
            p for p in combined if p.role in ("item", "alive", "rideable", "monster")
        )


def _is_int(value):
    """Return True for integers excluding booleans."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value):
    """Return True for ints/floats excluding booleans."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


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


def _parse_placements(raw_list, field_name, sprite_cache, path, seen_switch_ids):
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
        role = entry.get("role")
        obj_id = None
        mode = None
        timer = None
        switch_id = None
        facing = None
        health = None
        if role is not None:
            if role not in ("switch", "door", "item", "alive", "rideable", "monster"):
                raise ValueError(
                    "Invalid role %r in %s[%d] of %s" % (role, field_name, idx, path)
                )
            if role == "switch":
                raw_id = entry.get("id")
                if not isinstance(raw_id, str) or not raw_id:
                    raise ValueError(
                        "Switch %s[%d] requires a non-empty string 'id' in %s"
                        % (field_name, idx, path)
                    )
                if raw_id in seen_switch_ids:
                    raise ValueError(
                        "Duplicate switch id %r in %s" % (raw_id, path)
                    )
                seen_switch_ids.add(raw_id)
                obj_id = raw_id
                raw_mode = entry.get("mode")
                if raw_mode not in ("timer", "toggle"):
                    raise ValueError(
                        "Switch %r mode must be 'timer' or 'toggle' in %s"
                        % (obj_id, path)
                    )
                mode = raw_mode
                if mode == "timer":
                    raw_timer = entry.get("timer")
                    if (
                        not _is_number(raw_timer)
                        or raw_timer != raw_timer
                        or raw_timer <= 0.0
                        or raw_timer >= float("inf")
                    ):
                        raise ValueError(
                            "Timer switch %r requires positive finite 'timer' in %s"
                            % (obj_id, path)
                        )
                    timer = float(raw_timer)
            elif role == "door":
                raw_switch_id = entry.get("switch_id")
                if raw_switch_id is None:
                    switch_id = ""
                elif isinstance(raw_switch_id, str):
                    switch_id = raw_switch_id
                else:
                    raise ValueError(
                        "Door %s[%d] 'switch_id' must be a string in %s"
                        % (field_name, idx, path)
                    )
            elif role == "rideable":
                raw_facing = entry.get("facing")
                if raw_facing is None:
                    facing = "right"
                elif raw_facing in ("left", "right"):
                    facing = raw_facing
                else:
                    raise ValueError(
                        "Rideable %s[%d] 'facing' must be 'left' or 'right' in %s"
                        % (field_name, idx, path)
                    )
            elif role == "monster":
                raw_health = entry.get("health")
                if raw_health is None:
                    health = config.MONSTER_DEFAULT_HEALTH
                elif _is_int(raw_health) and raw_health > 0:
                    health = raw_health
                else:
                    raise ValueError(
                        "Monster %s[%d] 'health' must be a positive integer in %s"
                        % (field_name, idx, path)
                    )
                raw_facing = entry.get("facing")
                if raw_facing is None:
                    facing = "right"
                elif raw_facing in ("left", "right"):
                    facing = raw_facing
                else:
                    raise ValueError(
                        "Monster %s[%d] 'facing' must be 'left' or 'right' in %s"
                        % (field_name, idx, path)
                    )
                raw_id = entry.get("id")
                if raw_id is not None and raw_id != "":
                    if not isinstance(raw_id, str):
                        raise ValueError(
                            "Monster %s[%d] 'id' must be a string in %s"
                            % (field_name, idx, path)
                        )
                    if raw_id in seen_switch_ids:
                        raise ValueError(
                            "Duplicate switch id %r in %s" % (raw_id, path)
                        )
                    seen_switch_ids.add(raw_id)
                    obj_id = raw_id
        sprite = _get_cached_sprite(entry["sprite"], sprite_cache, path)
        placements.append(
            SpritePlacement(
                sprite,
                x,
                y,
                role=role,
                obj_id=obj_id,
                mode=mode,
                timer=timer,
                switch_id=switch_id,
                facing=facing,
                health=health,
                layer=field_name,
            )
        )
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
    seen_switch_ids = set()
    background = _parse_placements(
        data["background"], "background", sprite_cache, path, seen_switch_ids
    )
    foreground = _parse_placements(
        data["foreground"], "foreground", sprite_cache, path, seen_switch_ids
    )
    spawn_points = _parse_spawn_points(data["spawn_points"], path)
    level = Level(name, sky, background, foreground, spawn_points)
    for door in level.doors:
        if door.switch_id and door.switch_id not in seen_switch_ids:
            print(
                "Warning: door references unknown switch %r in %s"
                % (door.switch_id, path)
            )
    return level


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
