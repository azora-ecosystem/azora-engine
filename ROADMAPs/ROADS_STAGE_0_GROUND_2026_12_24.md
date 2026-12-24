# Roads stage 0: ground — implementation plan of 2026-12-24

**Goal:** land, plants, `azora-gpu` and the renderer know nothing about roads; roads tell a neutral `engine.scene.ground`
what they stand on, and draw themselves.

**Architecture:** a package that puts something on the land marks one function with `@GroundSource`. It is found by
compile-time reflection, as `@System` functions are, so whoever needs the ground asks for it without knowing who
answers. Each source keeps one `GroundLayer`: strips and discs to cut, fill and keep bare, and paving to drive on.

**Spec:** [ROADS_PLAN_2026_12_23.md](ROADS_PLAN_2026_12_23.md), stage 0. Approved 2026-12-24.

New work stands on the sculpted landscape only (owner, 2026-12-24). This stage gives it the agreement it is cut by in
stage 1; `gradeGround` for images of heights is today's algorithm, moved, so that the games that have one stay as they are.

## Constraints

- Nothing looks or drives differently, except: plants grow on a roundabout's island, and Studio finds the road when a
  vehicle start is put on it (its network had no contact index).
- Games written against today's Engine compile unchanged: `roadSurfaceAt(surface.roads, x, z)`,
  `cacheStaticRoadTransforms()`, `loadLandscapeColliders(world, root)`, `syncLandscapeColliders(…)`.
- No git, no new keyword, no third-party code. Public declarations are documented. Lines of at most 120 characters.

## Where things live

| File | What changes |
| --- | --- |
| `azora-scene/src/ground.az` (new) | `@GroundSource`, `Ground`, `GroundLayer`, `GroundStrip`, `GroundDisc`, `PavedGround`, grading, contact |
| `azora-roads/src/roads.az` | `layRoads`, the source; `roadPaving` in place of its own triangle index; `RoadBuild.Ground` |
| `azora-roads/src/drawing.az` (new) | `RoadMeshes` (resource with the GPU buffers), system `drawRoads` |
| `azora-roads/src/grading.az` | Removed; its algorithm is `gradeGround` |
| `azora-landscape/src/collision.az` | Reads `Ground`; `CollisionSurface.roads` becomes `PavedGround` |
| `azora-foliage/src/gpu.az` | `groundCovered` in place of `foliagePaved` |
| `azora-gpu/src/terrain.az`, `gpu.az` | `RoadRenderCache` leaves; `groundSettled` stays for `cacheStaticRoadTransforms` |
| `azora-render/src/scene.az` | Road drawing leaves; terrain is graded by `Ground` |
| `azora-game` | `exposed import` of `engine.roads` and `engine.roads.drawing`, so source and system are in every game and in Studio |

## Interfaces

```azora
annot @GroundSource for (.Func)                  // func(world: World!, ground: Ground!, ask: GroundAsk&)

pack GroundAsk { paving: Bool = false, frame: Int = -1 }   // frame >= 0: also look for what was only moved, once a frame
func refreshGround(world: World!, ask: GroundAsk& = .())
func groundOf(world: World!): Ground&
func groundLayout(world: World&): Long                     // a fingerprint of what stands on it; 0 where nothing does
func gradeGround(image: TerrainImage&, model: Mat4&, ground: Ground&, covered: Long = 0)
func groundCovered(ground: Ground&, x: Double, y: Double, z: Double, margin: Double): Bool
func pavedHeight(paving: PavedGround&, x: Double, z: Double): GroundHeight
func castPaving(paving: PavedGround&, origin: Vec3&, direction: Vec3&, length: Double): GroundRayHit
```

`roadSurfaceAt` stays in `engine.roads` and takes a `PavedGround&`; `castPavement` became `castPaving`.

Two things turned out otherwise than planned:

- The ground carries a **fingerprint** of what stands on it and not a counter. Two open scenes in Studio could reach the
  same count, and one would have been shown the land of the other.
- Reflection finds a function only in modules a program reaches by its own imports or by an `exposed import`. A plain
  `import` in `azora-game` left every road undrawn without a word from the compiler. Every later source or system of
  roads has to be exposed the same way.

## Review focus

