# Roads, streets and decals — design and plan of 2026-12-23

Draw a street on the land and have a real one: lanes, curbs, sidewalks, markings, signs, signals, stops, bridges and
tunnels, that follows the land when the land changes, and every part of which can be changed by hand.

**Status: approved by the owner on 2026-12-24.** The owner chose the sculpted landscape of `azora-landscape` as the
only land new work is built on, in place of the heightfield this plan first proposed. It replaces R1–R8 of the
[plan of 24 November](WATER_ROADS_VEGETATION_PLAN_2026_11_24.md) and answers the open items of the
[road roadmap](0.1/roads/README.md). Steps of the stages done:
[stage 0](ROADS_STAGE_0_GROUND_2026_12_24.md), [stage 1](ROADS_STAGE_1_LANDSCAPE_2026_12_24.md),
[stage 2](ROADS_STAGE_2_DECALS_LIGHTS_2026_12_26.md), [stage 3](ROADS_STAGE_3_NETWORK_2026_12_28.md),
[stage 4](ROADS_STAGE_4_INTERSECTIONS_2026_12_29.md),
[stage 5 work and measurements](ROADS_STAGE_5_FOLLOWING_THE_LAND_2026_12_30.md).

**31 December update.** [Procedural roads, Studio and TestRoads](ROADS_PROCEDURAL_2026_12_31.md)
records the implementation across stages 6–9 and 12. The tables below describe the goal. The dated update
distinguishes shipped controls, experimental layouts and work still needed.

## Goal

1. **Simple to draw.** Pick a road, click twice, there is a street. Cross another one, there is an intersection with the
   right markings, signs and signals.
2. **Deep when wanted.** Every lane, corner, sign, arrow, phase and pillar can be changed, and stays changed.
3. **At home in the Engine.** Small components and systems, the same in Studio and in the game; traffic, physics,
   vegetation, weather and streaming read one network.
4. **Looks real,** by day, at night, wet and under snow.

**Not in this plan:** the economy of a city builder, buildings and zoning, pipes and power lines, parking lots and
garages, people walking about (they get sidewalks, crossings and a walking graph; the crowd is a plan of its own),
legal certification of road designs. Regional markings cover Romania, Europe, the US and the UK.

**Would make it a failure:** work done by hand that a rebuild throws away; a second road system beside the first; a
rebuild of the whole network for one moved point; games and scenes of today that look or drive differently; a road
that only looks right from above.

## What exists today, and what it means here

Read in the sources on 2026-12-23.

| Part | Today | What it needs |
| --- | --- | --- |
| Roads | `SplineRoad` with ordered `RoadPoint` children; equal lanes, a shoulder, one crossfall | Any cross-section: curbs, sidewalks, medians, bike, bus and tram lanes |
| Junctions | `RoadJunction`: a T, a crossroads at right angles or a roundabout, placed by hand inside a circle | Any number of arms at any angle, made by drawing |
| Rebuild | Any change builds the whole network again | Only what the change touches |
| Markings | Strips of triangles in one plain colour, 3 m dashes with 6 m gaps | Decals with wear, the patterns of the standard |
| Signals | Drawn boxes; the through road is always green | Phases, and drivers that obey them |
| Lane graph | `LaneGraph`: directed lanes, turns, routes. Used by `azora-driving` and `azora-pursuit` | Speeds, priorities, signals, stable identities, local updates |
| Decals | None. Only [the proposal](../proposals/DECALS.MD) | The package |
| Land | `azora-landscape`: signed distances, so caves and overhangs, with brushes to raise, dig, smooth, flatten and hollow out. One dense grid of at most 6.5 million samples; Studio makes it up to 160 × 80 × 160 m. **Roads do not cut it, plants do not grow on it** | A town's size, kept only where the surface is; cut and filled by roads; plants |
| Land of older scenes | `HeightfieldTerrain`, an image of heights. Roads cut and fill it | Keeps working for the games that have it. Nothing new is built on it |
| Lights | **The 8 nearest lamps light the scene**, without shadows | Hundreds: one street at night has more than 8 |
| Reflections | A wet surface takes on the colour of the sky, nothing else | Lamps and buildings mirrored on wet asphalt |
| Repeated meshes | One draw each; only plants, particles and lightning are instanced | Instances for lamps, signs, posts and barriers |
| Weather | One wetness and one snow cover for the whole scene. Tyres do not feel either | Wetness and snow by lane, and grip |
| Scene files | An entity's parent and components. Relations are not saved | Stable keys in the components |
| Materials | 11, of which one asphalt | About 25 more |
| Studio undo | 512 entity records | One record for one action: a large street grid would use up the history |

