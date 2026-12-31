# Skids

What tyres leave behind where they slide: rubber on the road, and smoke or dust. Two components on a `Vehicle`, each for itself:

```azora
import engine.skids

world.insert(car, SkidMarks())
world.insert(car, TireSmoke())
```

| Component | What it says |
| --- | --- |
| `SkidMarks` | How dark the marks are and how wide |
| `TireSmoke` | How much smoke there is, its colour, and the colour of the dust that comes up where nothing is paved |

Both read how far each wheel of the vehicle slides and change nothing about how it drives. Marks are laid on the pavement itself, as the paint on it is, and lie under it in the order they came; when there are too many, the oldest go.
