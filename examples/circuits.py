"""Sample circuits: small machines built from parts, as values.

    from circuits import SAMPLES

    line = SAMPLES["lamp line"]
    print(line.describe())
    print(line.text(0, mode="power", legend=True))
    placed = line.turned(Frame((40, 63, -12), "west"))

    python examples/circuits.py
    python examples/circuits.py --sample "dust shapes" --mode fault --legend
    python examples/circuits.py --schem line.schem --nbt line.nbt

A :class:`~heaton_voxel.craft.build.machines.circuit.Circuit` is a
machine's parts -- each named by what it does, never by the game's facing
-- with the ports it is met by, the nets its signal must reach and the
space it keeps clear, with what its blocks hold and the entities that
stand in it. ``heaton_voxel.craft`` ships no circuit of its own beyond its
catalog's rules; these eight are samples, each drawn to hold one thing a
circuit settles or says, and together the corpus every frame, file and read
of a circuit is held to:

* ``"lamp line"`` -- a floor lever, two dust and a repeater lighting a lamp
  at the end of a smooth stone course, worked by hand from the north;
* ``"dust shapes"`` -- a lit torch feeding dust down a line, through a T,
  round a corner and up a block, into a lamp it keeps lit; beside it a dot
  and a cross that nothing joins, all on a stone course, which is natural
  ground a later earthwork takes;
* ``"garden corner"`` -- what a block update derives and a circuit settles
  over itself: a wall run tall under a slab and turning a corner, a pane
  and iron bars joining it, a fence run ending on glass, and a flight of
  stairs turning an outer and an inner corner;
* ``"torch inverter"`` -- a lever on a block whose far side holds a lit
  torch under a lamp, a button under a ceiling and a weighted plate, each
  a port with the floor a player stands on to work it;
* ``"repeater chain"`` -- a dust and a repeater, tiled three times, each
  copy's out port meeting the next one's in port;
* ``"switch and lamp"`` -- a floor lever's dust joined to a corner of dust
  that lights a lamp, the two met by their ports, their nets one;
* ``"containers"`` -- what a block holds: on a smooth stone casing, a
  hopper sending items into a chest, a comparator reading the chest into
  a lamp, and beside them a barrel, a furnace, and a dropper and a
  dispenser firing up, every one empty and at rest; items go in at the
  hopper from above, and an items net says they must come to the chest;
* ``"frame and cart"`` -- what stands in a circuit and writes no block of
  its own: an item frame hung on a stone block, holding an iron ingot
  turned three eighths, and a hopper minecart of 64 iron ingots resting
  on the stone casing beside it, nothing there giving or reading a signal.

What the last two hold, block entity by block entity and entity by
entity, is a case the game was asked about in ``fixtures/contents.json``,
so what a schematic or a writer stores of each has the game's own text to
be held to.

Each is unplaced: local ``(across, up, out)``, ``up=0`` the cell the
machine's feet stand in and ``up=-1`` its floor course; ``.at(x, y, z)``
stands one on the floor block ``(x, y, z)``.

Run, it prints every sample -- or the one ``--sample`` names -- in words
(``describe()``) and as text, each of its rows from its floor course up
(``text(up)``), in the ``kind`` view unless ``--mode`` names ``power`` or
``fault``, with what each character means under ``--legend``. ``--schem
PATH`` writes the sample as a Sponge schematic, its ports, nets, casing and
volume with it, and ``--nbt PATH`` as a vanilla structure, its cells alone
with no intent; either holds what the sample's blocks hold and the
entities that stand in it -- the lamp line where no sample is named. It
writes nothing else, and reads no world.

Exit codes: 0, the samples printed and any file written; 1, a file could
not be written.
"""

from __future__ import annotations