**The dependency to turn around first.** `azora-gpu`, `azora-render`, `azora-foliage` and `azora-landscape` import
`azora-roads`. Decals need `azora-gpu`, so roads cannot use decals until those four stop knowing about roads.

## Approaches

| How roads are described | For and against |
| --- | --- |
| **A network: nodes, segments between them, a road type for the cross-section** (proposed) | Every segment has an identity, so an edit is local and things attached to it survive. Needs a real solver for intersections |
| More fields on `SplineRoad` and `RoadJunction` | Less to write now. A spline runs through several junctions, so lanes, speeds and overrides have nothing stable to hold on to |
| A kit of ready-made pieces | Quick to look good. Fixed angles and widths, and does not follow the land |

| How markings are drawn | For and against |
| --- | --- |
| **Decals laid on the road's own triangles** (proposed, for markings) | Exact on bends and slopes, wet and snowy with the road, cheap |
| **Decals projected from a box** (proposed, for dirt, cracks, oil, tyre marks, leaves) | Lie on anything. Costs more per pixel, stretch on steep faces |
| Painted into the road's texture | Cheapest to draw. Blurred up close, or very large textures |

## Packages

| Package | Module | What is in it |
| --- | --- | --- |
| `azora-scene` | `engine.scene.ground` (new) | The agreement between land and what stands on it: who asks for a cut, a fill, an opening or a bare patch, and who answers for the height |
| | `engine.scene.cells` (new) | The agreement between a world kept in cells and what is in them: what is written, read and baked for a cell, and when it is ready |
| `azora-landscape` | `engine.landscape` | The land: large, sculpted, cut by the ground, with plants and distance levels |
| `azora-decals` (new) | `engine.decals` | Decals laid on triangles, projected decals, their materials, fading and limits |
| `azora-roads` | `engine.roads.network` | Nodes, segments, road types, curves, keys, changes |
| | `engine.roads.solve` | Heights, intersections, structures |
| | `engine.roads.surface` | Triangles, contact, distance levels, bare ground |
| | `engine.roads.markings` | Lines, crossings, arrows, words, as decals |
| | `engine.roads.signs`, `.signals`, `.transit`, `.furniture` | One each |
| | `engine.roads.weather` | Water, snow and ice by lane, grip |
| `azora-roads` | `engine.roads.streetpaint` | Scene-wide Custom, RO, EU, US and UK marking profiles. Sign faces, lettering and signal rules remain future work. |

The cross-section and height solvers are independent of the marking profile. Regional paint values are in `regionalLine`.
Land, plants and renderer read `engine.scene.ground` and no longer import roads. In the same way `azora-world-partition`
reads `engine.scene.cells`: it does not know roads, and roads do not know it.

## The model

### What is saved

| On | Component | Says |
| --- | --- | --- |
| A node | `RoadNode` | Its key |
| | `RoadIntersection` | Control, corner radii, crossings, islands, each `Automatic` until set |
| | `Roundabout` | Radius, lanes, apron, island |
| | `SignalPlan` | Phases and times, once somebody changes them |
| A segment | `RoadSegment` | Its key, its two nodes by key, the curve's two handles, the road type |
| | `RoadElevation` | `Automatic`, `OnGround`, `Bridge` or `Tunnel`, height above the ground at both ends |
| | `RoadSides` | What stands left and right: trees, grass, wider sidewalk, sound barrier, lamps, railing |
| | `BridgeStyle`, `TunnelStyle`, `RoadBanking`, `SpeedLimit`, `RoadWear` | Only where they differ from the type |
| A child of either | `HeightPin`, `LaneLink`, `RoadMarking`, `RoadSign`, `SignalHead`, `StreetProp`, `TransitStop`, `Crosswalk` | One thing set by hand, and its place: `OnRoad` with metres along, metres aside, height and turn |

- **A road type** is an `.azon` file: an ordered list of strips from left to right, each with its use, width,
  direction, height, surface, edge marking, and what is attached. Streets share it; changing it changes them all. The
  plan of November had a child entity for each lane; ten thousand segments would have carried the same lanes ten
  thousand times.
