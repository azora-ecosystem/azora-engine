# Decals

[Tests](../../tests/decals/src/main.az) · [Design](../../ROADMAPs/ROADS_STAGE_2_DECALS_LIGHTS_2026_12_26.md) · [Lamps of a view](../azora-render/src/lamps.az)

Pictures that lie on other things: dirt, cracks, oil, leaves, tyre marks, paint. A decal is an entity with a `Transform`, its box, and a `Decal`. There are two kinds:

- `Projected` falls through the box onto everything in it: land, roads, walls, props. For dirt, cracks and stains.
- `Laid` is cut from the triangles of the paving under the box. For paint and arrows: exact on bends and slopes, sharp from any distance. It lies on roads only.

```azora
import engine.decals

fin stain = world.spawnNamed("Oil")
world.insert(stain, Transform(translation: .(4.0, 0.0, -12.0), scale: .(3.0, 1.0, 3.0)))
world.insert(stain, Decal("Textures/Decals/oil/surface.aztexture"))
```

The picture falls along the box's own −y, and its foot is towards +z. On a wall, `decalTurn(normal, turn)` gives the rotation. The module is there with `import engine.game`; no system has to be called.

## Pictures

A decal shows a texture set (`.aztexture`: colour with what it covers, normal, roughness). These come with the Engine: `arrow-ahead`, `arrow-left`, `arrow-right`, `cracks`, `cracks-net`, `crossing`, `dirt`, `leaves`, `oil`, `paint-white`, `paint-yellow`, `tyre-marks`; and for what is painted as a road is made, or left as one drives, `paint-coat`, `paint-bicycle`, `paint-walker`, `paint-arrow`, an arrow `paint-turn-…` for each way that a lane can lead, and `tyre-slide`. Azora Studio copies one into the project when it is first picked (**World → Decals…**); all of them at once with

```sh
bash tools/import-standard-materials.sh PROJECT decals
```

They are made by `tools/generate-decals.py`. Your own set, imported as any other, works the same.

## What lies on what

A projected decal lies on what stands still. Whatever moves is drawn after it, so a car drives over a stain without being painted. A decal that is a child of something moving rides on it. `Mesh3d.takesDecals` off keeps one mesh clean: a parked car. Of two decals that overlap, the one with the higher `order` is on top.

Decals are wet, snowed on and lit as the surface under them.

## Limits

One `DecalSettings` in the scene changes them. Past a limit the least important fade out first, none blinks.

| Setting | Usual | What it bounds |
| --- | --- | --- |
| `most` | 1024 | Projected decals in a view; the smallest on the screen go first |
| `perCell` | 48 | Decals over each other in one place |
| `texels` | 512 | How sharp each picture is kept |
| `materials` | 64 | Different sets kept at once; the one longest out of sight makes room |
| `distance` | 1 | Times every decal's `fadeDistance` |

A view with projected decals is drawn apart from the window first, because they need its depth. The decals themselves cost 0.3 to 1 ms of the GPU for a thousand (M1 Max, 3024 × 1890).

## Marks laid by another package

`engine.decals.laid` cuts marks along a line out of triangles, and `engine.decals.drawing` draws them. This is how road markings are made: once for a piece of road, then one draw a frame.

```azora
fin line = markLine(middle)                        // points along the middle of the road
var marks: MarkMesh = .()
fin place: MarkPlace = .(along: 30.0, aside: 1.8, length: 6.0, width: 1.6)
for triangle in paving then marks.layAlong(triangle, line, .(arrow), place)
fin drawn = uploadMarks(app.gpu.device, marks)     // keep it
drawMarks(app, world, drawn)                       // from a RenderOpaque system, its order between -30 and -10
```

`MarkLook.wear`, from 0 to 1, takes paint away, first what lasts least: the pictures of paint say so for each texel. `MarkMesh.cover` paints a whole surface piece by piece. Its picture lies still in the world, so it goes on from piece to piece and is not drawn out in a bend.

## What it does not do

- Laid decals lie on paving, not on landscapes or meshes. Use a projected one there.
- Decals need textures with layers. The Vulkan driver has none yet, and a scene with decals is drawn without them there. In the browser laid marks are drawn; projected decals have not been tried there. `mobilePerformance` leaves them out too.
- A decal has no glow of its own.
