#!/usr/bin/env python3
"""Build what streets are covered with that no land has: cast concrete, paving stones and the stone of curbs.

    tools/generate-road-materials.py [name...]

None of them has a direction, since a street may go any way across them: concrete with its stains and pores, small
paving stones that fit into each other in no order, and granite.
"""

import importlib.util
import math
from pathlib import Path
import random
import sys

from material_source import texture_material

TOOLS = Path(__file__).resolve().parent
OUT = TOOLS.parent / "materials" / "roads"

# The noises and the way a picture is written are those of the decals.
spec = importlib.util.spec_from_file_location("decals", TOOLS / "generate-decals.py")
decals = importlib.util.module_from_spec(spec)
spec.loader.exec_module(decals)
decals.OUT = OUT / "Textures" / "Roads"

SIZE, Picture, layers, smooth, blend, clamp = (
    decals.SIZE, decals.Picture, decals.layers, decals.smooth, decals.blend, decals.clamp)


def covering(color, roughness):
    picture = Picture(color, roughness)
    picture.cover = [1.0] * (SIZE * SIZE)
    return picture


def concrete(rng):
    """Cast concrete: pale, stained by water and wheels, with sand in it and open pores."""
    picture = covering((150, 146, 138), 0.9)
    broad = layers(rng, (3, 0.45), (7, 0.35), (17, 0.2))
    stains = layers(rng, (5, 0.4), (13, 0.35), (31, 0.25))
    sand = layers(rng, (120, 0.4), (210, 0.6))
    pores = layers(rng, (64, 0.5), (97, 0.5))
    for i in range(SIZE * SIZE):
        pore = smooth(0.77, 0.83, pores[i])
        dark = smooth(0.52, 0.78, stains[i]) * 0.5
        tone = blend((140, 136, 128), (172, 168, 159), clamp(broad[i] * 0.8 + (sand[i] - 0.5) * 0.55 + 0.1))
        tone = blend(tone, (104, 99, 91), dark)
        picture.color[i] = blend(tone, (70, 67, 62), pore * 0.8)
        picture.height[i] = sand[i] * 1.1 - pore * 2.4 + broad[i] * 0.6
        picture.occlusion[i] = 1 - 0.5 * pore
        picture.roughness[i] = 0.84 + 0.12 * sand[i] - 0.1 * dark
    return picture


def paving(rng):
    """Small paving stones, each a little other in tone, height and tilt, with sand in the joints."""
    picture = covering((120, 116, 110), 0.88)
    count = 13
    points = [[(rng.random(), rng.random()) for _ in range(count)] for _ in range(count)]

    def near(px, py):
        """The two nearest stones: how far they are, and which the first is."""
        cx, cy = math.floor(px), math.floor(py)
        first = second = 9.0
        stone = (0, 0)
        for gy in range(cy - 2, cy + 3):
            for gx in range(cx - 2, cx + 3):
                ox, oy = points[gy % count][gx % count]
                d = math.hypot(gx + ox - px, gy + oy - py)
                if d < first:
                    first, second, stone = d, first, (gx, gy)
                elif d < second:
                    second = d
        return first, second, stone

    # Every point moves to the middle of what is nearest to it, until the stones are about as large as each other.
    for _ in range(14):
        sums = {}
        fine = count * 12
        for y in range(fine):
            for x in range(fine):
                px, py = (x + 0.5) / 12, (y + 0.5) / 12
                (gx, gy) = near(px, py)[2]
                one = sums.setdefault((gx % count, gy % count), [0.0, 0.0, 0])
                # Seen from the cell the stone is filed in.
                one[0] += px - gx
                one[1] += py - gy
                one[2] += 1
        for (gx, gy), (x, y, n) in sums.items():
            points[gy][gx] = (clamp(x / n, -0.45, 1.45), clamp(y / n, -0.45, 1.45))

    looks = [[(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1), rng.random()) for _ in range(count)]
             for _ in range(count)]
    warp_x, warp_y = layers(rng, (28, 0.6), (70, 0.4)), layers(rng, (28, 0.6), (70, 0.4))
    grain = layers(rng, (90, 0.4), (180, 0.6))
    broad = layers(rng, (3, 0.5), (8, 0.5))
    shades = ((116, 112, 106), (134, 129, 121), (101, 98, 95), (126, 117, 106))
    for i in range(SIZE * SIZE):
        x, y = i % SIZE, i // SIZE
        px = (x + 0.5) * count / SIZE + (warp_x[i] - 0.5) * 0.10
        py = (y + 0.5) * count / SIZE + (warp_y[i] - 0.5) * 0.10
        first, second, (gx, gy) = near(px, py)
        light, tilt_x, tilt_y, shade = looks[gy % count][gx % count]
        ox, oy = points[gy % count][gx % count]
        # How far inside its stone a texel is, in texels.
        inside = (second - first) * SIZE / count * 0.5
        top = smooth(1.2, 5.0, inside)
        tone = shades[int(shade * len(shades))]
        tone = tuple(v * (1 + 0.07 * light + 0.16 * (grain[i] - 0.5) + 0.12 * (broad[i] - 0.5)) for v in tone)
        picture.color[i] = blend((58, 54, 48), tone, smooth(0.8, 3.2, inside))
        lean = (px - gx - ox) * tilt_x + (py - gy - oy) * tilt_y
        picture.height[i] = top * (5.0 + 1.2 * lean + 0.5 * light) + grain[i] * 1.0
        picture.occlusion[i] = 0.55 + 0.45 * smooth(0.0, 4.0, inside)
        picture.roughness[i] = 0.95 - 0.13 * top - 0.05 * grain[i]
    return picture


def curbstone(rng):
    """Granite: pale, with dark and light grains."""
    picture = covering((158, 155, 149), 0.78)
    dark = layers(rng, (110, 0.5), (190, 0.5))
    pale = layers(rng, (100, 0.5), (170, 0.5))
    broad = layers(rng, (4, 0.6), (11, 0.4))
    for i in range(SIZE * SIZE):
        tone = blend((142, 139, 134), (170, 167, 161), clamp(broad[i] * 1.1 - 0.05))
        tone = blend(tone, (64, 62, 60), 0.75 * smooth(0.62, 0.72, dark[i]))
        picture.color[i] = blend(tone, (205, 202, 196), 0.7 * smooth(0.63, 0.73, pale[i]))
        picture.height[i] = (dark[i] + pale[i]) * 0.8 + broad[i] * 0.8
        picture.roughness[i] = 0.72 + 0.14 * pale[i]
        picture.occlusion[i] = 0.92 + 0.08 * dark[i]
    return picture


# The picture, its name, how many metres it covers, how much of its relief shows, and whether it may not be broken up.
SETS = {
    "concrete": (concrete, "Concrete", 2.4, 0.4, False),
    "paving": (paving, "Paving", 1.9, 0.6, True),
    "curbstone": (curbstone, "Curbstone", 0.9, 0.3, False),
}


def main():
    for name in sys.argv[1:] or SETS:
        build, label, tile, strength, whole = SETS[name]
        build(random.Random(name)).write(name)
        material = OUT / "Materials" / "Roads" / f"{name}.az"
        material.parent.mkdir(parents=True, exist_ok=True)
        material.write_text(texture_material(f"project.materials.roads.{name}", label,
                                             f"Textures/Roads/{name}/surface.aztexture", tile, strength, whole),
                            encoding="utf-8")
        print(name)


if __name__ == "__main__":
    main()