- **Keys** are saved, not entity numbers, so they survive undo, streaming and data from maps. At run time a system keeps
  the relations `StartsAt`, `EndsAt` and `OnRoad` in step with them, for queries from both ends.
- **Old scenes** load as before. `SplineRoad` and `RoadJunction` become a second source of the same network, and look and
  drive as they do today. **Convert to Network** in Studio turns them into the new form.

### Automatic until touched

Markings, signs, signals, lamps, pillars, crossings and corners are made by rules. They are not entities: a town has
tens of thousands. Each has a stable name made of its segment, its rule and its place in it.

- Moving, changing or removing one makes it a child entity that says so. The rule steps aside for that one only.
- It is held by metres along and aside, so it goes with the road when the road moves.
- When a segment is split or joined, what is on it is given its new place. If that place is gone, Studio lists it.
  Nothing disappears silently.
- **Back to Automatic** removes the override, for one thing, a segment or a selection.
- For what no setting covers, **Make Editable Mesh** turns a stretch into a mesh for the modelling tool. It no longer
  follows the land, and Studio says so first.

### What runs

All with `editor: true` unless they only make sense in play.

| System | Phase | Does |
| --- | --- | --- |
| `linkRoads` | `PreUpdate` | Keys to relations; collects what changed |
| `solveRoadHeights` | `PreUpdate` | Heights of changed segments and those they pull along |
| `solveIntersections` | `PreUpdate` | Mouths, corners, islands, movements |
| `cutGround` | `PreUpdate` | Cuts, fills, openings and bare patches, for the land and the plants |
| `buildRoads` | `PreUpdate`, workers | Triangles, contact, decals, instances and lanes of the changed tiles, put in place together |
| `runSignals` | `FixedUpdate` | Phases, buttons, sensors, priority for trams and buses |
| `weatherRoads` | `FixedUpdate` | Water, snow and ice by lane |
| `drawRoads`, `drawRoadShadows`, `drawDecals` | `RenderOpaque`, `RenderShadow` | Drawing, moved out of `engine.render.scene` |

`LaneGraph`, `roadSurfaceAt` and `castPavement` keep their form, so driving, racing and chases go on working.

## What can be built

### Roads

| Family | Types |
| --- | --- |
| Streets | Alley, residential with parking, one-way, dead end with a turning circle, collector with a shared centre turn lane, parallel, angled and perpendicular parking |
| Avenues | 4, 6 and 8 lanes, with and without a median, one-way with 2 to 4 lanes, unequal sides (2+1, 3+2), boulevard with trees |
| Highways | Two-lane rural, 2 to 5 lanes each way, shoulders with rumble strips, express lanes behind a buffer, median barrier, ramps and loops, lanes for speeding up and slowing down |
| Transit | Bus lane at the curb or in the middle, bus-only road; tram in the street, on its own bed (grass, ballast, paved), tram-only |
| Bicycles | Painted, buffered, protected by a curb, posts or parked cars, two-way, raised, shared path, waiting boxes, shared-lane markings |
| On foot | Sidewalks from narrow to wide, pedestrian street, paths, footbridges and underpasses |
| Unpaved | Gravel and dirt |

Everything is a list of strips, so a type nobody thought of is made in the editor and not in code. A change of type
along a road gets a taper of the right length by itself.

### Intersections

- **From drawing:** T, Y, X, skewed, five arms and more, staggered; merges and splits; a road over another stays over it.
- **At will:** turn lanes with tapers, slip lanes with islands, openings in a median, places to turn around, raised
  crossings, crossings between intersections, curb extensions.
- **Roundabouts:** mini, one lane, several lanes, with lanes that lead out by themselves. Placed on an existing
  intersection, with a size.
- **Interchanges:** diamond, diverging diamond, single point, cloverleaf, partial cloverleaf, trumpet, stack, directional
  T. They are ordinary networks saved as one piece, so the user's own are saved the same way.
- **Control:** none, yield, stop on the side road, stop on all arms, signals. Chosen from the roads that meet, or by hand.

How one is solved: arms are sorted by angle; each corner gets a curve tangent to both edges with the requested radius;
each road is cut where its corners begin; heights are carried over from the arms so water runs off; the middle is
triangulated with islands as holes, on the very points where the roads end, so there is no crack. What cannot be built
(an arm at too sharp an angle, a radius that does not fit) says why and leaves the last good state.

