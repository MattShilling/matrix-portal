import displayio
from adafruit_matrixportal.graphics import Graphics

from . import config

_LAYER_SKY = 0
_LAYER_BG = 1
_LAYER_BG_ITEMS = 2
_LAYER_PLAYERS = 3
_LAYER_FG = 4
_LAYER_FG_ITEMS = 5
_LAYER_FX = 6

_HEART_PIXELS = ((0, 0), (2, 0), (0, 1), (1, 1), (2, 1), (1, 2))


class Heart:
    def __init__(self, sprite):
        self.active = False
        self.x = 0.0
        self.y = 0.0
        self.sprite = sprite


def pixel_coord(value):
    return int(value + 0.5) if value >= 0.0 else int(value - 0.5)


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


def _build_flash_palette(sprite_def, resource_cache):
    cache_key = (sprite_def, "flash")
    cached = resource_cache.get(cache_key)
    if cached is not None:
        return cached
    num_colors = len(sprite_def.palette)
    palette = displayio.Palette(num_colors)
    palette.make_transparent(0)
    for idx in range(1, num_colors):
        palette[idx] = config.SWITCH_FLASH_COLOR
    resource_cache[cache_key] = palette
    return palette


def _build_layer_group(placements, resource_cache, placement_map):
    group = displayio.Group()
    for placement in placements:
        if placement.role in ("item", "alive", "rideable", "monster"):
            continue
        bitmap, palette = _build_sprite_resources(
            placement.sprite, resource_cache, transparent_zero=True
        )
        tile_grid = displayio.TileGrid(
            bitmap, pixel_shader=palette, x=placement.x, y=placement.y
        )
        group.append(tile_grid)
        if placement.role is not None:
            placement_map[placement] = (tile_grid, palette)
    return group


def _build_level_layers(level, interactables=None):
    resource_cache = {}
    placement_map = {}
    sky_bmp, sky_pal = _build_sprite_resources(
        level.sky, resource_cache, transparent_zero=False
    )
    sky = displayio.TileGrid(sky_bmp, pixel_shader=sky_pal, x=0, y=0)
    bg_group = _build_layer_group(level.background, resource_cache, placement_map)
    fg_group = _build_layer_group(level.foreground, resource_cache, placement_map)
    if interactables is not None:
        for sw in interactables.switches:
            entry = placement_map.get(sw.placement)
            if entry is None:
                continue
            tg, normal_pal = entry
            sw.tile_grid = tg
            sw.normal_palette = normal_pal
            sw.flash_palette = _build_flash_palette(sw.placement.sprite, resource_cache)
            sw.flashing = False
        for door in interactables.doors:
            entry = placement_map.get(door.placement)
            if entry is None:
                continue
            tg, _pal = entry
            door.tile_grid = tg
            tg.hidden = door.open
    return sky, bg_group, fg_group


def _sync_sprite_positions(player, px, py, wrap_x=True):
    if px != player.sprite.x:
        player.sprite.x = px
    if py != player.sprite.y:
        player.sprite.y = py
    if wrap_x and px > config.WIDTH - config.CUBE_SIZE:
        wx = px - config.WIDTH
        if wx != player.wrap_sprite.x:
            player.wrap_sprite.x = wx
        if py != player.wrap_sprite.y:
            player.wrap_sprite.y = py
        if player.wrap_sprite.hidden:
            player.wrap_sprite.hidden = False
    elif not player.wrap_sprite.hidden:
        player.wrap_sprite.hidden = True


