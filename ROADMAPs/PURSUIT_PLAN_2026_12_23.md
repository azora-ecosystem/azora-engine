# Chases — design and plan of 2026-12-23

Who is after whom, being seen and lost, how hard a chase gets, being caught and getting away: as parts of the Engine
that any game takes, leaves out or replaces. Approved by the owner on 2026-12-23. It stands on the parts of the
[racing plan](RACING_PLAN_2026_12_23.md).

## Goal

Some cars with a `Chaser`, one with a `Quarry` and an entity with a `Chase` make a chase without a line of game code:
police and a runaway, a hunt for a convoy, or a player who does the chasing. Every tactic is a component of its own.

**Not in this stage:** helicopters, people on foot, loose props that are pushed around, traffic that obeys signals.

**Would make it a failure:** a chaser that gets forces, speed or grip a player does not; chasers that know where a
hidden quarry is; a chase that is one closed block of settings; games that exist today driving differently.

## Approaches

How a chaser knows where to drive:

| Approach | For and against |
| --- | --- |
| **One line for all who chase the same quarry** (taken) | The middle of the road it took and is about to take, as wide as that road; off the road its own trail. Everybody is measured on one line |
| Each along its own lanes | Good from afar; a lane leaves a driver 0.45 m to each side, too little to block or box in |
| Straight at the quarry | Simple; cuts bends and runs into walls |

From afar chasers come by the shortest way of the `LaneGraph` and then change over to the common line.

## Constraints

- Azora only, no third-party code, nothing hardcoded for a demo. No git.
- `azora-pursuit` never imports `engine.game`, draws nothing and opens no window.
- One fixed physics rate, set by the world. No easing that depends on frame time, no unseeded chance.
- A chaser changes its `DrivePlan` in the set `AdjustPlan`, and ends in the `DriveInput` a player writes.
- Files of one purpose, documented; lines up to 120 characters; test-only declarations in `test scope`.

## Where things live

| Package | File | What is in it |
| --- | --- | --- |
| `azora-roads` | `lanes.az`, `lanebuild.az` | `Lane.leftEdge`, `Lane.rightEdge`: from a lane's middle to the edges of its road |
| | `corridor.az` (new) | `Corridor`: the middle and the width of the whole road along a row of lanes; the way straight on |
| `azora-vehicles` | `tires.az` (new) | `TireAir`: how much air is in each tyre, what a flat one does; without it nothing changes |
| `azora-driving` | `traffic.az`, `passing.az` | `Nearby.ignored`: whom a driver does not keep away from |
| `azora-pursuit` (new) | `chase.az` | `Chase`, `Quarry`, `Chaser`, the relation `Chases`, the events, `startChase`, `endChase`, `addHeat` |
| | `levels.az` | `ChaseLevel`: from how much heat on, how many come and what they may do |
| | `sight.az` | `Lookout`: who sees whom |
| | `chaselines.az` | The common line of each quarry |
| | `approach.az` | Coming from afar, and searching |
| | `roles.az` | Who does what |
| | `tailing.az` · `blocking.az` · `boxing.az` · `ramming.az` | The tactics |
| | `reserve.az` | `OnCall`: cars that wait to be called, and where they are put |
| | `roadblocks.az` · `strips.az` | `Roadblock`, `SpikeStrip` |
| | `judge.az` | Seen, lost, caught, away; heat |

## The order of a fixed step

`RunRace` → `RunChases` → `SenseTraffic` → `PlanDrive` → `AdjustPlan` → `ApplyDrive` → `StepVehicles` →
`PierceTires` → `SolveContacts` → `RecoverDrivers` → `JudgeChases`

`RunChases` acts on what `JudgeChases` saw at the end of the step before: it calls cars, gives roles, and lays the
lines anew before anybody looks for its place on them. Tactics run in `AdjustPlan` before `passSlower` and `keepAway`,
so other traffic is still passed and kept clear of. A rule of a game runs after a tactic and has the last word.

## The rules

- **Seen:** within range and angle of a `Lookout` with nothing solid between, or right beside it. What one sees all of
  the same `Chase` know. Lost, the common line ends where it was last seen, plus the road straight on from there; those
  who come to its end search the roads around, each another way.
- **Heat** grows by the second and by the hit; the highest `ChaseLevel` it reaches is in force. Without a level all
  chasers come and do what they can.
- **Caught:** slower than `catchSpeed` with a chaser within `catchDistance` for `catchTime` seconds; the time runs back
  when it gets going. **Away:** unseen for `escapeTime` seconds. What follows from either is the game's to say.
- **Reserve:** a car that is `OnCall` stands where the scene has it until it is called. It is put on the common line
  far enough away and out of the quarry's sight, at rest, and never where somebody is.
- **Roadblock:** cars of the reserve across the road, on a stretch that is nearly straight, before the next junction
  where there is one, with an opening if asked. Passed, they join the chase or go home.