### Markings, signs, signals

- **Markings:** edge, lane and centre lines in every pattern, stop and yield lines, crossings of each kind, arrows,
  words, bicycle and bus symbols, coloured lanes, hatched islands, parking bays. Paint has thickness, wear where wheels
  run, and reflects headlights.
- **Signs:** regulatory, warning, guide, route shields, street names, school, bicycle and railway. Faces are vector
  drawings made into one atlas, sharp up close; texts such as street names and exits can be typed. Posts, breakaway
  bases, overhead frames, or on the signal's arm.
- **Signals:** three lamps, arrows, flashing yellow arrow, walk and countdown, bicycle, tram bars, beacons, railway
  gates. On an arm, a wire, a post or a frame. Timed, called by sensors and buttons, or linked into a green wave; walk
  before green; priority for transit. Movements that would collide cannot be green together.
- **Lamps:** cobra head, double on the median, high mast at interchanges, decorative, for paths, for tunnels. Sodium or
  LED, lit by darkness.

### Bridges, tunnels, walls

- Raise a road and it becomes an embankment, then a bridge; lower it and it becomes a cut, then a tunnel. The heights at
  which that happens belong to the road type. Both can be forced or forbidden for a segment.
- **Bridges:** slab, girder, box, arch, truss, cable-stayed, suspension, footbridge. Deck, joints, bearings, pillars that
  keep off the lanes and tracks below, abutments, railings, clearance signs.
- **Tunnels:** rectangular or arched, lining, portals, ventilation, lamps, drains. The land above stays. Too little earth
  above is reported.
- **Walls** hold a cut or a fill where a slope does not fit.

### Stops

Bus stops at the curb, in a bay and on an extension; tram stops at the curb, on an island and in the middle. Shelter,
bench, sign, tactile paving, ramps, markings. Rails lie in the paving with their groove, with switches and crossings;
the wire hangs from poles or from walls. `TransitLine` names stops in order, so a bus or a tram can run it.

## How it follows the land

1. Heights are solved from the land **without** roads, so a road never reacts to its own cut.
2. The solver moves as little earth as it can within the greatest slope, the smoothest change of slope, the pins, the
   crossings and the headroom.
3. When the land changes under a road, only the segments above the change are solved again, and their neighbours as far
   as a pin or an unchanged height.
4. Where the new land asks for a bridge or a tunnel, it is made, unless the segment says otherwise.
5. What was set by hand holds. If it can no longer be right (a pin on a slope that is now too steep), the place is marked
   with its reason, and nothing is moved secretly.
6. Take the road away and the land underneath is as it was sculpted.

**The land is the sculpted landscape,** and only that. What is sculpted is kept as it is; what stands on it is cut out of
a copy, piece by piece, where it changed.

- **Cut and fill** are solids, not heights: a bank with its slopes is joined to the land, and the space over the road is
  taken out of it, up to where the slopes come out into the open. The slope is a setting of the road type.
- **A tunnel** is a tube taken out of the mountain. The land above it stays, and can be sculpted while the tunnel is there.
- **Sculpting** goes on under roads as anywhere else. The brush changes the land beneath, and the road is solved again
  over it.
- **Size.** The land is kept in small blocks, only where its surface passes; all else is one bit, earth or air. The brushes,
  the mesh and contact already work block by block, so they stay as they are. How much memory a square kilometre takes at
  which fineness is measured at the start of stage 1, before anything is built on it.

## How it looks

**Materials.** Asphalt new, worn and patched; concrete slabs with joints; cast and granite curbs; sidewalk concrete,
brick, stone and cobbles; tactile paving; paint white, yellow, red and green; bridge concrete, steel galvanised, painted
and rusted; sign sheeting; glass; rails, ballast, tunnel tiles, gravel, dirt. No texture repeats visibly: large-scale
tone, wheel tracks, oil in the lane's middle, cracks, sealed cracks, patches, manholes and drains vary along the road
from its own coordinates. `RoadWear` runs from new to broken.

**Weather.** Each lane holds water, snow, packed snow and ice.

| | Seen | Felt |
| --- | --- | --- |
| Rain | Darkens first where wheels run, flows with the crossfall to the gutter, stands in ruts and low places, rings from drops, spray behind cars | Less grip with depth and speed, up to floating |
| Drying | Wheel tracks dry first, gutters last | Comes back by lane |
| Snow | Covers markings, is pressed grey in the tracks, lies in banks at the curb, stays longer on bridges and in shade | Snow, packed snow and ice each with their grip |
| Night | Lamps, signals and headlights mirrored in the wet road; paint and signs shine back | – |

