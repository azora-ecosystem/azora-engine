# Gameplay

[Adventure template](../../templates/adventure/) · [Test game](../../tests/gameplay/src/main.az) · [0.1 plan](../../ROADMAPs/0.1/gameplay/README.md) · [ECS](../azora-ecs/README.md)

What most games are played with: who plays, what their hands mean, a body on foot, seats and vehicles to take over, things to use, objectives, and saving the run. Each is a component you place in the scene and a system that is already there. The package draws nothing and opens no window, so a whole game can be played in a test. Studio adds its editors in its own code.

```azora
import engine.gameplay
import engine.gameplay.devices      // hears the window's keys, buttons, sticks and touches

@System(phase: .Startup)
func begin(world: World!) {
    insertResource(world, footActions())
    insertResource(world, Session("harbour", .Playing))
    fin hero = world.spawnNamed("hero")
    world.insert(hero, Transform(translation: .(0.0, 1.0, 0.0)))
    world.insert(hero, Character())
    fin player = world.spawn()
    world.insert(player, Player())
    possess(world, player, hero)
}
```

## What is in it

| Module | What you place or call | What happens |
| --- | --- | --- |
| [actions](src/actions.az) · [devices](src/devices.az) | `Actions`, `footActions()` | Keys, buttons, sticks and touches become named actions from -1 to 1. Bindings can be changed, saved and recorded |
| [session](src/session.az) | `Session`, `goTo`, `togglePause` | Ready, playing, paused, failed, completed; only the moves that make sense |
| [character](src/character.az) | `Character`, `CharacterIntent` | Walks, runs, jumps, climbs steps and slopes, rides lifts |
| [ground](src/ground.az) · [solids](src/solids.az) | `rayGround`, `inSight` | What is underfoot and in the way: boxes, ramps, cooked meshes, landscapes, roads |
| [steering](src/steering.az) | The names in `footActions()` | The player's actions walk the character, turn the camera, use things, pause; `Player.steered = false` leaves that to you |
| [possession](src/possession.az) · [sitting](src/sitting.az) | `Player`, `Seat`, `possess`, `enterSeat`, `leaveSeat` | A player controls one thing at a time, and gets out only where there is room to stand |
| [camera](src/camera.az) | `FollowCamera` | Follows whatever the player controls, and stays out of walls |
| [interaction](src/interaction.az) | `Interactor`, `Interactable` | Finds what is near, in front and in sight; tells the game when it is used |
| [triggers](src/triggers.az) | `TriggerVolume`, `TriggerProbe` | Who came into a box, and who left it |
| [progress](src/progress.az) | `Objective`, `Checkpoint`, `Pickup`, `Countdown` | Counts, takes, respawns; each thing once, however many times it is touched |
| [saves](src/saves.az) | `PersistentId`, `saveGame`, `loadGame` | Saves the entities that have an id, with who controls what |

What happened is told by events, for the game to answer:

```azora
@System
func score(taken: Received<PickedUp>, purse: ResMut<Purse>) {
    taken.forEach { each -> purse.edit().coins += each.worth }
}
```

`PickedUp`, `CheckpointReached`, `ObjectiveChanged`, `CountdownEnded`, `Interacted`, `TriggerEntered`, `TriggerLeft`, `Possessed`, `CharacterLanded`, `SessionChanged`, `RunRestored` and `RestoreFailed` are all read this way.

## Where your code goes

The systems run in this order, those without a phase beside them in `.FixedUpdate`. A system of your own takes its place by naming the set it comes before or after.

| Set | What it does |
| --- | --- |
| `ReadActions` · `PauseSession` · `TurnCameras` · `SteerPlayers` (`.PreUpdate`) | Hears the devices, and turns what they say into intents |
| `GatherGround` (`.PreUpdate`) · `GatherSolids` | Knows what is around |
| `MoveCharacters` | Moves the bodies |
| `CheckTriggers` · `MakeProgress` | Who is where, and what it counts for |
| `Notice` · `UseNoticed` | What can be used, and using it |
| `ShowCharacters` · `FollowPlayers` (`.Update`) | Draws between two steps, and follows |

Whoever steers writes a `CharacterIntent` before `MoveCharacters`: a player's keys, a companion's plan, a recorded run. The same intents lead to the same place at any frame rate.

## Saving

```azora
saveGame(world, "Saves/slot-1.azon")
when loadGame(world, "Saves/slot-1.azon") {
    .Loaded, .Waiting then message.edit().say("Loaded")
    .Missing then message.edit().say("Nothing is saved yet")
    .Damaged then message.edit().say("The save is damaged")
    else message.edit().say("The save is from another version")
}
```

A thing is saved if it has a `PersistentId`, a text that stays the same in every run of the level. The save before stays beside it as `slot-1.azon.previous`, and a damaged one goes back to it. `.Waiting` means that some of what was saved is not loaded yet, such as a part of the world still to stream in. `loadOlder` takes a migration for saves of an older version of your game.

## Verification

- [x] Unit tests beside the code: 52 of them, run without a window.
- [x] A [test game](../../tests/gameplay/src/main.az) plays a run at 30, 60 and 144 frames a second and ends in the same place each time, then loads a save, respawns, and goes back from a damaged one.
- [x] The [Adventure template](../../templates/adventure/) is won by a scripted player in a native build on macOS.
- [ ] Gamepads: the actions take them, but the macOS window does not read them yet.
- [ ] A ceiling made of a cooked mesh does not stop a jump. Boxes and ramps do.
- [ ] Animation, sound and hints driven by these events are the game's own work for now.
