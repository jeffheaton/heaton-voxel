"""Machines: redstone built as checked rules.

A machine is a circuit of parts -- a lever, dust, a repeater, a lamp, a
hopper -- with the ports a player or another machine meets it by, the
nets its signal or its items must reach and the space it keeps clear. It
is written at rest, as one checked plan, and the game's own test server
runs it to the depth its rule states. This package holds the values, the
scenarios the game is asked, what it answered, and the rules.

The values a session names -- :class:`Part`, :class:`Circuit` with its
ports, nets and strokes (:class:`Stroke`) and the kinds a net carries
(``NET_KINDS``), the rules (:class:`LampSwitch`, :class:`HopperRun`,
:class:`ItemSorter`, :class:`RetractableBridge`, :class:`PistonDoor`) and
the proof levels -- are exported from here; the rest is imported from its
module:

* ``layout`` -- the layout text every verdict is pinned to, and its
  digest.
* ``parts`` and ``circuit`` -- the parts, named by what they do, and the
  circuit they make: its ports, nets and kept space, its digests, its
  schematics, and reading one that stands.
* ``casing`` -- the roles a casing plays, and whether a block fits one.
* ``stock`` -- the item ids the rules and rigs carry: the one hand-written
  machine file that names them.
* ``analog`` -- the comparator's arithmetic as a machine is built on it.
* ``catalog`` -- the plan's machines, and each rule's entry.
* ``rigs`` -- each part's rig and the twin built to fail beside it.
* ``scenario`` -- the scenarios the game is asked, the hash classes and
  what a verdict covers, and the verdict lookup.
* ``proven`` -- **generated** by ``tools/probe_machines.py``: what the game
  has run, and the properties it changes in play.
* ``proof`` -- what the game was asked of a layout, as a level.
* ``standing`` -- what a machine is held to before it is written and
  after: its play, its signals and its surroundings.
* ``mixin`` -- ``Builder.machine``, the writer, and ``MachineResult``.
* ``amenities`` -- the rules of the catalog's last category.
* ``itemways`` -- item routes: ``HopperRun``, ``ItemSorter``.
* ``pistons`` -- pistons: ``RetractableBridge``, ``PistonDoor``.

Where each design came from
---------------------------

+------------------------+----------------------------------------------------+
| rule                   | where it came from                                 |
+========================+====================================================+
| ``LampSwitch``         | a floor lever's 15 carried by dust, one repeater   |
|                        | restoring it past 15 cells, a redstone lamp lit    |
|                        | where the line ends (the game's                    |
|                        | ``RedstoneWireBlock``, ``RepeaterBlock``,          |
|                        | ``RedstoneLampBlock``); ours: the L layout and its |
|                        | casing course; fixture                             |
|                        | ``fixtures/machines/amenities.json``               |
+------------------------+----------------------------------------------------+
| ``HopperRun``          | hoppers carrying what is put in the first, one     |
|                        | item each 8 game ticks                             |
|                        | (``HopperBlockEntity.MOVE_ITEM_SPEED``), into a    |
|                        | chest (the game's ``HopperBlock``,                 |
|                        | ``HopperBlockEntity``); ours: the L and its casing |
|                        | course; fixture                                    |
|                        | ``fixtures/machines/itemways.json``                |
+------------------------+----------------------------------------------------+
| ``RetractableBridge``  | a sticky piston lifting one block into a walkway   |
|                        | and pulling it back (the game's                    |
|                        | ``PistonBaseBlock``, ``PistonStructureResolver``,  |
|                        | ``PistonMovingBlockEntity``); ours: the dot feed   |
|                        | beside the piston and the uneven banks; fixture    |
|                        | ``fixtures/machines/pistons.json``                 |
+------------------------+----------------------------------------------------+
| ``ItemSorter``         | a line of filter slices under a stream of hoppers, |
|                        | each sorting one kind into its chest and passing   |
|                        | the rest on to an overflow chest. The slice -- a   |
|                        | filter hopper read by a comparator, two dust on    |
|                        | blocks and a third a step down, a repeater back    |
|                        | under them into the block that holds a torch, the  |
|                        | torch under the block beside the lower hopper --   |
|                        | is the long-standing community item sorter         |
|                        | (Minecraft Wiki, "Tutorial: Hopper", item sorter), |
|                        | recalled by the design's review as the standard    |
|                        | tileable slice cell for cell. Nothing was          |
|                        | downloaded or copied for it: it was rebuilt from   |
|                        | the game's own rules (``HopperBlockEntity``,       |
|                        | ``ComparatorBlock``, ``RedstoneTorchBlock``,       |
|                        | ``HopperBlock``) and is run by the harness; ours:  |
|                        | the lead hopper, the gate hopper kept loaded, the  |
|                        | chest beside the gate, the plinth and the filter's |
|                        | count, derived from ``analog.items_for`` and never |
|                        | a literal. Whether a re-derived standard           |
|                        | arrangement meets the rule against copied grids is |
|                        | the owner's to say; fixture                        |
|                        | ``fixtures/machines/sorters.json``                 |
+------------------------+----------------------------------------------------+
| ``PistonDoor``         | two stacked pairs of sticky pistons, one pair each |
|                        | side of a doorway two wide and two high, the upper |
|                        | piston of each pair under a lintel line of powered |
|                        | dust and the lower one powered by                  |
|                        | quasi-connectivity alone (the game's               |
|                        | ``PistonBaseBlock.getNeighborSignal``); the        |
|                        | stacked sticky pair with a quasi-powered lower     |
|                        | piston is the common 2x2 door feed (Minecraft      |
|                        | Wiki, "Tutorial: Piston uses", piston doors);      |
|                        | ours: the layout, the top line and the single post |
|                        | the lever hangs on; fixture                        |
|                        | ``fixtures/machines/doors.json``                   |
+------------------------+----------------------------------------------------+
"""

from . import catalog  # noqa: F401
from .amenities import LampSwitch  # noqa: F401
from .circuit import (HAND, LAYOUT_FORMAT, NET_KINDS, PORT_KINDS,  # noqa: F401
                      VOLUMES, Circuit, Found, Joined, Net, Port, Stroke,
                      Tiled, casing_class, casing_members)
from .itemways import HopperRun, ItemSorter  # noqa: F401
from .parts import PART_KINDS, Part  # noqa: F401
from .pistons import PistonDoor, RetractableBridge  # noqa: F401
from .proof import PROOF_LEVELS, Proof, proof_of  # noqa: F401
from .standing import played  # noqa: F401

__all__ = ["Circuit", "Found", "HAND", "HopperRun", "ItemSorter", "Joined",
           "LAYOUT_FORMAT", "LampSwitch", "NET_KINDS", "Net", "PART_KINDS",
           "PORT_KINDS", "PROOF_LEVELS", "Part", "PistonDoor", "Port", "Proof",
           "RetractableBridge", "Stroke", "Tiled", "VOLUMES", "casing_class",
           "casing_members", "catalog", "played", "proof_of"]
