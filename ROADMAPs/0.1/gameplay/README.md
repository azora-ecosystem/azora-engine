# 11 · Gameplay

[Azora Engine + Studio 0.1](../../VERSION_0_1_ROADMAP.md) · May 2027 · [Release criteria](../../VERSION_0_1_ROADMAP.md#release-qualification)

**Experimental** · [Package](../../../packages/azora-gameplay/README.md) · [Adventure template](../../../templates/adventure/) · [Test game](../../../tests/gameplay/src/main.az) · [Game schedule](../../../packages/azora-game/src/game.az) · [Input](../../../packages/azora-input/src/)

**Baseline.** `azora-gameplay` has the session, actions, a character on foot, seats and possession, a camera, interaction, triggers, objectives and saves, as components and systems. The Adventure template is a small game made of them. The editors for them in Studio are the open part.

**Related work** · [Full ECS with Relations](../ecs/README.md) · [Vehicle System](../vehicles/README.md) · [Movie Maker](../movie-maker/README.md) · [Reactive UI Builder](../reactive-ui-builder/README.md)

**Studio starting point** — `azora-studio/native/src/play.az` in the sibling workspace.

## Implementation audit · 23 December 2026

**Engine — Partial** · **Studio — Partial** · [Test record and scope](../AUDIT.md)

The [package](../../../packages/azora-gameplay/README.md) has fifteen modules and depends on no window and no renderer, so a [whole run](../../../tests/gameplay/src/main.az) is played in a test. The old `movePlayer`, `resetCourse` and `senseCourse` of the Studio starter project remain project code.

Studio `play.az` manages a separate game process, pause, stop and frame presentation. `worldtools.az` places a vehicle start. The components show in the inspector through reflection; none has an editor of its own.

**Main gap** — Studio's editors, gamepads on macOS, and a run through a streamed world.

**Checklist key** — Checked items are implemented at the scope stated. **Partial** marks existing work with remaining requirements. An unmarked empty box means missing implementation or outstanding verification.

### Verified capabilities

- [x] Exercise motion, pickups and platform routes at 60, 120 and 240 Hz in the native Studio motion test. Its racing test also completed three laps.
- [x] Verify held and edge-triggered input with [embedded keys](../../../tests/embedded-keys/). The Vulkan run executed [the scene game](../../../tests/scene-game/) at the fixture's requested physics rate.
- [x] Play the [test game](../../../tests/gameplay/src/main.az) at 30, 60 and 144 frames a second to the same place, the same events and the same objectives, then save, load, respawn and go back from a damaged save.
- [x] Win the [Adventure template](../../../templates/adventure/) with a scripted player in a native Metal build.

## Engine and Studio boundary

- [x] **Engine owns** reusable controller, interaction, possession, input and checkpoint primitives.
- [ ] **Partial** — **Studio owns** Play session handling, trigger gizmos and debug panels. Project scripts own level rules.
- [ ] **Partial** — Keep all Studio logic out of Engine. Keep reusable Engine behavior out of Studio. Test the public operation without Studio, then compare the result with the editor workflow.

## Code and unit tests

- [ ] **Partial** — Follow the [engineering requirements](../engineering/README.md). The Engine's part is [fifteen modules](../../../packages/azora-gameplay/README.md#what-is-in-it). **Left:** Studio's tools, in files of their own.
- [x] Document public APIs, units, invariants, ownership and failure modes in code. Use appropriate Azora types, contracts, language features and ECS systems for each responsibility.
- [x] Unit-test every behavior and state transition, including normal, boundary, invalid and recovery paths. Cover stale seats, contested entry, lost focus, simultaneous triggers and corrupt saves. Add a regression test for every fix. 52 tests stand beside the code.

## Core loop

- [x] Define a session resource, player identity, controllable actor, camera owner, interaction target and level state. Represent start, playing, paused, cinematic, completed and restart transitions explicitly. Keep game rules in project `.az` systems. [session.az](../../../packages/azora-gameplay/src/session.az), [possession.az](../../../packages/azora-gameplay/src/possession.az).
- [ ] **Partial** — Author action maps for move, look, interact, confirm, pause, accelerate and brake. Support keyboard, mouse, gamepad and touch with dead zones, remapping, press/release and held states. Resolve input priority across editor, modal UI, gameplay and cinematics. Clear captured actions after focus loss. **Left:** the macOS window does not read gamepads yet, and Studio does not edit bindings. The [actions](../../../packages/azora-gameplay/src/actions.az) take both.
- [ ] **Partial** — Support a grounded character with walk, run, jump, slope and step limits, moving platforms and camera obstruction. Use fixed-step queries for contacts. Provide possession and seat relations for entering, switching and leaving vehicles. Check exit clearance and restore the previous controller atomically. **Left:** a ceiling made of a cooked mesh does not stop a jump.
- [x] Add interaction prompts based on range, facing, visibility and availability. Expose trigger enter/exit, checkpoint, timer, pickup and objective events. Track idempotent completion so duplicate contacts cannot double-award progress. [interaction.az](../../../packages/azora-gameplay/src/interaction.az), [triggers.az](../../../packages/azora-gameplay/src/triggers.az), [progress.az](../../../packages/azora-gameplay/src/progress.az).
- [x] Serialize checkpoint state by persistent IDs with schema versions, seed, active objective, possessed vehicle and relevant world deltas. Restore streamed dependencies before control returns. Validate missing references and recover from a failed load without overwriting the previous save. [saves.az](../../../packages/azora-gameplay/src/saves.az).

## Studio

- [ ] **Partial** — Add player-start placement, action-map editor, trigger volume gizmos, interaction preview, objective ordering and checkpoint inspection. Expose event traces, current input owner, camera stack, contact normals and a single-step fixed clock.
- [ ] **Partial** — Support Play from Here in a disposable world. Rebuild project systems before play, surface compile errors with source navigation and restore the edit world on stop. Allow explicit import of selected tuning changes.
- [ ] **Partial** — Ship a documented template containing a playable goal, a failure/retry path, a reactive HUD and an optional Movie Maker sequence. Keep it independent of the driving showcase's asset IDs. **Left:** a shot from Movie Maker, and a way to fail.

## Acceptance

- [ ] **Partial** — Start on foot, enter a vehicle, cross a partition boundary, activate a checkpoint, watch or skip a shot, complete a route and restart. Replay with keyboard, controller and touch. Confirm held inputs and audio do not leak across transitions. **Left:** a partition boundary, a shot, and a run by controller and by touch.
- [ ] **Partial** — Save, unload the occupied vehicle's cell, reload, recover the seat and continue. Try an invalid spawn, missing action and corrupt checkpoint. Verify useful errors and a recoverable session. **Left:** a run with a real streamed cell. A restore that waits for what is not loaded is unit-tested.
- [ ] **Partial** — Run at different render cadences with identical fixed input. Compare event order and objective state. Track time spent in input, controller queries and gameplay systems and count live subscriptions after repeated Play/Stop. **Left:** measured time, and Play and Stop again and again.

## Release evidence

- [ ] Link the sample project, automated checks, exact build and tested profiles. Attach the measurements or captures required above.
- [ ] Verify save, close, reopen, undo and packaged playback where applicable. Document migration, limitations, fallback behavior and unresolved issues.
