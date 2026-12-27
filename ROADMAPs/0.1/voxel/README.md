# 22 · Voxel Worlds

[Engine + Studio 0.1](../../VERSION_0_1_ROADMAP.md) · May 2027 · **Required for 0.1** · **Experimental target**

[Package and example](../../../packages/azora-voxel/README.md) · [Headless tests](../../../tests/voxel.az) · [Engineering requirements](../engineering/README.md)

A creator should be able to build a structure from blocks, let a player cut a
new passage through it, and save the changed world. The player can walk through
the opening as soon as the new surface appears. Repairs close it again.

**Release gate.** The workshop below must work in native Studio and in a
standalone build. The first phase provides the data and edit operations.
The remaining phases and acceptance checks are open.

## Ownership

- **Engine** owns block data, queries, edits, mesh generation, collision input and persistence. A voxel stores a discrete material ID. [Landscape](../terrain/README.md) continues to own smooth terrain fields.
- **Studio** owns creation commands, selection, brush controls, previews and undo history. Its tools call the same operations available to a game.
- **Projects** choose material palettes, cell scale in metres, generators, input bindings and gameplay rules. A project can depend directly on `azora-voxel`.

## Phase 1 · One editable chunk

**Implemented in Engine.** [Storage and brushes](../../../packages/azora-voxel/src/chunk.az) · [Exposed faces](../../../packages/azora-voxel/src/surface.az)

- [x] Store 16³ cells with integer material IDs, air at zero, a solid count and an edit revision. Read outside the isolated chunk as air.
- [x] Place, replace and remove a cell. Fill or clear an inclusive box. Excavate a sphere clipped to the chunk. Reject invalid requests before writing and preserve the revision on repeated edits.
- [x] Extract oriented unit faces in stable order. Preserve material IDs, expose cavities and suppress internal faces between opaque materials.
- [x] Run `bash tests/run.sh voxel` under the interpreter and native LLVM. Cover a full chunk, a tunnel, corner cuts, rejected edits, recovery and independent face snapshots.

## Phase 2 · Connected chunks and picking

- [ ] Index sparse chunks by signed integer coordinates. Split world cells using floor division. Test −17, −16, −1, 0, 15 and 16 on every axis. Distinguish unloaded cells from known air.
- [ ] Bind a volume to an ECS entity with a transform, positive cell scale and stable palette IDs. Keep cell storage in the volume. Expose a grid ray query with distance, hit cell, entry normal and adjacent placement cell. Specify ties, axis-aligned rays and origins inside a solid.
- [ ] Apply a box or sphere across all affected chunks as one reversible edit. Record before/after materials and changed bounds. Invalidate neighbours sharing a changed border. Reject stale or incomplete edits without partial writes.

## Phase 3 · Rendering, collision and damage

- [ ] Generate indexed meshes using neighbouring cell data at seams. Merge coplanar faces only when their material and shading agree. Compare coverage and normals against the phase 1 faces, including checkerboards and enclosed rooms.
- [ ] Build static collision from the same revision. Publish render and collision results together at a simulation boundary. Discard superseded work. Keep the last consistent pair if rebuilding fails and expose the failure.
- [ ] Convert a gameplay hit into a bounded material-aware cut. Report removed material counts and bounds once per edit. Keep dynamic debris optional. [Destructions](../destructions/README.md) owns rigid-body fracture and support solving.

## Phase 4 · Authoring, streaming and saves

- [ ] Provide a native Studio volume tool with palette, block placement, box fill, spherical removal, brush size and affected-chunk preview. Group each gesture into one undo step. Separate Play changes from authored edits.
- [ ] Save versioned cell data, palette references and scale. Use [World Partition](../world-partition/README.md) for residency. Retain edits across unloading and rebuild derived meshes and colliders after a cold start. Test truncated files, unknown material IDs and interrupted saves.
- [ ] Show resident chunks, dirty bounds, queued work, geometry counts and collision revisions. Cap resident memory and rebuild work per tick. On budget exhaustion, defer edits with visible feedback and keep the last consistent state.

## Acceptance

- [ ] **Voxel workshop.** Ship a small project with a two-material wall spanning two chunks. Aim at the seam, remove blocks, cross the opening, repair it and confirm the player is blocked. Repeat after undo, redo, save, reopen, stream-out and stream-in.
- [ ] Replay the same edits outside Studio. Compare material IDs, occupied bounds, ray hits and collision against a clean rebuild. Verify no hidden seam faces and no stale collider after rapid repeated cuts.
- [ ] Profile repeated edits and traversal on each declared [platform profile](../platforms/README.md). Record peak memory, touched chunks, p95 edit-to-publication time and worst frame. Exercise the resource limit and recovery.
- [ ] Link the sample, tested revision, build IDs, device results and outstanding limitations in the release report. Mark the workflow Experimental in Studio and the manual.

## Later work

Explore movable voxel bodies, support-driven collapse, finer damage scales
and distant representations after the static workflow qualifies. These
extensions are outside the 0.1 acceptance gate.
