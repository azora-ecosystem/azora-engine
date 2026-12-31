# Driving

[Test races](../../tests/racing-drivers/src/main.az) · [Vehicles, 0.1 plan](../../ROADMAPs/0.1/vehicles/README.md) · [Roads, 0.1 plan](../../ROADMAPs/0.1/roads/README.md) · [Gameplay](../azora-gameplay/README.md)

Vehicles that drive by components: races, traffic, chases, or a single car that follows a road. Every part can be left out or replaced. A driver that is not a player gets no force, grip or view of the road a player would not have: both end in the same `DriveInput`. The package draws nothing and opens no window.

A road, a race and some cars are a whole game:

```azora
import engine.driving

@System(phase: .Startup)
func lineUp(world: World!) {
    fin race = world.spawnNamed("Grand Prix")
    world.insert(race, RaceCourse(line: "Race Course", laps: 3))
    world.insert(race, StartingGrid(columns: 2))
    for slot: Int in 0..<6 {
        fin car = world.spawn()
        world.insert(car, Transform())
        world.insert(car, VehicleSetup(sport: true))
        world.insert(car, DrivenVehicle())
        world.insert(car, Racer(slot: slot))
        world.insert(car, RouteFollower())
        world.insert(car, DriverSkill(pace: 0.7 + 0.03 * (slot as Double)))
        world.insert(car, KeepDistance())
        world.insert(car, Overtaking())
        world.insert(car, Recovery())
    }
}
```

`"Race Course"` is the name of a `SplineRoad`, or of a `DrivingLine` where there is no road to draw. All of it can be placed in a scene as well, with no code: the 3D Racing starter of Azora Studio is made that way.

## What is in it

| Module | What you place or call | What happens |
| --- | --- | --- |
| [stepping](src/stepping.az) | `DrivenVehicle`, `VehicleSetup`, `HeldVehicle` | Builds the vehicle where its `Transform` stands, steps and shows it; holds it still |
| [controls](src/controls.az) | `driveActions()`, `possess`, `KeySteering` | The player's keys, stick and triggers become a `DriveInput`; `KeySteering` says how quickly keys turn the wheel, slower the faster the vehicle is |
| [routes](src/routes.az) | `RouteFollower`, `DrivingLine`, `LaneFollower` | What to drive along: a road, a line of points, or the lanes of every road there is: those of the street network, across its crossings, and of old roads |
| [journey](src/journey.az) | `Journey` | Drives to a place, however far, over streets that are not loaded yet; `arrived` when it is there |
| [racingline](src/racingline.az) | `cutsCorners` of a `RouteFollower` | The smoothest way through the bends between both edges |
| [drivers](src/drivers.az) · [hands](src/hands.az) | `DriverSkill` | How fast each bend can be taken, when to brake, and the pedals and steering for it |
| [traffic](src/traffic.az) · [passing](src/passing.az) | `KeepDistance`, `Overtaking` | Stays behind who is slower, or goes around where there is room |
| [recovery](src/recovery.az) | `Recovery` | Backs away from a wall, and is put back on the route when that does not help |
| [race](src/race.az) · [standings](src/standings.az) | `RaceCourse`, `Racer`, `startRace`, `putOnCourse` | Countdown, laps, places, times, the wrong way, the end |
| [gates](src/gates.az) · [grid](src/grid.az) | `RaceGate`, `StartingGrid` | Gates that must be passed, and where everybody starts |

What happened is told by events: `RaceStarted`, `GatePassed`, `LapCompleted`, `RacerFinished`, `RaceOver`, `VehicleHit` and `PutBack`. An `Impact3D` is on both vehicles that hit each other, as it is on one that hits a wall, so dents and debris need nothing more.

## The same parts, other games

| Game | Made of |
| --- | --- |
| Circuit race | A closed road, `RaceCourse`, `StartingGrid` |
| Sprint or hill climb | An open road: it is driven once, from its start to its end |
| Time trial | The same with one `Racer`; `bestLap` and `LapCompleted` are there already |
| Town traffic | `LaneFollower`, `KeepDistance` and `DriverSkill` with a `topSpeed`; no race. With a `Journey` a car goes somewhere |
| Oncoming traffic in a race | Both of the above in one scene |
| Chase | [Pursuit](../azora-pursuit/README.md) on top of any of these |

## Where your code goes

One fixed step goes through these sets:

`RunRace` → `SenseTraffic` → `PlanDrive` → `AdjustPlan` → `ApplyDrive` → `StepVehicles` → `SolveContacts` → `RecoverDrivers` → `TrackRace`

After `PlanDrive` every driver has a `DrivePlan`: how fast it would go and where on the road. A rule of your own changes that in the set `AdjustPlan`, and is a rule for every driver that has your component. This one slows drivers down for a wet stretch:

```azora
@Component
pack WetStretch {
    var from: Double = 200.0
    var to: Double = 350.0
    var speed: Double = 22.0
}

@System(phase: .FixedUpdate, inSet: "AdjustPlan", runAfter: "PlanDrive")
func mindTheWater(drivers: @query [WetStretch&, RouteFollower&, DrivePlan!]) {
    drivers.unpack { _, wet, follower, plan ->
        if follower.along > wet.from && follower.along < wet.to then plan.speed = min(plan.speed, wet.speed)
    }
}
```

A driver that is none of ours writes `DriveInput` in the set `ApplyDrive`.

## Rates and repeats

Everything is stepped at the world's fixed rate, and nothing depends on how long a frame took. The same start and the same input give the same race. The [test races](../../tests/racing-drivers/src/main.az) run at 30, 60 and 120 steps a second.

## What is not in it yet

Drivers for boats and aircraft, a cheaper model for hundreds of cars far away, traffic lights that traffic obeys, and pushing loose things around.
