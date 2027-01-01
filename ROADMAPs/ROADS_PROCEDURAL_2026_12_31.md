# Procedural roads · 31 December 2026

[Master plan](ROADS_PLAN_2026_12_23.md) · [Package guide](../packages/azora-roads/README.md) · [Regression project](../tests/road-combinations/src/main.az)

## In Studio

1. Choose **World → Roads → Design a street**. Set the number of general lanes per direction, the divider,
   transit, cycling, parking, drainage, shoulders and sidewalks. The width updates before creation.
2. **Create street** saves an editable road type. In **Edit section**, choose any strip, duplicate, move,
   turn or resize it. To combine several transit modes, add their strips here. Save a copy before changing
   just one stretch of a shared type.
3. For tramways choose **Centre T**, **Trackside**, **Roadside** or **Wire only**. Centre T shares one post
   between two adjacent tracks. A single track uses a cantilever. Trackside places posts next to the rails.
   For trolleybuses choose **Separate L arms** or **Joined bar**. Each pair of contact wires survives either choice.
4. **Platforms and shelters** reserves a 2.5 m island to the right of each transit lane. Place the stop type
   on the block serving the stop. A shelter, bench, sign and boarding stripe appear at the midpoint of the
   constant section when it is at least 12 m long. Leave at least 2.2 m of platform width. Avoid tight bends.
   The platform follows the grade. Shelter furniture follows the tangent at the stop.
5. **New railway** makes a separate track. Draw through a road at grade for a shared crossing node.
   Two opposing railway arms generate raised gates on incoming approaches. Choose **Game-controlled barriers**
   on the railway strip when the game provides moving arms and lights. TestRoads does this at three crossings.
   Keep bridges on separate levels. Tram tracks, bus lanes and wires can turn between two matching approaches.
   A tram or trolley strip that enters a roundabout continues on a matching exit. A switch chooses between a through route and a turning route, and contact wires follow that path without a gap at the ring. Covered by `tests/road_roundtram.az`.
6. In **Layouts**, pick a junction and place its centre, then its direction and size. Edit the resulting
   nodes and segments normally. For large junctions start on empty, nearly level land. Diamond and Cloverleaf
   reserve at least 560 m per side along the axis. Trumpet and Stack use at least 1,232 m. Check all levels
   against existing roads and landscape. Use **Curve → Clothoid** for an easing bend.
7. **Markings** changes the whole scene. **Custom** restores the original strip paint. The profile belongs
   to RoadGroup. A marking change replays decals on the published contact triangles. Worker jobs keep the
   profile they started with, and the renderer can repaint if it changed before publication.

## Coverage

| Category | Implemented | Further checks or work |
| --- | --- | --- |
| Geometry | Straight, circular, free spline, linear-curvature spiral sampled into tangent-matched cubics | Editing the original continuous spiral after conversion |
| Junction | T, Y, X, five-arm Multi, Staggered. Draw further arms directly | Conflicts in dense existing streets |
| Roundabout | Mini, Standard, Multi-lane, experimental Turbo with spiral markings and exit choice | Full movement and swept-path tests for turbo variants |
| Interchange | Diamond, Cloverleaf, Trumpet, Stack built from directed highways, ramps and separate levels | All origin/destination routes, clearance under load and terrain extremes |
| Lane use | Driving, bike, bus, tram, trolleybus, parking, emergency, railway | Passenger demand and dispatch editor |
| Direction | Forward, backward, both and two active reversible states | Timetables and clearing traffic before changing direction |
| Markings | Solid, dashed, double, both orders of mixed lines | Regional signs, text and comprehensive junction rules |
| Separation | Paved, grass and concrete median, guardrail | More end treatments |
| Crossing | Zebra, cycle continuation, through tram tracks, railway with raised or game-controlled gates | Accessible crossings and general signal editor |
| Transition | Merge, split, widening and narrowing through the existing approach and strip pairing solvers | Explicit track switches and wire turnouts |
| Infrastructure | Sidewalks, curbs, shoulders, gutters, platforms, shelters and timed stops | Citywide journeys with transfers and published schedules |
| Elevation | Automatic, ground, bridge, tunnel and ramp connections | See stages 5 and 6 for remaining acceptance work |

The generator produces ordinary RoadType files. Studio layouts create RoadSketch edits. Ground contact,
rendering and the lane graph use the existing solved network. Only Lane strips carry general traffic.
The rendered rail heads and sleepers publish their upper triangles for wheels. Posts and gate bases publish
upright collision volumes. These tests cover ground and ray queries. High-speed impacts, overhead wires,
shelter roofs and the raised booms do not have a full rigid-body simulation.

## TestRoads

The local project in `~/Documents/Azora/TestRoads` has 112 nodes, at least 23.2 km of streets and tracks
and 48 traffic cars. The generator checks travel in both directions between the centre and 73 road nodes
before turn restrictions. It writes the circuits to `src/lines.az`. Run `python3 tools/make-scene.py` from
the project root to regenerate the scene and models. This overwrites manual edits to generated files.
Regenerate the map in Studio after changing street geometry.

| Line | Circuit | Operation |
| --- | --- | --- |
| T1 | North boulevard and residential return | Four trams, four stops per direction, median T poles |
| B2 | Station district | Four buses, four stops per direction, continuous cycle bypass outside the boarding islands |
| T3 | Central blocks | Four trolleybuses, three stops per direction, independent L arms |
| R1 | 5.56 km perimeter, viaduct, mountain tunnel and motorway overpass | Three trains of three coaches, one stop at Gara Centrala |