import argparse
import os
import sys
from types import MappingProxyType

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from heaton_voxel.craft.block_registry import DATA_VERSION  # noqa: E402
from heaton_voxel.craft.build.machines.circuit import (  # noqa: E402
    Circuit,
    HAND,
    Net,
    Port,
)
from heaton_voxel.craft.build.machines.parts import Part  # noqa: E402
from heaton_voxel.craft.build.machines.stock import CARGO  # noqa: E402
from heaton_voxel.craft.contents import Stack  # noqa: E402
from heaton_voxel.craft.render import MACHINE_MODES  # noqa: E402
from heaton_voxel.nbt import NBTError  # noqa: E402

__all__ = ["SAMPLES", "main", "show"]


def _course(cells, block: str = "minecraft:smooth_stone", *,
            casing: bool = False) -> list:
    """A plain block in each of ``cells``."""
    return [Part.block(cell, block, casing=casing) for cell in cells]


def lamp_line() -> Circuit:
    """A floor lever, dust, a repeater and a lamp on a smooth stone casing
    course: the lever's 15 carried two cells by dust, restored by the
    repeater, lighting the lamp."""
    return Circuit(
        _course([(a, -1, 0) for a in range(5)], casing=True)
        + [Part.lever((0, 0, 0), on="down"),
           Part.dust((1, 0, 0)), Part.dust((2, 0, 0)),
           Part.repeater((3, 0, 0), toward="east"),
           Part.lamp((4, 0, 0))],
        name="lamp line",
        ports=[Port("pull", (0, 0, 0), "north", HAND, stand=(0, -1, -1))],
        nets=[Net("light", ((0, 0, 0),), ((4, 0, 0),))])


def dust_shapes() -> Circuit:
    """Every shape dust settles to, fed by a lit torch: a line from the
    torch to a T, one arm turning a corner and climbing a block, the other
    pointing into a lamp it lights; a dot and a cross that nothing joins.
    The course is stone, natural ground."""
    return Circuit(
        _course([(a, -1, o) for a in range(5) for o in range(4)],
                "minecraft:stone", casing=True)
        + [Part.torch((0, 0, 1), on="down"),
           Part.dust((1, 0, 1)), Part.dust((2, 0, 1)),
           Part.dust((2, 0, 0)), Part.dust((3, 0, 0)),
           Part.block((4, 0, 0), "minecraft:smooth_stone"),
           Part.dust((4, 1, 0)),
           Part.dust((2, 0, 2)), Part.lamp((2, 0, 3), lit=True),
           Part.dust((0, 0, 3), dot=True), Part.dust((4, 0, 3))],
        name="dust shapes",
        ports=[Port("glow", (2, 0, 3), "south", "power_out")],
        nets=[Net("glow", ((0, 0, 1),), ((2, 0, 3),), level=10)])


def garden_corner() -> Circuit:
    """The shapes a block update derives, settled over the circuit alone:
    a cobblestone wall run tall under a slab and turning a corner, a pane
    and iron bars joined to it, an oak fence run ending on glass, and oak
    stairs facing north turning an outer corner where a stair stands in
    front of them and an inner one where the next flight turns behind."""
    return Circuit(
        _course([(a, -1, o) for a in range(7) for o in range(5)])
        + _course([(0, 0, 0), (1, 0, 0), (2, 0, 0), (2, 0, 1)],
                  "minecraft:cobblestone_wall")
        + [Part.block((1, 1, 0), "minecraft:smooth_stone_slab[type=bottom]"),
           Part.block((1, 0, 1), "minecraft:glass_pane"),
           Part.block((0, 0, 1), "minecraft:iron_bars")]
        + _course([(0, 0, 3), (1, 0, 3), (2, 0, 3), (3, 0, 2)],
                  "minecraft:oak_fence")
        + [Part.block((3, 0, 3), "minecraft:glass"),
           Part.block((4, 0, 1), "minecraft:oak_stairs[facing=east]")]
        + _course([(4, 0, 2), (5, 0, 2), (6, 0, 2)],
                  "minecraft:oak_stairs[facing=north]")
        + _course([(6, 0, 3), (6, 0, 4)], "minecraft:oak_stairs[facing=east]"),
        name="garden corner",
        volume={(5, 0, 1): "access", (5, 1, 1): "access", (0, 1, 3): "clear"})


