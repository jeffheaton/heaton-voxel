"""A comparator's arithmetic as a machine names it,
:mod:`heaton_voxel.craft.build.machines.analog`, held to the generated facts
and to the static model it is built on.

None of its numbers is its own. A container's slots are the generated
``block_entity_of``'s, which ``tools/probe_block_shapes.py`` reads off the
jar; a reading is ``redstone.container_strength``, the game's own
``getRedstoneSignalFromContainer``, and the fewest items a reading needs is
``redstone.least_count``, both held to the game's answers in
``tests/test_redstone.py`` (``ContainerStrengthTests``). What is held here
is that the vocabulary says what those say: the slots every block's facts
give it, a double chest's two halves, the readings and least counts of the
model under the vocabulary's names, a count and its level inverting each
other, and the dust a level lights by the wire's own rule, 15 at most. No
test here holds the vocabulary's output as the game's answer.
"""

from __future__ import annotations

import ast
import os
import sys
import unittest
from unittest import mock

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.craft import redstone  # noqa: E402
from heaton_voxel.craft._plan import PlanView  # noqa: E402
from heaton_voxel.craft.block_facts import block_entity_of, classes_of  # noqa: E402
from heaton_voxel.craft.block_registry import BLOCK_IDS  # noqa: E402
from heaton_voxel.craft.build.machines import analog  # noqa: E402
from heaton_voxel.craft.build.machines.analog import (  # noqa: E402
    items_for,
    level_of,
    reach,
    slots_of,
    strength,
)
from heaton_voxel.nbt import NBTError  # noqa: E402

#: The slot counts and stack sizes every inversion is held over: the
#: containers a comparator reads by this arithmetic in 26.3 (a decorated
#: pot's 1, a furnace's 3, a hopper's or a brewing stand's 5, a dropper's
#: 9, a chest's 27 and a double chest's 54); the three sizes the game's
#: items have; and 7, a size only a ``max_stack_size`` component gives,
#: whose shares are no binary fractions, so that the order a fill is summed
#: in decides some of its readings and the inversion holds ``level_of``'s
#: order, the partial slot last, to ``items_for``'s.
SLOTS = (1, 3, 5, 9, 27, 54)
SIZES = (1, 7, 16, 64)

#: The blocks the game pairs into a double chest, by their class chains in
#: 26.3: a game that adds one fails here by name.
CHESTS = ("minecraft:chest", "minecraft:copper_chest",
          "minecraft:exposed_copper_chest", "minecraft:oxidized_copper_chest",
          "minecraft:trapped_chest", "minecraft:waxed_copper_chest",
          "minecraft:waxed_exposed_copper_chest",
          "minecraft:waxed_oxidized_copper_chest",
          "minecraft:waxed_weathered_copper_chest",
          "minecraft:weathered_copper_chest")


def _fill(count: int, stack: int) -> list:
    """``count`` items of one kind, slot by slot, ``stack`` to a slot, as the
    ``(count, size)`` pairs the arithmetic reads."""
    full, left = divmod(count, stack)
    return [(stack, stack)] * full + ([(left, stack)] if left else [])


