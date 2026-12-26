# Machines and redstone

## Find a rule and preview it in memory

Read `catalog.RULES` from the installed package. The broader `catalog.CATALOG`
also lists requested designs that may have no implementation. Look up the
constructor and a sample before choosing dimensions, materials and inputs.

```python
from inspect import signature
from heaton_voxel.craft.build.machines import catalog

rules = {entry.rule: entry for entry in catalog.RULES}
print(*sorted(rules))
entry = rules["SmelterArray"]
SmelterArray = catalog.rule_class(entry)
print(signature(SmelterArray), catalog.samples(entry)[0])

array = SmelterArray(3, casing="minecraft:stone")
placed = array.at(100, 65, 100)
print(placed.box(), placed.world_ports()["out"])
print(placed.text(0, legend=True))
print(array.describe(placed.frame))
```

The coordinates above are illustrative. For this array, the origin is the
floor block below the first collecting hopper. The row extends east, with
furnace fronts facing south. Feed ore from above and coal from behind each
furnace. The shared hopper line collects ingots in the chest. For another
orientation use `array.circuit().turned(Frame((x, y, z), "west"))` with
`Frame` from `heaton_voxel.craft.geometry`. Recheck the ports and box.

## Place through the worksite

1. Survey the actual floor and access path. Include the full `placed.box()`,
   approach, clearance and surrounding margin in the worksite. Protect nearby
   structures and use `b = site.builder()`.
2. For this array the approach starts one floor block beyond the chest's
   standing position. Set `doorstep = placed.world_cell((array.count, -1, 2))`
   and call `result = b.machine(placed, doorstep=doorstep)`. Other machines
   have different ports. Walk from a reachable floor block to their controls.
3. Read `result.describe()`, including `result.proof` and `result.unjudged`.
   Run `report = b.finish()` once after all construction. Check `report.machines`
   for conflicts with later edits and review `report.machines_unjudged`.
   Inspect the worksite checks and diff before any authorized save. Compare
   `placed.verify(save, at_rest=True, dimension=site.dimension)` in memory and
   after reopening. A block diff alone cannot establish container contents.
4. If refused, report the specific conflict. Try a covered orientation,
   position or layout within the requested area. Keep the default checks.
   Do not enable digging, overwriting or destruction just to bypass a refusal.

## Describe the evidence accurately

The writer checks recorded results against layout, orientation, site and
world and chunk versions. Tell the user which conditions were covered.
A lookup does not start Minecraft.

| Level | Evidence |
| --- | --- |
| `run` | This exact layout passed its recorded game scenario under covered conditions. |
| `equivalent` | A tested layout covers an allowed substitution. |
| `tiled` | Smaller arrays ran successfully. This size is inferred from those runs. |
| `model` | A routed line follows a model checked against sampled routes. |
| `static` | Only static checks apply. The default writer refuses this level. |

## Compose a custom circuit

For a design outside the catalog, declare parts, external ports and signal
paths. Local coordinates are `(across, up, out)` with the floor at `up=-1`.
Use `tiled` for repeats or `joined` to connect different circuits by port.

```python
from heaton_voxel.craft.build.machines import Circuit, Net, Part, Port

link = Circuit(
    [Part.block((i, -1, 0), "minecraft:stone", casing=True) for i in range(2)]
    + [Part.dust((0, 0, 0)), Part.repeater((1, 0, 0), toward="east", delay=2)],
    name="link",
    ports=[Port("in", (0, 0, 0), "west", "power_in"),
           Port("out", (1, 0, 0), "east", "power_out")],
    nets=[Net("carry", ((0, 0, 0),), ((1, 0, 0),))],
)
chain = link.tiled(3, (2, 0, 0), chain={"out": "in"}, name="relay")
print(chain.text(0, mode="fault", legend=True))
```

A clean fault view describes the resting state. A custom assembly needs its
own evidence for behavior over time, even when every part is familiar.
