# Roads stage 2: decals and lights — implementation plan of 2026-12-26

**Goal:** a street has all of its lamps, whatever repeats is drawn at once, and dirt, cracks, leaves, paint and arrows
lie on anything: put there with one click in Studio, or by a package such as `azora-roads` later.

**Architecture:** the view is cut into cells, across, down and into the depth. Lamps and projected decals are filed
under the cells they reach, on the CPU, once for a view; a pixel looks up its cell and asks only what is filed there.
All a shader needs of the lamps is in the one buffer it already gets, so shaders written by hand get every lamp without
a change. What stands still near a lamp is drawn once from the lamp's place, and the picture kept in the same buffer:
light stops where the lamp sees something nearer. Projected decals are blended over what is drawn by then, in a pass
that reads its depth; laid decals are triangles cut from the surface's own. Meshes that repeat are one draw with a table
of places.

**Spec:** [ROADS_PLAN_2026_12_23.md](ROADS_PLAN_2026_12_23.md), stage 2, "Approaches", "How it looks", "How it streams".

## Measured first

A straight street of 1.2 km at night: road, landscape, 109 houses, 300 posts of three boxes, a lamp on each. Apple M1
Max, window of 1512 × 945 points, picture of 3024 × 1890 pixels drawn at half that and rebuilt:

| | GPU | CPU, all threads |
| --- | --- | --- |
| Posts and lamps (8 of the 300 shine) | 3.0 ms | 3.21 ms |
| No posts, no lamps | 3.3 ms | 1.75 ms |

So 900 boxes cost 1.5 ms a frame of CPU, in the camera's view and the sun's cascade, and the lamps beyond the eighth are
dark. The GPU numbers move by half a millisecond with its clock.

## Decisions

- **What a lamp's light is stopped by.** Three ways were weighed. *A floor under each lamp* (the height of the ground
  below it) is one number, but it cuts off the light beside a bridge too, and is wrong under a deck and in a tunnel. *A
  ray through the scene for each pixel* needs a scene to trace. *The lamp's own view of what stands still* is exact for
  every shape, costs four reads for each lamp of a pixel, and is made once, since lamps and roads do not move. The last
  one is taken. The kept value is one over the distance, which is linear across a flat surface: a pixel works out what
  its own plane would have there, so a coarse picture does not stripe the road it lights.
- **What casts.** By default the ground does: landscapes, heightfields and roads with their bridges
  (`Light3d.stoppedBy: .Ground`). A scene of before with a lamp behind a wall keeps its look. `.Everything` adds every
  mesh that rests: real shadows of posts and houses. `Light3d.shadows` off lets light through all.
- **Projected decals are a pass of their own,** not a part of each material: materials written by hand have a fixed list
  of what is bound, and must stay as they are. The pass comes after what is still (land, roads, meshes at rest) and
  before what moves, plants and water, so a car driving over an oil stain is not painted with it. Decals that ride on
  something that moves come after that. The order of all of it is written down at `SystemPhase.RenderOpaque`.
- **The pass needs the depth of the scene,** so a view with decals draws the scene apart from the window
  (`AzGpu.layered`), as one with water does. A view without them is drawn as before.
- **A decal's material is a texture set** (`.aztexture`: colour with coverage, normal, roughness), the form Studio
  already imports. No new file type. The sets in use are layers of two texture arrays; the one longest out of sight
  makes room for a new one, and one set is read a frame.
- **Laid decals are cut on the CPU** from `PavedTriangle`s, by the place along and beside a middle line, so they bend
  with the road; without a line, by a box. They are drawn where they lie, with the depth of the road itself.
- **Instances are found, not asked for:** meshes at rest with the same triangles, pipeline, colour and glow are one
  draw. A material written by hand has a second vertex program made for it when it is cooked, unless it asks for the
  matrix of its mesh (`.model` and its like): those are drawn one by one, as before.
- **Limits are components with ranges** (`LampSettings`, `DecalSettings`), read from the scene, with defaults. Beyond a
  limit the least important fade before they go.