def torch_inverter() -> Circuit:
    """A lever on the west face of a block and a lit redstone torch on its
    east face, under a lamp the torch lights: pulled, the lever powers the
    block and the torch goes out. Beside them a button under a ceiling and
    a weighted plate, each worked from outside."""
    return Circuit(
        _course([(a, -1, o) for a in range(4) for o in range(2)], casing=True)
        + [Part.block((1, 0, 0), "minecraft:smooth_stone"),
           Part.lever((0, 0, 0), on="east"),
           Part.torch((2, 0, 0), on="west"),
           Part.lamp((2, 1, 0), lit=True),
           Part.block((0, 2, 1), "minecraft:smooth_stone"),
           Part.button((0, 1, 1), on="up", block="minecraft:oak_button",
                       handle="south"),
           Part.plate((3, 0, 1),
                      block="minecraft:light_weighted_pressure_plate")],
        name="torch inverter",
        ports=[Port("pull", (0, 0, 0), "west", HAND, stand=(-1, -1, 0)),
               Port("press", (0, 1, 1), "west", HAND, stand=(-1, -1, 1)),
               Port("plate", (3, 0, 1), "up", "entity_in"),
               Port("light", (2, 1, 0), "up", "power_out")],
        nets=[Net("invert", ((0, 0, 0),), ((1, 0, 0),), level=15),
              Net("weighed", ((3, 0, 1),), ((3, -1, 1),))],
        volume={(-1, 0, 0): "access", (-1, 1, 0): "access",
                (-1, 0, 1): "access", (-1, 1, 1): "access"})


def repeater_chain() -> Circuit:
    """A dust and a repeater at delay 2 on a casing course, met from the
    west and meeting the east, tiled three times: each copy's repeater
    meets the next copy's dust."""
    link = Circuit(
        _course([(0, -1, 0), (1, -1, 0)], casing=True)
        + [Part.dust((0, 0, 0)), Part.repeater((1, 0, 0), toward="east",
                                               delay=2)],
        name="link",
        ports=[Port("in", (0, 0, 0), "west", "power_in"),
               Port("out", (1, 0, 0), "east", "power_out")],
        nets=[Net("carry", ((0, 0, 0),), ((1, 0, 0),))])
    return link.tiled(3, (2, 0, 0), chain={"out": "in"},
                      name="repeater chain")


def switch_and_lamp() -> Circuit:
    """A floor lever and its dust, worked from the north, joined to dust
    that turns a corner into a lamp: the switch's out port meets the lamp's
    in port, and their two nets become one from the lever to the lamp."""
    switch = Circuit(
        _course([(0, -1, 0), (1, -1, 0)], casing=True)
        + [Part.lever((0, 0, 0), on="down"), Part.dust((1, 0, 0))],
        name="switch",
        ports=[Port("pull", (0, 0, 0), "north", HAND, stand=(0, -1, -1)),
               Port("out", (1, 0, 0), "east", "power_out")],
        nets=[Net("switched", ((0, 0, 0),), ((1, 0, 0),))],
        volume={(0, 0, -1): "access", (0, 1, -1): "access"})
    lamp = Circuit(
        _course([(2, -1, 0), (2, -1, 1), (2, -1, 2)], casing=True)
        + [Part.dust((2, 0, 0)), Part.dust((2, 0, 1)), Part.lamp((2, 0, 2))],
        name="lamp",
        ports=[Port("in", (2, 0, 0), "west", "power_in")],
        nets=[Net("lit", ((2, 0, 0),), ((2, 0, 2),))])
    return switch.joined(lamp, connect={"out": "in"}, name="switch and lamp")


