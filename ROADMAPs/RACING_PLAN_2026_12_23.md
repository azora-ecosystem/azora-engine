# Driving and racing parts — design and plan of 2026-12-23

Everything a racing game is made of, as parts of the Engine that any game takes, leaves out or replaces: circuits,
sprints, drifting, traffic, and later chases. Approved by the owner on 2026-12-23.

## Goal

A road or a line of points, some cars and a few components make a race without a line of game code. A game that wants
it another way writes one system between two of ours.

**Not in this stage:** rules of a chase (police, roadblocks), AI for boats and aircraft, a cheaper model for hundreds
of cars, loose props that are pushed around.

**Would make it a failure:** an AI that gets forces or grip the player does not; a "racing AI" that is one closed
block of settings; games that exist today driving differently.

## Approaches

| Approach | For and against |
| --- | --- |
| **Small behaviours over one plan** (taken) | Each can be left out or replaced; more parts to name and order |
| One racing driver with many settings | Quicker to make; closed, and every new idea is another setting |
| A full rigid-body world first | Cones and crates come with it; a much larger piece of work before two cars can touch |

## Constraints

- Azora only, no third-party code, nothing hardcoded for a demo. No git.
- Packages never import `engine.game`. Nothing changes for a game that calls `simulateVehicle` itself.
- One fixed physics rate, set by the world. No easing that depends on frame time, no unseeded chance.
- Files of one purpose, documented; lines up to 120 characters; test-only declarations in `test scope`.

## Where things live

| Package | File | What is in it |
| --- | --- | --- |
| `azora-physics-3d` | `pairs.az` | Which of many boxes touch: sort and sweep |
| | `rigid.az` | `RigidBox`, swept contact of two turned boxes, its points, impulses with friction, pushing apart |
| `azora-vehicles` | `crashes.az` | `VehicleContact`; vehicles against each other, `Impact3D` on both |
| `azora-roads` | `trackline.az` | `TrackLine`: a line measured along itself, its bends, the nearest place on it |
| | `lanes.az` | `LaneGraph`: directed lanes, what follows them, what is beside them, routes |
| `azora-driving` (new) | `routes.az` | `RouteFollower`, `LaneFollower`, `DrivingLine`, the lines drivers share |
| | `racingline.az` | The smoothest line between two edges |
| | `drivers.az` | `DriverSkill`, `DrivePlan`; planning speed and place, turning a plan into pedals |
| | `hands.az` | Pedals and steering for a plan |
| | `traffic.az` · `passing.az` | `Nearby`; `KeepDistance`, `Overtaking` |
| | `recovery.az` | `Recovery`: backing out, and being put back on the route |
| | `stepping.az` | Builds the vehicles, steps and shows them; `HeldVehicle` |
| | `controls.az` | The player's actions to the same `DriveInput` |
| | `race.az` · `standings.az` | `RaceCourse`, `Racer`, the countdown and the end; laps, places, the wrong way |
| | `gates.az` · `grid.az` | `RaceGate`, `StartingGrid` |

`Ground` stays in `azora-gameplay`, so the systems that need it are in `azora-driving` and not in `azora-vehicles`:
every game imports the latter, and would load colliders it never asked for.

## The order of a fixed step

`RunRace` → `SenseTraffic` → `PlanDrive` → `AdjustPlan` → `ApplyDrive` → `StepVehicles` → `SolveContacts` →
`RecoverDrivers` → `TrackRace`

A game's own rule runs after `PlanDrive` and before `ApplyDrive`, usually in the set `AdjustPlan`.

## Review focus

1. Cars placed into each other are pushed apart, not thrown: no speed is made from depth alone.
2. A route with fewer than two points, or one that is taken away: the driver brakes and waits.
3. A car destroyed during a race: places and laps of the others go on.
4. Two cars closing at 100 m/s in steps of 1/30 s touch, and do not pass through each other.
5. A wall behind a pushed car: it is not pushed through.

## Tasks

- [x] 1 `pairs.az`, `rigid.az` with tests: order of pairs, head-on at 100 m/s and 1/30 s, momentum kept, spin from an
  off-centre hit, chain of five, overlap at rest makes no speed.
- [x] 2 `DriveInput` a component; `steeringLimit` taken out of the step; `crashes.az`; project test of two real cars:
  rear-end momentum within 2 %, both `Impact3D`, a wall behind, layers that ignore each other.
- [x] 3 `trackline.az`, `lanes.az` with tests: length, bend of a circle, nearest on a closed line, two-way road, T-junction
  and crossroads with every movement, roundabout one way round, a bridge over a road is no crossing, shortest route.
- [x] 4 `azora-driving`: routes, racing line, drivers, stepping, controls, with tests of each rule by itself.
- [x] 5 `traffic.az`, `recovery.az` with tests: closes no gap at speed, passes a slow car, backs off a wall, is put back.
- [x] 6 `race.az`, `gates.az`, `grid.az` with tests: a gate skipped counts nothing, places, a sprint, a car destroyed.
- [x] 7 `tests/racing-drivers`: eight AI cars finish laps, a rear-end collision, the same twice, 30/60/120 Hz.
- [x] 8 The `3d-racing` starter on these parts, with opponents and places on screen; played by a script in Studio.
- [x] 9 The cost of eight and of thirty cars, release build; the old vehicle tests; `vehicles` and `roads` READMEs.

## Evidence

All of it ran on 2026-12-23 on an Apple silicon desktop with ten cores that other work kept busy.

| What | Result |
| --- | --- |
| Unit tests of the new modules | pass: contacts 8, lines and lanes 11, driving 12 |
| `tests/vehicle-crashes` | a rear-end hit keeps the momentum within 0.1 %; push, row, wall and layers |
| `tests/racing-drivers` | eight finish two laps at 30, 60 and 120 steps a second, twice with the same result |
| `vehicle-impacts`, `-stability`, `-switch-sound`, `sport-vehicles`, `world-driving`, `gameplay`, `forge` | pass |
| The `3d-racing` starter, headless | six cars finish three laps of 3 km; 12 touches, the hardest at 3.7 m/s; nobody put back |
| The starter in its window and inside Studio | 115 to 120 frames a second with six cars; played and stopped by a script |

What a fixed step costs, release build, flat ground, median of 3600 steps, the same in two runs on the quiet machine:

| Vehicles | Racing: physics, drivers, contacts, standings | Standing: physics and contacts |
| --- | --- | --- |
| 1 | 0.04 ms | 0.01 ms |
| 8 | 0.25 ms | 0.05 ms |
| 30 | 0.96 ms | 0.18 ms |

The starter's roads were laid anew at the same time. The course had 22 bends with a radius of about 12 m or less on a
road 12 m wide, the flyover climbed at 67 %, and the walls of the side roads stood in their lanes. Its mesh tool,
`azora-studio/native/tools/build-racing-meshes.py`, now refuses such a scene.

## What comes next

- Done on 23 December 2026: a chase as a package of its own, [`azora-pursuit`](PURSUIT_PLAN_2026_12_23.md).
- Traffic that obeys signals and priorities, which the `LaneGraph` does not hold yet.
- Triggers of a gamepad as analog pedals: `GamepadAxis` has none, so they are buttons.
