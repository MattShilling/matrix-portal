import displayio
from adafruit_matrixportal.graphics import Graphics

from . import config


def pixel_coord(value):
    return int(value + 0.5)


def _build_sky(level):
    sky_colors = []
    color_to_idx = {}
    for _, _, color in level.sky_bands:
        if color not in color_to_idx:
            color_to_idx[color] = len(sky_colors)
            sky_colors.append(color)
    for _, _, color in level.stars:
        if color not in color_to_idx:
            color_to_idx[color] = len(sky_colors)
            sky_colors.append(color)

    palette = displayio.Palette(len(sky_colors))
    for idx, color in enumerate(sky_colors):
        palette[idx] = color

    bitmap = displayio.Bitmap(config.WIDTH, config.HEIGHT, len(sky_colors))
    for y0, y1, color in level.sky_bands:
        c_idx = color_to_idx[color]
        start_y = max(0, y0)
        end_y = min(config.HEIGHT, y1)
        for y in range(start_y, end_y):
            for x in range(config.WIDTH):
                bitmap[x, y] = c_idx
    for sx, sy, color in level.stars:
        if 0 <= sx < config.WIDTH and 0 <= sy < config.HEIGHT:
            bitmap[sx, sy] = color_to_idx[color]

    return displayio.TileGrid(bitmap, pixel_shader=palette, x=0, y=0)


def _build_sprite_palette(color_map):
    keys = sorted(color_map.keys())
    key_to_idx = {key: idx + 1 for idx, key in enumerate(keys)}
    palette = displayio.Palette(len(keys) + 1)
    palette[0] = 0x000000
    palette.make_transparent(0)
    for idx, key in enumerate(keys):
        palette[idx + 1] = color_map[key]
    return key_to_idx, palette


def _build_bitmap(sprite_def, key_to_idx, bitmap_cache):
    cached = bitmap_cache.get(sprite_def)
    if cached is not None:
        return cached
    bitmap = displayio.Bitmap(
        sprite_def.width, sprite_def.height, len(key_to_idx) + 1
    )
    for cy, row in enumerate(sprite_def.rows):
        for cx, ch in enumerate(row):
            if ch != ".":
                bitmap[cx, cy] = key_to_idx[ch]
    bitmap_cache[sprite_def] = bitmap
    return bitmap


def _build_layer_group(placements, palette, key_to_idx, bitmap_cache):
    group = displayio.Group()
    for placement in placements:
        bitmap = _build_bitmap(placement.sprite, key_to_idx, bitmap_cache)
        group.append(
            displayio.TileGrid(
                bitmap, pixel_shader=palette, x=placement.x, y=placement.y
            )
        )
    return group


def _sync_sprite_positions(player, px, py):
    if px != player.sprite.x:
        player.sprite.x = px
    if py != player.sprite.y:
        player.sprite.y = py
    if px > config.WIDTH - config.CUBE_SIZE:
        wx = px - config.WIDTH
        if wx != player.wrap_sprite.x:
            player.wrap_sprite.x = wx
        if py != player.wrap_sprite.y:
            player.wrap_sprite.y = py
        if player.wrap_sprite.hidden:
            player.wrap_sprite.hidden = False
    elif not player.wrap_sprite.hidden:
        player.wrap_sprite.hidden = True


def setup_display(players, level):
    graphics = Graphics(
        bit_depth=config.BIT_DEPTH,
        width=config.WIDTH,
        height=config.HEIGHT,
        alt_addr_pins=None,
        color_order="RGB",
        serpentine=True,
        tile_rows=1,
        rotation=0,
        debug=False,
    )

    key_to_idx, sprite_palette = _build_sprite_palette(level.palette)
    bitmap_cache = {}

    sky = _build_sky(level)
    bg_group = _build_layer_group(
        level.background, sprite_palette, key_to_idx, bitmap_cache
    )
    player_group = displayio.Group()
    fg_group = _build_layer_group(
        level.foreground, sprite_palette, key_to_idx, bitmap_cache
    )

    square_bitmap = displayio.Bitmap(config.CUBE_SIZE, config.CUBE_SIZE, 2)
    square_bitmap[1, 1] = 1

    for player in players:
        palette = displayio.Palette(2)
        palette[0] = config.CUBE_COLOR
        palette[1] = player.dot_color
        px = pixel_coord(player.x) % config.WIDTH
        py = pixel_coord(player.y)
        sprite = displayio.TileGrid(
            square_bitmap,
            pixel_shader=palette,
            x=px,
            y=py,
        )
        wrap_sprite = displayio.TileGrid(
            square_bitmap,
            pixel_shader=palette,
            x=px - config.WIDTH,
            y=py,
        )
        wrap_sprite.hidden = True
        player.palette = palette
        player.sprite = sprite
        player.wrap_sprite = wrap_sprite
        player.dot_visible = True
        player_group.append(sprite)
        player_group.append(wrap_sprite)
        _sync_sprite_positions(player, px, py)

    graphics.splash.append(sky)
    graphics.splash.append(bg_group)
    graphics.splash.append(player_group)
    graphics.splash.append(fg_group)

    return graphics


def sync_player(player, dot_on):
    px = pixel_coord(player.x) % config.WIDTH
    py = pixel_coord(player.y)
    _sync_sprite_positions(player, px, py)
    if dot_on != player.dot_visible:
        player.palette[1] = player.dot_color if dot_on else config.CUBE_COLOR
        player.dot_visible = dot_on
