# Post-processing

[Settings](src/post.az) · [Passes](src/render.az) · [Shaders](shaders/) · [Tests](../../tests/post-process/src/main.az)

What happens to a view between the scene and the interface: how bright it is, how film shows it, and what a lens adds. A scene has it once an entity in it holds a `PostProcessVolume`; without one it is drawn as before, and pays nothing.

```azora
import engine.post

fin look = world.spawnNamed("Post Process")
world.insert(look, PostProcessVolume())
```

The module is there with `import engine.game`; no system has to be called. Azora Studio shows the same picture in its viewport, and every setting in the inspector (**Add Component → Post Process Volume**).

The settings of a new volume are meant to look natural: AgX, an eye that gets used to the light by half, shadows and highlights opened a little, faint bloom and grain. Depth of field, chromatic aberration and lens distortion are off.

## Volumes

`everywhere` holds in the whole world. Off, the volume is a box of `size` metres about its entity, turned and scaled with it, that comes in over `blendDistance` metres outside it. Where several hold, the one of higher `priority` is laid on top, `weight` of it. Numbers and colours blend; an effect that is off counts as one of no strength, so it comes in evenly.

A setting can be changed at any time. A view that jumps farther than 25 m in a frame, or turns away, starts without the frames before it.

## Passes

In the order they run. Each is left out where its strength is 0.

| Pass | What it does | Runs in |
| --- | --- | --- |
| Surfaces, Motion | Distances, the way surfaces face and how far things moved, from the scene's depth and velocity | the scene's size |
| Ambient occlusion | GTAO | half of it |
| Contact shadows | Short rays to the sun, where the sun falls | the scene's size |
| Reflections | Rays through the distances, gathered over frames | half |
| Lighting | Puts those three into the scene's light | the scene's size |
| Temporal resolve | The renderer's own anti-aliasing and upscaling, in half floats | the window's size |
| Exposure | A histogram of every 8th pixel, and the eye that gets used to it | |
| Local exposure | How bright each part of the view is, in a grid of tiles by brightness | 64-pixel tiles |
| Motion blur | By how far each thing moved while the shutter was open; left out while nothing moves | the window's size |
| Depth of field | By the lens: its opening, the film's height and the distance in focus; also draws the scene's own far blur | half |
| Bloom | The picture made smaller step by step and put together again | half and down |
| Film | Tone mapping, grading and the `.cube` table, baked into one table when they change | 48³ |
| Picture | Exposure, bloom, film, sharpening, vignette, grain, lens; to the window, under the interface | the window's size |

The first five run after what is opaque (`RenderLighting`), the rest after the whole scene (`RenderPost`).

`lookupTable` is a `.cube` file of the project, with 2 to 128 colours a side.

## Quality

`quality` says how clean the passes are, never how strong an effect is. Of the GPU of an M1 Max, a street of trees and buildings in a window of 3200 × 1800 takes 9.1 ms without a volume, and with one:

| Quality | Added |
| --- | --- |
| `Low` | 3.0 ms |
| `Medium` | 3.2 ms |
| `High` | 3.5 ms |

What costs most goes by the size of the window, so the way to a cheaper picture is to turn off local exposure, motion blur or depth of field rather than to lower the quality.

## Seeing what a pass does

`debugView` shows what one pass makes in place of the picture: normals, distance, motion, occlusion, contact shadows, reflections, surfaces, luminance in stops, local exposure, bloom, focus, or where the frames before could not be used. `showTimings` lists how long the GPU takes for each pass over the view; `AZORA_GPU_PASSES=1` prints it at the end of a run.

## Limits

- Metal only. With another renderer a volume changes nothing.
- Reflections and occlusion know only what is in the view.
- Leaves and grass that sway in the wind have no motion of their own, so they are not blurred by it.
