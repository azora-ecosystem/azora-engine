# azora-voxel

Build a wall, cut a hole in it and find the faces exposed by the edit.
The first release of the API works on one 16 × 16 × 16 chunk in memory.
It needs only the Azora standard library.

[Required for Engine 0.1 · Experimental target](../../ROADMAPs/0.1/voxel/README.md) · [API](src/voxel.az) · [Tests](../../tests/voxel.az)

## Try it

Add `"azora-voxel": {}` to the project's `dependencies` and import
`engine.voxel`. The `engine` facade also exposes this module.

```azora
import std.io
import engine.voxel

func main() {
    var wall = voxelChunkNew()
    fin built = wall.fillBox(.(0, 0, 0), .(8, 5, 0), 2) catch -1
    fin opened = wall.carveSphere(.(4, 2, 0), 1) catch -1
    fin repaired = wall.set(.(4, 2, 0), 3) catch -1
    assert built == 54 && opened == 5 && repaired == 1 panic "wall edits"
    fin faces = voxelFaces(wall)
    println("cells=${wall.solids} faces=${faces.size}")
}
```

The example prints `cells=50 faces=146`. A radius of one removes five cells
from a one-cell-thick wall. The repair adds the centre cell back.

## Coordinates and edits

A [chunk](src/chunk.az) owns 4,096 material IDs. Each local coordinate runs
from 0 to 15, with +Y up. A cell at `(x, y, z)` starts at that corner and
extends one cell along each positive axis. `voxelAir` is zero. Positive IDs
are opaque materials chosen by the project.

| Operation | Behaviour |
| --- | --- |
| `voxelChunkNew()` | Creates an empty chunk with zero solids and revision zero. |
| `chunk.materialAt(pos)` | Reads the material, including air outside the chunk. Use `pos.inside()` to distinguish an invalid address. |
| `chunk.set(pos, material)` | Places, replaces or clears one cell. |
| `chunk.fillBox(low, high, material)` | Writes both corners and every cell between them. Use `voxelAir` to cut a rectangular opening. |
| `chunk.carveSphere(centre, radius)` | Clears cell centres within an integer radius of 0–16 cells. The centre must be inside. The sphere clips at chunk boundaries. |
| `voxelFaces(chunk)` | Returns an owned array of [unit faces](src/surface.az) with cell, outward normal and material. |

Each edit returns the number of cells changed or a `VoxelFault`. Invalid
coordinates, reversed box corners, negative material IDs and invalid radii
leave the whole chunk unchanged. The example uses `catch -1` to flag errors.
Use `chunk.solids` for occupancy and `chunk.revision` to decide when to
refresh faces. A successful edit increments the revision once if any cells
changed. Keep one writer per chunk and extract faces between edits.

Faces include enclosed cavities and the outer boundary. Two opaque neighbours
hide their shared face even when their materials differ. The result is CPU
data. Neighbouring chunks, mesh upload, collision and persistence are planned
in the [roadmap](../../ROADMAPs/0.1/voxel/README.md).

Run `bash tests/run.sh voxel` from the Engine root to check the interpreter
and the native LLVM build.
