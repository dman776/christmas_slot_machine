"""Pixel art for the Christmas slot machine: 16x16 pictures as letter grids."""

from __future__ import annotations

import random

# One letter per pixel; '.' is off. '#' is the candy-cane body, striped red/white.
PALETTE: dict[str, tuple[int, int, int]] = {
    '.': (0, 0, 0),
    'W': (255, 255, 255),
    'R': (220, 0, 0),
    'S': (230, 120, 70),
    'K': (0, 0, 0),
    'P': (255, 50, 50),
    'N': (255, 80, 40),
    'G': (0, 140, 0),
    'Y': (255, 200, 0),
    'B': (0, 60, 255),
    'O': (255, 100, 0),
    'T': (110, 50, 10),
    'H': (70, 70, 110),
    'A': (200, 140, 60),
    'D': (140, 70, 20),
    'L': (210, 160, 110),
    'C': (100, 190, 255),
    'b': (0, 20, 140),
    'Q': (120, 170, 255),
    'E': (90, 190, 40),  # creeper light green
    'V': (20, 90, 10),  # creeper dark green
}

# Picture key -> (display name, 16 rows of 16 letters). Order = order on the reel.
PICTURES: dict[str, tuple[str, list[str]]] = {
    'santa': (
        'Santa',
        [
            "............WWW.",
            "..........RRWWW.",
            "........RRRRWW..",
            "......RRRRRR....",
            ".....RRRRRRRR...",
            "....RRRRRRRRRR..",
            "...WWWWWWWWWWWW.",
            "...WWWWWWWWWWWW.",
            "...SSSSSSSSSSSS.",
            "...SSSKSSSSKSSS.",
            "...SPPSSNNSSPPS.",
            "...WWWWWWWWWWWW.",
            "..WWWWWWRRWWWWWW",
            "..WWWWWWWWWWWWWW",
            "....WWWWWWWWWW..",
            "......WWWW......",
        ],
    ),
    'tree': (
        'Tree',
        [
            ".......YY.......",
            "......YYYY......",
            ".......GG.......",
            "......GGGG......",
            ".....GGRGGG.....",
            "....GGGGGGBG....",
            "......GGGG......",
            ".....GGGGOG.....",
            "....GGRGGGGG....",
            "...GGGGGGYGGG...",
            ".....GGGGGG.....",
            "....GGOGGGGG....",
            "...GGGGBGGRGG...",
            "..GGGRGGGGGYGG..",
            "......TTTT......",
            "......TTTT......",
        ],
    ),
    'candy_cane': (
        'Candy Cane',
        [
            ".....#####......",
            "....#######.....",
            "...###...###....",
            "...###...###....",
            "...###...###....",
            "...###...###....",
            ".........###....",
            ".........###....",
            ".........###....",
            ".........###....",
            ".........###....",
            ".........###....",
            ".........###....",
            ".........###....",
            ".........###....",
            ".........###....",
        ],
    ),
    'snowman': (
        'Snowman',
        [
            "......HHHH......",
            "......HHHH......",
            ".....HHHHHH.....",
            "......WWWW......",
            ".....WKWWKW.....",
            ".....WWOOWW.....",
            "......WWWW......",
            "..T.RRRRRRRR.T..",
            "...TWWWWWWRWT...",
            "...WWWWKWWRWW...",
            "..WWWWWWWWWWWW..",
            "..WWWWWKWWWWWW..",
            "..WWWWWWWWWWWW..",
            "..WWWWWKWWWWWW..",
            "...WWWWWWWWWW...",
            "....WWWWWWWW....",
        ],
    ),
    'reindeer': (
        'Reindeer',
        [
            "..A..A....A..A..",
            "..AA.A....A.AA..",
            "...AAA....AAA...",
            "....AA....AA....",
            ".DD..DDDDDD..DD.",
            "..DDDDDDDDDDDD..",
            "....DKDDDDKD....",
            "....DDDDDDDD....",
            ".....DDDDDD.....",
            ".....DLLLLD.....",
            ".....LLLLLL.....",
            ".....LLLLLL.....",
            ".....LLNNLL.....",
            "......NNNN......",
            "......NNNN......",
            ".......NN.......",
        ],
    ),
    'present': (
        'Present',
        [
            "................",
            "....YY....YY....",
            "...Y..Y..Y..Y...",
            "...Y...YY...Y...",
            "....YY.YY.YY....",
            "RRRRRRRYYRRRRRRR",
            "RRRRRRRYYRRRRRRR",
            ".RRRRRRYYRRRRRR.",
            ".RRRRRRYYRRRRRR.",
            ".RRRRRRYYRRRRRR.",
            ".YYYYYYYYYYYYYY.",
            ".RRRRRRYYRRRRRR.",
            ".RRRRRRYYRRRRRR.",
            ".RRRRRRYYRRRRRR.",
            ".RRRRRRYYRRRRRR.",
            ".RRRRRRYYRRRRRR.",
        ],
    ),
    'snowflake': (
        'Snowflake',
        [
            ".......W........",
            ".....C.C.C......",
            "..C...CCC...C...",
            "...C...C...C....",
            "....C..C..C.....",
            ".C...C.C.C...C..",
            "..C...CCC...C...",
            "WCCCCCCWCCCCCCW.",
            "..C...CCC...C...",
            ".C...C.C.C...C..",
            "....C..C..C.....",
            "...C...C...C....",
            "..C...CCC...C...",
            ".....C.C.C......",
            ".......W........",
            "................",
        ],
    ),
    'gingerbread_man': (
        'Gingerbread Man',
        [
            "......DDDD......",
            ".....DDDDDD.....",
            "....DDWDDWDD....",
            "....DDDDDDDD....",
            "....DWDDDDWD....",
            ".....DWWWWD.....",
            "......DDDD......",
            ".DDDDDDDDDDDDDD.",
            "DDWDDDDRRDDDDWDD",
            ".....DDDDDD.....",
            ".....DDRRDD.....",
            ".....DDDDDD.....",
            "....DDD..DDD....",
            "...DDD....DDD...",
            "..DWDD....DDWD..",
            "..DDD......DDD..",
        ],
    ),
    'star': (
        'Star',
        [
            ".......YY.......",
            ".......YY.......",
            "......YYYY......",
            "......YYYY......",
            ".....YYYYYY.....",
            "YYYYYYYYYYYYYYYY",
            ".YYYYYYYYYYYYYY.",
            "...YYYYWWYYYY...",
            "....YYYWWYYY....",
            "....YYYYYYYY....",
            "...YYYYYYYYYY...",
            "...YYYYYYYYYY...",
            "..YYYYY..YYYYY..",
            "..YYYY....YYYY..",
            ".YYY........YYY.",
            ".Y............Y.",
        ],
    ),
    'wreath': (
        'Wreath',
        [
            "......GGGG......",
            "....GRGGGGRG....",
            "...RGGGGGGGGR...",
            "..GGGGGGGGGGGG..",
            ".RGGGG....GGGGR.",
            ".GGGG......GGGG.",
            ".RGGG......GGGR.",
            ".GGGG......GGGG.",
            ".GGGG......GGGG.",
            "..RGGG....GGGR..",
            "..GGGGGGGGGGGG..",
            "...RRRGGGGRRR...",
            "..RRRRRYYRRRRR..",
            "...RRRRYYRRRR...",
            "......R..R......",
            "....RRR..RRR....",
        ],
    ),
    'bell': (
        'Bell',
        [
            "....GGGRRGGG....",
            ".....GGRRGG.....",
            "......YYYY......",
            ".....YYYYYY.....",
            ".....YWYYYY.....",
            "....YYWYYYYY....",
            "....YYWYYYYY....",
            "....YYYYYYYY....",
            "...YYYYYYYYYY...",
            "...YYYYYYYYYY...",
            "..YYYYYYYYYYYY..",
            ".YYYYYYYYYYYYYY.",
            "OOOOOOOOOOOOOOOO",
            "......OOOO......",
            ".......OO.......",
            "................",
        ],
    ),
    'stocking': (
        'Stocking',
        [
            ".....WWWWWWWW...",
            ".....WWWWWWWW...",
            ".....WWWWWWWW...",
            "......RRRRRR....",
            "......RRRRRR....",
            "......GGGGGG....",
            "......RRRRRR....",
            "......RRRRRR....",
            "......GGGGGG....",
            "......RRRRRR....",
            "...RRRRRRRRR....",
            "..RRRRRRRRRR....",
            ".GGRRRRRRRRR....",
            ".GGGRRRRRRR.....",
            "..GGGRRRRR......",
            "................",
        ],
    ),
    'ornament': (
        'Ornament',
        [
            "......YYYY......",
            "......Y..Y......",
            "......OOOO......",
            "......OOOO......",
            ".....bbbbbb.....",
            "....bQWBBBbb....",
            "...bQWBBBBBBb...",
            "..bbQBBBBBBBbb..",
            "..bBQBBBBBBBBb..",
            "..bBBBBBBBBBBb..",
            "..YYYYYYYYYYYY..",
            "..bBBBBBBBBBBb..",
            "..bYBBYBBYBBYb..",
            "...bBBBBBBBBb...",
            "...bbBBBBBBbb...",
            ".....bbbbbb.....",
        ],
    ),
    'train': (
        'Train',
        [
            "............WW..",
            "...........WWWW.",
            "............WW..",
            ".RRRRRR....HH...",
            "..RQQR.....HH...",
            "..RQQR.....HH...",
            "..RRRRRRRRRRRR..",
            "..RRRRRRRRRRRRY.",
            "..RRRRRRRRRRRRR.",
            "..YYYYYYYYYYYYYY",
            "..HHH.HHH.HHH.Y.",
            "..HWH.HWH.HWH.YY",
            "..HHH.HHH.HHH...",
            "TTTTTTTTTTTTTTTT",
            "T..T..T..T..T..T",
            "................",
        ],
    ),
    'lips': (
        'Red Lips',
        [
            "................",
            "................",
            "................",
            "...RRR....RRR...",
            "..RRPRR..RRRRR..",
            ".RRPRRRRRRRRRRR.",
            ".RRRRRRRRRRRRRR.",
            "RRRRRRRRRRRRRRRR",
            "................",
            ".RRRRRRRRRRRRRR.",
            ".RRRRRRRRRRRRRR.",
            "..RRPPPRRRRRRR..",
            "...RRRRRRRRRR...",
            ".....RRRRRR.....",
            "................",
            "................",
        ],
    ),
    'creeper': (
        'Creeper',
        [
            "EGEGGVGEVGVGGGEE",
            "GGGVEGVGGVGVVEGG",
            "GVGEEGVGVEVGGVVG",
            "EGVGVGVGEVEEEVEE",
            "EG....GGGV....EV",
            "EE....EEVG....GV",
            "EG....EGEE....GG",
            "VV....EEEV....EV",
            "EGGEEG....GEVEEE",
            "EGEEGV....GEGGEG",
            "GEEE........GGEE",
            "VEGE........VEEE",
            "EGGG........GGGG",
            "GEVG........EEGG",
            "EVEV..VEGV..VGEV",
            "EEEE..GEEG..GGGE",
        ],
    ),
    'campfire': (
        'Campfire',
        [
            "........R.......",
            ".......RR.......",
            "......RRR...R...",
            "..R...RORR..R...",
            "..RR.RROORR.RR..",
            "..RRRROOOORRRR..",
            "...RROOYYOORRR..",
            "...RROYYYYOORR..",
            "....ROYYYYYOR...",
            "....ROYYYYYOR...",
            ".....OOYYYOO....",
            "TT....OOOO....DD",
            ".TTT........DDD.",
            "...TTTT..DDDD...",
            ".....DDTTTT.....",
            "...DDDD..TTTT...",
        ],
    ),
}