Urban vehicles wait six seconds at platforms. Trains wait twelve. The three railway crossings share the
train positions. Their signals warn first, lower the barriers and keep them down until the rear coach clears.
AI drivers, including the player on automatic driving, wait for reopening. Manual drivers retain control.
The game supplies the vehicles, their colliders, the station, signal animation and route priorities.
These are fixed circuits. Transit vehicles and pedestrians have no map markers. Patrol indicators and the
player arrow remain. Keep `import engine.pursuit` in the main module for scene decoding and system discovery.
The project runs a Life Forge crowd. Each simulated person has a position and activity. Sixteen rigs display
the nearest visible people. A person leaving the camera can be represented by a different rig later.
Pedestrians follow two sidewalks and the painted crossing of a junction approach. They wait at the curb
and AI drivers yield. Separate zebra markings link median tram platforms to their sidewalk. Queues board
through one door and riders leave by the other. The same rider stays assigned to the vehicle and coach
until the next call. The single regional station means a full circuit for passengers boarding the train.
The demo uses local walking routes with return trips, without a citywide destination planner or transfers.
It does not simulate collisions between pedestrians and a manually driven car.

**K** visits the three urban boarding areas, the railway platform and a zebra crossing. **J** cycles between the station, train, tram, bus, trolleybus, cab and player. **C** returns to the player
and changes the driving camera. **O** toggles automatic driving. **N** visits the next place. **M** opens
the map and **H** toggles help. Use `TESTROADS_PLACE` values 19–22 for the urban services and crossing,
23–25 for reversible, emergency and guardrail sections, 26 for the station district, 5 for the road bridge
and 9 for the road tunnel. `TESTROADS_TRACE=1 TESTROADS_SECONDS=900` advances the timetable in 50 ms steps
and checks repeat visits and closed gates during train occupancy. This advances services, pedestrians and gates independently of car physics.
Use `TESTROADS_PLACE=22 TESTROADS_TRACE=1 TESTROADS_ALONE=1` for the real-time driver probe.

## Verification

- Run `python3 tools/check-transit.py --play` in the built TestRoads project for the generated circuits,
  map connectivity, colliders, timed services, passenger exchanges, gates and automatic driver. It checks
  real player impacts with a patrol car and with a civilian both within and outside patrol sight.
  Omit `--play` for asset checks.

- `tests/road-combinations` exercises 300 input combinations, file round trips, directional counts, tram
  supports, paint-only replay, stations, rail contact, gate timing, repeat stops, raised gate clearance and 13 layout sketches. The
  sketches pass plan checks, settle and build lane graphs on empty terrain. The printed counts are not
  exhaustive route or crash tests.
- `azora-studio/native/tests/road-combinations.sh` exercises creation, duplicate and undo, crossings,
  scene markings, layouts, saving, reopening and changing trolleybus supports.
- Existing native checks cover junctions, the road network after edits, memory, cells, shaping and a scene.
  The road-land mountain pass prints 6.6 m up, 8.4 m down and 4 diagnostics on both revision 1269958 and
  this change. Refreshed the stale expected line (7 m, 10 m and 5) from that unmodified build. All internal assertions pass.
- A nearly coincident pair of arms could cut a fan as far as a distant hairpin. The fallback for
  Together now caps the cut at the widest local road. The ordinary corner solver is unchanged.

## References

[ASAM OpenDRIVE 1.8.1 spirals](https://publications.pages.asam.net/standards/ASAM_OpenDRIVE/ASAM_OpenDRIVE_Specification/v1.8.1/specification/09_geometries/09_04_spiral.html)
and [lane sections](https://publications.pages.asam.net/standards/ASAM_OpenDRIVE/ASAM_OpenDRIVE_Specification/v1.8.1/specification/11_lanes/11_01_introduction.html)
inform curvature along distance and separate reference geometry, section and connectivity. Positive curvature
turns right in the Azora x,z plane. There is no XODR reader or writer here.

[NACTO lane widths](https://nacto.org/publication/urban-street-design-guide/street-design-elements/lane-width/)
and [bikeway design controls](https://nacto.org/publication/urban-bikeway-design-guide/designing-bikeways-for-all-ages-and-abilities/design-controls-for-bicycle-facilities/)
inform editable starting dimensions. The recipe uses 3.05 m general lanes, 3.35 m bus lanes, 2.2 m bike lanes
and a 0.6 m buffer, increased to 0.9 m beside parking. [Streetmix segments](https://docs.streetmix.net/contributing/code/reference/segments)
inspired composition from editable strips.

The [MUTCD 11th edition, Part 3](https://mutcd.fhwa.dot.gov/pdfs/11th_Edition/part3.pdf) and
[UK Traffic Signs Manual, chapter 5](https://assets.publishing.service.gov.uk/media/5c4ace6ded915d38a0611abc/traffic-signs-manual-chapter-05.pdf)
inform selected US and UK examples. US uses yellow for opposing traffic and a 3.048/9.144 m dash/gap.
UK examples use 2/4 m and 1/5 m. RO and EU use illustrative widths of 0.15 and 0.12 m with a 3/6 m pattern.
These visual presets do not certify legal compliance or change driving side.
