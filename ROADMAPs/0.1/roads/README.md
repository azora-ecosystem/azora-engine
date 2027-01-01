# 03 · Road System

[Azora Engine + Studio 0.1](../../VERSION_0_1_ROADMAP.md) · May 2027 · [Release criteria](../../VERSION_0_1_ROADMAP.md#release-qualification)

**Experimental** · [Geometry and queries](../../../packages/azora-roads/src/roads.az) · [Lanes](../../../packages/azora-roads/src/lanes.az) · [Lines along a road](../../../packages/azora-roads/src/trackline.az) · [Grading](../../../packages/azora-scene/src/ground.az) · [Current vegetation test](../../../packages/azora-foliage/src/gpu.az) · [Road design](../../../proposals/ROADS.MD)

**31 December 2026** · [Procedural design and validation](../../ROADS_PROCEDURAL_2026_12_31.md) · [Master plan](../../ROADS_PLAN_2026_12_23.md)

**1 January 2027.** Stage 5, following the land, was run again on Linux with Azora 0.1.0-dev.1 (`4330b339e`). `tests/road-land`, `tests/road-shaping`, `tests/road-cells` and the `profile`, `levels` and `limits` unit tests passed. The record is in [the stage 5 plan](../../ROADS_STAGE_5_FOLLOWING_THE_LAND_2026_12_30.md).

On ground whose waves already sit inside the slope, crest and hollow limits, the solved pavement follows those waves. A crest tighter than the type allows is still smoothed. A locked stretch still holds.

**Original baseline.** `SplineRoad` and ordered `RoadPoint` children define the road. `RoadJunction` covers T, crossroads and roundabout presets. The engine already builds bridge geometry, grades heightfields, shares paved triangles with vehicle contact and buckets road spans. `groundCovered` tests lateral span distance and junction rings with a vertical tolerance. The next step is a connected, editable network with exact coverage and local rebuilds.

**Related work** · [Non-Heightfield Terrain](../terrain/README.md) · [Vehicle System](../vehicles/README.md) · [Foliage and Vegetation Builder](../vegetation/README.md) · [Procedural Generation](../procedural-generation/README.md) · [World Partition](../world-partition/README.md)

**Studio starting point** — `azora-studio/native/src/worldtools.az` in the sibling workspace.

## Implementation audit · 14 December 2026

**Engine — Partial** · **Studio — Partial** · [Test record and scope](../AUDIT.md)

Engine `buildRoadNetwork` builds spans and triangles. `gradeGround` grades the heightfield against the strips those spans lay on the ground. A terrain edit driving a constrained road re-solve was not confirmed. The open roundabout center was rejected at rim height, which lost the planting island. Fixed on 24 December 2026.

Studio `worldtools.az` provides placement commands, `junctionSnap` and terrain picking. Inspection found no lane movement editor, longitudinal solver, tunnel workflow or signal phase editor. Existing signal geometry does not establish traffic logic.

### Addition · 23 December 2026

`buildLaneGraph` makes a `LaneGraph` of a scene's roads and junctions: directed lanes, what follows each, what runs beside it, and the movements across T-junctions, crossroads and roundabouts. It finds the nearest lane, with a direction if asked, and the shortest route with changes of lane. `TrackLine` measures a road along itself, with its bends and the place nearest to a point. Traffic in `azora-driving` drives by it. The graph is built whole, holds no speeds, turn restrictions or priorities, and does not follow the signals.

### Addition · 29 December 2026

`azora-roads` has a [street network](../../../packages/azora-roads/README.md): `RoadNode`s and `RoadSegment`s under saved keys, road types as files of strips, curbs with contact, sidewalks, medians, lane lines, tapers, closed patches at crossings, and lanes with lasting identities. An edit rebuilds only the squares it touches, on workers. Streets are kept in the squares of a streamed world. `SplineRoad` and `RoadJunction` go on beside it and can be converted. Studio draws, bends, splits, raises, retypes and removes streets, and edits cross-sections. Evidence, measurements and limits: [stage 3](../../ROADS_STAGE_3_NETWORK_2026_12_28.md). Corners with radii, turn lanes, signals, real bridges and tunnels, and a national standard are later stages of the [plan](../../ROADS_PLAN_2026_12_23.md).

### Addition · 30 December 2026

Streets of the network [meet in intersections](../../ROADS_STAGE_4_INTERSECTIONS_2026_12_29.md) at any angle and in any number: curbs and sidewalks with radii, medians that end with a nose, lanes to turn, to slow down and to join, slip lanes with islands, curbs built out, medians that go on through, places to turn back, and roundabouts of one to three lanes. All of it comes from the streets, and each part can be set by hand under the keys of its streets. Movements say which lane leads where, what crosses what and who gives way; drivers do not obey the last two yet. A map of all streets lies beside the squares of a streamed world, for routes to where nothing is loaded. Generated worlds can have such a network. Studio has a bar at each intersection, a roundabout tool and a lane editor. Stop lines, crosswalks, signs and signals are later stages.

### Addition · 30 December 2026, heights

Streets of the network [follow the land](../../ROADS_STAGE_5_FOLLOWING_THE_LAND_2026_12_30.md). Their heights are solved on the sculpted Landscape without its roads: as little earth moved as the greatest slope, crests, hollows and headroom of the road type allow, nodes first and then each street between two of them. Where the land is elsewhere there is a cut or a fill with slopes of its own, a wall, a bridge or a tunnel. An edit of the land goes on only as far as slopes are at their limit; whatever lies beyond stays the same to the last digit. Heights, locks and walls can be set by hand, by metres along the street, and stay with it when it is bent, split or joined. What cannot be met is built as well as it can be and is named, with its place. Studio moves streets under the land's own brushes, takes back both in one undo, lists what is wrong and shows a road from the side. A scene of before opens unchanged, and its streets go along only once somebody sculpts under them.

**Main gap** — Studio signal editing, and structure handles in Studio.

A valley bridge now has a deck, parapets and piers, and the ground under the deck stays open. A hill tunnel sweeps a clearance profile, keeps the cover above the bore, and builds lining and portals. Wheels stand on the deck or the tunnel floor. Covered by `tests/road_structures.az`.

**Checklist key** — Checked items are implemented at the scope stated. **Partial** marks existing work with remaining requirements. An unmarked empty box means missing implementation or outstanding verification.

### Verified capabilities

- [x] Lead every permitted way from every lane across a T-junction, a crossroads and a roundabout, and never from a road onto the bridge above it. Unit tests in [`lanebuild.az`](../../../packages/azora-roads/src/lanebuild.az). [Racing drivers](../../../tests/racing-drivers/) lets traffic take turns at a crossing and stay in its lanes.
- [x] Generate T-junction, crossroads and roundabout surfaces with an open island. [World driving](../../../tests/world-driving/) checked all three, second-lane coverage and asphalt contact.
- [x] Keep a bridge deck driveable above the ravine. The same test cast from above and below and measured at least 20 m of separation.
- [x] Filter vegetation at road height and preserve a point 5 m below it. The road probe passed on the Dolomites asphalt sample.

## Engine and Studio boundary

- [ ] **Partial** — **Engine owns** curve sampling, network topology, grading, clearance solving, signals, masking and contact.
- [ ] **Partial** — **Studio owns** spline handles, cross-section panel, junction editing and warning navigation.
- [ ] **Partial** — Keep all Studio logic out of Engine. Keep reusable Engine behavior out of Studio. Test the public operation without Studio, then compare the result with the editor workflow.

## Code and unit tests

- [ ] **Partial** — Follow the [engineering requirements](../engineering/README.md). Split implementation into focused files. Suggested Engine units include `arc_length.az`, `lane_graph.az`, `junction_patch.az`, `grade_solver.az`, `coverage.az`. Keep Studio tools in separate files by interaction.
- [ ] **Partial** — Document public APIs, units, invariants, ownership and failure modes in code. Use appropriate Azora types, contracts, language features and ECS systems for each responsibility.
- [ ] **Partial** — Unit-test every behavior and state transition, including normal, boundary, invalid and recovery paths. Cover coincident knots, invalid widths, grade conflicts, stacked crossings and old mask removal. Add a regression test for every fix.

## Network and road profiles

- [ ] Store persistent nodes, directed edges, lane sections and lane connectors. Give each edge a horizontal spline, vertical profile, cross-section template, material slots, speed, design constraints and independent ranges for structures. Preserve IDs across resampling. Splitting or merging returns an ID and station remap for attached objects.
- [ ] Import legacy lane counts into explicit forward and reverse lanes. Map `isBridge` to a full-length bridge range. Preserve old junction transforms and expose ambiguous connections for review. Keep legacy scenes readable during migration.
- [ ] **Partial** — Parameterize by arc length. Cache station-to-curve lookup and a transported local frame. Subdivide on chord error, heading change, grade break, bank change and lane-width interpolation error. Pin section boundaries, junction mouths and structure ends. Prevent flipped frames at vertical tangents and discontinuities at closed loops.
- [ ] **Partial** — Represent lane direction, type, width curve, height, camber, surface, friction, access, predecessor and successor. Support travel, turn, parking, cycle and bus lanes, median, shoulder, verge, curb and sidewalk. Add tapers, widening, crown, crossfall, superelevation and transition length. Derive UVs, dash phase and repeated props from continuous station.
- [ ] **Partial** — Generate paved strips, marked boundaries, curb risers, gutters, sidewalk ramps, barriers and retaining walls. Separate visual paint from solid contact. Give each wheel hit a surface ID, wetness, lane, station, lateral offset and friction. Query nearby geometry in 3D so a vehicle beneath an overpass stays on the lower road.

## Intersections, junctions and traffic controls

- [ ] Detect candidate crossings with a spatial index and refine them against the curves. Test vertical separation, structure type and explicit connection intent. Offer snap, connect, split, merge or grade separation. Never create an at-grade turn just because two splines overlap in plan view.
- [ ] **Partial** — Build T, Y, X, skewed and multi-arm intersections, roundabouts, merges, diverges and ramps from ordered approaches. Trim each approach at a solved mouth. Fit tangent curb returns to requested radii, interpolate elevations and triangulate the central polygon with islands as holes. Reuse shared boundary samples to avoid cracks or overlapping asphalt. All of this exists for the street network and is tested on awkward, hand-set and random nodes ([road junctions](../../../tests/road-junctions/)). What is left: markings, and highway interchanges as ready pieces.
- [ ] **Partial** — Generate permitted lane movements using direction, lane type and turn restrictions. Direction, lane position and links made by hand decide today; Studio connects lanes by dragging, and priority is known. Expose turning envelopes, stop/yield rules and pedestrian crossings. Validate missing successors, impossible radii, disconnected islands and conflicting paths. Keep roundabout circulation and entries explicit.
- [ ] **Partial** — Derive stop lines, zebra markings, arrows, sign placement and signal heads from the solved geometry. Support manual overrides anchored to lane and station. Run signal groups on fixed ticks with green, amber, all-red and pedestrian intervals. Reject incompatible greens using a movement conflict matrix. Publish the same aspect to rendering, scripts and driver logic.
- [ ] **Partial** — Provide lane sampling, nearest compatible lane, look-ahead curvature, route cost, signal state and next legal movement to gameplay. All but the signal state exist. Stream compact boundary connectivity even when detailed meshes are absent: `streets.azon` beside the squares does that.

## Landscape adaptation, bridges and tunnels

| Segment policy | What a landscape edit can change | What must remain stable |
|---|---|---|
| Follow terrain | Resample the selected underlying surface, smooth grade and recompute cut/fill | Plan alignment, explicit height pins, minimum radius and grade limits |
| Designed profile | Refit shoulders, embankments, cuts, retaining walls and drainage | Authored elevation and banking unless the designer accepts a proposed change |
| Bridge | Recast abutments and pier foundations, update clearance warnings | Deck profile, open ground and water beneath the span |
| Tunnel | Recompute portal seams, overburden, swept excavation and exposure warnings | Interior clearance, lining and driveable profile |
| Free-standing | Revalidate intersections and attachments | Absolute control points even without a landscape |

- [ ] **Partial** — **Solve once against upstream terrain.** Done for the street network, on the sculpted land as a whole ([road land](../../../tests/road-land/)). What is left: a choice of layers to follow, drainage, banking in bends, and the old `SplineRoad`. Read base terrain and selected upstream layers with the road's own grade excluded. Solve heights and vertical curves subject to max grade, grade change, locked points, approach continuity and clearances. Write a reversible cut/fill layer with falloff. Never feed that result back into the same solve. Report contradictory pins with station ranges and keep the last valid network. Contradictory pins are reported with their stations today, and Studio refuses the edit; code gets the street built as well as it can be.
- [x] **Bridge tools.** A bridge has a deck, parapets and piers, and leaves the ground and water beneath open. A tunnel sweeps a clearance profile, keeps terrain above the bore, and generates lining and portals. Wheels stay on the deck or the tunnel floor. Studio structure handles stay in azora-studio.
- [ ] **Tunnel tools.** Sweep an editable clearance profile along the road, subtract the bore from the SDF and generate lining, drainage, lighting sockets and portals. Convert a local heightfield region to a volume when a roof is required. Preserve terrain above the bore. Test portal collision, light leaks and double surfaces. Flag exposed roofs after erosion.
- [ ] **Partial** — **Assistance.** Studio shows a road from the side with slopes, cut, fill, headroom and crossings, and a list of what is wrong that flies to each. Candidate intervals with costs are missing. Highlight excessive grade, insufficient cover, earthwork volume and clearance conflicts in a longitudinal profile. Offer candidate cut, bridge and tunnel intervals with estimated costs. Preview changes and preserve manually locked spans. Report infeasibility instead of silently moving a locked road.

## Vegetation exclusion is part of the road build

- [ ] **Partial** — Derive exact coverage from final paved triangles, junction polygons, crossings, sidewalks and configured shoulders. Preserve holes for medians and planting islands. Rasterize tile-local signed edge distance, surface identity and vertical intervals. Keep exact triangle tests at ambiguous edges or stacked levels.
- [ ] **Partial** — Store brush strokes and generated densities independently. For painted, scattered and manually placed vegetation, apply the same final exclusion test after jitter and surface projection. Reject roots inside protected surfaces. Expand the margin by species footprint and expected wind displacement so blades and low branches cannot cross the asphalt edge.
- [ ] **Partial** — Use a vertical clearance test for elevated roads and tunnel surfaces. Permit low plants below a tall bridge and grass on a tunnel roof. Exclude plants colliding with piers, portals, road cuts or the swept traffic envelope. Show suppressed manual instances and the reason in Studio.
- [ ] Refresh both old and new footprints after edits, widening, lane deletion, undo or streaming. Share the coverage revision across CPU placement, GPU culling, shadows, far impostors and procedural generation. Remove or move a road and the original paint must reappear with the same seed.

## Incremental build and editor experience

- [ ] **Partial** — Map terrain tiles to nearby road intervals, junction dependencies and downstream consumers. Expand old and new bounds by grading width, interpolation support, prop reach and plant margin. Propagate a grade change until a fixed boundary or a verified unchanged profile. Include opposite cell borders and affected junction arms. Heights do this: random strokes and edits come out as if made in one go, also over squares that are not loaded ([road shaping](../../../tests/road-shaping/), [road cells](../../../tests/road-cells/)). Plant margins and props are left.
- [ ] **Partial** — During a drag, coalesce jobs per affected region and show a low-resolution preview with provisional suppression. At commit, build geometry, grade, collision, lane graph, masks and prop batches off the editor thread. Publish dependent outputs as one revision. Keep vehicles on the previous valid surface until the swap, then remap by lane ID and station or issue a safe-stop event. Under a brush pavement, cut land and its triangles change together, one step after the other; there is no low-resolution preview, and no safe-stop event.
- [ ] **Partial** — Cache per-section geometry by profile and curve hashes. Index junctions as well as spans. Batch props and markings by material and cell. Preserve border samples across LODs, retain near-field contact independently of camera LOD and avoid rebuilding static triangles during steady driving.
- [ ] **Partial** — The view from the side exists, linked to the viewport both ways. Studio needs plan, cross-section and elevation views linked by station, editable spline tangents, snapping, road presets, lane strip editor, junction movement editor, signal phase preview, structure handles and a drive-from-here command. Add repeaters for guardrails, fences, lamps, signs and bollards with automatic gaps at openings.
- [ ] Show dirty area, dependency edges, rebuilt metres, queued and cancelled jobs, preview latency, commit time, draw calls, triangle counts, query cost and excluded plants. Selecting a warning frames its location.

## Road acceptance suite

- [ ] Run all five fixtures in native Studio and in a packaged build. Save per-fixture captures, surface hits and generation IDs.

| Fixture | Action | Required observation |
|---|---|---|
| Mountain pass | Raise and lower ground across a hairpin, then lock a grade and repeat | Conforming sections update, pins hold, no feedback drift across ten rebuilds, distant sections retain their hashes. |
| Urban block | Drive every permitted turn at skewed T, X and Y intersections, a multi-lane roundabout and a merge | Continuous contact and markings, valid lane links, no conflicting green movements or coplanar pavement. |
| Stacked crossing | Drive over and under a bridge, then through a tunnel crossing a cell seam | Correct deck selection, intact roof, no false turns, no terrain plug and no missed wheel contact. |
| Painted meadow | Paint maximum density before and after creating roads, widen a junction, move it and undo | Zero protected-surface intrusions in instance tests and rendered views, including wind, shadows and distant LODs. Eligible plants survive below the bridge and above the tunnel. |
| Editing under load | Drag one point repeatedly while cells stream, cancel, undo and reopen | No obsolete revision becomes visible. Final output matches a clean rebuild. Unrelated tiles receive no work. |

Of these the *Mountain pass* is a test of the Engine since 30 December 2026: [road land](../../../tests/road-land/) (`aMountainPass`) raises and lowers the ground four times across one of two hairpins, with a locked grade beside it, and makes everything anew ten times. It has not been run in Studio or in a packaged build.

- [ ] **Proposed performance test.** Cook 100 km of roads with 200 junctions in a partitioned world. Edit a 100 m section between pinned boundaries. Target p95 first preview under 50 ms, committed local rebuild under 250 ms and main-thread publication under 2 ms on the reference desktop. Increase the remote network tenfold with the active set fixed. Track candidate counts and require zero scans of remote junctions per plant. Record worst-case propagation separately for an unconstrained mountain profile. Measured by hand on 30 December 2026 (Apple M1 Max, 100.8 km, 221 nodes of three arms or more, one node moved): pavement in Studio after 1 or 2 frames, all of it finished after 217 ms in the middle and 234 at worst where streets go with the land, the most in one frame of the main thread 4.6 ms in the middle and 5.1 at worst, which is above the target. A brush of 24 m under streets takes 5.4 ms in the middle, and 6.9 at worst, for streets, land and lanes together. The numbers are in [the evidence of the stage](../../ROADS_STAGE_5_FOLLOWING_THE_LAND_2026_12_30.md); there is no automatic test of them, and the tenfold network has not been tried.

## Release evidence

- [ ] Link the sample project, automated checks, exact build and tested profiles. Attach the measurements or captures required above.
- [ ] Verify save, close, reopen, undo and packaged playback where applicable. Document migration, limitations, fallback behavior and unresolved issues.
