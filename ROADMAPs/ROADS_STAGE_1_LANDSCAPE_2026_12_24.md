# Roads stage 1: the landscape — implementation plan of 2026-12-24

**Goal:** the sculpted landscape grows to a town's size, is seen to the horizon, carries plants, and is cut, filled and
tunnelled by the roads of today; its blocks come and go as a World Partition's cells do.

**Architecture:** the field is kept in shared blocks of 16³ samples, only where its surface passes. A copy shares its
blocks until it changes one, so *what was sculpted* and *what is left once roads have cut it* are two fields that differ
in a few blocks. Coarser fields of twice, four times … the cell follow it, for what is far away. Drawing, contact,
plants and Studio's brushes read one `Land` component; it asks `engine.scene.ground` what stands on it and
`engine.scene.cells` which parts of the world are wanted.

**Spec:** [ROADS_PLAN_2026_12_23.md](ROADS_PLAN_2026_12_23.md), stage 1 and "How it follows the land", "How it streams".

## Measured first

One square kilometre of a real height map (valley, then mountain with 128 m between lowest and highest point), detail
added, samples of 16 bits:

| Cell | Blocks of 8³ | Blocks of 16³ | Today's grid |
| --- | --- | --- | --- |
| 0.5 m | 128 – 156 MB | 179 – 249 MB | about 10 GB |
| 1 m | 33 – 40 MB | 41 – 63 MB | about 1.3 GB |
| 2 m | 8 – 10 MB | 14 – 16 MB | about 160 MB |

Decided from it: **blocks of 16³** (half as much again as 8³, but a sixth of the bookkeeping, and one block is what a brush, a
file and a mesh deal in), a **band of 4 cells** to either side of the surface, **1 m** as the cell of a new large land. A
flat land costs nothing: all its blocks are one.

## Constraints

- Landscapes saved before open and look the same; they are saved in the new form, and the old file goes only once the
  new one is complete.
- Games written against today's Engine compile unchanged: `loadLandscapeColliders`, `syncLandscapeColliders`,
  `castLandscape`, `landscapeWheel`, `landscapePenetration`, `drawScene`.
- Heightfields look, drive and carry plants as before. Nothing new is built on them.
- No git, no new keyword, no third-party code, no numbers fitted to a scene. Public declarations are documented. Lines
  of at most 120 characters. Tools of tests in `test scope`.

## Where things live

| File | What is in it |
| --- | --- |
| `azora-landscape/src/block.az` (new) | `Block`: a shared, counted block of samples; air and earth without memory |
| `…/field.az` | `Field` over regions of blocks: samples, rays, gradients |
| `…/brushes.az` (new) | The brushes, moved out of `field.az`, working block by block |
| `…/levels.az` (new) | Coarser fields made from finer ones, and how far each is off |
| `…/surface.az` | The mesh of 32³ cells of any level, with an edge that hides the step to a coarser neighbour |
| `…/lod.az` | Removed: levels take its place |
| `…/grading.az` (new) | Cut, fill and tubes: a sculpted block and the ground in, a cut block out |
| `…/files.az` (new), `volume.az` | A header and one file for each region of each level; the old form is still read |
| `…/land.az` (new) | `Land`: the fields of one landscape entity, kept up to date by `refreshLand` |
| `…/collision.az` | Contact over the land's levels |
| `azora-scene/src/ground.az` | Slopes of banks, `GroundTube`, `groundChanges` |
| `azora-scene/src/cells.az` (new) | `@CellPart`: who keeps something for a cell, and when it is ready |
| `azora-render/src/land.az` (new) | Systems `drawLand` and `castLand`, resource with the GPU meshes |
| `azora-foliage` | Plants on any land that can say how high and how steep it is |
| `azora-roads` | `SplineRoad.isTunnel`; strips carry the slope of their banks |
| `azora-world-partition` | Tells cells through `engine.scene.cells` |
| Studio `landscape.az`, `plugins.az`, `viewport.az`, `landscape-tools.azon` | Brushes edit the scene's `Land`; the Engine draws it; no size limit |

## Interfaces