1. A world whose program has no roads package: the ground is empty, land and plants work, nothing panics.
2. The last road is deleted: the land goes back to what the image says, the paving goes away.
3. A road is moved by its `Transform` alone, or hidden: land, contact and drawing follow.
4. Two colliders of one world (gameplay and a game's own) both get the paving.
5. Another scene is opened in the same window: no road of the last one is drawn, no buffer is left.

## Tasks

- [x] **1. Reference.** A headless program prints checksums of graded heights and of road contact for the Dolomites and
  the racing scene, from today's code; pictures of both, twice, for the noise between two runs.
- [x] **2. `engine.scene.ground`,** with unit tests: a strip cuts to 0.35 m under its surface, blends out over its width
  and leaves the rest; one that does not cut leaves the land; a disc with an inner radius is covered on its ring only;
  contact and rays; an empty ground.
- [x] **3. Roads as a source.** `tests/ground`, seen failing first: the five points of the review focus that need no
  window, and an unchanged world that rebuilds nothing. In `tests/world-partition`: a road that comes with a cell cuts
  the land and carries wheels, and takes both with it when the cell goes.
- [x] **4. Land and plants** read the ground. Task 1's checksums are the same to the last bit.
- [x] **5. Drawing** moves into `azora-roads`. Pictures differ by no more than two runs of today's code do, apart from
  the island.
- [x] **6. Studio:** placing on a road works; opening another scene leaves nothing behind.
- [x] **7. Workers tried.** Tiles of a large network built on 1, 2, 4 and 8 threads: same result, time, and memory left.
  The answer decides stage 2.
- [x] **8. Everything together:** `world-driving`, `vehicle-stability`, `racing-drivers`, `pursuit`, `foliage`,
  `world-partition`, `gameplay`, `scene-game`, `render-stages`, Studio's `racing.sh`, `pursuit.sh` and `templates.sh`;
  time of a rebuild before and after; the documents.

## Evidence

All on 2026-12-24, Apple silicon, 8 fast cores, the C++ compiler of 00:50.

| What | Before | After |
| --- | --- | --- |
| Checksums of land, contact, rays and covered samples on three maps | | The same to the last bit |
| Checksum of land free for plants | | The same, except the Dolomites, by its roundabout's island |
| Time of that program | 6.15 s | 3.52 s |
| Moving one road point of the Dolomites: everything rebuilt | more than 0.4 s | 0.3 s |

- **Pictures.** Racing: identical (mean 0.001 of 255). Dolomites, old and new running side by side: mean 0.01 to 0.14.
  The old program against its own earlier pictures: 0.14 to 0.60, because plants sway by the clock.
- **Tests that pass:** `ground` (new), `world-partition` (with roads that come and go with a cell, three times over),
  `world-driving`, `vehicle-stability`, `racing-drivers`, `pursuit`, `foliage`, `gameplay`, `render-stages`; six unit
  tests of `ground.az`; Studio's `racing.sh` and `pursuit.sh`; all eleven starters build.
- **`scene-game` fails as it did before:** it expects 120 physics steps a second and the default is 60. With 60 in a copy
  of the test it passes.
- **Studio,** driven by a script: roads are drawn, are gone in a scene that has none, and are back in the first. A
  vehicle start clicked on the asphalt stands at 56.365 m beside a centre line at 56.374 m: the crossfall. The click is
  now cast at the road itself, so a click under a bridge stays under it.
- **A game that never names roads** (`templates/dolomites-drive`) has them.

**Workers.** 96 squares, 1.58 million triangles, each built in a world of its own and handed back:

| Threads | Time | With the system's allocator |
| --- | --- | --- |
| 1 | 90 ms | 172 ms |
| 2 | 47 ms | 97 ms |
| 4 | 26 ms | 53 ms |
| 8 | 15 ms | 31 ms |

The result was the same in 48 runs of four times the size. So the network of stage 3 is built by workers, tile by tile,
and needs no slices on the main thread.

**Memory.** Rebuilding roads loses nothing of its own. Two losses were older than this stage, and both were the
compiler's. They were fixed there the same day and measured here again with the compiler of 01:49:

| What | Before | After |
| --- | --- | --- |
| Land changed under plants, each time (`field = .() * n` kept the old array) | 1.7 MB | Nothing: the same as with a road that stands still |
| 100 worlds with a road, dropped | 201 blocks | 1 block in all, however many worlds |

`ground`, `world-partition` and `foliage` pass with that compiler too.

Not of roads, and older than this stage: any frame of this program lost 6 to 8 small blocks, about 400 bytes, which is
85 MB an hour at 60 frames a second. The compiler did not destroy some values made for one use, and the input
diagnostic kept a text that grew. Fixed on 2026-12-24: a still scene holds as many blocks after 900 frames as after 60.
`tests/frame-memory` checks it, a part of the frame at a time. A text that changes while a component keeps it, as a
HUD's do, is still lost each time.

**Left for later stages.** The whole land is cut again for every change, which is most of the 0.3 s. Stage 1 cuts only
the blocks a change reaches, and stage 3 rebuilds only its tiles.