class AnalogVocabularyTests(unittest.TestCase):
    """The five names of ``machines.analog``, each held to what it is built
    on."""

    def refused(self, function, *args, **kwargs) -> str:
        with self.assertRaises(NBTError) as caught:
            function(*args, **kwargs)
        return str(caught.exception)

    # -- slots_of ---------------------------------------------------------

    def test_a_containers_slots_are_the_generated_facts(self):
        """5 for a hopper, 9 for a dropper or a dispenser, 27 for a chest or
        a barrel, 54 for a double chest: what the facts read off the jar
        say, and for every block that holds a container, whatever its
        count."""
        self.assertEqual(slots_of("minecraft:hopper"), 5)
        self.assertEqual(slots_of("minecraft:dropper"), 9)
        self.assertEqual(slots_of("minecraft:dispenser"), 9)
        self.assertEqual(slots_of("minecraft:chest"), 27)
        self.assertEqual(slots_of("minecraft:barrel"), 27)
        self.assertEqual(slots_of("minecraft:chest", double=True), 54)
        self.assertEqual(slots_of("minecraft:trapped_chest", double=True), 54)
        held = 0
        for name in sorted(BLOCK_IDS):
            found = block_entity_of(name)
            if found is None or found[1] is None or found[1] < 0:
                continue
            with self.subTest(block=name):
                self.assertEqual(slots_of(name), found[1])
                held += 1
        self.assertGreater(held, 40)

    def test_only_a_chest_pairs_into_a_double_chest(self):
        """A block pairs where ``ChestBlock`` is among its classes, the
        trapped chest and the copper chests by inheritance; every other
        container is refused a double, a barrel and a shulker box among
        them."""
        paired = []
        for name in sorted(BLOCK_IDS):
            found = block_entity_of(name)
            if found is None or found[1] is None or found[1] < 0:
                continue
            if "ChestBlock" in classes_of(name):
                self.assertEqual(slots_of(name, double=True), 2 * found[1])
                paired.append(name)
            else:
                with self.subTest(block=name):
                    self.assertEqual(
                        self.refused(slots_of, name, double=True),
                        f"{name} is no chest, and only a chest pairs into a "
                        f"double chest")
        self.assertEqual(paired, list(CHESTS))

    def test_an_id_with_no_namespace_is_minecrafts(self):
        """As the game parses an id (``Identifier.parse``): no namespace, or
        an empty one, is minecraft's."""
        self.assertEqual(slots_of("hopper"), 5)
        self.assertEqual(slots_of(":chest", double=True), 54)
        self.assertEqual(self.refused(slots_of, "stone"),
                         "minecraft:stone holds no container: it has no block "
                         "entity")

    def test_a_block_that_holds_no_container_is_refused_naming_it(self):
        self.assertEqual(self.refused(slots_of, "minecraft:stone"),
                         "minecraft:stone holds no container: it has no block "
                         "entity")
        for name in ("minecraft:lectern", "minecraft:comparator",
                     "minecraft:ender_chest"):
            with self.subTest(block=name):
                kind = block_entity_of(name)[0]
                self.assertEqual(self.refused(slots_of, name),
                                 f"{name} holds no container: its block "
                                 f"entity, a {kind}, has no slots")
                self.assertEqual(self.refused(slots_of, name, double=True),
                                 f"{name} holds no container: its block "
                                 f"entity, a {kind}, has no slots")
        self.assertEqual(self.refused(slots_of, "minecraft:no_such_block"),
                         "minecraft:no_such_block is no block the game has, so "
                         "it holds no container")
        for block in (None, 5, "", ("minecraft:chest",)):
            with self.subTest(block=block):
                self.assertEqual(self.refused(slots_of, block),
                                 f"a block is named by its id, not {block!r}")
        for double in (1, "yes", None):
            with self.subTest(double=double):
                self.assertEqual(
                    self.refused(slots_of, "minecraft:chest", double=double),
                    f"double is True or False, not {double!r}")

    def test_a_container_whose_slots_the_facts_could_not_read_is_refused(self):
        """A ``Container`` the probe could not make has ``None`` slots in the
        facts (none in 26.3): never guessed."""
        with mock.patch.object(analog, "block_entity_of",
                               return_value=("minecraft:hopper", None)):
            self.assertEqual(
                self.refused(slots_of, "minecraft:hopper"),
                "minecraft:hopper holds a minecraft:hopper whose slots are not "
                "known: the probe of the block facts could not read them")

    # -- strength and items_for: the static model's own ----------------------

    def test_strength_is_the_models_container_strength(self):
        """The same function under the vocabulary's name: the same readings
        (fills the game answered among them, ``ContainerStrengthTests``) and
        the same refusals, word for word."""
        fills = (([(41, 64)] + [(1, 64)] * 4, 5), ([(42, 64)] + [(1, 64)] * 4, 5),
                 ([(64, 16)], 27), ([(64, 64)], 3), ([], 27),
                 ([(4, 5), (6, 7), (4, 5), (3, 5), (4, 5)], 54))
        for stacks, slots in fills:
            with self.subTest(stacks=stacks, slots=slots):
                self.assertEqual(strength(stacks, slots=slots),
                                 redstone.container_strength(stacks, slots))
        for stacks, slots in (([], 0), ([(1, 64)] * 6, 5), ([(100, 64)], 5),
                              ([(1, 0)], 5), ([(1.5, 64)], 5), (None, 5)):
            with self.subTest(stacks=stacks, slots=slots):
                with self.assertRaises(NBTError) as model:
                    redstone.container_strength(stacks, slots)
                self.assertEqual(self.refused(strength, stacks, slots=slots),
                                 str(model.exception))

    def test_items_for_is_the_models_least_count(self):
        for slots in SLOTS:
            for stack in SIZES:
                for level in range(16):
                    with self.subTest(slots=slots, stack=stack, level=level):
                        try:
                            expected = redstone.least_count(level, slots=slots,
                                                            stack=stack)
                        except NBTError as caught:
                            self.assertEqual(
                                self.refused(items_for, level, slots=slots,
                                             stack=stack), str(caught))
                        else:
                            self.assertEqual(items_for(level, slots=slots,
                                                       stack=stack), expected)
        self.assertEqual(items_for(3, slots=5), 46)

    # -- level_of: the inverse of items_for ---------------------------------

    def test_items_for_and_level_of_invert_each_other(self):
        """Over every level, the six containers and the four sizes: the
        fewest items for a level read that level and one fewer read less;
        where no count reads a level, ``items_for`` says so and names the
        levels every count reads, which are exactly ``level_of``'s."""
        for slots in SLOTS:
            for stack in SIZES:
                levels = None
                for level in range(16):
                    with self.subTest(slots=slots, stack=stack, level=level):
                        try:
                            count = items_for(level, slots=slots, stack=stack)
                        except NBTError as caught:
                            if levels is None:
                                levels = sorted({
                                    level_of(n, slots=slots, stack=stack)
                                    for n in range(slots * stack + 1)})
                            self.assertNotIn(level, levels)
                            words = ", ".join(map(str, levels[:-1]))
                            self.assertEqual(
                                str(caught),
                                f"{slots} slots of {stack}-stacks never read "
                                f"{level}: they read {words} and {levels[-1]}")
                            continue
                        self.assertEqual(level_of(count, slots=slots,
                                                  stack=stack), level)
                        if count:
                            self.assertLess(level_of(count - 1, slots=slots,
                                                     stack=stack), level)
                        else:
                            self.assertEqual(level, 0)

    def test_a_count_reads_as_the_fill_it_makes(self):
        """``level_of`` is ``strength`` of the slot-by-slot fill, a full
        container's included, and a partial slot last: a container filled
        slot by slot holds its full slots first, and the game sums its
        slots in slot order. Where a share is no binary fraction the order
        decides a reading. Worked by hand from the bytecode: 45 stone of
        size 7 in 9 slots are six full slots and 3; float32 rounds the
        share 3/7 up to 0.42857143 and the sum 6 + 3/7 down to 6.4285712,
        under 45/7, which over 9 slots is 0.71428567 and 14 times that
        9.9999994, held by float32 as 10 - 2**-20: it floors to 9 and
        reads 10. Summed with the partial slot first, the same 45 come to
        6.4285717, over 45/7, and read 11, as exact arithmetic would."""
        for count, slots, stack in ((0, 5, 64), (45, 5, 64), (46, 5, 64),
                                    (319, 5, 64), (320, 5, 64), (65, 27, 64),
                                    (16, 1, 16), (5, 5, 1), (3456, 54, 64),
                                    (45, 9, 7)):
            with self.subTest(count=count, slots=slots, stack=stack):
                self.assertEqual(level_of(count, slots=slots, stack=stack),
                                 strength(_fill(count, stack), slots=slots))
        self.assertEqual(level_of(45, slots=5), 2)
        self.assertEqual(level_of(46, slots=5), 3)
        self.assertEqual(level_of(45, slots=9, stack=7), 10)
        self.assertEqual(strength([(3, 7)] + [(7, 7)] * 6, slots=9), 11)

    def test_level_of_refuses_a_count_no_container_holds(self):
        for count in (-1, 1.5, True, "3", None):
            with self.subTest(count=count):
                self.assertEqual(self.refused(level_of, count, slots=5),
                                 f"a count is a whole number of items, 0 or "
                                 f"more, not {count!r}")
        self.assertEqual(self.refused(level_of, 321, slots=5),
                         "5 slots of 64-stacks hold 320 items at most, not 321")
        self.assertEqual(self.refused(level_of, 6, slots=5, stack=1),
                         "5 slots of 1-stacks hold 5 items at most, not 6")
        # slots and stack as least_count refuses them, word for word
        for slots in (0, True, 2.5):
            with self.subTest(slots=slots):
                self.assertEqual(self.refused(level_of, 1, slots=slots),
                                 self.refused(redstone.least_count, 1,
                                              slots=slots))
        for stack in (0, 100, 16.0):
            with self.subTest(stack=stack):
                self.assertEqual(
                    self.refused(level_of, 1, slots=5, stack=stack),
                    self.refused(redstone.least_count, 1, slots=5, stack=stack))

    # -- reach: the dust a level lights ---------------------------------------

    def test_reach_is_the_dust_a_level_lights(self):
        """``min(level, length)`` for a level 0 to 15, and so the wire's own
        rule says: a line of dust settled from a lever
        (``redstone.settle_wires``, held to the game by
        ``fixtures/redstone.json``) is lit at power ``p`` for ``p`` cells
        from its cell at ``p``, and dark after them."""
        length = 32
        cells = {(x, -1, 0): "minecraft:stone" for x in range(length + 1)}
        cells[(0, 0, 0)] = "minecraft:lever[face=floor,facing=north,powered=true]"
        wires = [(x, 0, 0) for x in range(1, length + 1)]
        cells.update(dict.fromkeys(
            wires, "minecraft:redstone_wire[east=side,north=side,power=0,"
                   "south=side,west=side]"))
        power = redstone.settle_wires(PlanView.of(cells), wires)
        for level in range(16):
            start = 16 - level                  # the dust at power ``level``
            self.assertEqual(power[(start, 0, 0)], level)
            for run in range(length - start + 1):
                with self.subTest(level=level, length=run):
                    lit = sum(1 for x in range(start, start + run)
                              if power[(x, 0, 0)] > 0)
                    self.assertEqual(reach(level, length=run), lit)
                    self.assertEqual(reach(level, length=run), min(level, run))

    def test_reach_takes_a_level_over_15_as_15(self):
        """A comparator gives out what it reads, unclamped
        (``ComparatorBlock.getInputSignal`` keeps the analog signal as it
        is and ``calculateOutputSignal`` returns it, javap, 26.3), and a
        container whose stacks hold more than their size reads past 15: a
        chest of 64 ender pearls, a stack of 16, in each of its 27 slots
        sums to 108.0, which over 27 slots is 4.0 and reads 57, all of it
        exact in float32 (one such slot alone, the game read 3); and 99 of
        a 1-stack in every slot read 1387, the most any container reads.
        The dust beside the comparator comes to 15 all the same, since the
        wire takes its power through ``SignalGetter.getBestNeighborSignal``,
        which answers 15 for any signal of 15 or more (javap, 26.3), so the
        line lights what a reading of 15 lights."""
        self.assertEqual(strength([(64, 16)] * 27, slots=27), 57)
        self.assertEqual(strength([(99, 1)] * 27, slots=27), 1387)
        for level in (16, 57, 1387):
            for length in range(33):
                with self.subTest(level=level, length=length):
                    self.assertEqual(reach(level, length=length),
                                     reach(15, length=length))
                    self.assertEqual(reach(level, length=length),
                                     min(15, length))

    def test_reach_refuses_a_level_no_comparator_gives_and_a_bad_length(self):
        for level in (-1, True, 2.0, "3", None):
            with self.subTest(level=level):
                self.assertEqual(self.refused(reach, level, length=3),
                                 f"a comparator's output is a whole number, "
                                 f"0 or more, not {level!r}")
        for length in (-1, 1.5, True, None):
            with self.subTest(length=length):
                self.assertEqual(self.refused(reach, 3, length=length),
                                 f"a line of dust is a whole number of cells, "
                                 f"0 or more, not {length!r}")

    # -- the module ------------------------------------------------------------

    def test_the_module_imports_no_builder_and_works_no_float_of_its_own(self):
        """It imports the static model, the generated facts and the refusal
        it raises, and nothing of the Builder (``MachineImportTests`` holds
        that for every machine module); and every number it works is a
        whole one -- no float or complex literal, no ``/`` or ``**``, no
        ``float()``, ``round()`` or ``complex()`` -- so each reading it
        gives is the model's, and a machine and the model read a container
        one way."""
        path = analog.__file__
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
        package = "heaton_voxel.craft.build.machines".split(".")
        found = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    base = package[:len(package) - node.level + 1]
                    found.add(".".join(base + ([node.module] if node.module else [])))
                else:
                    found.add(node.module)
        self.assertEqual(found, {"__future__", "itertools", "heaton_voxel.nbt",
                                 "heaton_voxel.craft.block_facts",
                                 "heaton_voxel.craft.redstone"})
        floats = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and \
                    type(node.value) in (float, complex):
                floats.append(f"line {node.lineno}: {node.value!r}")
            elif isinstance(node, (ast.BinOp, ast.AugAssign)) and \
                    isinstance(node.op, (ast.Div, ast.Pow)):
                floats.append(f"line {node.lineno}: {type(node.op).__name__}")
            elif isinstance(node, ast.Call) and \
                    isinstance(node.func, ast.Name) and \
                    node.func.id in ("float", "round", "complex"):
                floats.append(f"line {node.lineno}: {node.func.id}()")
        self.assertEqual(floats, [])
        self.assertIs(analog.container_strength, redstone.container_strength)
        self.assertIs(analog.least_count, redstone.least_count)
        self.assertEqual(analog.__all__, ["slots_of", "strength", "items_for",
                                          "level_of", "reach"])
        for name in analog.__all__:
            self.assertTrue(callable(getattr(analog, name)), name)


if __name__ == "__main__":
    unittest.main()