```azora
// engine.landscape.block
inline fin blockCells: Int = 16          // samples along a block's side
inline fin landUnits: Int = 4096         // stored steps in one cell of distance
pack Block { at: Long }                  // 0 is all air, 1 all earth; clone shares, dtor lets go

// engine.landscape.field
func &.value(i: Int, j: Int, k: Int): Double         // metres, negative in the ground, as before
func !.setBlock(a: Int, b: Int, c: Int, block: Block)
func &.has(a: Int, c: Int): Bool                     // whether the region with this column of blocks is loaded
func startingField(cellsX: Int, cellsY: Int, cellsZ: Int, cell: Double, bottom: Bool = true): Field

// engine.landscape.levels
func coarser(fine: Field&): Field
func coarsen(fine: Field&, coarse: Field!, box: Reach&)

// engine.landscape.surface
func meshNode(field: Field&, a: Int, b: Int, c: Int): SurfaceMesh   // node of 32³ cells: vertices, indices, bounds

// engine.landscape.grading
func gradeBlocks(source: Field&, cut: Field!, ground: Ground&, areas: Array<GroundArea>&): Bool

// engine.landscape.land
@Component pack Land { sculpted: Array<Field>, cut: Array<Field>, revision: Long, … }
func refreshLand(world: World!, root: String, eye: Vec3&)
func landAt(world: World!, entity: Entity): Land&

// engine.scene.ground
pack GroundTube { …the floor's middle line, half its width, its height, arched }
pack GroundArea { x0, z0, x1, z1 }
func groundChanges(before: Ground&, after: Ground&): Array<GroundArea>

// engine.scene.cells
annot @CellPart for (.Func)              // func(world: World!, cell: WorldSquare&, stage: CellStage): Bool
func tellCell(world: World!, cell: WorldSquare&, stage: CellStage): Bool   // true once everybody is ready
```

**How the ground cuts.** For every column of samples the ground gives two heights: how high the banks of a fill reach
there and how low the sides of a cut. Fill joins earth from the road down to the *first* ground below, and a cut takes
earth from the road up to the *first* open air. So a cave under a road stays a cave, and an arch over it stays an arch.
Every level is cut from its own sculpted blocks with its own cell, so the land never comes through a road, however far.

**What is loaded.** A level's region (256 cells a side) is held while the eye is within 256 of that level's cells of it,
the coarsest levels always. Contact beyond the fine blocks stands on the coarser ones. In a divided world a cell is ready
once the land under it is loaded and cut, and older cells are kept until then.

## Review focus

1. A car, or a chaser far from the player, on land whose fine blocks are not loaded: it stands on the coarser land.
2. The last road is deleted: the land's blocks are the very ones that were sculpted, not copies.
3. A road over a cave, and one under a natural arch: neither cave nor arch is touched.
4. The land is moved, turned about its height or scaled while a road is on it; one that is tilted is left uncut.
5. A stroke across the edge of a region, at the rim of the land, and under a road.
6. Saving fails half way (a full disk): the landscape can still be opened as it was last saved.

## Tasks

- [x] **1. Measure** a square kilometre at several finenesses, before anything is built on it.
- [x] **2. Blocks and field.** Unit tests first: the field and today's dense one agree at every sample of a sculpted
  land; a copy shares blocks and a change to it leaves the first alone; a flat land of 4 km has one block; rays; every
  brush against the dense one, and a hundred stamps of `raise` in one place without a plateau.
- [x] **3. Levels.** A plane is exact at every level; a ball is off by less than a tenth of the level's cell; a change
  makes the same levels as building them anew.
- [x] **4. Files.** What is read is what was written, to the last bit; only changed regions are written; the old form
  is read; a save that fails leaves the last one whole. Size on disk of a square kilometre.
- [x] **5. Mesh.** Neighbours of one level share their vertices; every open edge has its hem; time of a node.
- [x] **6. The ground cuts.** Unit tests for points 2 to 4 of the review focus, a bed exactly under the road, banks at
  their slope, a tube with the land over it untouched, `groundChanges` naming what a moved road left and reached and
  nothing else, a local cut equal to a cut of everything.
- [x] **7. `Land` and contact.** `tests/ground` grows by the sculpted land: wheels on the road, on the bank, in the
  tunnel and on the mountain over it; points 1 and 4; nothing done while nothing changes.
- [x] **8. Drawing.** Levels by what they are off on the screen, shadows, light. Pictures from above and from the
  driver's seat; time of a frame and of a changed road.