def _sync_item_sprite(item, wrap_x=True):
    tg = item.tile_grid
    if tg is None:
        return
    wrap_tg = item.wrap_sprite
    if item.dead:
        if not tg.hidden:
            tg.hidden = True
        if wrap_tg is not None and not wrap_tg.hidden:
            wrap_tg.hidden = True
        return
    if tg.hidden:
        tg.hidden = False
    if item.is_monster and item.flash_palette is not None:
        should_flash = (
            item.death_flash_on if item.dying else item.flash_left > 0.0
        )
        if should_flash != item.flashing:
            shader = item.flash_palette if should_flash else item.normal_palette
            tg.pixel_shader = shader
            if wrap_tg is not None:
                wrap_tg.pixel_shader = shader
            item.flashing = should_flash
    px = pixel_coord(item.x)
    if wrap_x:
        px %= config.WIDTH
    py = pixel_coord(item.y)
    if px != tg.x:
        tg.x = px
    if py != tg.y:
        tg.y = py
    if tg.flip_x != item.flip_x:
        tg.flip_x = item.flip_x
    if wrap_tg is None:
        return
    if wrap_tg.flip_x != item.flip_x:
        wrap_tg.flip_x = item.flip_x
    if wrap_x and px > config.WIDTH - item.width:
        wx = px - config.WIDTH
        if wx != wrap_tg.x:
            wrap_tg.x = wx
        if py != wrap_tg.y:
            wrap_tg.y = py
        if wrap_tg.hidden:
            wrap_tg.hidden = False
    elif not wrap_tg.hidden:
        wrap_tg.hidden = True


def _build_item_group(items, resource_cache, wrap_x=True):
    item_group = displayio.Group()
    for item in items:
        bitmap, palette = _build_sprite_resources(
            item.sprite, resource_cache, transparent_zero=True
        )
        if item.is_monster:
            item.normal_palette = palette
            item.flash_palette = _build_flash_palette(item.sprite, resource_cache)
            item.flashing = False
        px = pixel_coord(item.x)
        if wrap_x:
            px %= config.WIDTH
        py = pixel_coord(item.y)
        tg = displayio.TileGrid(bitmap, pixel_shader=palette, x=px, y=py)
        tg.hidden = item.dead
        item.tile_grid = tg
        item_group.append(tg)
        if wrap_x:
            wrap_tg = displayio.TileGrid(
                bitmap, pixel_shader=palette, x=px - config.WIDTH, y=py
            )
            wrap_tg.hidden = True
            item.wrap_sprite = wrap_tg
            item_group.append(wrap_tg)
        else:
            item.wrap_sprite = None
        _sync_item_sprite(item, wrap_x=wrap_x)
    return item_group


def _build_item_groups(items, resource_cache, wrap_x=True):
    bg_items = []
    fg_items = []
    for item in items:
        if item.carried_by is not None or item.layer != "background":
            item.render_in_fg = True
            fg_items.append(item)
        else:
            item.render_in_fg = False
            bg_items.append(item)
    return (
        _build_item_group(bg_items, resource_cache, wrap_x=wrap_x),
        _build_item_group(fg_items, resource_cache, wrap_x=wrap_x),
    )


def load_level_items(graphics, items, wrap_x=True):
    bg_item_group, fg_item_group = _build_item_groups(items, {}, wrap_x=wrap_x)
    root = graphics.display.root_group
    root[_LAYER_BG_ITEMS] = bg_item_group
    root[_LAYER_FG_ITEMS] = fg_item_group


def sync_items(graphics, items, wrap_x=True):
    root = graphics.display.root_group
    bg_group = root[_LAYER_BG_ITEMS]
    fg_group = root[_LAYER_FG_ITEMS]
    for item in items:
        _sync_item_sprite(item, wrap_x=wrap_x)
        want_fg = item.carried_by is not None or item.layer != "background"
        if item.tile_grid is not None and want_fg != item.render_in_fg:
            src = fg_group if item.render_in_fg else bg_group
            dst = fg_group if want_fg else bg_group
            src.remove(item.tile_grid)
            dst.append(item.tile_grid)
            if item.wrap_sprite is not None:
                src.remove(item.wrap_sprite)
                dst.append(item.wrap_sprite)
            item.render_in_fg = want_fg


def load_level_display(graphics, level, interactables=None, items=None, wrap_x=True):
    sky, bg_group, fg_group = _build_level_layers(level, interactables=interactables)
    root = graphics.display.root_group
    root[_LAYER_SKY] = sky
    root[_LAYER_BG] = bg_group
    root[_LAYER_FG] = fg_group
    if items is not None:
        bg_item_group, fg_item_group = _build_item_groups(items, {}, wrap_x=wrap_x)
        root[_LAYER_BG_ITEMS] = bg_item_group
        root[_LAYER_FG_ITEMS] = fg_item_group