Bridges, tunnels and shelters keep what is below them dry. Freezing needs a temperature, which the weather does not
have yet: a `Temperature` part in `azora-weather`, and without it a guess from whether it snows. Grip changes only where
the scene has `RoadWeather`. New networks get it, games of today do not.

**What the renderer needs for that.** Lights and projected decals sorted into cells of the view, so a pixel asks only
those near it and a street can have hundreds. A lamp on a bridge must not light the road under it. Reflections of the
previous frame, looked up only where a surface is smooth and wet. Instances. Reflective paint.

## In Studio

```
┌ Roads ───────────────┐ ┌ Viewport ─────────────────────────────────────────┐
│ ⌕ Search roads       │ │  Straight  Curve  Free  Grid  Parallel  Roundabout│
│ Streets  Avenues     │ │                                                   │
│ Highways Transit     │ │            ╭───────── 84 m · 4.2 % · R 60 ──╮     │
│ Bikes  Paths  Yours  │ │   ●━━━━━━━━╯                                ○     │
│ ┌────┐ ┌────┐ ┌────┐ │ │        height  +6.0 m  →  bridge                  │
│ │2+P │ │4+M │ │Tram│ │ │                                                   │
│ └────┘ └────┘ └────┘ │ │  ⌖ Snap: grid · angle · road · length · contour   │
│ Upgrade ▾  Bulldoze  │ └───────────────────────────────────────────────────┘
│ ─ Selected ───────── │ ┌ Cross-section ────────────────────────────────────┐
│ Avenue, 4 lanes      │ │ walk │ bike │ ↑ │ ↑ │ median │ ↓ │ ↓ │ bike │ walk│
│ Height   Automatic ▾ │ │  2.4    1.8  3.3 3.3   4.0    3.3 3.3  1.8    2.4  │
│ Speed    35 mph      │ └───────────────────────────────────────────────────┘
└──────────────────────┘
```

**Level one, drawing.** Choose a road and click. Tools: straight, curve, free drawing that is fitted to clean curves,
grid, parallel at a distance, roundabout, interchange, replace the type of a road, bulldoze. Two keys change the height.
While drawing, the finished road is seen in place with its length, slope, radius and cut or fill, and in red with the
reason where it cannot be built. It snaps to roads, ends, angles, lengths, the grid and contour lines.

**Level two, touching.** Without any tool: drag a node, drag a road to bend it, hold a key to split it. Point at an
intersection and a small bar offers its control, crossings, corners and roundabout. **Upgrade** paints trees, bike
lanes, sound barriers or lamps onto roads. A sign or a lamp is dragged like anything else.

**Level three, editors.**

| Editor | For |
| --- | --- |
| Cross-section | Add, drag, widen and turn round lanes; saved as a type of one's own |
| Lane connections | Draw which lane leads where; forbid turns |
| Signals | Phases as bars on a time line, played on the intersection |
| Profile | The road from the side: land, road, pins, bridges, tunnels, headroom |
| Standard | Signs and markings of the country, texts, the user's own |

A list of problems flies to each. **Drive From Here** puts a car on the road. All of it goes through commands, so
scripts, tests and the assistant can do it too, and one action is one undo.

## How it streams

Roads work with `azora-world-partition` from the first stage that saves them, not as a last step. What stands in the way
today: a road is cut where a cell ends and its curve breaks there; a cell that arrives has every road of the world built
again; baked cells hold meshes and contact but no lanes; and what comes from a cell can be seen in Studio, not changed.

- **Who holds what.** A node is written in the cell it stands in. A segment is written in every cell it passes through,
  under one key, with its two nodes, its solved heights and where it ends at each intersection. It is loaded once and
  stays until the last cell that holds it goes. All arms of an intersection are therefore there whenever it is.
- **Nothing is solved over a gap.** Playing reads the solved heights and ends; only an edit solves. So a road looks the
  same whichever of its cells are loaded, and in whatever order they came.
- **Only where it changed.** The ground says which places changed, and the land cuts only the blocks there. A cell that
  arrives costs its own roads and nothing else.
