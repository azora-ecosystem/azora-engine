# Azora GeoForge — design and plan of 2026-12-23

**Turn real-world geographic data into playable 3D worlds.**

**Status: proposed. Nothing is built until the owner approves it.**

## Goal

Pick a city, a region or a country in Studio and get it as a 3D world: its relief, roads, buildings, water and
vegetation, generated while you watch and adjustable all the way. When it is right, turn it into static meshes and a
landscape for the finished product. The editable version stays in the project.

**Not in this design:** satellite photographs draped over the ground, photogrammetry, interiors, live traffic or
weather data, a round planet.

**Would make it a failure:** a second procedural generator or a second streamer beside the ones the Engine has; an
Engine that reaches for the network; work done by hand that disappears without a warning; a finished game that breaks
a data licence because nobody told its author.

## Approaches

| Approach | For and against |
| --- | --- |
| **Real data fills the plan of the existing generator** (proposed) | `WorldPlan` already holds roads, junctions and buildings, and World Partition already caches and streams its cells. GeoForge replaces the noise with data. The plan has to learn real shapes first |
| GeoForge makes its own entities and streams them | Quicker to a first picture. A second generator and a second streamer, which the owner ruled out |
| Converting outside the Engine | Needs third-party tools, and nothing is generated live |

## What exists today, and what it means here

Read in the sources on 2026-12-23.

| Part | Today | What GeoForge needs |
| --- | --- | --- |
| Non-heightfield landscape | `Field` in `azora-landscape`: signed distances on one dense grid, at most 6.5 million samples. At 5 m cells that is about 2 km x 2 km x 200 m. Found only through a Studio plugin's id | Many small fields side by side, coarser with distance, in a binary file |
| Roads on it | Cut and fill work on heightfield images only (`gradeGround` in `ground.az`) | The same for fields, and tunnels |
| Plants on it | Foliage stands on heightfields only; the plants are grass and fir | Any ground, and broadleaf trees |
| Junctions | `RoadJunction` draws a T, a crossroads at right angles or a roundabout | Any number of arms at any angle |
| Rivers and lakes | `River`, `RiverPoint` and `Lake` are declared. No system draws them and no query finds them | Both, in the water package itself |
| World Partition | Loads `.azcell` cells with `.azmesh` and `.azcol` beside them. Nothing in the Engine writes them. Imports `engine.game` | A writer; the import gone |
| Generator | `planWorld` makes a plan from noise and `generateWorldCell` turns it into cells. Buildings are boxes, roads one of three kinds | Outlines, roofs, road widths, bridges, areas |
| Drawing far from the origin | Positions reach the GPU as 32-bit floats. They are 4 mm apart at 50 km and 31 mm at 300 km | Drawing relative to the camera, for countries |
| Threads | Each `async` call gets a real thread natively. No native Engine code does its work that way yet | A few workers with a queue |

## Packages

`azora-water` becomes `azora-hydro` first, module `engine.water` becomes `engine.hydro`. Components keep their names, so
saved scenes load unchanged.

| Package | Module | Built on | What is in it |
| --- | --- | --- | --- |
| `azora-geo-forge-core` | `engine.geoforge.core` | core, ecs, io, math, scene, jobs, procedural | Coordinates, file readers, the clipped store, `GeoRegion`, edits, notices |
| `azora-geo-forge-landscape` | `engine.geoforge.landscape` | geo core, landscape | Elevation to fields |
| `azora-geo-forge-roads` | `engine.geoforge.roads` | geo core, roads | Streets, motorways, junctions, bridges, tunnels |
| `azora-geo-forge-buildings` | `engine.geoforge.buildings` | geo core | Outlines to walls, roofs, windows |
| `azora-geo-forge-vegetation` | `engine.geoforge.vegetation` | geo core, foliage | Forests, parks, tree rows, single trees |
| `azora-geo-forge-hydro` | `engine.geoforge.hydro` | geo core, hydro | Rivers, lakes, coasts |
| `azora-geo-forge-streaming` | `engine.geoforge.streaming` | the ones above, world-partition | Which cells are made, when, and conversion to static |
| `azora-geo-forge` | `engine.geoforge` | all of them | The family in one import |

