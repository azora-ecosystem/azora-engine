# Vegetation

Trees and woods that grow by themselves, stand on the sculpted land, move in the scene's wind and stop a car. The meshes, the leaves and the bark are made by the package; there are no files to bring along. Grass is in [azora-foliage](../azora-foliage/README.md).

```azora
import engine.vegetation

fin wood = world.spawn()
world.insert(wood, Transform(translation: .(120.0, 0.0, -40.0)))
world.insert(wood, TreeGrove(wood: .Oaks, radius: 80.0, trees: 200))
```

The module is there with `import engine.game`; no system has to be called. In Azora Studio **Tree**, **Tree Grove** and **Tree Settings** are components of the category Landscape.

| Component | What it says |
| --- | --- |
| `Tree` | One tree where its entity is: its kind, height and seed. `onGround` puts it on the land, or on the green strip of a street |
| `TreeGrove` | A wood round its entity: which trees grow together, how many, how high, the bushes between them, how steep the land may be, how far they keep from roads |
| `TreeSettings` | For the whole scene: how far trees are seen, how finely they are drawn, how far they throw shadows |

There are twelve kinds: oak, beech, maple, birch, poplar, ash, willow, hazel, a shrub, a sapling, spruce and pine. Woods mix them: `Mixed`, `Oaks`, `Beeches`, `Birches`, `Riverside`, `Conifers`, `Park`, `Thicket`. How a kind grows is a row of numbers in [species](src/species.az).

## Where they stand

A tree asks the ground for room: its trunk keeps off roads, sidewalks and bridges, and limbs that hang low keep off as far as they reach. A tree that has no room is not there, and comes back once the road is gone. A wood is planted again when its grove, the land or a road is another; one that is the same stays as it is, tree for tree.

## Wind

They follow the scene's `Wind` and its `WindZone`s: trunks bend, limbs sway one after another, leaves shiver. A gust crosses a wood as it does the grass below it.

## Trunks

Every trunk is a body of [azora-gameplay](../azora-gameplay/README.md) as high as a car or a person reaches. Bushes are none.

## How they are drawn

A few trees of each kind are grown beside the game and then drawn many times, turned and sized each in its own way. With distance twigs are left out, and what is left is wider, so that a crown stays as dense as it was.

## What it does not do yet

- Trees throw sharp shadows only as far as those of the sun go, some 40 m.
- Far away a tree is still a mesh and not a picture, so a wood of thousands costs triangles.
- They do not know of houses: a grove that reaches into one plants trees in it. Give it a smaller radius.
- Nothing breaks a trunk, and no season changes a leaf.
- On the web, which has no threads, trees are grown one a frame, and a scene is without some of them at first.
