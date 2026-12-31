# Map

A map of the scene in a corner of the window that becomes large with a key, and marks on it for whatever moves. The streets, the water and the buildings on it are not written by anybody: Azora Studio draws them from the scene whenever it is saved.

```azora
import engine.map

world.insert(world.spawn(), WorldMap(place: .BottomLeft, reach: 200.0))
world.insert(car, MapMark(symbol: .Arrow, radius: 8.0, follow: true))
world.insert(police, MapMark(color: .(0.2, 0.5, 1.0, 1.0), waits: true))
```

| Component | What it says |
| --- | --- |
| `WorldMap` | The corner it is in, its size, how far one sees, whether it turns; its key and how large it becomes; the colour of each thing on it |
| `MapMark` | Its entity is on every map: as a `Dot`, an `Arrow` that points as it does, or an `Area` of so many metres. `follow` puts the map's middle on it; `waits` keeps it at the edge while it is beyond |

A map that has no `key` never becomes large. While it is large the wheel of the mouse makes it nearer or farther, unless `zoomStep` is 0.

## What is drawn on it

A sheet is an `.azon` file with `"format": "azora-map"`: lines and areas, each of a kind. [mapsheet](../azora-scene/src/mapsheet.az) reads and writes it and knows nothing of streets. Each package draws its own things with a function that is marked `@MapSource`: the [streets](../azora-roads/src/mapping.az), the shape of the [land](../azora-landscape/src/mapping.az) and the [water](../azora-water/src/mapping.az). A package of yours does it in the same way.

A game only reads the sheet. Whatever changes the streets while a game runs does not change the map.

## What it does not do yet

- It is flat: what lies over something else is drawn after it, and that is all.
- No names, no routes and no search.