- **How finely the view is cut** was measured. For lamps 12 × 8 × 16 cells: of 9.65 lamps that light a place 10.92 are
  asked for; five times as many cells ask 10.5 and take more than twice as long to file. For decals 16 × 10 × 24, since
  the whole pass costs 0.3 to 0.4 ms of the GPU with 1000 of them.
- **Studio asks the depth of the view what is under the pointer** (`SurfaceProbe`), a few frames behind, in place of its
  own rays, which know most meshes only by their bounds: a decal can be put on whatever is seen.
- **The sets come into a project one by one,** when Studio's tool first takes one up;
  `tools/import-standard-materials.sh PROJECT decals` copies all of them.

## Constraints

- A scene with at most 8 lamps looks the same. One with more gets those it lacked.
- Shaders written by hand that call `localLights(lights, p, n, v, albedo, f0)`, and materials with the fixed list of
  bindings, compile and work unchanged. So do games: `drawScene`, `roadSurfaceAt`, `buildRoadNetwork(world, .Render)`,
  `network.triangles`, `loadLandscapeColliders` and the others named in stages 0 and 1.
- `azora-decals` knows `azora-gpu`, `azora-scene` and `azora-render`, never `azora-roads`.
- Metal first. The Vulkan and browser builds go on working with what they have, and what they lack is listed below.
- No git, no new keyword, no third-party code, no numbers fitted to a scene, nothing that depends on the frame rate.

## Where things live

| File | What is in it |
| --- | --- |
| `azora-gpu/src/viewcells.az` (new) | `ViewCells`: files spheres and boxes under the cells of a view |
| `azora-gpu/src/framemem.az` (new) | `FrameMemory`: buffers the CPU fills while the GPU reads the last ones |
| `azora-gpu/src/batches.az` (new) | `MeshBatches`: which meshes are one draw, and their table of places |
| `azora-gpu/src/lampviews.az` (new) | `LampMemory`: which lamp has which pictures, and who makes room |
| `azora-photon-field/shaders/view_cells.az` (new) | The cell of a place, and its list |
| `azora-photon-field/shaders/lamps.az` (new) | One lamp on a surface, and what stops it |
| `…/shaders/photon.az` | `localLights`: the same call, over the cell's lamps |
| `azora-render/src/lamps.az` (new) | `LampSettings`, gathering, filing, the lamps' own views |
| `azora-render/src/slots.az` (new) | Where the things of a scene are, kept from frame to frame; was in `scene.az` |
| `azora-render/src/scene.az` | Instances; what rests before what moves |
| `azora-core` `SystemPhase.RenderLampShadow` (new) | Systems that draw what stands still as a lamp sees it |
| `azora-roads/src/drawing.az`, `azora-render/src/land.az` | Roads and land as a lamp sees them |
| `azora-material-fusion/shaders/material_instances.az` (new) | The vertex program of materials drawn many at once |
| `azora-decals/src/decals.az` (new) | `Decal`, `DecalSettings`, `decalTurn`: components and what they mean |
| `…/src/laid.az` (new) | Cutting marks out of triangles, and their mesh |
| `…/src/materials.az` (new) | Texture sets in the layers of two texture arrays |
| `…/src/drawing.az` (new) | `drawLaidDecals`, `drawDecals`, `drawMovingDecals`; `drawMarks` for other packages |
| `…/src/probe.az` (new) | `SurfaceProbe`: what the view shows at a place of it |
| `…/shaders/decals.az` (new) | Both kinds, lit as every surface is |
| `tools/generate-decals.py` (new), `materials/decals/` | The twelve texture sets, made by our own generator |
| `tests/{lamps,instances,decals,night-cells}` (new) | What each part must do, by the pictures it makes |
| Studio `decaltool.az` (new) and its panel | Pick, see it under the pointer, click; then the usual handles and fields |

## Interfaces