- [x] **9. Plants** on the sculpted land: on its top, off roads and steep places; heightfields plant as before.
- [x] **10. Cells.** `tests/world-partition` grows by a large land: regions that come and go, a cell that is ready only
  once its land is cut, memory after ten laps as after one.
- [x] **11. Studio.** Create up to 8 km, brushes up to 128 m, save, reopen, a road and a grove placed on it. Undo of a
  stroke, since blocks are shared and keeping the old ones costs nothing.
- [x] **12. Everything together.** All Engine tests that touch land, roads or drawing, Studio's `racing.sh`,
  `pursuit.sh` and `templates.sh`, a sample land with a road, a cut, a fill and a tunnel through it; the documents.

## Evidence

All on 2026-12-24 and 2026-12-25, Apple silicon, 8 fast cores. Cells of 1 m unless it says otherwise.

| What | Before | After |
| --- | --- | --- |
| Memory of a square kilometre of hills | about 1.3 GB | 41 – 63 MB |
| Largest land Studio makes | 160 m a side, 80 m high | 8 km a side, 1 km high |
| Largest brush in Studio | 24 m | 128 m |
| One press of a brush with a radius of 24 m, all levels and the cut with it | 8.2 ms | 3.8 – 4.2 ms |
| The same with 90 m | 55 – 64 ms | 8.5 – 9.3 ms |
| The same with 128 m | 100 – 117 ms | 13 – 14.5 ms |
| Studio's memory for one long stroke of 128 m, 60 moves | 900 MB | 173 MB |

"Before" for the brushes is the first form of this stage, before the work was shared among 8 threads; one thread and
eight give the same land to the last bit.

- **Saving.** A square kilometre of hills with its levels: 137 ms, 23 MB in 43 files. The 25 regions around who looks are
  read in 92 ms. A save that is stopped halfway leaves the last one whole, and nothing of its own.
- **Cutting.** 5 km of road: 461 ms at the finest level, 209 ms at all the others together, a few columns a frame while
  one looks on. Nothing is cut where nothing changed: looking costs 0.17 ms.
- **Drawing.** Flying over the land, 900 frames: 8 ms at most, with plants 8 ms at 246,000 to 330,000 triangles. A square
  of the mesh is made in 0.28 ms. In Studio an 8 km land runs at 120 frames a second at rest and at about 17 ms a frame
  under the 128 m brush.
- **Streaming.** Ten times down a 3 km road and back at 200 m/s, the land and its roads coming and going with the cells:
  as much memory in use as after the first time.
- **Driving.** A car at 90 km/h through a tunnel and over a filled hollow is never off the road, and stays within 4 mm of
  its line; across country at 50 km/h it never leaves the ground.
- **Unit tests:** 42 in `azora-landscape`, 8 of the ground, 3 of drawing. **Tests that pass:** `ground`,
  `world-partition`, `land-driving` (new), `plants-drawn` (new: compares pixels with and without plants), `foliage`,
  `render-stages`, `scene-environment`, `frame-memory`, `gameplay`, `world-driving`, `pursuit`, `racing-drivers`, the
  five of vehicles and six more; Studio's `racing.sh` and `pursuit.sh`; all eleven starters build.
- **Studio,** driven by a script: a land of 4 km and one of 8 km made, sculpted with every brush, saved, reopened, undone
  and redone; a road and a grove placed on it; two scenes in turn without losing what is not saved; a car driven in Play
  through a cut and a tunnel.
- **Heightfields** look as before: against the old program the pictures differ by 0.02 to 0.03 of 255, but for the grass
  that stage 0 left on a roundabout's island. Their plants had vanished along the way, which no test saw;
  `plants-drawn` does now.
- **`scene-game` fails as it did before stage 0.**

**The compiler.** Two faults were found here and repaired in `azora-lang` on 2026-12-25. Values of a type from a module
that only another module imports were not freed when given away, and those of a `Copy` pack were not copied into an
array; that was the memory of the long stroke. And `azora test --llvm` ran tests before the program's constants were
made.

**Left for later stages.**

- The sun's sharp shadows reach 40 m around the one who looks, as they did; a far mountain does not shade a valley.
- Light that bounces off the land does not reach what stands on it. It does from a heightfield, close
  to the one who looks.
- A road's own mesh is still built whole for every change. Tiles are stage 3.