`-core` is an addition to the owner's list: the submodules share it, and the family package cannot be both what they
import and what imports them. The layers do not know each other. They meet in the plan: roads write where they cut,
buildings and vegetation read it.

What is useful without geographic data goes to the package it belongs to: tiled fields, cutting and tunnels to
`azora-landscape`, junctions with any arms to `azora-roads`, rivers and lakes to `azora-hydro`, the cell writer to
`azora-world-partition`, wider plans to `azora-procedural`.

## Components and systems

All on one entity, the region. A layer left out is a layer not made.

| Component | Says |
| --- | --- |
| `GeoRegion` | Name, centre in latitude and longitude, extent or border, seed, `mode`: `Dynamic` or `Static` |
| `GeoSource` (children) | One file: elevation, map or land cover, its order and its notice |
| `GeoLandscape` | Cell size near and far, height scale, smoothing, how buildings and trees are taken out of the elevation |
| `GeoRoads` | Which classes, lanes and widths where the map says nothing, junction radius, sidewalks |
| `GeoBuildings` | Storey height, height where it is unknown, roofs, facades, detail |
| `GeoVegetation` | Density and mix for each kind of land |
| `GeoHydro` | Which rivers, widths and depths where unknown, sea level |
| `GeoStreaming` | Cell size, radii, threads, milliseconds a frame |

| System | Phase | Does |
| --- | --- | --- |
| `readGeoSources` | `PreUpdate`, editor | Opens the clipped store, notices a changed source |
| `planGeoCells` | `PreUpdate`, editor | Finds which cells a change touches and queues them, nearest first |
| `makeGeoCells` | worker threads | One cell of one layer: data to plan to geometry |
| `commitGeoCells` | `PreUpdate`, editor | Puts finished cells in the world within the time allowed. The old cell stays until then |

They take `World`, `Time` and the camera as parameters. None imports `engine.game`.

World Partition will ask for cells instead of calling one generator: it lists what it wants, a generator answers. The
recipe of today becomes one generator, GeoForge another.

## Data, licences and notices

Checked on 2026-12-23: the GLO-30 licence was read whole, in its 2020 text, and the OSM Foundation's guidance on
attribution and games. For Geofabrik and WorldCover only search results were seen. Each is read again, in its current
text, before its download is built. This is not legal advice.

| Data | From | Format | Licence | What it asks |
| --- | --- | --- | --- | --- |
| Elevation, 30 m, world | Copernicus GLO-30 | GeoTIFF | Free; copying, distribution and modification allowed | The "produced using Copernicus WorldDEM-30 ..." notice and a no-liability sentence |
| Roads, buildings, water, borders, names | OpenStreetMap, as Geofabrik extracts | `.osm.pbf` | ODbL 1.0 | Naming OpenStreetMap and the ODbL; a database made from it is offered under the ODbL |
| Land cover, 10 m, world | ESA WorldCover 2021 | GeoTIFF | CC BY 4.0 | Attribution |
| The user's own, such as national lidar | A file | GeoTIFF | The user's | A notice typed in |

- **The elevation is a surface model.** It includes roofs and treetops. Under mapped buildings and forests the ground is
  taken from around them. This helps, and dense centres will still be soft. Lidar terrain, where a country publishes it,
  is much better, which is why own files are supported from the first stage.
- **OpenStreetMap in a finished game.** The OSM Foundation treats a game as a produced work: name the source on the
  start screen, in the credits or in a menu. A game that ships the *dynamic* version ships a database, which has to be
  offered under the ODbL. Studio says so when it is chosen.
- **Not used by default:** the public Overpass server, which asks applications not to rely on it, and Nominatim, which
  forbids search as you type. Places are searched in the downloaded file.
- Overture Maps was looked at. Its buildings are under the ODbL too, and its GeoParquet files need another set of
  decoders. It can be added later as one more reader.

Readers are written in Azora: GeoTIFF (plain, LZW, Deflate, with predictors), `.osm.pbf`, inflate.

**Notices** are collected by the region, from the sources it used, into `NOTICES.txt` and a component a game can show.

## Downloads and the offline cache

- The Engine never uses the network. Studio downloads, through the system's own API, after a question that names the
  provider, the licence and the size.
