# 04 · Vehicle System

[Azora Engine + Studio 0.1](../../VERSION_0_1_ROADMAP.md) · May 2027 · [Release criteria](../../VERSION_0_1_ROADMAP.md#release-qualification)

**Experimental** · [Vehicle physics](../../../packages/azora-vehicles/src/vehicles.az) · [Workshop](../../../packages/azora-vehicles/src/workshop.az) · [Boat](../../../packages/azora-vehicles/src/boat.az) · [Aircraft](../../../packages/azora-vehicles/src/aircraft.az) · [Crashes](../../../packages/azora-vehicles/src/crashes.az) · [Driving and racing](../../../packages/azora-driving/README.md) · [Chases](../../../packages/azora-pursuit/README.md)

**Baseline.** Vehicle types cover cars, bicycles, motorcycles, boats, helicopters and planes.

**1 January 2027.** A bicycle has its own setup: two wheels, pedal power, freewheel, rider mass and lean. It starts, brakes, weaves and falls at a fixed step of 1/60 s. Motorcycle behaviour is unchanged. Covered by `tests/vehicle_bicycle.az`. Existing work includes sprung wheel contacts, drivetrain, hull and aircraft simulation, pilot systems, collision and synthesized audio. `VehicleSetup` provides tuning presets. Vehicles run into each other. Drivers, traffic and races are components of `azora-driving`, and chases of `azora-pursuit`.

**Related work** · [Full ECS with Relations](../ecs/README.md) · [Road System](../roads/README.md) · [Water Dynamics](../water/README.md) · [Destructions](../destructions/README.md) · [Procedural Audio](../procedural-audio/README.md)

**Studio starting point** — `azora-studio/native/src/worldtools.az` in the sibling workspace.

## Implementation audit · 14 December 2026

**Engine — Partial** · **Studio — Partial** · [Test record and scope](../AUDIT.md)

Engine [vehicle dynamics](../../../packages/azora-vehicles/src/vehicles.az) applies separate compression and rebound coefficients, an anti-roll term and a combined friction circle. Presentation offsets the chassis from the physical center. Ground grip is sampled per wheel. Hulls sample `waterLevelAt` on fixed ticks, without a current vector.

Studio `forge.az` provides six vehicle kinds and wheel count, dimensions, power, grip and spring controls. Inspector fields and setup multipliers cover only part of the planned workshop.

### Addition · 23 December 2026

`DriveInput` is a component, written alike by a player and by a driver of `azora-driving`. That package steps every vehicle that has one, at the world's fixed rate, and holds drivers, traffic, recovery, gates, the starting grid and races. [`crashes.az`](../../../packages/azora-vehicles/src/crashes.az) lets vehicles collide with each other through the box solver of `azora-physics-3d` ([`rigid.az`](../../../packages/azora-physics-3d/src/rigid.az)). The [plan](../../RACING_PLAN_2026_12_23.md) has the design and the measurements.

[`azora-pursuit`](../../../packages/azora-pursuit/README.md) adds chases to it: being seen, lost, caught and away, heat levels, four tactics, a reserve, roadblocks and spike strips. [`tires.az`](../../../packages/azora-vehicles/src/tires.az) gives each tyre its own air: a flat one grips and rolls worse and stands lower, and a vehicle without `TireAir` steps exactly as before. The [plan of the chase](../../PURSUIT_PLAN_2026_12_23.md) has the design and the measurements.

**Main gap** — Editable physical assemblies, curves and instrumentation. For racing games: loose props, and traffic that obeys signals.

**Checklist key** — Checked items are implemented at the scope stated. **Partial** marks existing work with remaining requirements. An unmarked empty box means missing implementation or outstanding verification.

### Verified capabilities

- [x] Vehicles hit each other with momentum, friction and spin, and both get an `Impact3D`. [Vehicle crashes](../../../tests/vehicle-crashes/) checks a rear-end hit within 0.1 %, a push at speed, a row of cars, a car held by a wall and layers.
- [x] Drivers use the grip, brakes and `DriveInput` a player has. [Racing drivers](../../../tests/racing-drivers/) runs eight of them for two laps at 30, 60 and 120 fixed steps a second, twice with the same result, with one taken away in mid-race, and with a player among them.
- [x] Vehicles chase one another by the same `DriveInput`. [Pursuit](../../../tests/pursuit/) checks each tactic, being lost and getting away, being caught at 30, 60 and 120 fixed steps a second and twice with the same result, a roadblock with spikes, a chaser that a player drives, and cars taken out in mid-chase.
- [x] Tyres go flat one by one. The same test compares speed and stopping distance with one and four flat, and drives over spikes at 100 m/s.
- [x] Verify flat-ground launch, weave and rollover behavior with [vehicle stability](../../../tests/vehicle-stability/). [Sport vehicles](../../../tests/sport-vehicles/) and [vehicle switching](../../../tests/vehicle-switch-sound/) also passed. Switching checks bound the audio signal only.
- [x] Create a six-wheel vehicle from Studio and preserve its setup in the saved scene. The native assembly test used a local proposal fixture.

## Engine and Studio boundary

- [ ] **Partial** — **Engine owns** vehicle assembly, physical constraints, drivetrain, contact, control processing and sound parameters.
- [ ] **Partial** — **Studio owns** mount handles, tuning panels, curve editing and telemetry presentation.
- [ ] **Partial** — Keep all Studio logic out of Engine. Keep reusable Engine behavior out of Studio. Test the public operation without Studio, then compare the result with the editor workflow.

## Code and unit tests

- [ ] **Partial** — Follow the [engineering requirements](../engineering/README.md). Split implementation into focused files. Suggested Engine units include `tire_force.az`, `suspension.az`, `torque_curve.az`, `pilot_state.az`. Keep Studio tools in separate files by interaction.
- [ ] **Partial** — Document public APIs, units, invariants, ownership and failure modes in code. Use appropriate Azora types, contracts, language features and ECS systems for each responsibility.
- [ ] **Partial** — Unit-test every behavior and state transition, including normal, boundary, invalid and recovery paths. Cover zero speed, reverse gear, airborne wheels, saturation, invalid mass and ownership handover. Add a regression test for every fix.

## Editable assemblies

- [ ] **Partial** — Save reusable chassis, axle, wheel, tire, differential, engine, transmission, brake, aerodynamic and controller settings.
- [ ] **Partial** — Give each wheel a mount, steering limit, suspension travel, drive and brake share.
- [x] Separate visual pivots from physical centers.
- [ ] **Partial** — Migrate sport presets to editable curves with per-instance overrides.

## Fixed-step dynamics

- [x] Compute suspension loads, compression and rebound damping, anti-roll forces and a combined longitudinal/lateral slip limit.
- [ ] **Partial** — Sample road friction and wetness per wheel.
- [ ] **Partial** — Expose torque versus RPM, gearing, clutch, steering response, traction control and ABS.
- [ ] **Partial** — Add configurable lean assistance for two-wheel vehicles.
- [ ] Bound substeps and report saturation.

## Other vehicles

- [ ] **Partial** — Expose hull samples, draft, drag, rudder and planing curves.
- [ ] Sample currents at the physics tick.
- [ ] **Partial** — Edit lift/drag curves, control surfaces, landing gear and rotor response.
- [ ] **Partial** — Share possession, cameras, contact events, damage hooks and audio state across types. Contact events and damage hooks cover all that touch each other; drivers exist for wheeled vehicles only.

## Studio workshop

- [ ] Drag mounts, center of mass, hull points and collision shapes in orthographic views.
- [ ] Validate units, inertia, wheel clearance and disconnected parts.
- [ ] Provide slow motion, live tuning, A/B presets, torque and suspension graphs, slip and contact overlays and a telemetry recording export.
- [ ] Keep Play changes only on explicit apply.

## Acceptance

- [ ] **Partial** — Run braking, slalom, split-grip, curb, landing, grade and bridge tests.
- [ ] **Partial** — Switch vehicles under load without stuck controls or lingering sound.
- [ ] Float and turn a boat, take off and land a plane, hover a helicopter and steer both two-wheel types.
- [ ] **Partial** — Replay at 30, 60 and 120 Hz rendering with the same fixed input ticks. A race of eight repeats exactly at one rate and finishes at all three fixed rates; differing render rates over one fixed rate remain to be recorded.
- [ ] **Partial** — Compare trajectories and peak loads against recorded tolerances.

## Release evidence

- [ ] Link the sample project, automated checks, exact build and tested profiles. Attach the measurements or captures required above.
- [ ] Verify save, close, reopen, undo and packaged playback where applicable. Document migration, limitations, fallback behavior and unresolved issues.