```azora
// engine.scene
Light3d.stoppedBy: LampStop = .Ground                // or .Everything
Mesh3d.takesDecals: Bool = true

// engine.render.lamps
@Component pack LampSettings { most 512, perCell 64, pictures 640, texels 64, eachFrame 8 }
func App!.nextLampShadow(world, meshes): Bool        // begins one more lamp's view; false when there is none to make
SystemPhase.RenderLampShadow                         // a package draws here what of its own stops a lamp's light

// engine.decals: the box of a decal is its Transform; the picture falls along the box's -y, its foot towards +z
enum DecalKind { Projected Laid }
@Component pack Decal { material, kind, order, color, opacity, repeatX, repeatZ, maxAngle, relief, fadeDistance }
@Component pack DecalSettings { most 1024, perCell 48, texels 512, materials 64, distance 1 }
func decalTurn(normal, turn): Vec3                   // the rotation of a box on a surface that faces [normal]

// engine.decals.laid and .drawing: how a package lays marks of its own (road markings, stage 7)
fin line = markLine(points)
marks.layAlong(triangle, line, look: MarkLook, at: MarkPlace)       // a piece of a mark, cut out of one triangle
fin drawn = uploadMarks(device, marks)                              // kept with the piece of world it belongs to
drawMarks(app, world, drawn)                                        // from RenderOpaque, order between -30 and -10

// engine.decals.probe
probe.ask(x, y)                                      // 0..1 across and down the view; the answer comes in three frames
probe.answered, probe.found, probe.at, probe.normal

// engine.gpu.viewcells
cells.begin(view, eye, forward, grid); cells.addSphere(center, radius); cells.addBox(place)
cells.finish(perCell, most, ranked); cells.write(address)
```

## Review focus

1. A lamp on a bridge, and one under it: the road below the first and the deck above the second stay dark.
2. More lamps in a cell than its list holds, and more in the view than the limit: the nearest and brightest stay, and
   none blinks as the camera moves.
3. A car over a decal, a parked car that drives off, a mesh dragged in Studio: neither painted nor leaving a hole.
4. Decals at the edge of the picture, with the camera inside a decal's box, on a wall, on a slope too steep for it, and
   where a near thing hides a far one: no smear, no halo.
