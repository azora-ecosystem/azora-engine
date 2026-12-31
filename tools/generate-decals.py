#!/usr/bin/env python3
"""Build the engine's decals: dirt, cracks, oil, tyre marks, leaves and the paint of roads, each a texture set.

    tools/generate-decals.py [name...]

A set is an `.aztexture` of 512 x 512 texels: colour (sRGB) with what it covers, normal, and roughness, occlusion,
height and metal. The foot of a picture is at the bottom: +z of a decal's box, where whoever follows a line comes from.

The sets of paint that wears (`paint-coat`, `paint-bicycle`, `paint-walker`, `paint-arrow` and the `paint-turn-*`) are
white, for a mark to colour, and whole. Instead of occlusion they say how long each texel lasts, 0 to 1, as many of one
value as of any other: worn to a third, a mark has lost the third of its texels that last least.
"""

import math
from multiprocessing import Pool
from pathlib import Path
import random
import struct
import sys

SIZE = 512
OUT = Path(__file__).resolve().parents[1] / "materials" / "decals" / "Textures" / "Decals"


def clamp(value, low=0.0, high=1.0):
    return low if value < low else high if value > high else value


def smooth(low, high, value):
    t = clamp((value - low) / (high - low))
    return t * t * (3 - 2 * t)


def mix(a, b, t):
    return a + (b - a) * t


