# Pursuit

[Test chases](../../tests/pursuit/src/main.az) · [Driving](../azora-driving/README.md) · [Vehicles, 0.1 plan](../../ROADMAPs/0.1/vehicles/README.md) · [Design](../../ROADMAPs/PURSUIT_PLAN_2026_12_23.md)

Who is after whom, being seen and lost, how hard a chase gets, being caught and getting away. It adds to `azora-driving` what a chase needs, and every part can be left out or replaced. A chaser gets no force, speed or grip that a player does not have, and does not know where a hidden quarry is. The package draws nothing and opens no window.

A road, a car that runs and some that chase are a whole game:

```azora
import engine.driving
import engine.pursuit

@System(phase: .Startup)
func lineUp(world: World!) {
    fin rules = world.spawnNamed("Police")
    world.insert(rules, Chase(catchTime: 3.0, escapeTime: 15.0))
    fin runaway = world.spawnNamed("Runaway")
    world.insert(runaway, Transform())
    world.insert(runaway, VehicleSetup(sport: true))
    world.insert(runaway, DrivenVehicle())
    world.insert(runaway, Quarry())
    for i: Int in 0..<3 {
        fin car = world.spawn()
        world.insert(car, Transform(translation: .(0.0, 0.5, 20.0 + 9.0 * (i as Double))))
        world.insert(car, VehicleSetup(sport: true))
        world.insert(car, DrivenVehicle())
        world.insert(car, Chaser())
        world.insert(car, Lookout())
        world.insert(car, Tailing())
        world.insert(car, Blocking())
        world.insert(car, Boxing())
        world.insert(car, RouteFollower(cutsCorners: false))
        world.insert(car, DriverSkill(pace: 0.9))
        world.insert(car, KeepDistance())
        world.insert(car, Recovery())
    }
}
```

Whoever has the `Quarry` is chased: a player, or another driver. All of it can be placed in a scene as well, with no code: the 3D Pursuit starter of Azora Studio is made that way.

## What is in it

| Module | What you place or call | What happens |
| --- | --- | --- |
| [chase](src/chase.az) | `Chase`, `Quarry`, `Chaser`, `startChase`, `endChase`, `addHeat` | The rules, who may be chased and who chases; the relation `Chases` says who is after whom |
| [sight](src/sight.az) | `Lookout` | Sees as far and as wide as you say, unless something solid is between |
| [levels](src/levels.az) | `ChaseLevel` | From how much heat on how many come, and what they may do |
| [judge](src/judge.az) | | Seen, lost, caught, away; heat by the second and by the hit |
| [chaselines](src/chaselines.az) | | One line for all after the same quarry: the road it took and is about to take, or its trail off the road |
| [approach](src/approach.az) | | The shortest way there by the lanes of every road, and by the map of the whole world where they are not loaded; a search where it was last seen |
| [roles](src/roles.az) | | Who does what, of what the level allows and the driver can |
| [tailing](src/tailing.az) | `Tailing` | Stays close behind |
| [blocking](src/blocking.az) | `Blocking` | Gets before it and slows down |
| [boxing](src/boxing.az) | `Boxing` | With others, one before, one behind and one beside, brings it to a stop |
| [ramming](src/ramming.az) | `Ramming` | Hits it off its middle, which turns it |
| [reserve](src/reserve.az) | `OnCall` | A car that waits where you put it until it is called |
| [roadblocks](src/roadblocks.az) | `ChaseLevel.roadblocks`, `setRoadblock`, `resetChase` | Cars of the reserve across the road ahead, with a way through if you want one |
| [strips](src/strips.az) | `SpikeStrip` | Opens every tyre that rolls over it, and only those |

What happened is told by events: `ChaseStarted`, `QuarryLost`, `QuarryFound`, `ChaseLevelReached`, `QuarryCaught`, `QuarryAway`, `ChaserCalled`, `RoadblockSet`, `RoadblockPassed` and `TirePierced`. What follows from being caught is your game's to say: the quarry stays `Caught` until `startChase` or `endChase`. One that got away can be chased again after the `truce`.

## The same parts, other games

