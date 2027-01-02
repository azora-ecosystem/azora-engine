# ECS

[Guide program](../../tests/ecs_guide.az) · [Benchmark](../../tests/ecs-benchmark/src/main.az) · [0.1 plan](../../ROADMAPs/0.1/ecs/README.md) · [Gameplay package](../azora-gameplay/README.md)

Entities, components, relations, events, resources and the systems that run over them. The package depends on `azora-core` alone, so a program without a window can use it, and Studio reads the same world a game runs. Every snippet below comes from [one program](../../tests/ecs_guide.az), which the tests run interpreted and as a native build.

```azora
import engine.core      // @Component, @System, @Relation, @Event, @Resource
import engine.ecs       // everything else
```

## Components and entities

A component is a pack. An entity is a number the world gives out, with the count of times it has been given out before, so a handle kept too long names nothing and not a stranger.

```azora
/** Where something is along the road, in metres. */
@Component
pack Position derives Clone { var x: Double = 0 }

fin thief = world.spawnNamed("thief")
world.insert(thief, Position(20))
world.edit<Position>(thief).x += 5      // marks it as changed
fin at = world.get<Position>(thief).x   // reads it
world.despawn(thief)
```

| You want | Write |
| --- | --- |
| Give, take, ask | `world.insert(e, value)` · `world.remove<T>(e)` · `world.has<T>(e)` |
| Several at once | `world.spawnBundle(a, b)` · `world.insertBundle(e, a, b)` |
| Whose handle | A handle names the world that spawned it. Another world treats it as gone. |
| Read, write, look for | `world.get<T>(e)` · `world.edit<T>(e)` · `world.find<T>(e)`, null where there is none |
| A tree of entities | `world.setParent(child, parent)` · `world.childrenOf(e)` · `world.despawnTree(e)` |
| A copy, with its links | `world.cloneEntity(e)` · `world.cloneTree(e)` |

`derives Clone` lets a component be copied with its entity. One without it stays behind.

## Systems

A function marked `@System` runs. Nothing registers it. What it works with are its parameters, and each time it runs it is given them.

```azora
@System(phase: .FixedUpdate)
func drive(cars: @query [Position!, Speed&] without Stopped, world: World!) {
    cars.unpack { _, position, speed -> position.x += speed.x * world.fixedTimestep }
}
```

| Parameter | What the system gets |
| --- | --- |
| `@query [Position!, Speed&]` | Every entity that has both; `!` to write, `&` to read |
| `QueryOf<Position!, Maybe<Speed>>` | Every entity that has `Position`; `Speed` is read where it is present |
| `QueryOf<Position!, MaybeMut<Speed>>` | The same, and `Speed` may be written where it is present |
| `… with T` · `… without T` · `… with [Prey, Changed<Fear>]` | The same, narrowed |
| `QueryWhere<Related<Chases>, Position&>` | Any filter: `With`, `Without`, `AnyOf`, `Added`, `Changed`, `Related` |
| `Single<Player&, Transform!>` | The one entity that has them |
| `Res<T>` · `ResMut<T>` | A resource to read, or to `edit()` |
| `Commands` | Changes to make once the system ends |
| `Received<E>` · `Events<E>!` | Events sent since it last ran; the channel to send on |
| `Removals<T>` | Entities that lost their `T` since it last ran |
| `world: World!` | The world itself |

`Added`, `Changed`, `Received` and `Removals` count from the last run of the system that asks. A system that runs once a second sees what a whole second brought, and two systems that ask the same question both get the answer.

A runner with more to give than a world adds parameters of its own: the frame loop of `engine.game` also gives `time: Time&`.

A query whose storages, relations and scene have not changed membership reuses the candidate set kept on the world. Adding, removing or despawning rebuilds it.

`unpack` is the fastest walk. `for row in cars` gives tuples (`row.0` is the entity) and can be left early.

### When a system runs

```azora
@System(phase: .FixedUpdate, runAfter: "drive")
func catchUp(chasers: QueryWhere<Related<Chases>, Position&>, commands: Commands, world: World!) { … }
```

Phases go in this order, once a frame:

| Phase | What belongs in it |
| --- | --- |
| `.Startup` | Once, before the first frame |
| `.PreUpdate` | What the others will want to know, such as input |
| `.FixedUpdate` | The simulation, in steps of one length: none, one or several in a frame |
| `.Update` · `.PostUpdate` | The game, then what follows from what moved: cameras, attachments |
| `.RenderSky` … `.Render` | Drawing; [core.az](../azora-core/src/core.az) says what each stage can count on |
| `.Audio` · `.Last` | Sound, then what waits for the frame to be over |

Within a phase, `runBefore` and `runAfter` name systems or sets (`inSet`), and `order` breaks what is left even. A cycle report lists each participating system with its declaration line and column. Systems that merely wait on the cycle are omitted. `interval` runs a system once, every so many frames, or every so much time.

Systems are found when the program is compiled, so the plan is known before it runs: `systemPlan().orderOf(.FixedUpdate)` lists it. `plan.batches(phase)` groups the systems that touch nothing in common, by what their parameters say they read and write. The worker runner keeps each batch contiguous in plan order.

