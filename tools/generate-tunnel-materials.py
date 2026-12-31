#!/usr/bin/env python3
"""Build what the insides of tunnels are covered with: the cast concrete of a vault, wall panels, and grey steel.

    tools/generate-tunnel-materials.py [name...]

Each is an `.aztexture` of 1024 x 1024 texels (the steel 512), with colour, normal, and roughness, occlusion, height and
metal. All have a direction: across a picture is along the tunnel, and down it is down the wall, as water runs. `panel`
is a wall of [WALL] metres from its foot to its top: what the wheels throw up is at the bottom of it.
"""

import importlib.util
import math
from multiprocessing import Pool
from pathlib import Path
import random
import sys

TOOLS = Path(__file__).resolve().parent

# The noises and the way a picture is written are those of the decals, at twice their size.
spec = importlib.util.spec_from_file_location("decals", TOOLS / "generate-decals.py")
decals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decals)
decals.OUT = TOOLS.parent / "materials" / "tunnels" / "Textures" / "Tunnels"
decals.SIZE = SIZE = 1024

Picture, layers, smooth, blend, clamp = decals.Picture, decals.layers, decals.smooth, decals.blend, decals.clamp

# How many metres a picture covers, along and up: the vault's concrete, the panels, the steel.
VAULT = 6.0
PANELS = 6.0
WALL = 3.0


def covering(color, roughness):
    picture = Picture(color, roughness)
    picture.cover = [1.0] * (SIZE * SIZE)
    return picture


def dots(rng, count, low, high):
    """How deep in one of [count] round holes each texel is, 0 to 1, of [low] to [high] texels across."""
    deep = [0.0] * (SIZE * SIZE)
    for _ in range(count):
        x, y = rng.random() * SIZE, rng.random() * SIZE
        radius = low + (high - low) * rng.random() ** 3
        stretch = 0.7 + 0.6 * rng.random()
        for dy in range(-math.ceil(radius / stretch), math.ceil(radius / stretch) + 1):
            for dx in range(-math.ceil(radius * stretch) - 1, math.ceil(radius * stretch) + 2):
                px, py = math.floor(x) + dx, math.floor(y) + dy
                away = math.hypot((px + 0.5 - x) / stretch, (py + 0.5 - y) * stretch) / radius
                if away < 1:
                    at = py % SIZE * SIZE + px % SIZE
                    deep[at] = max(deep[at], 1 - away * away)
    return deep


def streaks(rng, count, longest, widest, rows=0):
    """Water that ran down from [count] places, some of them edges [rows] apart, and is lost at its foot."""
    marks = [0.0] * (SIZE * SIZE)
    for _ in range(count):
        x, top = rng.random() * SIZE, rng.randrange(SIZE)
        if rows and rng.random() < 0.8:
            top = int(rng.randrange(rows) * SIZE / rows)
        long = int(longest * (0.25 + 0.75 * rng.random()))
        wide = widest * (0.3 + 0.7 * rng.random())
        strong = 0.35 + 0.65 * rng.random()
        for step in range(long):
            part = step / long
            x += (rng.random() - 0.5) * 0.5
            half = wide * (1 - 0.65 * part)
            here = strong * smooth(0, 0.12, part) * (1 - part) ** 0.8
            row = (top + step) % SIZE * SIZE
            for dx in range(-math.ceil(half), math.ceil(half) + 1):
                fade = 1 - abs(dx + math.floor(x) + 0.5 - x) / (half + 0.5)
                if fade > 0:
                    at = row + (math.floor(x) + dx) % SIZE
                    marks[at] = max(marks[at], here * min(1.0, fade * 1.7))
    return marks


def off_line(value, every):
    """How far a place is from the nearest line of a row that is [every] apart."""
    return abs((value / every + 0.5) % 1.0 - 0.5) * every