- **Ready means drivable.** A cell counts as loaded once its land is cut and its contact is in place. Until then the
  cell before it stays, so no car meets land where a road should be.
- **Lanes reach farther than cells.** The lane graph of the whole world is kept in a compact form, so traffic, chases and
  routes plan over what is not loaded.
- **Far away** a road is one strip from an overview of the world, so it does not end in nothing at the edge of the loaded
  cells.
- **Baked for the finished game:** triangles, contact, markings, instances and the land already cut.
- **In Studio** roads are drawn across cells as if there were none. The cells under the tool are held; one edit writes
  every cell it touched, and undo brings back a cell that has gone meanwhile. If an edit reaches into a cell that is not
  loaded, it is loaded first.
- **Generated worlds** (`azora-procedural`) make this network too, in place of pieces that end at the cell.

## Speed

Targets from the road roadmap, on the reference desktop, with 100 km of roads and 200 intersections: first preview of an
edit under 50 ms, finished local rebuild under 250 ms, under 2 ms of that on the main thread, and no work anywhere else.
Driving through cells at 250 km/h keeps every frame inside its time, and memory after ten laps is what it was after one.
Added here: a street at night with 300 lamps, wet, at 60 frames a second at the native size of the window.

- Tiles of 64 m with their own triangles, decals and instances, in three distance levels; far away a road is one strip.
- Workers with a queue; an edit that is overtaken is dropped. Proven in stage 0: building tiles on 8 threads is 6 times
  as fast as on one, with the same result.

## Stages

Each ends in something that can be used, with unit tests, a headless project under `tests/`, a Studio script, pictures
from above and from the driver's seat, the old road, driving, racing and chase tests, measurements, and this file
brought up to date. Each brings the materials it needs. An edit is always checked against a clean rebuild: both must be
the same. From stage 3 on, so is a world loaded cell by cell, in several orders, against the same world loaded whole.