# Idle screen shown between spins (WLED preset): PUSH / ME.
IDLE_ART: list[str] = [
    "................",
    "................",
    "###.#.#.###.#.#.",
    "#.#.#.#.#...#.#.",
    "###.#.#.###.###.",
    "#...#.#...#.#.#.",
    "#...###.###.#.#.",
    "................",
    "................",
    "....R.R.RRR.....",
    "....RRR.R.......",
    "....RRR.RR......",
    "....R.R.R.......",
    "....R.R.RRR.....",
    "................",
    "................",
]
IDLE_PALETTE = {'.': (0, 0, 0), '#': (255, 255, 255), 'R': (220, 0, 0)}


# Pictures whose flames flicker while they are held on screen.
FLICKER: set[str] = {"campfire"}
FLICKER_FPS = 10
_FLAME = "RYO"
_HOTTER = {"R": "O", "O": "Y", "Y": "Y"}
_COOLER = {"R": "R", "O": "R", "Y": "O"}


def flicker(art: list[str], rnd: random.Random) -> list[str]:
    """One flicker frame: each flame column reaches a row higher or lower, and colours shift a shade."""
    out = [list(row) for row in art]
    for x in range(len(art[0])):
        shift = rnd.choice((-1, 0, 0, 1))  # -1 = taller, 1 = shorter
        if shift:
            for y in range(len(art)):
                src = y + shift
                if 0 <= src < len(art) and art[y][x] in _FLAME + "." and art[src][x] in _FLAME + ".":
                    out[y][x] = art[src][x]
    for row in out:
        for x, ch in enumerate(row):
            if ch in _FLAME and rnd.random() < 0.2:
                row[x] = (_HOTTER if rnd.random() < 0.5 else _COOLER)[ch]
    return ["".join(row) for row in out]


def render(art: list[str], brightness: float, palette: dict | None = None) -> bytes:
    """Return 16x16 RGB bytes (row-major) for a letter grid, scaled by brightness 0-1."""
    pal = palette or PALETTE
    px = bytearray()
    for y, row in enumerate(art):
        for x, ch in enumerate(row):
            if ch == "#" and pal is PALETTE:
                ch = "R" if ((x + y) // 2) % 2 else "W"
            px.extend(round(c * brightness) for c in pal[ch])
    return bytes(px)
