import displayio
from adafruit_display_shapes.rect import Rect
from adafruit_matrixportal.graphics import Graphics

from . import config


def pixel_coord(value):
    return int(value + 0.5)


def setup_display(players):
    graphics = Graphics(
        bit_depth=2,
        width=config.WIDTH,
        height=config.HEIGHT,
        alt_addr_pins=None,
        color_order="RGB",
        serpentine=True,
        tile_rows=1,
        rotation=0,
        debug=False,
    )

    square_bitmap = displayio.Bitmap(config.CUBE_SIZE, config.CUBE_SIZE, 2)
    square_bitmap[1, 1] = 1

    border = Rect(0, 0, config.WIDTH, config.HEIGHT, outline=config.BORDER_COLOR)
    graphics.splash.append(border)

    for player in players:
        palette = displayio.Palette(2)
        palette[0] = config.CUBE_COLOR
        palette[1] = player.dot_color
        sprite = displayio.TileGrid(
            square_bitmap,
            pixel_shader=palette,
            x=pixel_coord(player.x),
            y=pixel_coord(player.y),
        )
        player.palette = palette
        player.sprite = sprite
        player.dot_visible = True
        graphics.splash.append(sprite)

    return graphics


def sync_player(player, dot_on):
    px = pixel_coord(player.x)
    py = pixel_coord(player.y)
    if px != player.sprite.x:
        player.sprite.x = px
    if py != player.sprite.y:
        player.sprite.y = py
    if dot_on != player.dot_visible:
        player.palette[1] = player.dot_color if dot_on else config.CUBE_COLOR
        player.dot_visible = dot_on