A game with a window has all this done by the frame loop. A headless program can run the same phases explicitly.

```azora
var world: World = .()
fin plan = systemPlan()
for frame: Int in 0..<150 {
    world.progress(1.0 / 60.0)
    runSystems(plan, world)
}
```

### Running independent systems

Use `runSystemsWorkers(plan, world, workers)` for a frame with a worker budget. One worker and WebAssembly execute the job list locally. The caller selects query rows and prepares storage before launching jobs. Each job owns its pending commands and write counters. At a barrier the caller joins the jobs and applies commands in phase, system, chunk and local order. A dependency such as `runAfter` puts a reader in a later batch so it sees the committed changes.

A system with a single query can opt into chunks. Each word covers 64 entity IDs. The body runs once per chunk, so put per-system side effects in a separate system. Resource writes require a single invocation. Use `Deferred` to queue changes to existing handles from workers.

```azora
@System(phase: .Update, chunkWords: 1)
func move(bodies: @query [Motion!], log: Deferred)
scope bodies.unpack { entity, body ->
    body.value++
    log.insert(entity, Mark(1))
}
```

All render phases, audio and final work run on the caller. Use `@System(mainThread: true)` for platform calls or shared state outside the declared access set. Whole-world access, multiple queries, immediate allocation through `Commands` and parameters without a worker provider also stay on the caller. Setting `world.cancelled` stops further dispatch after outstanding work joins.

### Checking deterministic playback

Set `world.traceCommands = true` to retain each nonempty barrier's merged command log in `world.commandTrace`. Read it before the next `beginFrame`, which clears the trace. The log records command kinds, handles and storage slots. Inserted values move to component storage as usual. For a portable comparison use component names and logical entity IDs with generations. Storage slots and world IDs are local to a run.

The [replay test](../../tests/ecs_replay.az) runs six ticks with 520 drivers. Each driver inserts exactly one claim per tick, so its committed priority is also its command payload. Ordered child lists and the contested seat winner are checked separately. Tick three cancels after the claim barrier and keeps the previous winner. The next frame resumes normally. Run `bash tests/run.sh ecs_replay` to compare each tick with the checked-in component, edge and command hashes.

The fixture uses integers. For a floating-point reduction that needs bitwise replay, keep chunk boundaries fixed and combine partial results in a fixed order. Regrouping additions by worker count can change rounding. Tests for approximate results should specify an absolute or relative tolerance separately from the exact hashes.

### Changing the world while it is walked

Queue structural edits through `Commands` while walking a query. The serial runner commits them after the system ends. The worker runner commits after the batch. Both skip commands for stale entities.

```azora
commands.insert(police, Stopped())
commands.remove<Speed>(police)
commands.despawn(thief)
```

## Relations

A relation links two entities and can carry a value. It is found from both ends, without a list to keep in step on either.

```azora
/** Who is after whom, and how close is close enough, in metres. */
@Relation
pack Chases derives Clone { var reach: Double = 5 }

/** A car's wheel, which goes when the car does. */
@Relation(exclusive: true, onTargetGone: .Despawn)
pack WheelOf derives Clone

world.relate(police, thief, Chases(reach: 6))
world.countTo<Chases>(thief)            // how many are after it
fin driver = world.sourcesOf<Drives>(thief)[0]
linksOf<Chases>(world).eachTarget(police) { id, chase -> … }
```

| Rule | What it says |
| --- | --- |
| `exclusive: true` | One target at most; a new link takes the place of the old |
| `acyclic: true` | Nobody may be reached from itself, so the links make a tree |
| `onTargetGone: .Despawn` | Those linked to it go with it; with `.Detach`, the default, only the link goes |

A clone takes its links with it. A scene file writes each link once, with its type, ends, order and payload, and load rebuilds both indices.

A link to another entity inside a cloned tree follows that entity’s copy. An external link keeps its original target unless the caller chooses `outside: .Drop` or `outside: .Reject`.

`Related<R>` keeps sources that have any outgoing link. `RelatedTo<R, T>` keeps sources whose target has `T`. `linksOf<R>(world).eachEdge` walks one result per link. `joinRelated<R>` returns source and target for every edge between two row sets. `joinOnTarget<R, S>` returns left source, right source and shared target. `descendantsOf<R>` and `ancestorsOf<R>` walk a bounded depth and visit a cycle once. `sharedTargets<R>` returns source, source, target for every pair that meets.

A system can take `Links<R>!` to edit edge payloads or `TargetMut<R, T>` to edit a target component through a borrowed edge. The scheduler records the relation and component accesses separately. For a mutable join, `tryEach` returns false before any callback if two matching scene sources share a target. Use `eachSerial` to accumulate in source ID order, then outgoing edge order. Each callback receives the source, target, payload and writable component. Queue structural edits through `Commands` during the walk. See the [transfer example](../../tests/ecs_join.az).

## Observers

An observer is told after a write has finished. Buffered events stay on their own channels.

