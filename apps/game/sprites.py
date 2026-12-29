"""Pure-Python pixel-art sprite definitions and solid-rect extraction."""


class SpriteDef:
    """Immutable character-grid sprite definition ('.' means transparent)."""

    def __init__(self, rows):
        rows_tuple = tuple(rows)
        height = len(rows_tuple)
        width = len(rows_tuple[0]) if height else 0
        for row in rows_tuple:
            if len(row) != width:
                raise ValueError("Sprite rows must have equal length")
        self.rows = rows_tuple
        self.width = width
        self.height = height


def solid_rects_from_rows(rows, offset_x=0, offset_y=0):
    """Extract solid (x, y, w, h) rects from non-'.' pixels, merging vertical spans."""
    rects = []
    active = {}

    for row_idx, row in enumerate(rows):
        current_spans = set()
        col = 0
        length = len(row)
        while col < length:
            if row[col] == ".":
                col += 1
                continue
            start = col
            while col < length and row[col] != ".":
                col += 1
            current_spans.add((start, col - start))

        for span in list(active.keys()):
            if span not in current_spans:
                y_start, height = active.pop(span)
                rects.append((offset_x + span[0], offset_y + y_start, span[1], height))

        for span in current_spans:
            if span in active:
                active[span][1] += 1
            else:
                active[span] = [row_idx, 1]

    for span, (y_start, height) in active.items():
        rects.append((offset_x + span[0], offset_y + y_start, span[1], height))

    return tuple(rects)


# Exact 4-bit-per-channel colors (0x_H_H_H); '.' is always transparent index 0.
FOREST_PALETTE = {
    "D": 0x113311,  # foliage shadow green
    "M": 0x116622,  # foliage mid green
    "H": 0x339933,  # foliage highlight green
    "B": 0x442211,  # bark dark brown
    "T": 0x663311,  # bark mid brown
    "G": 0x228822,  # grass mid green
    "L": 0x44BB33,  # grass bright green
    "E": 0x332211,  # earth dark brown
    "S": 0x553322,  # earth mid brown
    "P": 0x444455,  # pebble slate
    "F": 0x22AA22,  # 1-px green floor
}

TALL_TREE = SpriteDef(
    (
        "....HHH....",
        "...HMMMH...",
        "..HMMMMMH..",
        ".HMMMMDMDH.",
        ".HMMMDMMMD.",
        "HMMMMDMMMMD",
        "HMMMMMDMMMD",
        ".DMMMMMMMD.",
        ".DDMMMMMDD.",
        "..DDDMDDD..",
        "....BTB....",
        "....BTB....",
        "....BTB....",
        "....BTT....",
        "....BTB....",
        "....BTB....",
        "...BBTBB...",
        "...BTBTB...",
    )
)

PINE_TREE = SpriteDef(
    (
        "....H....",
        "...HMH...",
        "...DMD...",
        "..HMMMD..",
        ".HMMMDMD.",
        "..DMMMD..",
        ".HMMMDMD.",
        "HMMMMMMMD",
        ".DDDMDDD.",
        ".HMMMMMD.",
        "HMMMMMMMD",
        "DDDMDDDDD",
        "...BTB...",
        "...BTB...",
        "...BTB...",
    )
)

SMALL_PINE = SpriteDef(
    (
        "...H...",
        "..HMH..",
        "..DMD..",
        ".HMMMD.",
        "..DMD..",
        ".HMMMD.",
        "HMMMMMD",
        "DDDMDDD",
        "...T...",
        "..BTB..",
        "..BTB..",
        "..BTB..",
    )
)

GRASS_TUFT_WIDE = SpriteDef(
    (
        "L.L.L",
        "GGLGG",
        "GGGGG",
    )
)

GRASS_TUFT_SMALL = SpriteDef(
    (
        "L.L",
        "GGG",
    )
)

HILL_RIGHT = SpriteDef(
    (
        "........LLLLLLLL........",
        "........GGGGGGGG........",
        "........SSPSSEEE........",
        "...LLLLLSSSEESSSLLLL....",
        "...GGGGGEEEESEEEGGGG....",
        "...SSSSEESSSPSEESSSS....",
        "LLLSSSSEEEESSEEEESSSSLLL",
        "GGGEEESSSSSEEEEESSSSEGGG",
    )
)

FOREST_FLOOR = SpriteDef(("F" * 64,))