5. Cells of the world that come and go for many laps: no lamp, picture, texture layer or buffer is left behind.
6. Two views in a frame (Studio's viewport and a preview): each has its own cells.
7. A shader written by hand, an old scene, a game that calls `drawScene` itself.
8. A decal whose material is missing or damaged; none at all; an opacity of nothing; a box with no height.
9. Instances of a mesh that mirrors, of one that is hidden or streamed out in between, and of a shader with its own
   vertex stage.

## Tasks

- [x] **1. The base.** Build, tests, Studio, pictures and times before anything changes.
- [x] **2. Cells of the view.** `ViewCells`, tests against asking every item, its cost for several grids.
- [x] **3. All lamps.** The buffer, the shader, particles and rain; same pictures with 8 or fewer; limits that fade.
- [x] **4. What stops them.** Views of lamps, roads and land in them, the bridge test (`tests/lamps`).
- [x] **5. Instances.** Camera, cascade and lamps' views; stock and hand-written vertex stages; motion
  (`tests/instances`).
- [x] **6. Projected decals.** Materials, the pass, order, angle, distance, limits, what moves (`tests/decals`).
- [x] **7. Laid decals.** Cutting, bends and slopes, the mesh, wet and snow; `Decal.kind = .Laid` on paving.
- [x] **8. Decal materials** from our generator, looked at by day, at night and wet.
- [x] **9. World Partition.** Laps with lamps and decals, memory before and after (`tests/night-cells`).
- [x] **10. Studio.** The panel, the ghost under the pointer, placing, undo, saving, the script that proves it.
  (`native/tests/decals.sh` in Studio: placing, undo, the three handles, another picture, deleting, reopening)
- [x] **11. Everything again.** Tests, starters, pictures, 300 lamps, documents, evidence.

## Evidence

All on 2026-12-26, Apple M1 Max. "Before" is the Engine as stage 1 left it, "after" this stage, both built with the same
compiler (the copy of 21:41) and run in turn. The street of "Measured first", at 72 km/h through it, a picture of
3024 × 1890 pixels. It was measured twice, since the laptop changed from mains to its battery in between, and with that
from its high power mode to its low one. Compare within a column, not across. "Half" is drawn at half size and rebuilt,
"every" draws every pixel.

| The street, GPU ms a frame | Mains: half | Mains: every, two runs | Battery: half | Battery: every, two runs |
| --- | --- | --- | --- | --- |
| Before, 8 of 300 lamps shine | 5.28 | 5.13, 5.17 | 6.56 | 6.33, 6.30 |
| After, 8 lamps in it | 5.64 | 5.56, 4.85 | 6.57 | 4.60, 4.60 |
| After, 300 lamps | 6.04 | 6.10, 5.92 | 7.63 | 7.45, 7.38 |
| After, 300 lamps and 1000 decals | 6.07 | 6.97, 7.00 | 8.29 | 7.97, 7.90 |
| The same, wet | | 6.98, 7.05 | | |

"Half" is the median of five runs. The GPU changes its clock with its load, so single runs of the same thing are up to
0.7 ms apart. On the battery the code was as it is now; on mains it was that of before the last fault below was
repaired.

- **The target, 300 lamps at 60 frames a second with every pixel drawn, is met,** in the low power mode too. Of 1000
  frames the middle one takes 8.33 ms, the screen's 120 a second. In the four runs 95 of 100 stay within 8.3 to 12.0 ms
  and 99 of 100 within 10.4 to 16.7 ms. The longest took 16.7 ms, and 18.6 in one run on mains.
- **With 1000 decals as well** 95 of 100 stay within 9.4 to 13.3 ms. On mains the longest took 16.7 ms. On the battery
  it took 25.0 and 29.0 ms: 99 of 100 stay within 16.7 in one run and 18.2 in the other.
- **Instances** pay for the lamps: before, the CPU ran 15.50 million instructions a frame, after it 9.78 with 292 more
  lamps shining, and 13.17 with 1000 decals (on the battery 15.17, 9.45 and 12.91). A street with neither lamps nor
  posts went from 4.90 to 3.96.
- **Filing the lamps** of the street takes 146 µs and 51 KB (measured in the afternoon, with an older compiler).
- **Memory.** In `tests/night-cells`, nine laps along a street whose lamps and decals come and go with their cells:
  41,470 blocks of memory after the first lap, 41,493 after the ninth. The GPU's grows to 47, 51 and 53 MB in the
  first three laps, and stays there but for the window's own pictures. In 47 more runs, side by side or beside other
  work, the blocks grew by 46 at most from the fourth lap to the ninth.
- **Old scenes look the same.** All eleven starters at their 200th frame, before against after: the five that stand
  still differ by 0.000 to 0.003 of 255, the four with small things that move by 0.005 to 0.051. In racing and pursuit
  that frame falls on another moment in every run, so four runs of each were compared: before against itself 0.08 to
  1.42 in racing and 1.28 to 6.34 in pursuit, before against after 0.04 to 2.55 and 0.64 to 7.20; the low ends are
  runs that met the same moment. In still scenes 26 to 55 smoothed pixels in the outermost row or column of the
  picture differ. The night street with 8 lamps, wet, is the same.
- **Studio** stays at 120 frames a second with the panel open, a decal under the pointer, and decals of both kinds in
  the view. Single frames are longer when a picture is read for the first time.

**Tests.** With `bash tools/harness.sh tests/NAME`, or a script that runs three at a time:

- **All 29 projects with an expected output pass:** `audio-dsp`, `audio-output`, `constructor-ui`, `decals`,
  `embedded-keys`, `foliage`, `forge`, `frame-memory`, `gameplay`, `ground`, `instances`, `lamps`, `land-driving`,
  `local-lights`, `night-cells`, `particles`, `plants-drawn`, `pursuit`, `racing-drivers`, `render-stages`,
  `scene-environment`, `sport-vehicles`, `vehicle-crashes`, `vehicle-impacts`, `vehicle-stability`,
  `vehicle-switch-sound`, `weather-parts`, `world-driving`, `world-partition`. New among them: `decals`, `lamps`,
  `instances`, `night-cells`; `constructor-ui` got its expected output here. `scene-game`, which failed before stage
  0, was not run.
- **The four new ones from a clean checkout** did not pass at first. `decals` did not make its own folder.
  `night-cells` failed now and then on a busy machine: it compared all that was in use after the fourth lap and the
  ninth, and the system adds a picture of the window (2.4 MB), or some thousand blocks of its own, when it likes. It
  now looks at what every lap leaves behind; a planted leak of 50 blocks and one small texture a lap makes it fail.
- **`tests/run.sh`:** 10 of 10. **Unit tests** of the modules made or changed: 25 of 25 (`engine.decals` 2, `.laid` 4,
  `.materials` 3; `engine.gpu.batches` 1, `.viewcells` 4, `.lampviews` 1; `engine.math.quat` 1, `engine.render.land`
  3, `engine.ecs.schedule` 6).
- **Studio:** `native/tests/decals.sh` (new), `racing.sh`, `pursuit.sh` and `forge.sh` pass. The first drives the
  window by a script and reads the saved scene: three decals placed on a road and a wall, undo as one change, moving,
  turning and sizing by the handles, another picture, picking, deleting, reopening.
- **Starters and templates:** the eleven starters of Studio build and run with both Engines, the fourteen templates of
  the Engine compile with both.

**A fault found by looking.** The lit parapet of a bridge was dark in blotches under a headlight. The parapets on a
road's left are inside out: the eye sees their far side through the near one, but the lamp saw the near one, and
shaded the far. A lamp's picture leaves out the same faces now as the eye's; for that it also had to stop being drawn
as in a mirror. `tests/lamps` has a stage for it: 9 of 255 at the darkest place before, 44 after, as much as without
any shadow.

**Checked again at the end of the day,** by another reader, with the compiler of 23:27: the 29 projects, `tests/run.sh`,
the 25 unit tests, the four tests of Studio and the eleven starters pass. Racing and pursuit, before and after in turn,
three runs each: the same GPU and frame times within what two runs of one build differ by. Two things were mended:

- `DecalSettings.distance` did not reach laid decals until something else had them cut again. `tests/decals` has a stage
  for it, which fails without the repair.
- Studio put a `Laid` decal on bare land without a word, where it cannot be seen. It says so now.

## What Vulkan and the browser lack

- Every shader compiles to SPIR-V for Vulkan 1.0 and passes its validator. On MoltenVK, `particles`, `render-stages`,
  `local-lights`, `foliage` and `weather-parts` pass, two starters give the same picture as before, and a street of 300
  lamps runs.
- **No decals on Vulkan:** the driver has no textures with layers. `gfxLayers` says so, and a scene with decals is drawn
  without them.
- Tests that read their picture back use Metal for it and stop on Vulkan, so **what stops a lamp's light was not checked
  there**.
- Nothing of this is in the browser, which has bindings of its own. They were not touched and not run.
- `mobilePerformance` leaves out the lamps' pictures, and `Decal`s of both kinds.

## Known limits

- **Laid decals lie on paving only,** not on landscapes or meshes.
- A point lamp takes six pictures, a spot lamp one; lamps that move share half of `LampSettings.eachFrame`, so many
  moving point lamps get their shadows late.
- A line of light at the foot of a bridge's parapet is real: the road's old mesh has a gap of 0.08 m there. The
  parapets on its left are inside out. Both go with the new mesh, stage 7.
- A road's old painted lines stay visible under full snow, and look dark on a wet night, as before. Lamps on snow
  saturate: there is no tone mapping.
- Where two meshes lie exactly in one plane, another of them may win than before: repeated meshes are drawn together.
- A texture set that changes on disk, or is mended, is seen after the program starts again: each is read once.
- Studio finds a decal under a click by its box, and an imported mesh by its bounds. In wireframe and in 2D no decal
  can be placed.

## Left for later stages

- Road markings from laid decals, with the pictures made here for a start (stage 7). `engine.decals.laid` is ready for
  it, and `azora-decals` does not know `azora-roads`.
- Wet reflections of lamps (stage 10).
- A compiler fault, not repaired here: `*x` on a value that is no pointer passes the checker and stops the back end
  (azora-lang issue 166). It was met through `a ** 2.0`, which is no power in Azora. It blocked nothing.