def containers() -> Circuit:
    """What a block holds, on a smooth stone casing course: every block
    part that keeps a block entity, each empty and at rest. A hopper sends
    items east into a chest whose front faces north, and a comparator reads
    the chest into a lamp, its output 0 and the lamp unlit while the chest
    is empty; beside them stand a barrel, its lid up, a furnace whose front
    faces south, and a dropper and a dispenser firing up. Items go in at the
    hopper from above, its ``item_in`` port, and the items net says they
    must come to the chest."""
    return Circuit(
        _course([(a, -1, o) for a in range(4) for o in range(2)], casing=True)
        + [Part.hopper((0, 0, 0), into="east"),
           Part.chest((1, 0, 0), front="north"),
           Part.comparator((2, 0, 0), toward="east"),
           Part.lamp((3, 0, 0)),
           Part.barrel((0, 0, 1), lid="up"),
           Part.furnace((1, 0, 1), front="south"),
           Part.dropper((2, 0, 1), firing="up"),
           Part.dispenser((3, 0, 1), firing="up")],
        name="containers",
        ports=[Port("in", (0, 0, 0), "up", "item_in")],
        nets=[Net("carry", ((0, 0, 0),), ((1, 0, 0),), kind="items")])


def frame_and_cart() -> Circuit:
    """What stands in a circuit and writes no block of its own, on a stone
    casing course, nothing there giving or reading a signal: an item frame
    hung on the stone block to its south, holding one iron ingot turned
    three eighths, and a hopper minecart of 64 iron ingots resting on the
    casing east of it. Each is one the game was asked about, the cases
    ``frame.item`` and ``cart.hopper_items`` of ``fixtures/contents.json``.
    The course is stone, natural ground."""
    return Circuit(
        _course([(a, -1, o) for a in range(2) for o in range(2)],
                "minecraft:stone", casing=True)
        + [Part.block((0, 0, 1), "minecraft:stone"),
           Part.frame((0, 0, 0), on="south", item=Stack(CARGO), turns=3),
           Part.cart((1, 0, 0), kind="hopper", items=[Stack(CARGO, 64)])],
        name="frame and cart")


#: The eight samples by name, in the order the docstring gives them; the
#: lamp line first.
SAMPLES = MappingProxyType({circuit.name: circuit for circuit in (
    lamp_line(), dust_shapes(), garden_corner(), torch_inverter(),
    repeater_chain(), switch_and_lamp(), containers(), frame_and_cart())})


def show(circuit: Circuit, *, mode: str = "kind",
         legend: bool = False) -> str:
    """A circuit in words, then each of its rows as text, its floor course
    first: what :func:`main` prints of a sample."""
    (_, low, _), (_, high, _) = circuit.bounds(volume=False)
    return "\n\n".join([circuit.describe()] + [
        circuit.text(up, mode=mode, legend=legend)
        for up in range(low, high + 1)])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--sample", choices=list(SAMPLES), default=None,
        help="print and write this sample alone (default: print all eight, "
             "and write the lamp line)")
    parser.add_argument(
        "--mode", choices=MACHINE_MODES, default="kind",
        help="kind: what stands in each cell and which way it points; "
             "power: the signal each cell shows; fault: the cells that "
             "would change at their next update (default: kind)")
    parser.add_argument("--legend", action="store_true",
                        help="say what each character and mark means")
    parser.add_argument(
        "--schem", metavar="PATH",
        help="write the sample as a Sponge .schem, its ports, nets, casing "
             "and volume with it")
    parser.add_argument(
        "--nbt", metavar="PATH",
        help="write the sample as a vanilla structure .nbt, its cells alone")
    args = parser.parse_args(argv)

    shown = ([SAMPLES[args.sample]] if args.sample is not None
             else list(SAMPLES.values()))
    print("\n\n\n".join(show(circuit, mode=args.mode, legend=args.legend)
                         for circuit in shown))
    chosen = shown[0]
    for path, form, words in (
            (args.schem, "sponge", "a .schem, its intent with it"),
            (args.nbt, "structure", "a structure .nbt, its cells alone")):
        if path is None:
            continue
        try:
            chosen.to_schematic(DATA_VERSION).save(path, format=form)
        except (OSError, NBTError) as error:
            print(f"error: {chosen.name!r} could not be written to "
                  f"{path}: {error}", file=sys.stderr)
            return 1
        print(f"wrote {chosen.name!r} to {path} as {words}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