| Game | Made of |
| --- | --- |
| Police and a runaway | `Quarry` on the player's car, `Chaser` on the others |
| The player is the police | `Quarry` on a driver with a `LaneFollower`, `Chaser` on the player's car: it catches and sees like the rest, and is given no role |
| Hunt for a convoy | Several with a `Quarry` and one `Chase` |
| Two gangs | Two `Chase` entities; everybody names one of them |
| A trap on a road | A `SpikeStrip` alone, with no chase at all |

A chaser can do as much as its components say: without `Ramming` it never rams, whatever the level allows. With no `ChaseLevel` in the world everybody within `reach` comes and does what they can.

## Heat and levels

`Quarry.heat` grows by `heatPerSecond` while it is chased and by `heatPerHit` with each hit, and cools by `cooling` when nobody is after it. The `ChaseLevel` with the most heat that is reached is in force. `addHeat` is for whatever else should count in your game.

```azora
func addLevels(world: World!) {
    fin first = world.spawn()
    world.insert(first, ChaseLevel(number: 1, heat: 0.0, chasers: 2))
    fin second = world.spawn()
    world.insert(second, ChaseLevel(number: 2, heat: 40.0, chasers: 4, blocking: 1, boxing: 3))
    fin third = world.spawn()
    world.insert(third, ChaseLevel(number: 3, heat: 120.0, chasers: 6, ramming: 1, roadblocks: 25.0, strips: true))
}
```

## Cars that wait

A chaser with `OnCall` stands still, sees nobody and is not counted until there are too few on the road. Then it is put on a lane `distance` metres away, at rest, where the quarry does not see it and nobody stands. If somebody sees where it stands now, it drives off from there instead. Once nobody needs it any more it drives away, and it is put back where it stood when it is out of sight.

A roadblock is made of the same cars. Its place is nearly straight, clear of junctions, on the way the quarry is about to take, and out of its sight; without such a place, or without cars, there is none. Who gets past it is chased by those who stood there.

## Where your code goes

One fixed step goes through these sets; those in bold are of this package:

`RunRace` → **`RunChases`** → `SenseTraffic` → `PlanDrive` → `AdjustPlan` → `ApplyDrive` → `StepVehicles` → **`PierceTires`** → `SolveContacts` → `RecoverDrivers` → **`JudgeChases`**

The tactics change a `DrivePlan` in `AdjustPlan`, as [any rule of yours](../azora-driving/README.md#where-your-code-goes) does. One that runs after them has the last word. This one keeps a car far behind the quarry, while the others do the rest:

```azora
@Component
pack Shadowing {
    var distance: Double = 40.0
}

@System(phase: .FixedUpdate, inSet: "AdjustPlan", runAfter: "PlanDrive, mindStrips", runBefore: "ApplyDrive")
func shadow(world: World!, drivers: @query [Shadowing&, Chaser&, DrivePlan&, Vehicle&]) {
    for driver in drivers.entities() {
        fin quarry = quarryOf(world, driver)
        if !world.isAlive(quarry) then continue
        fin away = placeOf(world, driver).distanceTo(placeOf(world, quarry))
        fin slowly = world.get<Vehicle>(quarry).speed + (away - world.get<Shadowing>(driver).distance) * 0.5
        world.edit<DrivePlan>(driver).speed = min(world.get<DrivePlan>(driver).speed, max(0.0, slowly))
    }
}
```

A chaser with the role `.Own` is left alone altogether: it still sees and catches, and where it drives is up to you.

## Rates, repeats and cost

Everything is stepped at the world's fixed rate, and chance is seeded, so the same start and the same input give the same chase. The [test chases](../../tests/pursuit/src/main.az) run at 30, 60 and 120 steps a second.

A fixed step of everything in the world, median of 3600, release build on an Apple M-series Mac:

| Cars | All after one | The same cars driving about |
| --- | --- | --- |
| 8 | 0.42 ms | 0.56 ms |
| 30 | 1.9 ms | 2.3 ms |

The slowest hundredth of the steps of a chase takes 0.8 ms and 2.4 ms. Those after the same quarry share one line, which is cheaper than a way of their own for each.

## What is not in it yet

Helicopters and people on foot, traffic that makes way for a siren, loose props that are pushed around, and boats or aircraft that chase.
