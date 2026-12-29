"""Pure-Python game progression loader."""

import json

from .levels import validate_level_name
from .sprites import SPRITES_DIR

GAMES_DIR = SPRITES_DIR.rsplit("/", 1)[0] + "/games"


class GameDef:
    """Ordered level progression definition."""

    def __init__(self, name, levels):
        self.name = name
        self.levels = tuple(levels)


def load_game_file(path):
    """Load and validate a JSON game progression file into a GameDef instance."""
    with open(path, "r", encoding="utf-8") as handle:
        data = json.load(handle)

    if not isinstance(data, dict):
        raise ValueError("Game JSON root must be an object in %s" % (path,))

    name = data.get("name")
    if not isinstance(name, str) or not name:
        raise ValueError("Game 'name' must be a non-empty string in %s" % (path,))

    raw_levels = data.get("levels")
    if not isinstance(raw_levels, list) or len(raw_levels) < 1:
        raise ValueError("Game 'levels' must be a non-empty list in %s" % (path,))

    levels = [validate_level_name(entry, path) for entry in raw_levels]
    return GameDef(name, levels)


def get_game(name):
    """Load and return the JSON GameDef matching name from GAMES_DIR."""
    validate_level_name(name)
    return load_game_file(GAMES_DIR + "/" + name + ".json")