def lining(rng):
    """Concrete cast against steel forms: smooth, pored, grey in broad stains, with lime where water came through."""
    picture = covering((138, 134, 126), 0.8)
    broad = layers(rng, (3, 0.4), (6, 0.35), (13, 0.25))
    lifts = layers(rng, (2, 9, 0.5), (4, 23, 0.5))
    clouds = layers(rng, (9, 0.4), (23, 0.35), (51, 0.25))
    grain = layers(rng, (170, 0.45), (330, 0.55))
    holes = dots(rng, 4200, 0.6, 2.9)
    wet = streaks(rng, 120, SIZE * 0.55, 9, 5)
    lime = streaks(rng, 46, SIZE * 0.32, 5, 5)
    texel = VAULT / SIZE
    for y in range(SIZE):
        for x in range(SIZE):
            i = y * SIZE + x
            u, v = (x + 0.5) * texel, (y + 0.5) * texel
            # Forms of 1.5 by 1.2 metres: each left its edge, a little proud, and its own tone.
            across, down = off_line(u, 1.5), off_line(v, 1.2)
            seam = max(smooth(0.011, 0.004, across), smooth(0.011, 0.004, down))
            form = (math.floor(u / 1.5) * 37 + math.floor(v / 1.2) * 17) % 11 / 10 - 0.5
            # Where a form was tied: a plug, four to each.
            tx, ty = abs(across - 0.32), abs(down - 0.28)
            plug = math.hypot(tx, ty)
            sunk = smooth(0.032, 0.026, plug)
            rim = smooth(0.009, 0.003, abs(plug - 0.031))
            tone = clamp(0.6 + (broad[i] - 0.5) * 0.85 + (lifts[i] - 0.5) * 0.6 + (clouds[i] - 0.5) * 0.8 + form * 0.3)
            color = blend((116, 113, 106), (188, 184, 175), tone)
            color = tuple(c * (0.93 + 0.14 * grain[i]) for c in color)
            color = blend(color, (58, 54, 48), clamp(wet[i] * 0.5))
            color = blend(color, (206, 203, 194), clamp(lime[i] * 0.75 * (0.55 + 0.7 * clouds[i])))
            color = blend(color, (62, 60, 56), holes[i] * 0.72)
            color = blend(color, (88, 85, 79), sunk * 0.35 + rim * 0.55)
            picture.color[i] = blend(color, (112, 108, 101), seam * 0.6)
            picture.height[i] = (grain[i] * 0.55 + clouds[i] * 1.4 + broad[i] * 2.0 - holes[i] * 3.2 + seam * 1.3
                                 - sunk * 1.6 - rim * 1.0 + lime[i] * 0.9)
            picture.occlusion[i] = 1 - 0.6 * holes[i] - 0.25 * rim
            picture.roughness[i] = clamp(0.8 + 0.1 * grain[i] - 0.3 * wet[i] + 0.08 * lime[i])
    return picture