def setup_display(players, level, wrap_x=True, interactables=None, items=()):
    graphics = Graphics(
        default_bg=None,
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

    sky, bg_group, fg_group = _build_level_layers(level, interactables=interactables)
    player_group = displayio.Group()

    square_bitmap = displayio.Bitmap(config.CUBE_SIZE, config.CUBE_SIZE, 2)
    square_bitmap[1, 1] = 1

    for player in players:
        palette = displayio.Palette(2)
        palette[0] = config.CUBE_COLOR
        palette[1] = player.dot_color
        px = pixel_coord(player.x)
        if wrap_x:
            px %= config.WIDTH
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
        _sync_sprite_positions(player, px, py, wrap_x=wrap_x)

    fx_group = displayio.Group()
    heart_bitmap = displayio.Bitmap(config.HEART_WIDTH, config.HEART_HEIGHT, 2)
    for hx, hy in _HEART_PIXELS:
        heart_bitmap[hx, hy] = 1
    heart_palette = displayio.Palette(2)
    heart_palette.make_transparent(0)
    heart_palette[1] = config.HEART_COLOR
    hearts = []
    for _ in range(config.MAX_HEARTS):
        heart_sprite = displayio.TileGrid(
            heart_bitmap, pixel_shader=heart_palette, x=0, y=0
        )
        heart_sprite.hidden = True
        fx_group.append(heart_sprite)
        hearts.append(Heart(heart_sprite))

    bg_item_group, fg_item_group = _build_item_groups(items, {}, wrap_x=wrap_x)
    root = displayio.Group()
    root.append(sky)
    root.append(bg_group)
    root.append(bg_item_group)
    root.append(player_group)
    root.append(fg_group)
    root.append(fg_item_group)
    root.append(fx_group)
    graphics.display.root_group = root

    return graphics, hearts


def sync_player(player, dot_on, wrap_x=True):
    px = pixel_coord(player.x)
    if wrap_x:
        px %= config.WIDTH
    py = pixel_coord(player.y)
    _sync_sprite_positions(player, px, py, wrap_x=wrap_x)
    if dot_on != player.dot_visible:
        player.palette[1] = player.dot_color if dot_on else config.CUBE_COLOR
        player.dot_visible = dot_on


def spawn_heart(hearts, player, other, wrap_x=True):
    if not hearts:
        return
    chosen = None
    for heart in hearts:
        if not heart.active:
            chosen = heart
            break
    if chosen is None:
        chosen = hearts[0]
        for heart in hearts[1:]:
            if heart.y < chosen.y:
                chosen = heart

    bx = other.x
    if wrap_x:
        best_dist = abs(bx - player.x)
        for off in (-float(config.WIDTH), float(config.WIDTH)):
            cand = other.x + off
            dist = abs(cand - player.x)
            if dist < best_dist:
                best_dist = dist
                bx = cand

    other_w = getattr(other, "width", config.CUBE_SIZE)
    mid_x = (
        (player.x + config.CUBE_SIZE * 0.5) + (bx + other_w * 0.5)
    ) * 0.5 - config.HEART_WIDTH * 0.5
    if wrap_x:
        mid_x %= config.WIDTH
    start_y = min(player.y, other.y) - config.HEART_HEIGHT

    chosen.active = True
    chosen.x = mid_x
    chosen.y = start_y
    chosen.sprite.x = pixel_coord(mid_x)
    chosen.sprite.y = pixel_coord(start_y)
    chosen.sprite.hidden = False


def update_hearts(hearts, dt):
    for heart in hearts:
        if not heart.active:
            continue
        heart.y -= config.HEART_RISE_SPEED * dt
        if heart.y + config.HEART_HEIGHT <= 0.0:
            heart.active = False
            heart.sprite.hidden = True
            continue
        py = pixel_coord(heart.y)
        if py != heart.sprite.y:
            heart.sprite.y = py


def clear_hearts(hearts):
    for heart in hearts:
        heart.active = False
        heart.sprite.hidden = True


def sync_interactables(interactables):
    for sw in interactables.switches:
        should_flash = sw.flash_left > 0.0
        if sw.tile_grid is not None and should_flash != sw.flashing:
            sw.tile_grid.pixel_shader = (
                sw.flash_palette if should_flash else sw.normal_palette
            )
            sw.flashing = should_flash
    for door in interactables.doors:
        if door.tile_grid is not None and door.tile_grid.hidden != door.open:
            door.tile_grid.hidden = door.open
