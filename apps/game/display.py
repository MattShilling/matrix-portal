import displayio
from adafruit_matrixportal.graphics import Graphics

from . import config


def pixel_coord(value):
    return int(value + 0.5)


def _build_sprite_resources(sprite_def, resource_cache, transparent_zero=True):
    cache_key = (sprite_def, transparent_zero)
    cached = resource_cache.get(cache_key)
    if cached is not None:
        return cached

    num_colors = len(sprite_def.palette)
    palette = displayio.Palette(num_colors)
    for idx, color in enumerate(sprite_def.palette):
        palette[idx] = color
    if transparent_zero:
        palette.make_transparent(0)

    width = sprite_def.width
    height = sprite_def.height
    pixels = sprite_def.pixels
    bitmap = displayio.Bitmap(width, height, num_colors)
    for cy in range(height):
        row_offset = cy * width
        for cx in range(width):
            bitmap[cx, cy] = pixels[row_offset + cx]

    resources = (bitmap, palette)
    resource_cache[cache_key] = resources
    return resources


def _build_layer_group(placements, resource_cache):
    group = displayio.Group()
    for placement in placements:
        bitmap, palette = _build_sprite_resources(
            placement.sprite, resource_cache, transparent_zero=True
        )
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

    resource_cache = {}

    sky_bmp, sky_pal = _build_sprite_resources(
        level.sky, resource_cache, transparent_zero=False
    )
    sky = displayio.TileGrid(sky_bmp, pixel_shader=sky_pal, x=0, y=0)
    bg_group = _build_layer_group(level.background, resource_cache)
    player_group = displayio.Group()
    fg_group = _build_layer_group(level.foreground, resource_cache)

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
