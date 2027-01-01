# 01 · Full ECS with Relations

[Azora Engine + Studio 0.1](../../VERSION_0_1_ROADMAP.md) · May 2027 · [Release criteria](../../VERSION_0_1_ROADMAP.md#release-qualification)

**Beta** · [Package](../../../packages/azora-ecs/README.md) · [Guide program](../../../tests/ecs_guide.az) · [Benchmark](../../../tests/ecs-benchmark/src/main.az) · [Jobs](../../../packages/azora-jobs/src/) · [Earlier ECS design](../../../proposals/ECS.MD)

**Baseline.** `World` has generational entities, a sparse store for each component with a set of who has it, typed relations found from both ends, queries over those sets, change ticks for each system, events, resources, deferred commands and a plan made at compile time. Running systems on several threads, joins between relations and the Studio inspector are the open parts.

**Design goal.** Combine flexible relation pairs and graph queries with statically checked component access. Azora should express typed many-to-many edges, payload filters, ordered children and cross-cell links in one query model. Measure the cost of each capability independently.

**Related work** · [World Partition](../world-partition/README.md) · [Gameplay](../gameplay/README.md) · [Reactive UI Builder](../reactive-ui-builder/README.md)

**Studio starting point** — `azora-studio/native/src/scene.az` in the sibling workspace.

## Implementation audit · 23 December 2026

**Engine — Partial** · **Studio — Partial** · [Test record and scope](../AUDIT.md)

Parents are a relation like any other, so children are found, moved and despawned without a scan. Relations carry a value and say what they allow: one target, no circles, what goes when a target does. A clone takes its links along. A plan knows what each system reads and writes, and which could run beside each other; it runs them one by one.

Studio reads the world's own child lists for its hierarchy, duplicate, delete and reparenting. No relation or schedule inspector exists.

**Main gap** — Systems on several threads.

**Checklist key** — Checked items are implemented at the scope stated. **Partial** marks existing work with remaining requirements. An unmarked empty box means missing implementation or outstanding verification.

### Verified capabilities

- [x] Replace, remove and despawn owned components with exactly one drop per value. [Ownership tests](../../../tests/owned-ecs/) passed alongside [headless ECS](../../../tests/headless-ecs/).
- [x] Execute filtered queries, projections and ordered phases. Both query fixtures passed in two execution modes. [Scheduled ECS](../../../tests/scheduled-ecs/) verified phase order and fixed-step consumption.
- [x] Reject self-parenting and circles in parents and in any relation marked `acyclic`. Unit tests of [relation.az](../../../packages/azora-ecs/src/relation.az) and [world.az](../../../packages/azora-ecs/src/world.az).
- [x] Keep both ends of a relation in step through replacing, unlinking, despawning and cloning. [relation.az](../../../packages/azora-ecs/src/relation.az), [link.az](../../../packages/azora-ecs/src/link.az), [copy.az](../../../packages/azora-ecs/src/copy.az).
- [x] Tell each system what was added, changed, removed and sent since that system last ran. [filter.az](../../../packages/azora-ecs/src/filter.az), [removals.az](../../../packages/azora-ecs/src/removals.az), [channel.az](../../../packages/azora-ecs/src/channel.az).
- [x] Run the [guide program](../../../tests/ecs_guide.az) with the same output interpreted and as a native build.

## Engine and Studio boundary

- [ ] **Partial** — **Engine owns** entity identity, component storage, relation indices, query plans, observers and scheduling. **Left:** workers.
- [ ] **Partial** — **Studio owns** graph inspector, selection, relation picker and schedule visualization.
- [ ] **Partial** — Keep all Studio logic out of Engine. Keep reusable Engine behavior out of Studio. Test the public operation without Studio, then compare the result with the editor workflow.

## Code and unit tests

- [ ] **Partial** — Follow the [engineering requirements](../engineering/README.md). The Engine's part is [twenty-one files](../../../packages/azora-ecs/README.md#how-it-stores-things), one for each responsibility. **Left:** Studio's inspectors, in files of their own.
- [x] Document public APIs, units, invariants, ownership and failure modes in code. Use appropriate Azora types, contracts, language features and ECS systems for each responsibility.
- [ ] **Partial** — Unit-test every behavior and state transition, including normal, boundary, invalid and recovery paths. Cover stale generations, cycles, duplicate edges, aliasing joins and deterministic worker merges. Add a regression test for every fix. **Left:** joins and workers, which do not exist yet.

## Storage, identity and lifecycle

- [x] Keep entity handles local to their world. Validate world ownership and generation on lookup, mutation, command playback and deserialization. Resolve persistent references through a world-local ID map. Never serialize a pointer or a reusable slot as identity. A spawned handle names its world. `isAlive`, lookup and command playback refuse a handle from another world. A stale generation still names nothing. Persistent ids are in the [Gameplay saves](../../../packages/azora-gameplay/src/saves.az).
- [ ] **Partial** — Register component and relation schemas with stable symbols, size, alignment, move, drop, clone policy, reflection and version. Keep compact numeric IDs in hot loops. Support zero-sized tags, unique resources, dense table columns for frequently iterated sets and sparse stores for high-churn or rare components. **Left:** versions, and dense table columns.
- [ ] Group dense columns into aligned chunks. Cache archetype transitions and per-query matching layouts. Migrate a row once per structural batch, update swapped row locations and drop each removed value exactly once. Allow sparse membership changes without relocating unrelated dense columns. Separate transient frame storage from long-lived pools.
- [ ] **Partial** — Compile typed `@query` terms into a plan. Cover required, optional, excluded, any-of, singleton, resource, added, changed and removed data. Select the smallest useful candidate set. Cache layout matches independently of row revisions. Make unchanged hot iterations allocation-free after warm-up. Optional terms are `Maybe<C>` to read and `MaybeMut<C>` to write: the entity is kept whether or not it has `C`, and the value is null where it does not. Queries reuse the candidate set while membership is unchanged. On this Linux host, after warm-up, 32 steady walks of 256 entities allocated 0 blocks and 0 bytes (`tests/query-alloc`). Warm-up itself grew the heap by 336 bytes.
- [x] Spawn an entity with several components in one operation, and insert several components onto an existing entity in one operation. `spawnBundle` and `insertBundle` store each component once. A dead handle refuses the insert. The headless test covers spawn, replace, a missing entity and despawn.
- [x] Define last-seen ticks per reader, including skipped systems, wraparound and removal records. Separate buffered events with independent cursors from lifecycle observers. Dispatch observers after consistent commit, queue nested writes for the next barrier and diagnose feedback loops. `observe` registers the seven lifecycle kinds. Nested writes wait for the next flush. A loop sets `observers.looped`.

## Relation semantics

A logical edge has a source, relation type, target and optional typed payload. A schema defines outgoing and incoming cardinality, duplicate handling, order, cycle policy, ownership, target deletion and streaming behavior. Keep one authoritative edge record with maintained forward and reverse indices. Store exclusive links inline where profitable and high-cardinality adjacency in packed ranges. Avoid creating a distinct table layout for every unique target.

| Proposed relation | Cardinality and policy | Consumer and invariant |
|---|---|---|
| `ChildOf` | One parent, ordered inverse, acyclic, detach by default | Scene transforms and UI. Preserve `setParent`, `getParent` and `removeParent` as adapters. |
| `Owns` | Many children, one owning source per child, acyclic | Dispose owned rig controls or UI subtrees exactly once. Reject conflicting ownership. |
| `ConnectsTo` | Many-to-many, directed, cycles allowed | Lane turns carry priority, cost and permitted vehicle classes. A roundabout must remain traversable. |
| `Occupies` | Exclusive on driver and seat | Validate a seat change atomically. A contested request has one winner. |
| `DependsOn` | Many-to-many, acyclic within a build graph | Find affected terrain, roads, plant tiles and material variants through reverse traversal. |
| `BoundTo` | Persistent, optionally unresolved while streamed out | Movie tracks and gameplay references reconnect to the original persistent ID when its cell returns. |

- [x] Provide insert, replace, detach, reorder, incoming/outgoing iteration, wildcard target matching, existence tests, payload updates, bounded ancestor/descendant traversal and joins sharing a target variable. Distinguish one result per matching edge from one result per source. Expose depth limits and visited sets on cyclic graphs. `Related<R>` matches any target. `RelatedTo<R, T>` keeps a source whose target has `T`. `eachEdge` yields one result per link. `joinRelated` and `joinOnTarget` join on a shared target. `descendantsOf` and `ancestorsOf` take a depth and visit a cycle once.
- [ ] **Partial** — Validate a transaction against its final graph before applying either index. Handle self-links, duplicates, stale endpoints, cycles, prohibited deletion and multi-edge conflicts. Define detach, cascade, restrict and unresolved-reference behavior separately. Unloading a cell is distinct from deleting its contents. **Left:** `restrict`, unresolved references, and refusing a whole batch at once.
- [ ] **Partial** — Support cloning a subtree by allocating all destinations, remapping internal links and applying an explicit external-reference policy. Roll back failed imports. Rebuild inverse indices on load. Save edge order and payloads once. Scene files save each relation link once, with type, ends, order and payload, and load rebuilds both indices. A missing target fails the load and despawns what that load spawned. **Left:** undoing a failed clone import.
- [x] Verify a query that finds wet road lanes that connect to any open lane in a loaded cell, filters the turn payload by vehicle class, and returns source lane, target lane and cost. The plan should touch indexed neighbors and explain its chosen starting set. The unit test `wet lanes join open lanes and filter the turn payload` walks `joinRelated` from wet sources to open targets and keeps class 1.

## Scheduler and Studio

- [ ] **Partial** — Infer read/write sets for component columns, resources, relation topology, edge payloads, indirect target access and event streams. Reject aliasing mutable joins when two sources can write one target. Offer a deterministic reduction or a serialized pass. Treat opaque mutable world access as exclusive. **Left:** targets reached through a relation, and reductions.
- [ ] **Partial** — Build a dependency graph from phases, sets, explicit ordering and hazards. Report cycles with source locations. Run independent systems and disjoint chunks on workers. Keep main-thread platform and render submissions pinned. Merge deferred commands by phase, system order, chunk order and local sequence, independent of worker completion. **Left:** source lines in the report of a circle. `runSystemsWorkers` merges commands by system order, pins render, and stops when cancelled. Systems that share one world still run one at a time, because two tasks writing that world fault.
- [ ] **Partial** — Define where structural changes become visible. Invalidate borrowed rows at barriers. Provide a serial reference executor and single-worker browser path. Expose schedule dependencies, blocked parallelism, query matches, archetype churn, relation fan-out, allocations and timings in Studio. **Left:** everything Studio is to show. Changes asked for through `Commands` are made when the system that asked ends.
- [ ] **Partial** — Add a relation inspector with incoming and outgoing links, target picker, payload editor, ordered reparenting, unresolved targets and cycle diagnostics. Support multi-selection, undo and scene diff. Migrate legacy hierarchies through the same validated commands.

## Beta proof and comparative benchmarks

- [ ] **Partial** — Extend [headless](../../../tests/headless-ecs/), [ownership](../../../tests/owned-ecs/) and [schedule](../../../tests/scheduled-ecs/) tests. Compare randomized operations with a simple reference graph. Include one million mutations, slot reuse, deep trees, wide hubs, cycles, drops, invalid joins and unload/reload. Assert both indices and lifecycle counts after each batch. **Left:** random operations against a reference, and one million of them.
- [ ] Replay identical input with 1, 2 and 8 workers where available. Hash canonical component data, ordered edges and emitted commands after each tick. Require equal results for deterministic systems, including cancellation and conflicting seat claims. Document floating-point reductions separately.
- [ ] **Partial** — Pin two current independent ECS implementations for comparative runs, one optimized for relation pairs and one for typed relationships. Record versions and build hashes in benchmark artifacts. Repeat with the latest stable versions at RC and retain the original baselines. **Left:** flecs, and a second run at RC.
- [ ] **Partial** — Test 10k, 100k and 1M entities. Measure spawn/despawn, add/remove, dense position updates, 1% changed rows, sparse multi-component joins, reparenting, reverse lookups, depth traversal, many-to-many edits and mixed scheduled frames. Vary target density and skew. Separate cold plan construction, steady-state iteration and deferred flush. **Left:** 1M entities, changed rows, reparenting, traversal and mixed frames.
- [ ] **Partial** — Use identical input traces, equivalent observable work, release optimizations, hardware, thread counts and checksums. Report median and p95 ns/entity or ns/edge, throughput, peak bytes per entity and edge, allocations and scaling. Disclose adapters and unsupported comparisons. Include the current Azora implementation as a regression baseline. **Left:** p95, bytes and allocations.
- [ ] **Performance objective** — beat both comparison baselines on the predeclared mixed relation workload and avoid a regression above 5% on Azora's existing dense iteration workload. Publish per-case results including losses, variance and reproduction commands. A comparative claim requires repeatable measurements. The Beta gate requires the evidence, correctness suite and a documented disposition for missed budgets.

### Measured beside bevy_ecs · 24 December 2026

Nanoseconds for one entity, the middle of nine runs: Apple M1 Max, one thread, release builds, Azora 0.1.0-dev and bevy_ecs 0.20.0 with Rust 2024 at `opt-level = 3`. The same work was written for both. bevy_ecs was measured on the same machine a day earlier. The Azora side is [the benchmark project](../../../tests/ecs-benchmark/src/main.az).

| 100,000 entities | Azora | bevy_ecs | |
|---|---:|---:|---|
| Link and unlink two entities | 102 | 667 | Azora 6.5 times faster |
| Add and remove a component | 62 | 67 sparse, 121 table | Azora slightly faster |
| Read by entity, in no order | 10.7 | 11 | Level |
| Spawn, then two inserts | 140 | 127, or 35 as a bundle | 1.1 times slower on the M1 Max run. `spawnBundle` and `insertBundle` now store each component once. |
| The same add and remove through commands | 101 | 86 | 1.2 times slower |
| Walk two components | 2.9 | 2.0 | 1.5 times slower |
| Spawn and despawn through commands | 188 | 109 | 1.7 times slower |
| Walk where one in a hundred matches | 10.7 | 4.7 | 2.3 times slower |

At 10,000 entities, reading by entity (8.8 and 9.2), adding and removing (59 and 72 sparse) and the thin walk (11.0 and 12.2) are level or better. Plain components now stand in the pages of their storage instead of a heap block each, which made the walk, spawning and commands 1.4 to 1.9 times faster than the day before. Two walks did not gain: `for row in` (12.2, was 11.8) and the thin walk (10.7, was 9.7).

### Bundle spawn · 1 January 2027

Linux x64 cloud VM, release build of `tests/ecs-benchmark`, middle of nine runs, nanoseconds for one entity. This machine is not the M1 Max used above, so the numbers are a record of this run and are not a comparison with bevy_ecs.

| entities | spawn, then two inserts | spawn a two-component bundle |
|---|---:|---:|
| 10,000 | 303.0 | 305.4 |
| 100,000 | 346.3 | 337.5 |

### Walks · 1 January 2027

Same Linux x64 host, Azora release `tests/ecs-benchmark`, middle of nine runs, nanoseconds as the benchmark prints them. bevy_ecs 0.15.4 and flecs 4.1.1 were built and run on this host. The sparse number is the whole timed loop divided by the entity count, including 100 walks, matching the Azora benchmark. flecs and bevy_ecs rebuilt their queries each turn. No win is claimed: Azora is behind both on the dense walk and the 1% walk.

| 100,000 entities | Azora | bevy_ecs 0.15.4 | flecs 4.1.1 |
|---|---:|---:|---:|
| Walk two components | 9.7 | 3.53 | 1.64 |
| Walk where one in a hundred matches | 17.4 | 0.60 | 1.11 |

| entities | Azora dense walk |
|---|---:|
| 10,000 | 9.5 |
| 100,000 | 9.7 |
| 1,000,000 | 10.3 |

`unpack` no longer asserts the page size on every group of eight. Query results are unchanged.

`spawnBundle` still writes the two storages one after the other. The API is in place; closing the gap to an archetype bundle spawn is the storage rewrite marked out of scope for that issue.

## Release evidence

- [ ] Link the sample project, automated checks, exact build and tested profiles. Attach the measurements or captures required above.
- [ ] Verify save, close, reopen, undo and packaged playback where applicable. Document migration, limitations, fallback behavior and unresolved issues.