- **Spike strip:** opens every tyre that rolls over it, whoever's it is, by the way each wheel took in the step.

## Review focus

1. A quarry or a chaser that is taken out of the world in the middle of a chase: the others go on, or stop.
2. No roads at all, or a quarry in a field: the trail is the line.
3. A car at 100 m/s and 1/30 s crosses a strip 0.4 m deep: every wheel over it is pierced.
4. A road too narrow to box in on: who has no room stays behind, and nobody is steered off the road.
5. Fewer cars in reserve than a roadblock wants, or none: it is made of those there are, or not at all.
6. Two chases at once, and a chaser that a player drives: each counts for its own.

## Tasks

Each begins with its tests, which are run and seen to fail first. Unit tests: `azora test <module file>` over staged
sources; projects: `tools/harness.sh`.

- [x] 1 `corridor.az` and the edges of lanes. Tests: the middle of a two-way road from either lane; three lanes one
  way; a crossroads straight on without a jump sideways; the narrowest width; the way straight on, and one that ends.
- [x] 2 `tires.az` and its use in the step. Tests: no component, the same step bit for bit; a flat tyre grips and
  rolls worse and stands lower; it leaks in the time set; repaired it is as before; drivers brake earlier on flats.
- [x] 3 `Nearby.ignored`; `chase.az`, `sight.az`, `chaselines.az`. Tests: hidden by a box; behind its back; the line on
  a road, off it, and from one to the other without a kink; it ends where the quarry was last seen.
- [x] 4 `approach.az`, `roles.az`, `levels.az`, `judge.az`. Tests: caught, away, heat to a level and back; as many
  chasers as the level says; a role is kept for a while; the chaser of another chase counts for nothing.
- [x] 5 The four tactics, each by itself on a straight road and in a bend.
- [x] 6 `reserve.az`, `roadblocks.az`, `strips.az`. Tests: never in sight, never on top of somebody; the opening is as
  wide as asked; fewer cars than wanted; a strip at 100 m/s and 1/30 s; both wheels of one side only.
- [x] 7 `tests/pursuit`, headless, with an `expected.txt`: caught, away, a roadblock, a strip, each tactic, a chaser
  lost in mid-chase, a player who chases, 30, 60 and 120 steps a second, the same twice.
- [x] 8 The `3d-pursuit` starter: a small town, the level, being seen and the time to being caught on screen; played by
  a script without a window, and in Studio if it builds.
- [x] 9 The cost of eight and of thirty cars, release build. The old tests: `racing-drivers`, `vehicle-crashes`,
  `vehicle-impacts`, `sport-vehicles`, `world-driving`. The package README and `ROADMAPs/0.1/vehicles/README.md`.

## Evidence

All of it with one compiler and one `std`, on an Apple M1 Max, on 23 December 2026.

| Check | Result |
| --- | --- |
| Unit tests of the 23 modules that are new or were changed | 50 pass |
| `tests/pursuit` | each tactic, away, caught at 30, 60 and 120 steps a second and twice the same, roadblock and spikes |
| `racing-drivers`, `vehicle-crashes`, `vehicle-impacts`, `sport-vehicles`, `world-driving` | pass, with the output they had |
| The `3d-pursuit` starter, headless, `azora-studio/native/tests/pursuit.sh` | below |
| The starter in its window and inside Studio | made as a new project, played and stopped by a script; so are the other ten |
| The code in the README of the package | built and run as it is written |

In the starter a car that stands still is caught after 33 s. A closed roadblock on the ring road opens four tyres of the
player and none of the police. Three games of 110 s by a driver of the engine reach level 4, with four cars called and
three roadblocks; two end caught, and twice the runaway gets away. Starting again leaves nothing behind.

What a fixed step costs, release build, a town of nine blocks, everything in the world, 3600 steps, two runs alike:

| Vehicles | All after one: median | Slowest hundredth | The same cars driving about: median |
| --- | --- | --- | --- |
| 8 | 0.42 ms | 0.6 to 0.8 ms | 0.56 ms |
| 30 | 1.9 ms | 2.4 ms | 2.3 ms |

A chase costs less than the same cars in traffic, since its chasers share one line and look for no way of their own.

**Not verified:** Studio from its own sources. The compiler refuses `azora-studio/native/src/viewport.az` at line 821,
which has nothing to do with chases; Studio was built from a private copy in which that one statement is a function.

## What the work changed in the design

- A car of the reserve that can be seen where it stands drives off from there, and one that is not needed any more
  drives away before it is put back; at first they stood about in view.
- Chasers that come from afar aim ahead of the quarry, and turn around on the road where that is much shorter.
- A roadblock counts as passed only once the quarry has come up to it, and its spikes lie on the same road as its cars.
- `resetChase` begins a game anew. `endChase` forgets who saw the quarry, or it would be chased again at once.

## What comes next

- Traffic that makes way, and that obeys signals.
- Loose props to run over, for roadblocks and streets.
- Helicopters, which need a driver for aircraft.