def blend(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def noise(cells, rng, down=None):
    """Smooth random values, 0 to 1, that fit together at the edges: `cells` across and `down` cells down."""
    down = down or cells
    grid = [[rng.random() for _ in range(cells)] for _ in range(down)]

    def along(count):
        steps = []
        for pixel in range(SIZE):
            at = (pixel + 0.5) * count / SIZE
            cell = int(at)
            part = at - cell
            steps.append((cell % count, (cell + 1) % count, part * part * (3 - 2 * part)))
        return steps

    across = along(cells)
    values = []
    for y0, y1, ty in along(down):
        top, bottom = grid[y0], grid[y1]
        for x0, x1, tx in across:
            a = top[x0] + (top[x1] - top[x0]) * tx
            values.append(a + (bottom[x0] + (bottom[x1] - bottom[x0]) * tx - a) * ty)
    return values


def layers(rng, *parts):
    """A sum of noises, each (cells, weight), or (across, down, weight), bent so that no grid shows in it."""
    total = [0.0] * (SIZE * SIZE)
    whole = sum(part[-1] for part in parts)
    for part in parts:
        one = noise(part[0], rng, part[1] if len(part) == 3 else None)
        weight = part[-1] / whole
        cells = part[:-1]
        if max(cells) > 6:
            one = bent(one, rng, cells[0], cells[-1])
        total = [a + b * weight for a, b in zip(total, one)]
    return total


def bent(values, rng, cells, down):
    """The same noise read a little beside each texel, by up to a cell."""
    calm = max(3, cells // 2), max(3, down // 2)
    aside, along = noise(calm[0], rng, calm[1]), noise(calm[0], rng, calm[1])
    wide, tall = SIZE / cells * 2.2, SIZE / down * 2.2
    moved = []
    for y in range(SIZE):
        row = y * SIZE
        for x in range(SIZE):
            fx, fy = x + (aside[row + x] - 0.5) * wide, y + (along[row + x] - 0.5) * tall
            x0, y0 = math.floor(fx), math.floor(fy)
            tx, ty = fx - x0, fy - y0
            a, b = y0 % SIZE * SIZE, (y0 + 1) % SIZE * SIZE
            left, right = x0 % SIZE, (x0 + 1) % SIZE
            top = values[a + left] + (values[a + right] - values[a + left]) * tx
            low = values[b + left] + (values[b + right] - values[b + left]) * tx
            moved.append(top + (low - top) * ty)
    return moved


class Picture:
    """What is being painted: by texel its colour, cover, roughness, occlusion and height (in texels)."""

    def __init__(self, color, roughness=0.9):
        count = SIZE * SIZE
        self.color = [color] * count
        self.cover = [0.0] * count
        self.roughness = [roughness] * count
        self.occlusion = [1.0] * count
        self.height = [0.0] * count

    def write(self, name):
        base, normal, surface = bytearray(), bytearray(), bytearray()

        def byte(value):
            return min(255, max(0, round(value * 255)))

        height = self.height
        for i in range(SIZE * SIZE):
            x, y = i % SIZE, i // SIZE
            right = height[y * SIZE + (x + 1) % SIZE] - height[y * SIZE + (x - 1) % SIZE]
            below = height[(y + 1) % SIZE * SIZE + x] - height[(y - 1) % SIZE * SIZE + x]
            nx, ny = -right * 0.5, -below * 0.5
            long = math.sqrt(nx * nx + ny * ny + 1)
            base += bytes((*(byte(c / 255) for c in self.color[i]), byte(self.cover[i])))
            normal += bytes((byte(nx / long * 0.5 + 0.5), byte(ny / long * 0.5 + 0.5), byte(1 / long * 0.5 + 0.5), 255))
            surface += bytes((byte(self.roughness[i]), byte(self.occlusion[i]), byte(0.5 + height[i] * 0.05), 0))
        file = OUT / name / "surface.aztexture"
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes(b"AZTX" + struct.pack("<ii", SIZE, SIZE) + base + normal + surface)


def middle(i):
    """A texel's place, -1 to 1 each way."""
    return (i % SIZE + 0.5) / SIZE * 2 - 1, (i // SIZE + 0.5) / SIZE * 2 - 1


def dirt(rng):
    """Dried mud and dust, thick where it gathered and thin at its ragged edge."""
    picture = Picture((104, 88, 68), 0.96)
    broad = layers(rng, (4, 0.4), (9, 0.3), (21, 0.2), (45, 0.1))
    fine = layers(rng, (60, 0.3), (130, 0.4), (230, 0.3))
    for i in range(SIZE * SIZE):
        x, y = middle(i)
        away = math.hypot(x, y)
        body = broad[i] * 1.7 + (fine[i] - 0.5) * 0.45 - 0.42 - away * 0.62
        thick = smooth(-0.10, 0.34, body) * smooth(1.0, 0.75, away)
        crumb = smooth(0.60, 0.72, fine[i]) * smooth(-0.34, 0.0, body) * smooth(1.0, 0.8, away)
        picture.cover[i] = clamp(thick * (0.72 + 0.4 * fine[i]) + crumb * 0.45) * 0.94
        picture.color[i] = blend((70, 59, 47), (133, 118, 97), clamp(broad[i] * 0.55 + fine[i] * 0.6 - 0.12))
        picture.height[i] = thick * 1.6 + fine[i] * 2.2 * thick
        picture.occlusion[i] = 0.75 + 0.25 * fine[i]
    return picture


def crack_lines(rng):
    """One crack across the picture with branches: pieces (x0, y0, x1, y1, width) in texels."""
    pieces = []

    def walk(x, y, way, length, width, depth):
        gone = 0.0
        turn = 0.0
        while gone < length and width > 0.35:
            step = rng.uniform(5, 13)
            turn = turn * 0.45 + rng.gauss(0, 0.42)
            nx, ny = x + math.cos(way + turn) * step, y + math.sin(way + turn) * step
            if not (14 < nx < SIZE - 14 and 14 < ny < SIZE - 14):
                return
            now = width * (1 - 0.75 * gone / length) * rng.uniform(0.6, 1.35)
            pieces.append((x, y, nx, ny, now))
            if depth < 3 and rng.random() < (0.11 if depth == 0 else 0.07):
                walk(nx, ny, way + rng.choice((-1, 1)) * rng.uniform(0.5, 1.25), length * rng.uniform(0.2, 0.5),
                     now * 0.72, depth + 1)
            x, y = nx, ny
            gone += step

    walk(18, SIZE * 0.55, -0.08, SIZE * 1.25, 3.0, 0)
    walk(SIZE * 0.52, SIZE * 0.5, 1.35, SIZE * 0.5, 2.0, 1)
    return pieces


def distances(pieces, reach):
    """By texel: how far beyond the edge of the nearest piece it is, up to `reach`."""
    away = [reach] * (SIZE * SIZE)
    for x0, y0, x1, y1, width in pieces:
        dx, dy = x1 - x0, y1 - y0
        long = dx * dx + dy * dy or 1.0
        span = reach + width
        for y in range(max(0, int(min(y0, y1) - span)), min(SIZE, int(max(y0, y1) + span) + 1)):
            for x in range(max(0, int(min(x0, x1) - span)), min(SIZE, int(max(x0, x1) + span) + 1)):
                t = clamp(((x - x0) * dx + (y - y0) * dy) / long)
                off = math.hypot(x - x0 - dx * t, y - y0 - dy * t) - width * 0.5
                if off < away[y * SIZE + x]:
                    away[y * SIZE + x] = off
    return away


def crumbled(picture, away, rng, seen=None):
    """A crack where `away` is below 0: open and dark, its rim worn paler."""
    grain = layers(rng, (90, 0.5), (200, 0.5))
    for i, off in enumerate(away):
        off += (grain[i] - 0.5) * 1.6
        shown = 1.0 if seen is None else seen[i]
        open_ = smooth(0.9, -0.5, off) * shown
        rim = smooth(6.0, 0.6, off) * (1 - open_) * shown
        picture.cover[i] = clamp(open_ * 0.96 + rim * 0.30 * (0.4 + grain[i]))
        picture.color[i] = blend((132, 127, 120), (20, 19, 18), smooth(0.05, 0.55, open_))
        picture.occlusion[i] = 1 - 0.75 * open_
        picture.height[i] = -3.2 * smooth(2.0, -1.0, off) * shown
    return picture


def cracks(rng):
    return crumbled(Picture((40, 38, 36), 0.97), distances(crack_lines(rng), 8.0), rng)


def cracks_net(rng):
    """Where a surface is worn out: a net of cracks, close in the middle and open at the edge."""
    count = 11
    points = [[(rng.random(), rng.random()) for _ in range(count)] for _ in range(count)]
    warp_x, warp_y = layers(rng, (14, 0.6), (40, 0.4)), layers(rng, (14, 0.6), (40, 0.4))
    rough = layers(rng, (5, 0.6), (13, 0.4))
    away, seen = [], []
    for i in range(SIZE * SIZE):
        x, y = middle(i)
        px = (x * 0.5 + 0.5) * count + (warp_x[i] - 0.5) * 0.7
        py = (y * 0.5 + 0.5) * count + (warp_y[i] - 0.5) * 0.7
        cx, cy = math.floor(px), math.floor(py)
        first = second = 9.0
        for gy in (cy - 1, cy, cy + 1):
            for gx in (cx - 1, cx, cx + 1):
                ox, oy = points[gy % count][gx % count]
                d = math.hypot(gx + ox - px, gy + oy - py)
                if d < first:
                    first, second = d, first
                elif d < second:
                    second = d
        body = 1.12 - math.hypot(x, y) + (rough[i] - 0.5) * 0.9
        away.append((second - first) * SIZE / count * 0.5 - 0.35 - 1.1 * smooth(0.2, 0.9, body))
        seen.append(smooth(0.16, 0.42, body) * smooth(1.0, 0.9, max(abs(x), abs(y))))
    return crumbled(Picture((40, 38, 36), 0.97), away, rng, seen)


def oil(rng):
    """What dripped from a parked car: a dark, still shining middle, soaked in around it, and single drops."""
    picture = Picture((21, 18, 16), 0.5)
    edge = layers(rng, (5, 0.5), (12, 0.3), (30, 0.2))
    grain = layers(rng, (70, 0.5), (170, 0.5))
    drops = [(0.0, 0.05, 0.50), (0.24, -0.2, 0.30), (-0.27, 0.22, 0.26)]
    for _ in range(26):
        way, far = rng.uniform(0, math.tau), rng.uniform(0.45, 0.9)
        drops.append((math.cos(way) * far, math.sin(way) * far, rng.uniform(0.012, 0.055)))
    for i in range(SIZE * SIZE):
        x, y = middle(i)
        body = -9.0
        for ox, oy, size in drops:
            body = max(body, (size - math.hypot(x - ox, y - oy)) / max(size, 0.12))
        body += (edge[i] - 0.5) * 0.75
        soaked = smooth(0.0, 0.55, body)
        wet = smooth(0.42, 0.72, body)
        picture.cover[i] = clamp(soaked * 0.62 + wet * 0.3) * (0.82 + 0.18 * grain[i])
        picture.color[i] = blend((40, 34, 29), (13, 12, 12), wet)
        picture.roughness[i] = mix(0.72, 0.2 + 0.18 * grain[i], wet)
        picture.height[i] = grain[i] * 0.7 * (1 - wet)
    return picture


def tyre_marks(rng):
    """Rubber left by one tyre that slid: darkest at its shoulders, streaked along its way, worn off at both ends."""
    picture = Picture((24, 23, 23), 0.78)
    streaks = layers(rng, (46, 3, 0.5), (120, 4, 0.5))
    patches = layers(rng, (4, 9, 0.4), (9, 26, 0.35), (40, 70, 0.25))
    grain = layers(rng, (110, 0.4), (220, 0.6))
    for i in range(SIZE * SIZE):
        x, y = middle(i)
        side = abs(x)
        band = smooth(0.92, 0.80, side + (patches[i] - 0.5) * 0.10)
        grooves = 1.0
        for groove in (0.0, 0.40):
            grooves *= 1 - 0.72 * smooth(0.055, 0.03, abs(side - groove))
        shoulder = 0.62 + 0.38 * smooth(0.45, 0.8, side)
        ends = smooth(1.0, 0.45, abs(y) + (streaks[i] - 0.5) * 0.45)
        held = smooth(0.16, 0.62, streaks[i] * 0.6 + patches[i] * 0.55 - 0.05)
        # Only the tops of the stones take the rubber.
        picture.cover[i] = clamp(band * grooves * shoulder * ends * held * (0.55 + 0.75 * grain[i])) * 0.86
        picture.height[i] = grain[i] * 0.5
    return picture


def tyre_slide(rng):
    """Rubber of a tyre that goes on sliding: as [tyre_marks], without ends, so that one picture follows on another."""
    picture = Picture((21, 20, 20), 0.74)
    streaks = layers(rng, (46, 2, 0.5), (120, 3, 0.5))
    patches = layers(rng, (5, 3, 0.5), (24, 40, 0.5))
    grain = layers(rng, (110, 0.4), (220, 0.6))
    for i in range(SIZE * SIZE):
        side = abs(middle(i)[0])
        band = smooth(0.95, 0.74, side + (patches[i] - 0.5) * 0.08)
        shoulder = 0.72 + 0.28 * smooth(0.45, 0.8, side)
        held = 0.55 + 0.45 * smooth(0.25, 0.65, streaks[i] * 0.7 + patches[i] * 0.3)
        picture.cover[i] = clamp(band * shoulder * held * (0.62 + 0.55 * grain[i])) * 0.9
        picture.height[i] = grain[i] * 0.3
    return picture


LEAF_COLORS = ((146, 103, 52), (158, 124, 66), (122, 74, 42), (102, 70, 46), (128, 62, 40), (108, 98, 56), (84, 60, 43),
               (118, 88, 54))


def leaves(rng):
    """Fallen leaves, one over the other, each with its veins, its curl and its shadow."""
    picture = Picture((92, 62, 36), 0.82)
    for number in range(46):
        far = rng.random() ** 0.62 * 0.80
        way = rng.uniform(0, math.tau)
        cx = SIZE * (0.5 + 0.5 * far * math.cos(way))
        cy = SIZE * (0.5 + 0.5 * far * math.sin(way))
        long = rng.uniform(46, 78)
        wide = long * rng.uniform(0.30, 0.42)
        turn = rng.uniform(0, math.tau)
        c, s = math.cos(turn), math.sin(turn)
        color = LEAF_COLORS[rng.randrange(len(LEAF_COLORS))]
        light = rng.uniform(0.70, 1.12)
        bend, curl, phase = rng.uniform(-0.16, 0.16), rng.uniform(1.2, 3.4), rng.uniform(0, 6)
        reach = int(long * 0.75) + 8

        def leaf(px, py):
            """How far inside the leaf a texel is, along it (0 at the stalk, 1 at the tip) and across (-1 to 1)."""
            along = (px * c + py * s) / long + 0.5
            across = (-px * s + py * c) / wide - bend * math.sin(math.pi * clamp(along)) * 2
            if along < 0.0 or along > 1.0:
                return -1.0, along, across
            half = math.sin(math.pi * along ** 0.82) ** 0.85 * (1 - 0.28 * along)
            half *= 1 + 0.07 * math.sin(along * 58 + phase)
            return half - abs(across), along, across / max(half, 0.05)

        for y in range(max(2, int(cy) - reach), min(SIZE - 2, int(cy) + reach)):
            for x in range(max(2, int(cx) - reach), min(SIZE - 2, int(cx) + reach)):
                i = y * SIZE + x
                shade = smooth(-0.22, 0.22, leaf(x - cx - 4, y - cy - 5)[0]) * 0.42
                if shade > 0.0:
                    left = 1 - shade
                    now = picture.cover[i] * left + shade
                    picture.color[i] = blend(picture.color[i], (16, 13, 10), shade / max(now, 0.01))
                    picture.cover[i] = now
                    picture.occlusion[i] *= 1 - 0.4 * shade
                inside, along, across = leaf(x - cx, y - cy)
                seen = smooth(0.0, 0.07, inside)
                # The stalk.
                px, py = x - cx, y - cy
                stalk = -(px * c + py * s) - long * 0.5
                if -3 < stalk < long * 0.24:
                    seen = max(seen, smooth(1.7, 0.7, abs(-px * s + py * c - stalk * bend * 1.5)))
                if seen <= 0.0:
                    continue
                rib = smooth(0.075, 0.02, abs(across))
                veins = smooth(0.80, 0.97, math.sin((along * 9.5 - abs(across) * 1.9) * math.tau) * 0.5 + 0.5)
                blotch = 0.5 + 0.5 * math.sin(px * 0.21 + phase) * math.sin(py * 0.17 + phase * 2)
                tone = light * (0.86 + 0.2 * blotch) * (1 - 0.18 * smooth(0.55, 1.0, abs(across)))
                painted = tuple(clamp(v * tone, 0, 255) for v in color)
                painted = blend(painted, (176, 150, 104), 0.34 * rib + 0.10 * veins * (1 - rib))
                picture.color[i] = blend(picture.color[i], painted, seen)
                picture.cover[i] = picture.cover[i] * (1 - seen) + seen
                picture.occlusion[i] = mix(picture.occlusion[i], 0.95, seen)
                picture.roughness[i] = 0.62 + 0.16 * blotch
                rise = (3.0 + number * 0.02 + curl * across * across * 2.2 + 1.1 * math.sin(along * 5 + phase)
                        - 0.9 * rib - 0.5 * veins)
                picture.height[i] = mix(picture.height[i], rise, seen)
    return picture


def paint(rng, color, shape):
    """Road paint worn by wheels where `shape`, a texel's distance inside the painted part in texels, is above 0."""
    picture = Picture(color, 0.62)
    broad = layers(rng, (3, 0.4), (8, 0.35), (19, 0.25))
    stones = layers(rng, (80, 0.3), (130, 0.4), (210, 0.3))
    scuffs = layers(rng, (60, 4, 0.5), (24, 6, 0.5))
    fissures = distances(crack_lines(rng), 3.0)
    dull = tuple(v * 0.66 for v in color)
    for i in range(SIZE * SIZE):
        inside = shape(i % SIZE + 0.5, i // SIZE + 0.5) + (stones[i] - 0.5) * 5.0 + (broad[i] - 0.5) * 3.0
        # Paint goes first from the tops of the stones, most where many wheels ran.
        worn = smooth(0.58, 0.74, stones[i] * 0.68 + broad[i] * 0.42)
        chipped = smooth(0.66, 0.71, broad[i] * 0.66 + stones[i] * 0.42)
        whole = smooth(-0.8, 1.2, inside)
        picture.cover[i] = whole * (1 - 0.72 * worn) * (1 - 0.92 * chipped) * (1 - 0.7 * smooth(0.7, -0.4, fissures[i]))
        soot = smooth(0.35, 0.8, scuffs[i]) * 0.55 + (1 - stones[i]) * 0.22
        picture.color[i] = blend(color, dull, clamp(soot))
        picture.roughness[i] = 0.5 + 0.28 * stones[i]
        picture.height[i] = stones[i] * 1.8 + 0.6 * whole
        picture.occlusion[i] = 0.86 + 0.14 * stones[i]
    return picture


def cell_edges(rng, count):
    """By texel: how far from the border between two of `count` by `count` cells it is, in texels; fits at the edges."""
    points = [[(rng.random(), rng.random()) for _ in range(count)] for _ in range(count)]
    warp_x, warp_y = layers(rng, (14, 0.6), (40, 0.4)), layers(rng, (14, 0.6), (40, 0.4))
    away = []
    for i in range(SIZE * SIZE):
        px = (i % SIZE + 0.5) / SIZE * count + (warp_x[i] - 0.5) * 0.7
        py = (i // SIZE + 0.5) / SIZE * count + (warp_y[i] - 0.5) * 0.7
        cx, cy = math.floor(px), math.floor(py)
        first = second = 9.0
        for gy in (cy - 1, cy, cy + 1):
            for gx in (cx - 1, cx, cx + 1):
                ox, oy = points[gy % count][gx % count]
                d = math.hypot(gx + ox - px, gy + oy - py)
                if d < first:
                    first, second = d, first
                elif d < second:
                    second = d
        away.append((second - first) * SIZE / count * 0.5)
    return away


def ranked(values):
    """The same order in even steps from 0 to 1."""
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    for rank, i in enumerate(order):
        ranks[i] = (rank + 0.5) / len(values)
    return ranks


def wearing(rng, shape, driven=True):
    """
    White paint, whole where `shape`, a texel's distance inside the painted part in texels, is above 0. Soot is drawn out
    the way one drives over it, from the foot of the picture to its top; not `driven`, it lies in blots that point
    nowhere, for a picture that may be seen from any side.
    """
    picture = Picture(WHITE, 0.62)
    broad = layers(rng, (3, 0.45), (7, 0.35), (17, 0.2))
    stones = layers(rng, (60, 0.25), (110, 0.4), (200, 0.35))
    scuffs = layers(rng, (60, 4, 0.5), (24, 6, 0.5)) if driven else layers(rng, (9, 0.4), (23, 0.35), (60, 0.25))
    fissures = cell_edges(rng, 15)
    dull = tuple(v * 0.7 for v in WHITE)
    # Paint goes first along its fine cracks and from the tops of the stones, most where many wheels ran.
    lasts = ranked([(1 - stones[i]) * 0.55 + (1 - broad[i]) * 0.62 - 0.34 * smooth(2.2, 0.2, fissures[i])
                    for i in range(SIZE * SIZE)])
    for i in range(SIZE * SIZE):
        inside = shape(i % SIZE + 0.5, i // SIZE + 0.5) + (stones[i] - 0.5) * 2.5
        whole = smooth(-1.0, 1.0, inside)
        picture.cover[i] = whole
        soot = smooth(0.35, 0.8, scuffs[i]) * 0.5 + (1 - stones[i]) * 0.2
        picture.color[i] = blend(WHITE, dull, clamp(soot))
        picture.roughness[i] = 0.5 + 0.28 * stones[i]
        picture.height[i] = stones[i] * 1.8 + 0.6 * whole
        picture.occlusion[i] = lasts[i]
    return picture


WHITE = (226, 225, 218)
YELLOW = (222, 168, 38)


def strip(x, y):
    """The whole picture, its two long sides a little ragged."""
    return min(x, SIZE - x) - 5


def bar(x, y):
    """One bar of a crossing, as wide as the gap beside it."""
    return min(x - SIZE * 0.25, SIZE * 0.75 - x)


def within(points):
    """The distance inside a shape with corners `points`, -1 to 1 each way."""
    corners = [((x + 1) * SIZE / 2, (y + 1) * SIZE / 2) for x, y in points]

    def inside(x, y):
        least, odd = 1e9, False
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
            dx, dy = x1 - x0, y1 - y0
            t = clamp(((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy))
            least = min(least, math.hypot(x - x0 - dx * t, y - y0 - dy * t))
            if (y0 > y) != (y1 > y) and x < x0 + (y - y0) / dy * dx:
                odd = not odd
        return least if odd else -least

    return inside


# Stretched along the road, as they are painted: a box four times as long as it is wide shows them right.
AHEAD = ((0.0, -0.96), (0.62, -0.30), (0.17, -0.38), (0.17, 0.96), (-0.17, 0.96), (-0.17, -0.38), (-0.62, -0.30))
RIGHT = ((-0.50, 0.96), (-0.50, -0.42), (-0.40, -0.56), (0.12, -0.62), (0.12, -0.92), (0.94, -0.50), (0.12, -0.08),
         (0.12, -0.38), (-0.10, -0.36), (-0.16, -0.28), (-0.16, 0.96))


def mirrored(points):
    return tuple((-x, y) for x, y in points)


class Sign:
    """A sign of paint in a box `wide` by `long` metres; its middle is (0, 0), and what lies ahead has y below 0."""

    def __init__(self, wide, long):
        self.wide, self.long = wide, long
        self.parts = []

    def stroke(self, points, width):
        """A line through `points`, `width` wide."""
        self.parts += [(*a, *b, width * 0.5) for a, b in zip(points, points[1:])]
        return self

    def ring(self, x, y, across, along, width):
        """An ellipse around (x, y), so far across and along from there to the middle of its line."""
        steps = 40
        return self.stroke([(x + across * math.cos(math.tau * i / steps), y + along * math.sin(math.tau * i / steps))
                            for i in range(steps + 1)], width)

    def inside(self):
        """The distance inside of it, for `wearing`."""
        texel = (self.wide + self.long) * 0.5 / SIZE

        def shape(px, py):
            x, y = (px / SIZE - 0.5) * self.wide, (py / SIZE - 0.5) * self.long
            best = -1.0
            for x0, y0, x1, y1, half in self.parts:
                dx, dy = x1 - x0, y1 - y0
                if min(x0, x1) - half - 0.02 > x or max(x0, x1) + half + 0.02 < x:
                    continue
                t = clamp(((x - x0) * dx + (y - y0) * dy) / max(dx * dx + dy * dy, 1e-9))
                best = max(best, half - math.hypot(x - x0 - dx * t, y - y0 - dy * t))
            return best / texel

        return shape


def bicycle():
    """One seen from its side, upright for whoever rides towards it: 1 m wide and 1.3 m long."""
    sign = Sign(1.0, 1.3)

    def at(x, y):
        """From metres of a real one, its rear wheel on the left, to those of the sign, drawn out along the road."""
        return x * 0.545, 0.585 - y * 1.17

    rear, front, pedals = at(-0.54, 0.345), at(0.54, 0.345), at(-0.10, 0.30)
    saddle, neck, head = at(-0.27, 0.86), at(0.30, 0.76), at(0.27, 0.98)
    seat = at(-0.235, 0.74)
    for hub in (rear, front):
        sign.ring(*hub, 0.165, 0.345, 0.05)
    sign.stroke([rear, pedals, neck, seat, rear], 0.05).stroke([pedals, saddle], 0.05)
    sign.stroke([head, neck, front], 0.05)
    sign.stroke([at(-0.40, 0.875), at(-0.14, 0.875)], 0.07).stroke([head, at(0.44, 0.985)], 0.05)
    sign.stroke([at(-0.17, 0.20), at(-0.02, 0.20)], 0.05).stroke([pedals, at(-0.09, 0.20)], 0.045)
    return sign.inside()


def walker():
    """Somebody who walks, upright for whoever walks towards it: 0.7 m wide and 1.6 m long."""
    sign = Sign(0.7, 1.6)
    sign.stroke([(0.02, -0.62), (0.02, -0.60)], 0.20)
    sign.stroke([(0.0, -0.36), (-0.01, 0.02)], 0.19)
    sign.stroke([(0.06, -0.40), (0.17, -0.14), (0.27, 0.02)], 0.075)
    sign.stroke([(-0.06, -0.40), (-0.17, -0.18), (-0.20, 0.06)], 0.075)
    sign.stroke([(0.03, 0.02), (0.12, 0.34), (0.20, 0.72)], 0.10)
    sign.stroke([(-0.04, 0.02), (-0.08, 0.38), (-0.22, 0.70)], 0.10)
    return sign.inside()


# An arrow for cycles and walkers: right in a box 2.4 times as long as it is wide.
ARROW = ((0.0, -0.97), (0.94, -0.30), (0.33, -0.30), (0.33, 0.97), (-0.33, 0.97), (-0.33, -0.30), (-0.94, -0.30))


def turns(ahead, right, left):
    """The arrow of a lane that leads there: in a box four times as long as it is wide, as [AHEAD]."""
    foot = 0.0 if right == left else -0.30 if right else 0.30
    shapes = []
    if ahead:
        shapes.append(within(((foot, -0.96), (foot + 0.38, -0.44), (foot + 0.13, -0.48), (foot + 0.13, 0.96),
                              (foot - 0.13, 0.96), (foot - 0.13, -0.48), (foot - 0.38, -0.44))))
    # Beside a head for straight on the others branch off lower down.
    down = 0.52 if ahead else 0.0
    for wanted, side in ((right, 1), (left, -1)):
        if not wanted:
            continue
        neck = side * 0.50
        branch = ((foot - side * 0.13, 0.96), (foot - side * 0.13, -0.30 + down), (foot + side * 0.02, -0.46 + down),
                  (neck, -0.56 + down), (neck, -0.86 + down), (side * 0.96, -0.46 + down), (neck, -0.06 + down),
                  (neck, -0.36 + down), (foot + side * 0.20, -0.29 + down), (foot + side * 0.13, -0.22 + down),
                  (foot + side * 0.13, 0.96))
        shapes.append(within(branch))
    return lambda x, y: max(shape(x, y) for shape in shapes)


SETS = {
    "dirt": dirt,
    "cracks": cracks,
    "cracks-net": cracks_net,
    "oil": oil,
    "tyre-marks": tyre_marks,
    "tyre-slide": tyre_slide,
    "leaves": leaves,
    "paint-white": lambda rng: paint(rng, WHITE, strip),
    "paint-yellow": lambda rng: paint(rng, YELLOW, strip),
    "crossing": lambda rng: paint(rng, WHITE, bar),
    "arrow-ahead": lambda rng: paint(rng, WHITE, within(AHEAD)),
    "arrow-right": lambda rng: paint(rng, WHITE, within(RIGHT)),
    "arrow-left": lambda rng: paint(rng, WHITE, within(mirrored(RIGHT))),
    "paint-coat": lambda rng: wearing(rng, lambda x, y: 9.0, driven=False),
    "paint-bicycle": lambda rng: wearing(rng, bicycle()),
    "paint-walker": lambda rng: wearing(rng, walker()),
    "paint-arrow": lambda rng: wearing(rng, within(ARROW)),
    "paint-turn-ahead": lambda rng: wearing(rng, turns(True, False, False)),
    "paint-turn-right": lambda rng: wearing(rng, turns(False, True, False)),
    "paint-turn-left": lambda rng: wearing(rng, turns(False, False, True)),
    "paint-turn-ahead-right": lambda rng: wearing(rng, turns(True, True, False)),
    "paint-turn-ahead-left": lambda rng: wearing(rng, turns(True, False, True)),
    "paint-turn-both": lambda rng: wearing(rng, turns(False, True, True)),
    "paint-turn-all": lambda rng: wearing(rng, turns(True, True, True)),
}


def build(name):
    # By its name, so that one can be made again without the others.
    SETS[name](random.Random("azora " + name)).write(name)
    return name


if __name__ == "__main__":
    wanted = sys.argv[1:] or list(SETS)
    unknown = [name for name in wanted if name not in SETS]
    if unknown:
        sys.exit(f"no such decal: {', '.join(unknown)} (there are {', '.join(SETS)})")
    with Pool() as pool:
        for name in pool.imap(build, wanted):
            print(name)
