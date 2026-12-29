"""Pure-Python indexed BMP sprite loader and solid-rect extraction."""

import struct

_GAME_DIR = __file__.rsplit("/", 1)[0] if "/" in __file__ else "."
SPRITES_DIR = _GAME_DIR + "/assets/sprites"


class SpriteDef:
    """Immutable indexed sprite definition (palette index 0 is transparent)."""

    def __init__(self, width, height, palette, pixels):
        if width <= 0 or height <= 0:
            raise ValueError("Sprite dimensions must be positive")
        palette_tuple = tuple(palette)
        if len(palette_tuple) < 1:
            raise ValueError("Sprite palette must contain at least one color")
        pixel_bytes = bytes(pixels)
        if len(pixel_bytes) != width * height:
            raise ValueError("Sprite pixel buffer length does not match width * height")
        self.width = width
        self.height = height
        self.palette = palette_tuple
        self.pixels = pixel_bytes


def solid_rects_from_pixels(pixels, width, height, offset_x=0, offset_y=0):
    """Extract solid (x, y, w, h) rects from non-zero pixels, merging vertical spans."""
    rects = []
    active = {}

    for row_idx in range(height):
        row_offset = row_idx * width
        current_spans = set()
        col = 0
        while col < width:
            if pixels[row_offset + col] == 0:
                col += 1
                continue
            start = col
            while col < width and pixels[row_offset + col] != 0:
                col += 1
            current_spans.add((start, col - start))

        for span in list(active.keys()):
            if span not in current_spans:
                y_start, span_height = active.pop(span)
                rects.append(
                    (offset_x + span[0], offset_y + y_start, span[1], span_height)
                )

        for span in current_spans:
            if span in active:
                active[span][1] += 1
            else:
                active[span] = [row_idx, 1]

    for span, (y_start, span_height) in active.items():
        rects.append((offset_x + span[0], offset_y + y_start, span[1], span_height))

    return tuple(rects)


def load_bmp_sprite(path):
    """Load an uncompressed 4-bit or 8-bit indexed Windows BMP into a SpriteDef."""
    with open(path, "rb") as f:
        data = f.read()

    if len(data) < 54 or data[0:2] != b"BM":
        raise ValueError("Invalid BMP header: " + path)

    pixel_offset = struct.unpack_from("<I", data, 10)[0]
    dib_size, width, height, planes, bit_count, compression = struct.unpack_from(
        "<IiiHHI", data, 14
    )
    if dib_size < 40:
        raise ValueError("Unsupported BMP DIB header size: " + path)
    if width <= 0 or height == 0:
        raise ValueError("Invalid BMP dimensions: " + path)
    if planes != 1:
        raise ValueError("Unsupported BMP plane count: " + path)
    if bit_count not in (4, 8):
        raise ValueError("Unsupported BMP bit depth (expected 4 or 8): " + path)
    if compression != 0:
        raise ValueError("Unsupported BMP compression (expected uncompressed): " + path)

    colors_used = struct.unpack_from("<I", data, 46)[0]
    max_colors = 1 << bit_count
    num_colors = colors_used if colors_used > 0 else max_colors
    if num_colors < 1 or num_colors > max_colors:
        raise ValueError("Invalid BMP palette size: " + path)

    palette_offset = 14 + dib_size
    if palette_offset + num_colors * 4 > pixel_offset or pixel_offset > len(data):
        raise ValueError("Truncated BMP palette or invalid pixel offset: " + path)

    palette = []
    for i in range(num_colors):
        entry = palette_offset + i * 4
        blue = data[entry]
        green = data[entry + 1]
        red = data[entry + 2]
        palette.append((red << 16) | (green << 8) | blue)

    top_down = height < 0
    abs_height = -height if top_down else height
    if bit_count == 8:
        row_stride = (width + 3) & ~3
    else:
        row_stride = (((width + 1) >> 1) + 3) & ~3

    if pixel_offset + row_stride * abs_height > len(data):
        raise ValueError("Truncated BMP pixel data: " + path)

    pixels = bytearray(width * abs_height)
    for file_row in range(abs_height):
        dst_row = file_row if top_down else (abs_height - 1 - file_row)
        src = pixel_offset + file_row * row_stride
        dst = dst_row * width
        if bit_count == 8:
            row_bytes = data[src : src + width]
            for col in range(width):
                val = row_bytes[col]
                if val >= num_colors:
                    raise ValueError("BMP pixel index out of palette range: " + path)
                pixels[dst + col] = val
        else:
            for col in range(width):
                byte = data[src + (col >> 1)]
                val = (byte >> 4) if (col & 1) == 0 else (byte & 0x0F)
                if val >= num_colors:
                    raise ValueError("BMP pixel index out of palette range: " + path)
                pixels[dst + col] = val

    return SpriteDef(width, abs_height, palette, pixels)


def load_sprite(name_or_path):
    """Load a BMP sprite from an explicit path or relative to SPRITES_DIR."""
    path = name_or_path if "/" in name_or_path else (SPRITES_DIR + "/" + name_or_path)
    return load_bmp_sprite(path)