```azora
observe(world, .Spawn, "", [seen.!] { note: Observation! -> seen++ })
observe(world, .Add, "Health", onHealth)
world.spawn()
```

`observe` registers add, change, remove, relate, unrelate, spawn and despawn. An empty type name matches every type. A write made from an observer waits for the next barrier. A loop that never settles sets `world.observers.looped` and stops.

## Events and resources

```azora
@Event
pack Caught {
    var car: Entity
    var at: Double
}

@System
func count(caught: Received<Caught>, tally: ResMut<Tally>, world: World!) {
    caught.forEach { each ->
        tally.edit().caught++
        println("${world.getName(each.car)} caught in step ${world.tick}, at ${round(each.at)} m")
    }
}
```

An event stays for the frame it was sent in and the next, so a reader sees it wherever it stands in the frame. A resource is a value the world has one of: `insertResource(world, Tally())`, `resource<Tally>(world)`, `editResource<Tally>(world)`, `takeResource<Tally>(world)`.

## How it stores things

Each component type has a [storage](src/storage.az) of its own. A value gets a cell there and stays in it: values are never moved, so what a query or `world.edit` lends stays good while others come and go. The cells follow the ids, eight at a time, sixty-four to a page: entities spawned one after another have their values side by side, in every storage. Beside the storage stands a [set](src/presence.az) of who has it, one bit each. A query is the `and` of such sets, sixty-four entities at a time, so nothing has to be kept for each query, and giving or taking a component moves no other.

A component that owns nothing and takes at most 128 bytes (numbers, enums, text, and packs of these) stands in its page itself. One that owns something, such as an array, is a block of its own, and the page holds its address.

A storage also keeps the order things came in, which costs a pass over what follows when one leaves. Where the order means nothing, `ensureStorage<Burning>(world).unordered()` gives it up, and taking one out costs the same however many there are.

| File | What is in it |
| --- | --- |
| [world.az](src/world.az) · [entity.az](src/entity.az) | Entities, names, parents, the clock, the commit of commands |
| [storage.az](src/storage.az) · [component.az](src/component.az) · [pages.az](src/pages.az) · [presence.az](src/presence.az) · [rows.az](src/rows.az) | Where components live, and who has them |
| [query.az](src/query.az) · [filter.az](src/filter.az) | Queries, `Single`, and what narrows them |
| [relation.az](src/relation.az) · [link.az](src/link.az) · [copy.az](src/copy.az) | Links both ways, and copies that keep them |
| [schedule.az](src/schedule.az) · [access.az](src/access.az) | The plan, its order, and who may run beside whom |
| [command.az](src/command.az) · [log.az](src/log.az) | What is asked for now and done later |
| [events.az](src/events.az) · [channel.az](src/channel.az) · [removals.az](src/removals.az) · [resource.az](src/resource.az) | Events, what was removed, resources |

## What it costs

Nanoseconds for one entity, the middle of nine runs: Apple M1 Max, macOS, release build, 24 December 2026. "Before" is the day before, when every component was a heap block of its own; both were measured in turn on the same quiet machine.

| Operation | 10,000 entities | before | 100,000 entities | before |
| --- | --- | --- | --- | --- |
| Walk two components, `unpack` | 2.8 | 5.0 | 2.9 | 5.5 |
| Walk two components, `for row in` | 12.1 | 11.3 | 12.2 | 11.8 |
| Walk where one in a hundred matches | 11.0 | 12.7 | 10.7 | 9.7 |
| Read by entity, in no order | 8.8 | 9.1 | 10.7 | 17.0 |
| Spawn with two components | 110 | 191 | 140 | 221 |
| Add and remove a component | 59 | 61 | 62 | 74 |
| The same through `Commands` | 92 | 127 | 101 | 143 |
| Link and unlink two entities | 76 | 101 | 102 | 145 |
| Spawn and despawn through `Commands` | 140 | 235 | 188 | 300 |

`for row in` did not gain: it is slightly slower than it was, and four times slower than `unpack`, so use `unpack` where the walk is long. The thin walk over 100,000 entities is slightly slower too.

Run it on your machine with `bash tools/build.sh tests/ecs-benchmark release` and then `tests/ecs-benchmark/.azora-build/ecs-benchmark`. The [plan](../../ROADMAPs/0.1/ecs/README.md) says what comes next.

## Verification

- [x] Unit tests beside the code of the modules.
- [x] The [guide program](../../tests/ecs_guide.az), [query filters](../../tests/query_filters.az) and the [ECS integration projects](../../tests/) print the same interpreted and natively: `bash tests/run.sh`.
- [x] The Engine's templates and Studio run on it.
- [x] [Worker replay](../../tests/ecs_workers.az) checks conflicts, ordered child links, command playback, pinned callbacks and cancellation with a serial run and worker budgets of 1, 2 and 8. On Wasm, supply `azoraTimeMonotonicNanoseconds` when measuring systems.
- [x] [Cycle diagnostics](../../tests/ecs_schedule_cycle.az) exclude downstream systems.
- [ ] Verify remaining ECS programs on WebAssembly.
