# Azora Engine

Azora Engine is a modular runtime for games and applications written in Azora.
The native toolchain compiles Azora to LLVM IR and links a platform executable
with Clang. A project can use the built-in frame loop, load a scene, or run
simulation code without opening a window.

[Quick start](#quick-start) · [Spinning cube](#spinning-cube) · [Packages](#packages-and-projects) · [Platforms](#platforms-and-rendering) · [Tests](#tests-and-diagnostics) · [0.1 roadmap](ROADMAPs/VERSION_0_1_ROADMAP.md)

## Quick start

Run the commands below from the `azora-engine` directory. You need Bash,
Python 3, Clang, an Azora compiler with LLVM and shader support, and its
matching standard library. See [Platforms and rendering](#platforms-and-rendering)
for the graphics tools required on your host.

For a macOS source checkout with `azora-lang` in the same parent directory,
build the compiler and native runtime once.

```sh
bash ../azora-lang/build.sh release
export AZORA_COMPILER_BIN="$PWD/../azora-lang/build/release/azora"
export AZORA_STDLIB="$PWD/../azora-lang/std"
bash runtime/build.sh
"$AZORA_COMPILER_BIN" version
```

Keep the two exports in your shell when working from source. With an
installed bundle, [the build script](tools/build.sh) can find its bundled
`tools/azorac/azora`. It also checks `PATH` for `azora`. An explicit compiler
path as the third script argument takes precedence over `AZORA_COMPILER_BIN`.

Start with the [game template](templates/game/src/main.az). The first command
checks the staged Azora code. The second builds the executable and shaders.
The third launches the game.

```sh
bash tools/build.sh templates/game check
bash tools/build.sh templates/game build
bash tools/build.sh templates/game run
```

The template displays a spinning cube and a ground grid. Move with **WASD**,
use **Q/E** to descend or ascend, and look around with the arrow keys.
Press **R** to reset the camera or **Esc** to quit.

| Starting point | What to explore |
| --- | --- |
| [App](templates/app/) | Window, text, controls and interaction |
| [Game](templates/game/) | A camera, meshes and a per-frame callback |
| [ECS game](templates/game-ecs/) | Components, systems, queries and render submission |
| [Adventure](templates/adventure/) | A small whole game: a hero, a cart to drive, objectives, saving, made of [gameplay](packages/azora-gameplay/README.md) components |
| [Third person](templates/third-person/) | Scene configuration, character assets and gameplay systems |
| [Dolomites Drive](templates/dolomites-drive/) | Terrain, roads, vegetation, vehicles, weather and world partition |

## Spinning cube

Create a project directory beside the Engine checkout.

```sh
mkdir -p ../cube/src
```

Save this example as `../cube/src/main.az`. The build script recognizes the
default entry file and resolves the Engine packages from its imports.

```azora
module game

import engine.app
import engine.gpu
import engine.gpu.draw
import engine.input
import engine.math
import engine.platform
import engine.render

pack Scene {
    var camera: Camera
    var cube: Mesh
    var ready: Bool
}

impl GameSystem for Scene {
    func !.run(app: App!) {
        if !self.ready {
            self.cube = app.meshCube(1.0)
            self.ready = true
        }

        self.camera.update(app, app.deltaTime(), 5.0, 1.8)
        app.applyCamera(self.camera)
        app.drawMesh(self.cube, mat4RotationY(app.timeNow()), 0.9, 0.5, 0.2)
        if app.keyPressed(.Escape) then app.quit()
    }

    func !.shutdown(app: App!) {
        if self.ready then app.releaseMesh(self.cube)
        self.ready = false
    }
}

func main() {
    var game = engine("Spinning Cube", 1280, 720)
    game.setClearColor(0.06, 0.07, 0.09)
    game.addUpdateSystem(Scene(cameraDefault(), .(0, 0), false) as GameSystem)
    game.run()
}
```

```sh
bash tools/build.sh ../cube check
bash tools/build.sh ../cube run
```

In `func !.run(app: App!)`, `!.` gives the method mutable access to `self`.
The parameter `App!` borrows the application mutably for the call. A
read-only method uses `&.` and a shared parameter uses `App&`. The receiver
is available as `self` throughout the body.

The scene creates the mesh on its first frame, reuses it on subsequent
frames and releases it in `shutdown` while the graphics device is still
available. The [application host](packages/azora-app/src/app.az) stores the
scene as a `GameSystem` when `addUpdateSystem` registers it.

### Frame lifecycle

The `Engine` host owns a `World`, a `Time` clock and a `SystemPlan`. ECS
systems run in scheduled phases. `GameSystem` callbacks receive the platform
`App` and can keep state between frames.

1. Open the window, set the clear color, run `.Startup` and call systems registered with `addStartupSystem`.
2. On each frame, advance the clock and world, then run `.PreUpdate`.
3. Drain accumulated fixed steps. `.FixedUpdate` may run zero or more times per frame.
4. Run `.Update`, call the systems registered with `addUpdateSystem` in order, then run `.PostUpdate`.
5. Run `.Render`, present the frame, then run `.Audio` and `.Last`.
6. On exit, call `shutdown` on update callbacks, then startup callbacks, and finally shut down the app.

What a system asks for, how systems are ordered and how they share a world is
in the [ECS guide](packages/azora-ecs/README.md).

Use `game.run()` for an interactive session. For a bounded integration test,
`game.runFrames(6)` returns true when all six frames complete. See the
[platform implementation](packages/azora-platform/src/platform.az) for
projects that manage `appInit`, `frame` and `present` directly.

### Inspect a running scene game

A host can set `AZORA_PLAY_SNAPSHOT_EVERY=N` on a child running
`runSceneGame` and continuously drain its standard output. A positive integer
enables system timing and emits frames 1, 1 + N, 1 + 2N and so on, after
`.Last` has completed. Unset or zero disables the stream. Use a larger
interval for large scenes. Serialization and a slow reader can delay a frame.

Read the AZON object between `AZORA_PLAY_V1_BEGIN <frame>` and
`AZORA_PLAY_V1_END <frame>` on their own lines. Match the frame numbers,
discard incomplete frames and ignore unrelated output outside the markers.
The game flushes each completed snapshot. The protocol is one-way.

- `frame` is the presented frame number. `tick` is the world tick.
- `entities` includes live entities, including streamed content, and excludes
  ECS resources. Use the pair `id` and `generation` within this session.
  `parent` is an ID in the same frame or -1. `name` is the ECS name.
  `components` uses the scene's inspectable field names and serialization rules.
- Each entry in `systems` gives the registered `name`, `phase`, cumulative
  `runs` and last measured duration `lastMs` in milliseconds. A system that
  has never run reports zero for both numbers.

The [writer](packages/azora-game/src/inspection.az) borrows the world and
schedule read-only. It accepts no commands and opens no scene file. See the
[headless reader](tests/scene-game/inspect.py) for a working example.

## Packages and projects

The [workspace manifest](workspace.azon) lists Engine packages. Each
`packages/<name>/package.azon` declares a module, dependencies and optional
native link requirements. For example, [azora-app](packages/azora-app/package.azon)
provides `engine.app` and depends on the core, ECS and platform packages.
The [Engine facade](packages/azora-engine/src/engine.az)
exposes a broad set of modules through `import engine`. Import individual
modules such as `engine.ecs` or `engine.tilemap.coords` to keep a project's
dependencies focused.

The [resolver](tools/azpm.py) reads `engine` imports in the project's
`src/*.az` files and explicit dependencies in the optional `azora.azon`.
It resolves transitive dependencies and collects source directories,
frameworks and libraries. The build script copies the result into
`.azora-build/`. Edit the original files in `src/` and `packages/`.
Staged copies are regenerated during the next build.

```sh
python3 tools/azpm.py graph
python3 tools/azpm.py resolve templates/game
python3 tools/azpm.py resolve templates/third-person
```

### Scene projects

The cube defines its own `main`. A scene project explicitly lists
`azora-game` in `azora.azon`. The resolver then adds the [scene entry
point](packages/azora-game/entrypoint.az) and generates `main` in the staged
source. Keep the project's own entry file focused on scene configuration
and gameplay imports.

The [third-person manifest](templates/third-person/azora.azon) selects
[thirdPerson.az](templates/third-person/src/thirdPerson.az) in `src/` and
[scene.azscene](templates/third-person/scene.azscene) in the project root.
Its runtime settings are shown below.

```json
{
  "project": {
    "name": "third-person",
    "version": "0.1.0",
    "entry": "thirdPerson.az",
    "src": "src",
    "scene": "scene.azscene",
    "targets": ["llvm"]
  },
  "dependencies": {
    "azora-game": {},
    "azora-physics-3d": {}
  }
}
```

```sh
bash tools/build.sh templates/third-person check
bash tools/build.sh templates/third-person run
```

### Source map

| Area | Where to start |
| --- | --- |
| Application and scheduling | [Host](packages/azora-app/src/app.az), [ECS](packages/azora-ecs/README.md), [jobs](packages/azora-jobs/src/), [scene runtime](packages/azora-game/src/) |
| Voxel worlds | [Voxel](packages/azora-voxel/README.md) supports block edits, box fills, spherical cuts and exposed faces in a single chunk. |
| Roads | [Roads](packages/azora-roads/README.md): streets between nodes, road types, crossings and what is painted there, heights that follow the land, bridges, lanes for traffic |
| Playing | [Gameplay](packages/azora-gameplay/README.md): actions, character, seats, camera, interaction, objectives, saves |
| Driving and racing | [Driving](packages/azora-driving/README.md): drivers, traffic, races, gates, starting grids |
| Chases | [Pursuit](packages/azora-pursuit/README.md): who is after whom, heat levels, tactics, roadblocks, spike strips |
| Trees and grass | [Vegetation](packages/azora-vegetation/README.md): trees and woods that grow by themselves; [foliage](packages/azora-foliage/src/): grass and firs |
| Map | [Map](packages/azora-map/README.md): a map in the corner that is drawn from the scene, and marks on it |
| Window and interaction | [Platform](packages/azora-platform/), [input](packages/azora-input/), [UI](packages/azora-ui/src/) |
| Rendering | [GPU resources and drawing](packages/azora-gpu/src/), [rendering](packages/azora-render/src/), [materials](packages/azora-material-fusion/README.md), [decals](packages/azora-decals/README.md), [post-processing](packages/azora-post-process/README.md), [Photon Field](packages/azora-photon-field/README.md) |
| Animation and 2D | [Animation Core](packages/azora-animation-core/README.md), [sprite animation](packages/azora-animation-2d/src/), [TileMap](packages/azora-tilemap/README.md), [2D physics](packages/azora-physics-2d/src/) |
| Simulation and sound | [3D physics](packages/azora-physics-3d/src/), [vehicles](packages/azora-vehicles/src/), [skids](packages/azora-skids/README.md), [audio](packages/azora-audio/src/), [offline speech](runtime/voice/README.md) |
| Native integration | [Runtime bindings](runtime/src/), [Vulkan driver](runtime/src/vulkan/), [packaging](tools/package.sh) |

For a world assembled from several packages, follow the
[Dolomites Drive dependencies](templates/dolomites-drive/azora.azon) into
the [driving scene](templates/dolomites-drive/dolomites.azscene).
Streets are `RoadSegment`s between `RoadNode`s, with a road type each: see
[Roads](packages/azora-roads/README.md). The older kind stays as it was:
road control points are child entities ordered by `RoadPoint.order`.
`SplineRoad` controls the cross section and terrain grading. Rendering and
vehicle contact use the paved triangles. Foliage roots follow the terrain
triangles, including stitched edges between levels of detail. The
[heightmap generator](tools/generate-dolomites-heightmap.py) recreates the
template's 16-bit terrain.

## Platforms and rendering

The build script selects a host target and renderer. `AZORA_TARGET` and
`AZORA_RENDERER` override the defaults. The [deployment matrix](ROADMAPs/0.1/platforms/README.md)
tracks the remaining work and acceptance checks for each platform.

| Target | Current path | Setup or remaining work |
| --- | --- | --- |
| macOS | Metal by default, optional Vulkan | Install the Xcode Metal tools. Vulkan also needs SDL2, a Vulkan loader, MoltenVK and the shader tools. |
| Linux | Desktop Vulkan | Install Clang, pkg-config, SDL2 2.0.18 or later, Vulkan development files, `glslangValidator` and a TrueType font. `AZORA_FONT` selects a font file. |
| Windows x64 | Desktop Vulkan | Use a MinGW-compatible Clang environment with Bash, pkg-config, SDL2, Vulkan and `glslangValidator`. Make `SDL2.dll` available at launch. DirectX 12 runtime support remains on the roadmap. |
| Android arm64 | Vulkan and NativeActivity | The [APK packager](tools/android-apk.py) targets devices with API 29 or later. |
| iOS | Planned Metal host | Device packaging, signing and lifecycle validation remain open. |
| Web | Wasm64 and WebGPU | Use Emscripten, Cargo and a browser with WebGPU, Wasm memory64 and JSPI. |

### Browser builds

The Web target stages the portable window, renderer and audio interfaces before
the Azora compiler generates LLVM IR. Emscripten links that IR with the browser
runtime. Cargo builds the SPIR-V to WGSL translator. Install the shader tools
including `glslangValidator`, put `emcc` on PATH and use a current Azora SDK.

```sh
AZORA_TARGET=web bash tools/build.sh templates/dolomites-drive run
```

Open `http://127.0.0.1:8080`. Set `PORT` to choose another port. For deployment,
replace `run` with `release` and serve the entire project folder
`.azora-build/web/site/` over HTTPS. Serve `.mjs` as JavaScript and `.wasm`
as `application/wasm`. Audio starts after a user gesture.
Call `await window.azora.reload()` to close the session and rerun the entry point.

#### Persistent browser saves

`saveGame`, `writeTextFile`, `writeBinaryFile` and `removeFile` use IndexedDB on
Web. The runtime restores files before the entry point runs. A write reports
success after its transaction commits. If storage is blocked or full, a save
can return false. The last committed file remains intact. Direct libc writes
and empty directories live only in the current Wasm instance.

Use the same browser profile, origin (including port), deployment directory
and project name to reopen a save. The name comes from `project.name` in
`azora.azon`, falling back to the project folder. Updating the project version
keeps the saves. Clearing site data or closing a private browsing session
can erase them. In Adventure, press F5 to save and F9 to load.

The tests use installed Chrome and Node.js 20 or newer. Set `CHROME` to select
a browser executable. They inspect rendered pixels, exercise game controls,
compile every bundled shader and restart each project twice. The Adventure
test also closes and relaunches Chrome with a temporary profile, compares
saved bytes and checks recovery from a damaged save and a quota failure.

```sh
for project in templates/*; do
    AZORA_TARGET=web bash tools/build.sh "$project" release || exit 1
done
npm ci --prefix tools/web-test
npm test --prefix tools/web-test
```

### Desktop builds

Metal builds use the package sources under `src/` and the native runtime
from `runtime/build/` in a source checkout. Vulkan builds overlay each
package's available `vulkan/` files during staging. The output directories
keep the binaries and shaders for each backend separate.

| Build | Output relative to the project |
| --- | --- |
| macOS Metal | `.azora-build/<directory-name>` |
| Desktop Vulkan | `.azora-build/vulkan-<target>/<directory-name>` with `.exe` on Windows |
| Android debug | `.azora-build/vulkan-android/<directory-name>.apk` |

Use `AZORA_RENDERER=vulkan bash tools/build.sh templates/game run` to
select Vulkan on macOS. Set `VK_DRIVER_FILES` if your loader needs an
explicit driver manifest. The driver negotiates Vulkan 1.0 through 1.4.
It needs graphics, compute and independent blending. Vulkan 1.0 also
requires `VK_KHR_maintenance1`. Use `AZORA_VULKAN_MAX_VERSION=1.2` to
exercise a lower API level.

For a desktop cross-build, set `AZORA_TARGET` to `linux` or `windows` and
point `AZORA_CLANG` at a wrapper that supplies the target, sysroot, SDL2
and Vulkan libraries. Windows and desktop cross-builds can use
`AZORA_VOICE_LIB` to link a speech archive built for the target.

### Android

Install the Android SDK platform and build tools, an NDK with
`native_app_glue`, a JDK and host `glslangValidator`. Set `ANDROID_HOME`
or `ANDROID_SDK_ROOT` to the SDK root. Set `ANDROID_NDK_HOME` to select
a particular NDK.

```sh
AZORA_TARGET=android bash tools/build.sh templates/third-person build
```

`build` produces a locally signed `third-person.apk`. Use `run` to install
and launch it on an attached device through adb. `release` produces an
unsigned `aligned.apk` for signing. Set `AZORA_ANDROID_PACKAGE` to customize
the application ID and `project.androidOrientation` in `azora.azon` to
choose an orientation such as `sensorLandscape`.

The default `performance` profile requests 120 Hz on supported devices,
caps the short edge at 720 pixels and scales input to the render surface.
Actual frame rate depends on the scene and device. Select `AZORA_ANDROID_PROFILE=quality`
for the native window resolution. `AZORA_ANDROID_SHORT_EDGE` overrides the
cap, with `0` disabling it. `AZORA_ANDROID_OPTIMIZE` overrides `-O3`.

The first contact also drives mouse input. Use `app.hasTouch()` to detect
touch support, `app.touchIn(x, y, width, height, edge)` for held contacts
or press edges, and `app.touchAxisX(x, y, width, height, travel)` for a
horizontal axis clamped to the range from −1 to 1.

### Shader builds

Shader modules use `@Execution("GPU")` before the module declaration.
The native build automatically invokes the [shader cooker](tools/shader-cook.sh).
For a standalone build, pass the target list as **one quoted argument**.
Choose the formats supported by your installed tools.

```sh
bash tools/shader-cook.sh templates/third-person "$PWD/build/shaders" "metallib spv dxil"
```

Metal libraries use Apple's Metal tools, SPIR-V uses glslang and DXIL uses
DXC. `AZORA_SHADER_SCOPE=project` limits cooking to project materials.
`AZORA_SHADER_SCOPE=engine` selects Engine libraries. The default includes both.

For Vulkan, [the shader packer](tools/vulkan-shaders.py) adds descriptor
bindings and sampler settings to each `.vk` entry. Keep the cooked `shaders/`
directory, including `.spv.stamp` and `.spv.stamp.bindings` files, beside the
executable. Launch from the project data directory so asset paths resolve.

## Tests and diagnostics

Run these commands from a source checkout. The dual-mode test script
uses `AZORA_BIN` to override the sibling release compiler. The qualification
scripts accept `AZORA_COMPILER_BIN`.

| Command | Coverage |
| --- | --- |
| `bash tests/run.sh` | Interpreted and native language integration tests |
| `bash tests/qualify-tilemap-animation.sh` | TileMap, Animation Core and Physics 2D source checks, unit tests and a headless ECS and sprite playback project |
| `bash tests/qualify-native.sh headless` | Native ECS project and native ABI checks with AddressSanitizer and UndefinedBehaviorSanitizer |
| `python3 tests/abi/verify.py` | C buffers, ECS keys, integer boundaries, PCM leases and fixed-step physics across native LLVM, wasm32 and Wasm64 |
| `bash tools/build.sh tests/gameplay run` | A whole run played without a window, at three frame rates; compare with its `expected.txt` |
| `bash tools/build.sh tests/ecs-benchmark release` | What the ECS costs; run the executable it builds |
| `bash tests/qualify-native.sh foundation` | Ownership, scheduling, UI, scene I/O, materials and lighting |
| `bash tools/harness.sh tests/lamps` | Lamps, and what stops their light, read from pictures; the same for `tests/decals`, `tests/instances` and `tests/night-cells` |
| `bash tests/qualify-vulkan.sh` | Vulkan render stages, particles, game loop and frame readback |

The [ABI checks](tests/abi/verify.py) use Clang, Emscripten and Node with
memory64 support. Use `--native-only` for the interpreter and host compiler.
Add `--audio` to exercise device shutdown and reopening with the SDL callback,
silent PCM, SDL2 and Vulkan headers. The test needs a working output device.

Each C build supplies its own record size, alignment and field offsets.
The gate also exchanges a 13-byte packed record with C and checks both
sentinels around it. Native checks use AddressSanitizer and UBSan.
Run `python3 tests/abi/verify.py --audio` to include callback shutdown,
device reopening and stale handles in the same run.
On wasm32, C owns the buffers and Azora passes opaque handles through its
generated host. On native and Wasm64 the linker combines both languages.
The interpreter provides the portable reference trace. Each of 600 physics
steps at 120 Hz must match within absolute or relative tolerance `1e-12`.
The traces live in `tests/abi/.azora-build/`.

To capture a frame without opening a desktop window, run the game with an
available Vulkan device. This example saves frame three and stops after six
frames. Check the image as well as the process exit code.

```sh
AZORA_RENDERER=vulkan AZORA_HEADLESS=1 AZORA_WINDOW_SIZE=640x384 \
  AZORA_FRAME_LIMIT=6 AZORA_CAPTURE="3:$PWD/frame.png" \
  bash tools/build.sh templates/game run
```

With Metal a window does open. `AZORA_WINDOW_BEHIND=1` opens it behind all others and
leaves the keyboard where it is, so that tests can run on a desk in use.

If a build fails, run `check` first and inspect the resolver output for the
selected entry file and package paths. For Metal shader errors, inspect
`.azora-build/shaders.log`. If the compiler cannot build a cached package
interface, the build can fall back to compiling the full program.
`AZORA_PACKAGE_INTERFACE=0` disables that cache for diagnosis.

## Library bundle

Run `bash tools/package.sh` to build the host runtime and release compiler,
assemble `dist/azora-engine-<version>/` and create the corresponding
`.azlib` ZIP archive. The script uses `../azora-lang` by default. Pass
`--azora-lang <path>` to select another checkout.

The bundle includes [library metadata](library.json), the workspace,
packages, templates, materials, build tools, compiler and native libraries.
The [speech adapter](runtime/voice/README.md) builds offline from the
bundled sources and returns PCM and phoneme data for audio and facial
animation.

## Engine and Studio

Engine owns reusable runtime behavior, asset formats, simulation, rendering
and headless operations. Studio owns editing tools, selection, gestures,
undo history and previews. Studio calls the same public Engine APIs used
by games and build tools. Keep editor logic in Studio and shared behavior
in Engine. See the [native Studio architecture](../azora-studio/NATIVE_ARCHITECTURE.md)
in the sibling checkout.

The [0.1 roadmap](ROADMAPs/VERSION_0_1_ROADMAP.md) targets May 2027 across
3 Beta and 19 Experimental systems. [Voxel Worlds](ROADMAPs/0.1/voxel/README.md)
is required for 0.1 and tracks its progress separately from the original
[implementation audit](ROADMAPs/0.1/AUDIT.md). Follow the
[engineering requirements](ROADMAPs/0.1/engineering/README.md) for focused
source files, API documentation, ownership contracts, unit tests, boundary
cases and failure recovery.

[Apache License 2.0](LICENSE) · [Speech library license](runtime/voice/FLITE-LICENSE.txt)