- [x] **0. Ground** (2026-12-24, [evidence](ROADS_STAGE_0_GROUND_2026_12_24.md#evidence)). `engine.scene.ground`; land,
  plants, `azora-gpu` and renderer stop importing roads; drawing becomes systems of `azora-roads`; workers tried. The
  planting island of a roundabout stays green. *Nothing looks different: pictures before and after are compared.*
- [x] **1. The landscape** (2026-12-25, [evidence](ROADS_STAGE_1_LANDSCAPE_2026_12_24.md#evidence)). Blocks in place of
  the dense grid, so it grows to a town's size; distance levels; plants on it; cut, fill and tubes by
  `engine.scene.ground`, first with the roads of today; Studio's size limit goes. The ground says where it changed;
  blocks of land come and go with the cells of World Partition. *Usable: a large sculpted land with a road through it.*
- [x] **2. Decals and lights** (2026-12-26, [evidence](ROADS_STAGE_2_DECALS_LIGHTS_2026_12_26.md#evidence)).
  `azora-decals` with both kinds, fading, limits, a tool to place them; lights and decals by cell; instances. *Usable:
  decals on anything, streets full of lamps.*
- [x] **3. The network** (2026-12-29, [evidence](ROADS_STAGE_3_NETWORK_2026_12_28.md#evidence)). Nodes, segments, types,
  curves, curbs and sidewalks, contact, lanes, old scenes, local rebuild; the panel, straight, curve, free, grid and
  parallel, snapping, height, undo; the cross-section editor. Saved and loaded by cell, drawn across cells. The main
  thread still does more than 2 ms in a frame after an edit (3.5 in the middle, 7.2 at most). *Usable: draw any
  street.*
- [x] **4. Intersections** (2026-12-30, [evidence](ROADS_STAGE_4_INTERSECTIONS_2026_12_29.md#evidence)). The solver,
  corners, islands, turn lanes, tapers, merges, roundabouts, movements, the lane connection editor. Intersections on the
  edge of a cell; the lanes of the whole world; generated worlds make the network. The main thread does more in a frame
  after an edit than before: 4.6 ms in the middle, 9.8 at most, where 2 are wanted. *Usable: a street network that is
  driven by the traffic of today.*
- [ ] **5. Following the land.** Solver and editor implemented. Close the remaining measurements and acceptance
  checklist in the [stage record](ROADS_STAGE_5_FOLLOWING_THE_LAND_2026_12_30.md).
- [ ] **6. Bridges and tunnels.** Decks and tunnels are in use. Verify portals, openings and headroom on complex layouts. *Usable: over a valley and through a mountain.*
- [ ] **7. Regional standards.** Visual profiles and repainting implemented. Verify jurisdiction-specific rules
  for markings, signs, lettering, placement and handedness.
- [ ] **8. Signals.** Control, phases, poles, drivers of `azora-driving` that stop, yield and wait; the signal editor.
  *Usable: a crossing that works.*
- [ ] **9. Transit, bicycles, walking.** Platforms, shelters, track, wire and cycle crossings implemented.
  TestRoads runs tram, bus, trolleybus and regional rail circuits with timed stops, a station, automatic
  barriers and AI driver braking. See [running services](ROADS_PROCEDURAL_2026_12_31.md#testroads).
  Life Forge pedestrians walk on sidewalks, use marked crossings, queue, board and leave at stops.
  Next come switches, a dispatch editor and connected pedestrian journeys across multiple blocks.
  *Usable: a tram through the town.*
- [ ] **10. Weather and wear.** Lane states, the look of rain, snow and ice, reflections, grip, spray, tyre marks, wear.
  *Usable: drive home in the rain.*
- [ ] **11. Street life.** Lamps, benches, bins, hydrants, bollards, trees, barriers, fences, by rule and by hand.
- [ ] **12. Large.** Four interchange sketches implemented. Verify movements and clearance, then baked cells, the overview far away, distance levels, the targets above measured, a
  sample town over many cells, the guide.

The landscape comes first because everything stands on it. Decals come before roads because everything painted is made
of them. Following the land comes after intersections because a network has to be right on flat ground before it is right
on a slope.

## Other work in the same place

- The chase work changed `azora-roads` until 2026-12-23. It is finished, so stage 0 can begin.
- GeoForge needs intersections with any arms, bridges and tunnels. It takes them from stages 4 and 6 and fills this
  network instead of building its own. The large landscape it planned for itself is stage 1 here.
- The racing and chase starters keep their roads until somebody converts them.

## Risks

1. **Intersections** are the hardest part. They are developed against a set of awkward cases (sharp angles, wide next to
   narrow, six arms, short distances between two, slopes) before the tool is.
2. **Edits that spread.** A height can pull a long way. The reach is measured, shown, and ends at pins.
3. **Every material is compiled again** when lights and decals are sorted by cell. Projects do that by themselves on the
   next build; hand-written shaders go on without projected decals.
4. **Size.** Thirteen stages. After each one the order can change, and nothing later is needed for what is done to be used.
5. **A large sculpted land** takes more memory and time than an image of heights. If a square kilometre does not fit at a
   fineness that carries a curb-high bank, the blocks near roads get finer cells than the rest.
6. **Cells and the land.** World Partition streams what stands on the land, never the land itself. That it also streams
   blocks of land is new. Stage 1 tried it: ten laps take no more memory than one, and no wheel is without land.
7. **Vulkan and the browser** draw with other backends. Metal comes first, and what is missing elsewhere is written down.

## Decided by the owner on 2026-12-24

| Question | Decided |
| --- | --- |
| Which land | The sculpted landscape of `azora-landscape`, and only that |
| Where textures come from | Free scans under CC0 (ambientCG, Poly Haven), each named before it is downloaded, varied by our shaders |
| People on the sidewalks | Later, as a plan of its own |
| World Partition | Roads are part of it from the start, not at the end |

## Sources

- **City builder tools:** [Paradox on the road tools](https://www.paradoxinteractive.com/games/cities-skylines-ii/features/road-tools),
  read whole. It describes grid and parallel drawing, slopes in the guides, cuts that become tunnels, two-way, one-way
  and unequal variants, tram tracks and bus lanes, upgrades by replacing, and roundabouts placed on intersections. It
  was written before the release.
- [Design references and limitations](ROADS_PROCEDURAL_2026_12_31.md#references) cover ASAM OpenDRIVE, NACTO,
  Streetmix, MUTCD and UK examples.
- **Rights to sign faces and lettering:** not confirmed yet. A [private site](https://trafficsign.us/copyright.html) calls the
  basic designs public domain. The official wording, and exceptions such as route shields, are read before stage 7.
- **Textures:** [ambientCG](https://ambientcg.com) and [Poly Haven](https://polyhaven.com/license) say CC0. Only search
  extracts were seen; each asset's page is read before use.

## Evidence

Filled in as stages end.