- Files go to one cache shared by all projects, with a limit and a button to clear it.
- The project keeps only what lies in its region, clipped and indexed by cell, under `GeoForge/<region>/data`. From
  then on it works offline, on another machine too.

## Coordinates

- Each region has its own transverse Mercator projection around its centre, on WGS84. 1 unit is 1 m, X is east, north is
  -Z as in `Wind`, height is above sea level.
- Its error grows with the square of the distance east or west of the centre: about 1 mm per km at 10 km, 1.1 m per km
  at 300 km.
- Everything is computed in 64 bits. Drawing far from the origin stays exact enough to about 50 km. For countries,
  positions are taken relative to the camera before they become 32-bit. That touches every shader's inputs, so it is a
  stage of its own.

## Dynamic and static

```
GeoForge/<region>/
  region.azon        settings and the version of the dynamic world
  data/              clipped data                                  always kept
  edits.azon         what was changed by hand, by map id           always kept
  static/            cells, meshes, collisions, landscape tiles    made by Convert
    made-from.azon   the version of the dynamic world it came from
```

- **Dynamic:** a change makes only the touched cells of the touched layer again.
- **Edits by hand** (a building's height, a road's lanes, something removed or moved) are kept beside the data under the
  map's own ids. They survive regeneration and newer data.
- **Convert to static** writes ordinary cells: `.azcell`, `.azmesh`, `.azcol` and landscape tiles. The finished game
  loads them with World Partition alone, without GeoForge or its data.
- **The warning.** The first change in dynamic mode while a static version exists asks: *"Changing the dynamic version
  deletes the static one: 214 cells, 380 MB, 6 changed by hand. You will have to convert again."* **Cancel** or **Change
  and delete**. The static version goes to the Trash. Nothing is asked in static mode, and looking around in dynamic
  mode asks nothing.
- Converting to a new version writes beside the old one and replaces it only when complete.

## Studio

A **GeoForge** panel, opened from the World menu:

- a flat map of the data: search a place, take its border (city, county, country) or draw a rectangle, with an estimate
  of cells and size before anything is made;
- the layers with a switch, progress and time for each; their settings are the components above, so every one is in the
  Inspector, with undo;
- `Dynamic | Static`, **Convert**, and what the static version was made from;
- sources, notices and the cache.

## Stages

Each is usable by itself, and ends with module tests, a headless project under `tests/` through `tools/harness.sh`, the
old tests of every package touched, a Studio script, measurements and this file brought up to date. Test data is
written by the tests themselves, so no data set enters the repository.

- [ ] **0. `azora-hydro`.** The rename everywhere it is named.
- [ ] **1. Relief.** Core, GeoTIFF, projection, tiled fields with distance levels, collision, the panel with a file or a
  download. *Usable: drive over real mountains.*
- [ ] **2. Roads.** `.osm.pbf`, roads, junctions with any arms, bridges, tunnels, cutting the field, the lane graph.
  *Usable: a real road network, with the traffic of `azora-driving`.*
- [ ] **3. Dynamic and static.** Edits by hand, Convert, the warning. *Usable: ship what stages 1 and 2 make.*
- [ ] **4. Buildings.** Outlines, parts, heights, roofs, facades, distance levels, collision. *Usable: a city.*
- [ ] **5. Water.** Rivers and lakes made real in `azora-hydro`, then from data, beds cut, coasts to `Ocean`.
- [ ] **6. Vegetation.** Plants on any ground, broadleaf trees, forests and parks from the map and land cover.
- [ ] **7. Countries.** Drawing relative to the camera, streaming at speed, limits for memory and disk.

Stage 3 comes before buildings on purpose: every later layer then arrives with its static form instead of having it
added afterwards.

## Risks

1. **Speed is not known yet.** Fields with distance levels are measured at the start of stage 1, on a mountain and on a
   plain, before the rest is built on them.
2. **Map data has holes.** Heights and lanes are often missing. What is guessed is marked, and can be shown in colour.
3. **Other work in the same files.** Junctions meet the racing work in `azora-roads`; changes there wait
   until it is done.
4. **Allocation from threads** by Engine code is untried. A test with several workers comes before the workers are used.

## Evidence

Filled in as stages end.
