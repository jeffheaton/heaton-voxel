"""A comparator's arithmetic, as a machine names it: how many slots a block
holds, what a fill reads, the fewest items a reading needs, and how far
the dust a comparator powers carries what it reads.

No reading is worked out here. What a comparator reads of a fill is
:func:`~heaton_voxel.craft.redstone.container_strength` -- the game's own
``getRedstoneSignalFromContainer``, float32 at every step and in slot
order -- and the fewest items a reading needs is
:func:`~heaton_voxel.craft.redstone.least_count`, so a machine and the
static model can never read one container two ways. A container's slots
are the generated facts'
(:func:`~heaton_voxel.craft.block_facts.block_entity_of`, read off the
jar): 5 for a hopper, 9 for a dropper or a dispenser, 27 for a chest or a
barrel, 54 for a double chest; no table of them is kept here.

* :func:`slots_of` -- the slots of the container a block holds, doubled
  for a double chest;
* :func:`strength` -- what a comparator reads of a container holding some
  stacks;
* :func:`items_for` -- the fewest items of one kind, filled slot by slot,
  that read a level;
* :func:`level_of` -- the level a count of one kind, filled slot by slot,
  reads: the inverse of :func:`items_for`;
* :func:`reach` -- how many cells of a line of dust a comparator's output
  lights, 15 at most.

A threshold is built on the last three: a comparator reading a hopper of
64-stacks lights the third cell of the dust before it once the hopper
holds ``items_for(3, slots=slots_of("minecraft:hopper"))`` items, 46, and
not at 45, since ``level_of(45, slots=5)`` is 2 and ``reach(2, length=3)``
is 2.

Part of :mod:`heaton_voxel.craft.build.machines`.
"""

from __future__ import annotations

import itertools

from ....nbt import NBTError
from ...block_facts import SIGNAL_MAX, block_entity_of, classes_of, known
from ...redstone import _slots, _stack_size, container_strength, least_count

__all__ = ["slots_of", "strength", "items_for", "level_of", "reach"]

#: The class of every block the game pairs into a double chest
#: (``ChestBlock.getContainer``): in 26.3 the chest, the trapped chest and
#: the eight copper chests, each found by its class chain, never by name.
_CHEST = "ChestBlock"


def _block_id(block) -> str:
    """``block`` as the game reads an id: with no namespace, or an empty
    one, it is minecraft's (``Identifier.parse``)."""
    if not isinstance(block, str) or not block:
        raise NBTError(f"a block is named by its id, not {block!r}")
    namespace, colon, path = block.partition(":")
    if colon and namespace:
        return block
    return f"minecraft:{path if colon else block}"


def slots_of(block, *, double=False) -> int:
    """The slots of the container ``block`` holds, as the generated facts
    say: its block entity's (``block_entity_of(block)[1]``), and twice that
    with ``double=True``, a double chest's two halves read as one container
    (``CompoundContainer``). ``block`` is a block id; an id with no
    namespace is minecraft's, as the game reads one.

    Refused (``NBTError``), naming the block: an id that is no text, or no
    block the game has; ``double`` that is no ``bool``; a block that holds
    no container -- no block entity, or one that is no ``Container``, a
    comparator's or a lectern's; and ``double=True`` for a block that is no
    chest, since only a chest pairs."""
    name = _block_id(block)
    if not known(name):
        raise NBTError(f"{name} is no block the game has, so it holds no "
                       f"container")
    if type(double) is not bool:
        raise NBTError(f"double is True or False, not {double!r}")
    found = block_entity_of(name)
    if found is None:
        raise NBTError(f"{name} holds no container: it has no block entity")
    kind, slots = found
    if slots is None:
        raise NBTError(f"{name} holds a {kind} whose slots are not known: the "
                       f"probe of the block facts could not read them")
    if slots < 0:
        raise NBTError(f"{name} holds no container: its block entity, a "
                       f"{kind}, has no slots")
    if not double:
        return slots
    if _CHEST not in classes_of(name):
        raise NBTError(f"{name} is no chest, and only a chest pairs into a "
                       f"double chest")
    return 2 * slots


def strength(stacks, *, slots) -> int:
    """What a comparator reads of a container of ``slots`` slots holding
    ``stacks``, ``(count, size)`` pairs in slot order: the static model's
    :func:`~heaton_voxel.craft.redstone.container_strength` itself, its
    refusals included."""
    return container_strength(stacks, slots)


def items_for(level, *, slots, stack=64) -> int:
    """The fewest items of one kind, filled slot by slot with ``stack`` to a
    slot, that a comparator reads as ``level`` of a container of ``slots``
    slots: the static model's
    :func:`~heaton_voxel.craft.redstone.least_count` itself, its refusals
    included -- a level no count reads among them, naming the levels every
    count does."""
    return least_count(level, slots=slots, stack=stack)


def level_of(count, *, slots, stack=64) -> int:
    """The level a comparator reads of a container of ``slots`` slots
    holding ``count`` items of one kind, filled slot by slot with ``stack``
    to a slot: :func:`strength` of that fill. The inverse of
    :func:`items_for`: ``level_of(items_for(n, slots=s), slots=s)`` is
    ``n``, and one item fewer reads less.

    Refused (``NBTError``), in this order: a count that is no whole number,
    or one below 0; ``slots`` and ``stack`` as :func:`items_for` refuses
    them; and a count the container cannot hold, more than ``slots *
    stack``."""
    if type(count) is not int or count < 0:
        raise NBTError(f"a count is a whole number of items, 0 or more, not "
                       f"{count!r}")
    slots = _slots(slots)
    stack = _stack_size(stack)
    if count > slots * stack:
        raise NBTError(f"{slots} slots of {stack}-stacks hold "
                       f"{slots * stack} items at most, not {count}")
    full, left = divmod(count, stack)
    fill = itertools.repeat((stack, stack), full)
    if left:
        fill = itertools.chain(fill, ((left, stack),))
    return container_strength(fill, slots)


def reach(level, *, length) -> int:
    """How many cells of a line of ``length`` dust a comparator's output of
    ``level`` lights, beginning with the dust beside it: ``min(level, 15,
    length)``. Dust one step along from dust at power ``p`` comes to ``p -
    1`` (the wire's rule,
    :func:`~heaton_voxel.craft.redstone.wire_target`), so a line read at
    ``level`` is lit for ``level`` cells, 15 at most, and dark after them;
    a threshold reads a level by the last cell it lights.

    A comparator gives out what it reads and does not stop at 15
    (``ComparatorBlock.getInputSignal`` keeps the analog signal of the
    block at its input as it is, and ``calculateOutputSignal`` returns it),
    and a container whose stacks hold more than their size reads past 15
    (:func:`strength`). The dust beside it comes to 15 all the same: the
    wire takes its power from the blocks round it through
    ``SignalGetter.getBestNeighborSignal``, which answers 15 for any signal
    of 15 or more (javap, 26.3, all three), so such a line lights what a
    reading of 15 lights.

    Refused (``NBTError``): a level that is no whole number, or one below
    0; a length that is no whole number, or one below 0."""
    if type(level) is not int or level < 0:
        raise NBTError(f"a comparator's output is a whole number, 0 or "
                       f"more, not {level!r}")
    if type(length) is not int or length < 0:
        raise NBTError(f"a line of dust is a whole number of cells, 0 or "
                       f"more, not {length!r}")
    return min(level, SIGNAL_MAX, length)