def panel(rng):
    """Enamelled panels of 1.5 by 1 metre, three high: washed now and then, sooty, sprayed from below, scratched."""
    picture = covering((214, 214, 206), 0.3)
    dust = layers(rng, (5, 0.35), (17, 0.35), (47, 0.3))
    film = layers(rng, (7, 3, 0.5), (29, 7, 0.5))
    specks = dots(rng, 2600, 0.6, 1.9)
    washed = streaks(rng, 260, SIZE * 0.42, 7, 3)
    grain = layers(rng, (260, 1.0))
    scratch = [0.0] * (SIZE * SIZE)
    for _ in range(60):
        x, y = rng.random() * SIZE, SIZE * (0.35 + 0.6 * rng.random())
        way, long = (rng.random() - 0.5) * 0.5, rng.randrange(20, 190)
        for step in range(long):
            at = math.floor(y + math.sin(way) * step) % SIZE * SIZE + math.floor(x + math.cos(way) * step) % SIZE
            scratch[at] = max(scratch[at], 0.4 + 0.6 * math.sin(step / long * math.pi))
    for y in range(SIZE):
        high = WALL * (1 - (y + 0.5) / SIZE)
        for x in range(SIZE):
            i = y * SIZE + x
            u = (x + 0.5) * PANELS / SIZE
            across, down = off_line(u, 1.5), off_line(high, 1.0)
            # A gap of 12 mm between panels, whose edges are folded back.
            gap = smooth(0.010, 0.005, min(across, down))
            edge = smooth(0.030, 0.010, min(across, down))
            # A screw a hand from each corner, and rust that ran from some of them.
            screw = math.hypot(across - 0.09, down - 0.09)
            head = smooth(0.0135, 0.0105, screw)
            around = smooth(0.021, 0.013, screw) - head
            sheet = (math.floor(u / 1.5) * 29 + math.floor(high) * 13) % 7 / 6
            color = blend((218, 219, 212), (238, 238, 231), clamp(sheet * 0.6 + dust[i] * 0.4))
            soot = clamp((film[i] - 0.38) * 1.1 + 0.16)
            spray = smooth(1.15, 0.05, high + (dust[i] - 0.5) * 0.9) * (0.62 + 0.38 * film[i])
            color = blend(color, (120, 116, 106), clamp(soot * 0.3 + washed[i] * 0.34))
            color = blend(color, (74, 68, 59), clamp(spray * 0.8))
            color = blend(color, (52, 48, 42), clamp(specks[i] * (0.15 + 0.85 * spray)))
            color = blend(color, (150, 150, 146), scratch[i] * 0.5)
            color = blend(color, (100, 97, 90), edge * 0.45 + around * 0.6)
            color = blend(color, (138, 138, 136), head)
            picture.color[i] = blend(color, (18, 18, 17), gap)
            picture.height[i] = -gap * 5 - edge * 1.4 + head * 2.2 - around * 0.6 + spray * grain[i] * 0.9 - scratch[i] * 0.5
            picture.occlusion[i] = 1 - 0.85 * gap - 0.2 * edge
            picture.roughness[i] = clamp(0.2 + 0.2 * soot + 0.55 * spray + 0.22 * washed[i] + 0.3 * gap + 0.2 * scratch[i])
    return picture


def steel(rng):
    """Sheet steel, painted grey over zinc: brushed along, with dust that lies and drips that ran."""
    picture = covering((150, 154, 157), 0.42)
    broad = layers(rng, (4, 0.5), (11, 0.5))
    dust = layers(rng, (19, 0.4), (43, 0.6))
    brushed = layers(rng, (6, 260, 0.6), (15, 400, 0.4))
    grain = layers(rng, (300, 1.0))
    drips = streaks(rng, 90, SIZE * 0.3, 4)
    chips = dots(rng, 520, 0.8, 5.5)
    for i in range(SIZE * SIZE):
        worn = chips[i] if broad[i] > 0.52 else 0.0
        chip = smooth(0.25, 0.5, worn)
        color = blend((136, 141, 145), (170, 174, 176), clamp(broad[i] * 0.7 + brushed[i] * 0.4 - 0.05))
        color = blend(color, (110, 107, 99), clamp((dust[i] - 0.42) * 1.7) * 0.38)
        color = blend(color, (86, 80, 71), drips[i] * 0.5)
        picture.color[i] = blend(color, (112, 82, 58), chip * 0.75)
        picture.height[i] = brushed[i] * 0.7 + grain[i] * 0.35 - chip * 1.2 + dust[i] * 0.3
        picture.occlusion[i] = 1 - 0.2 * chip
        picture.roughness[i] = clamp(0.34 + 0.12 * brushed[i] + 0.3 * clamp((dust[i] - 0.42) * 1.7) + 0.4 * chip)
    return picture


# The picture, and how many texels it is across.
SETS = {"lining": (lining, 1024), "panel": (panel, 1024), "steel": (steel, 512)}


def make(name):
    global SIZE
    build, SIZE = SETS[name]
    decals.SIZE = SIZE
    build(random.Random(name)).write(name)
    return name


if __name__ == "__main__":
    with Pool(3) as pool:
        for made in pool.imap_unordered(make, sys.argv[1:] or SETS):
            print(made)
