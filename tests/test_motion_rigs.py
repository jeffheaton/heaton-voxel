"""The motion rigs: ``rigs.motion_cases()``, family ``motion``, and the three
hand tables beside them.

Each of the 50 is held here to a table written out by hand in the notation
the rigs were designed in -- ``u`` the unit step toward the face a rig
pushes, ``2u+up`` two of them and one up, ``HERE`` the piston's cell --
block for block, volume for volume and step for step, so a rig cannot
drift from what it was built to show without failing by name. Then what
the harness will make of them: each compiles in the identity frame, every
copy must leave one trace, no two layouts are one, with one another or
with a rig of ``rigs.cases()``, and each scenario's poses are the
snapshots it takes after a still.

Every kind of part meets the game through a rig of this family or of
``rigs.cases()`` but seven: the observer and the daylight detector, which
meet it in the catalog slices built on them (``SLICE_MET``), since a rig
would send the parts family's 146 cases to the game again; the trapdoor,
met the same way in ``HatchEntrance`` (core set, group 2), whose vendored
``entrances`` records ``tests/test_group2_runs.py`` holds it to; still
water, met in ``CaneFarm`` and ``GourdFarm`` (core set, group 3), whose
vendored ``canes`` and ``gourds`` records lay it in every layout; and
group 5's three, the waxed copper bulb in ``JebDoor``, the lectern in
``BookKey`` and the painting in ``PaintingDoor``, whose vendored
``jebs``, ``bookkeys`` and ``paintings`` records lay each in every
layout; and group 8's note block, met in ``NoteSequencer``, whose
``notes`` records lay it in every layout once that family is vendored;
group 9's crop, met in ``PistonHarvester``; and group 10's rail and
villager, met in ``CartStation`` and ``TradingHall``.

The tables are held to the rigs: ``MOTION_TRAVELS`` names every pose of
every rig and only pistons; ``MOTION_HELD`` names a rig and its partner;
``MOTION_TWIN_FAILS`` names each twin's deciding step, which the rig beside
it names too, the cell that step reads and what a failure finds there in
the judge's own words. What the game showed is held to the same tables by
``tests/test_motion_runs.py``, from the vendored records; nothing here
asks the motion model or the game.
"""

from __future__ import annotations

import importlib
import os
import re
import sys
import unittest
from types import MappingProxyType

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.blocks import BlockState  # noqa: E402
from heaton_voxel.craft.build.machines import rigs  # noqa: E402
from heaton_voxel.craft.build.machines import scenario as sc  # noqa: E402
from heaton_voxel.craft.build.machines.parts import PART_KINDS  # noqa: E402

#: The ids, in order, each rig beside its twin.
IDS = (
    "part_piston_pushing_down", "part_piston_pushing_down_twin",
    "part_piston_pushing_up", "part_piston_pushing_up_twin",
    "part_piston_pushing_north", "part_piston_pushing_north_twin",
    "part_piston_pushing_south", "part_piston_pushing_south_twin",
    "part_piston_pushing_west", "part_piston_pushing_west_twin",
    "part_piston_pushing_east", "part_piston_pushing_east_twin",
    "part_sticky_pushing_down", "part_sticky_pushing_down_twin",
    "part_sticky_pushing_up", "part_sticky_pushing_up_twin",
    "part_sticky_pushing_north", "part_sticky_pushing_north_twin",
    "part_sticky_pushing_south", "part_sticky_pushing_south_twin",
    "part_sticky_pushing_west", "part_sticky_pushing_west_twin",
    "part_sticky_pushing_east", "part_sticky_pushing_east_twin",
    "part_piston_pushes_12", "part_piston_pushes_12_twin",
    "part_piston_blocked_obsidian", "part_piston_blocked_obsidian_twin",
    "part_piston_blocked_chest", "part_piston_blocked_chest_twin",
    "part_slime_carries", "part_slime_carries_twin",
    "part_honey_carries", "part_honey_carries_twin",
    "part_slime_leaves_honey", "part_slime_leaves_honey_twin",
    "part_piston_quasi", "part_piston_quasi_twin",
    "part_piston_jammed", "part_piston_jammed_twin",
    "part_sticky_leaves_glazed", "part_sticky_leaves_glazed_twin",
    "part_sticky_pulls_piston", "part_sticky_pulls_piston_twin",
    "part_sticky_leaves_obsidian", "part_sticky_leaves_obsidian_twin",
    "part_sticky_pull_blocked", "part_sticky_pull_blocked_twin",
    "part_sticky_pulls_nothing", "part_sticky_pulls_nothing_twin",
)

#: The kinds of part no rig holds, each to the catalog rules whose cases
#: put it to the game instead: the observer in the slice ``ObserverTap``
#: (family ``sensors``), the daylight detector in ``NightLights``
#: (``lights``) and ``DaylightClock`` (``clocks``); the trapdoor in
#: ``HatchEntrance`` (``entrances``, core set, group 2); and still water in
#: ``CaneFarm`` (``canes``) and ``GourdFarm`` (``gourds``, core set, group
#: 3), every layout of which lays one; and group 5's three, the waxed copper
#: bulb in ``JebDoor`` (``jebs``), the lectern in ``BookKey``
#: (``bookkeys``) and the painting in ``PaintingDoor`` (``paintings``);
#: group 8's note block in ``NoteSequencer`` (``notes``); and group 9's
#: crop in ``PistonHarvester`` (``harvesters``); and group 10's two, the
#: rail in ``CartStation`` and the villager in ``TradingHall``; and group
#: 11's TNT in ``Bomber``, the family that rule's segment vendors; and
#: group 12's two, the stream in ``ItemStream`` and ``BubbleLift`` and the
#: bubble column in ``BubbleLift``, the families ``streams`` and
#: ``bubbles``; and group 13's two, the crop in ``WaterHarvestField``,
#: the first game run of a crop on farmland, and the bubble column in
#: ``BubbleElevator``, the first of a dragging column in a rule, the
#: families ``fields`` and ``elevators``; and group 14's two, lava in
#: ``ChickenCooker`` and the turf in ``ShearStation``, the families
#: ``cookers`` and ``shears``; and group 15's two, the hive in
#: ``HoneyStation`` and the sapling in ``TreeFarm``, the families
#: ``apiaries`` and ``timbers``; and group 17's two, the bed in ``IronFarm``
#: and the portal in ``PortalGoldFarm``, the families ``ironworks`` and
#: ``portals``. A
#: rig would make the parts family's 146 cases be vendored again. ``tests/test_machine_parts.py``
#: reads it too, and each family's vendored fixture is held to it (group
#: 1's segment S10 for its three; group 2's S9 for ``entrances``, whose
#: ``TrapdoorSliceTests`` in ``tests/test_group2_runs.py`` holds the
#: trapdoor to ``entrances.json``).
SLICE_MET = MappingProxyType({"observer": ("ObserverTap",),
                              "detector": ("NightLights", "DaylightClock"),
                              "trapdoor": ("HatchEntrance",),
                              "water": ("CaneFarm", "GourdFarm"),
                              "bulb": ("JebDoor",),
                              "lectern": ("BookKey",),
                              "painting": ("PaintingDoor",),
                              "note": ("NoteSequencer",),
                              "crop": ("PistonHarvester", "WaterHarvestField"),
                              "rail": ("CartStation",),
                              "villager": ("TradingHall",),
                              "tnt": ("Bomber",),
                              "stream": ("ItemStream", "BubbleLift"),
                              "bubbles": ("BubbleLift", "BubbleElevator"),
                              "lava": ("ChickenCooker",),
                              "turf": ("ShearStation",),
                              "hive": ("HoneyStation",),
                              "sapling": ("TreeFarm",),
                              "bed": ("IronFarm",),
                              "portal": ("PortalGoldFarm",)})

#: The six faces, in the order the rigs take them.
FACES = ("down", "up", "north", "south", "west", "east")

#: The unit step toward each face.
UNIT = {"down": (0, -1, 0), "up": (0, 1, 0), "north": (0, 0, -1),
        "south": (0, 0, 1), "west": (-1, 0, 0), "east": (1, 0, 0)}

#: Where each pushing rig's twin turns its piston: a quarter turn clockwise
#: from above, north for up and down.
QUARTER = {"down": "north", "up": "north", "north": "east", "east": "south",
           "south": "west", "west": "north"}

#: The lever of a rig's feed, hung on the smooth stone toward its face.
LEVER = {
    "down": "lever[face=floor,facing=north,powered=false]",
    "up": "lever[face=ceiling,facing=north,powered=false]",
    "north": "lever[face=wall,facing=south,powered=false]",
    "south": "lever[face=wall,facing=north,powered=false]",
    "west": "lever[face=wall,facing=east,powered=false]",
    "east": "lever[face=wall,facing=west,powered=false]",
}

FEED = "-u smooth_stone; -2u {lever}"

A_OUT = ('wake 0; use -2u; still 20 "extended"; '
         'expect HERE {{extended: true}} 0; block 2u {block} 0 "pushed"; '
         'block u piston_head 0; snapshot "out"')
BACK = 'use -2u; still 20 "retracted"; '


def _cell(token: str, face: str) -> tuple:
    """A cell of the notation: ``HERE``, ``(x,y,z)``, or terms joined by
    ``+``, each ``[-][n]u`` toward ``face`` or ``up``."""
    token = token.strip()
    if token == "HERE":
        return (0, 0, 0)
    if token.startswith("("):
        return tuple(int(v) for v in token.strip("()").split(","))
    total = [0, 0, 0]
    for term in token.split("+"):
        if term == "up":
            step, count = (0, 1, 0), 1
        else:
            found = re.fullmatch(r"(-?)(\d*)u", term)
            if found is None:
                raise ValueError(f"no cell: {token!r}")
            count = int(found.group(2) or 1) * (-1 if found.group(1) else 1)
            step = UNIT[face]
        total = [a + count * b for a, b in zip(total, step)]
    return tuple(total)


def _id(name: str) -> str:
    return name if name.startswith("minecraft:") else "minecraft:" + name


def blocks_of(text: str, face: str) -> dict:
    """``{cell: state text}`` from ``"cell state; ..."``."""
    found = {}
    for item in text.split(";"):
        cell, state = item.split()
        found[_cell(cell, face)] = _id(state)
    return found


def volume_of(text: str, face: str) -> dict:
    """``{cell: kind}`` from ``"kind cell; ..."``."""
    found = {}
    for item in text.split(";"):
        kind, cell = item.split()
        found[_cell(cell, face)] = kind
    return found


def steps_of(text: str, face: str) -> list:
    """The neutral steps of ``"verb args; ..."``: each cell resolved toward
    ``face``, each block an id, each name a quoted word written last."""
    steps = []
    for item in text.split(";"):
        item = item.strip()
        name = None
        quoted = re.fullmatch(r'(.*?)\s*"([a-z_0-9]+)"', item)
        if quoted:
            item, name = quoted.group(1), quoted.group(2)
        verb, _, rest = item.partition(" ")
        if verb in ("snapshot", "unchanged"):
            steps.append((verb, name))
            continue
        if verb == "wake":
            step = ("wake", int(rest))
        elif verb == "use":
            step = ("use", _cell(rest, face))
        elif verb == "still":
            step = ("still", int(rest))
        elif verb == "expect":
            cell, props, within = re.fullmatch(r"(\S+) \{(.*)\} (\d+)",
                                               rest).groups()
            table = dict(pair.split(": ") for pair in props.split(", "))
            step = ("expect", _cell(cell, face), table, int(within))
        elif verb == "block":
            cell, block, within = rest.split()
            step = ("block", _cell(cell, face), _id(block), int(within))
        else:
            raise ValueError(f"no verb: {item!r}")
        steps.append(step + ((name,) if name else ()))
    return steps


def _piston(face: str, sticky: bool = False) -> str:
    return (f"{'sticky_piston' if sticky else 'piston'}"
            f"[extended=false,facing={face}]")


def _intent(face: str, sticky: bool) -> dict:
    return {"pushing": face, "sticky": sticky}


def expected() -> list:
    """Every rig as the hand table writes it: ``(id, part, intent, blocks,
    volume, steps, face)``, the last the face its notation resolves
    toward."""
    table = []
    for face in FACES:
        for twin in (False, True):
            push = QUARTER[face] if twin else face
            sweep = (f"sweep (" + ",".join(map(str, UNIT[push])) + ")"
                     if twin else "sweep 2u")
            table.append((
                f"part_piston_pushing_{face}" + ("_twin" if twin else ""),
                "piston", _intent(push, False),
                f"HERE {_piston(push)}; {FEED}; u granite", sweep,
                A_OUT.format(block="granite") + "; " + BACK
                + "expect HERE {extended: false} 0; block 2u granite 0; "
                  'block u air 0; snapshot "back"', face))
    for face in FACES:
        for twin in (False, True):
            table.append((
                f"part_sticky_pushing_{face}" + ("_twin" if twin else ""),
                "piston", _intent(face, not twin),
                f"HERE {_piston(face, not twin)}; {FEED}; u diorite",
                "sweep 2u",
                A_OUT.format(block="diorite") + "; " + BACK
                + 'block u diorite 0 "pulled"; block 2u air 0; '
                  'snapshot "back"', face))
    for count, twin in ((12, False), (13, True)):
        table.append((
            "part_piston_pushes_12" + ("_twin" if twin else ""), "piston",
            _intent("east", False),
            f"HERE {_piston('east')}; {FEED}; "
            + "; ".join(f"{n}u andesite" for n in range(1, count + 1)),
            f"sweep {count + 1}u",
            'wake 0; use -2u; still 20 "extended"; '
            'expect HERE {extended: true} 0 "went_out"; '
            'block 13u andesite 0; snapshot "out"', "east"))
    for what, rig, twin_block in (
            ("obsidian", "obsidian", "blackstone"),
            ("chest", "chest[facing=north,type=single,waterlogged=false]",
             "bookshelf")):
        for twin in (False, True):
            block = twin_block if twin else rig
            table.append((
                f"part_piston_blocked_{what}" + ("_twin" if twin else ""),
                "piston", _intent("east", False),
                f"HERE {_piston('east')}; {FEED}; u {block}", "sweep 2u",
                'wake 0; use -2u; still 20 "held"; '
                'expect HERE {extended: false} 0 "held_back"; '
                f'block u {block.split("[")[0]} 0; snapshot "held"',
                "east"))
    for rig, carrier, top, twin_carrier, twin_top, part, holds in (
            ("slime_carries", "slime_block", "granite", "polished_andesite",
             "granite", "slime", 'block 2u+up granite 0 "carried"'),
            ("honey_carries", "honey_block", "diorite", "polished_diorite",
             "diorite", "honey", 'block 2u+up diorite 0 "carried"'),
            ("slime_leaves_honey", "slime_block", "honey_block",
             "slime_block", "slime_block", "slime",
             'block 2u slime_block 0; block 2u+up air 0 "left"')):
        for twin in (False, True):
            under = twin_carrier if twin else carrier
            table.append((
                f"part_{rig}" + ("_twin" if twin else ""),
                {"slime_block": "slime", "honey_block": "honey"}.get(
                    under, "block"),
                {} if under in ("slime_block", "honey_block")
                else {"block": _id(under), "casing": False},
                f"HERE {_piston('east')}; {FEED}; u {under}; "
                f"u+up {twin_top if twin else top}",
                "sweep 2u; sweep 2u+up",
                f'wake 0; use -2u; still 20 "extended"; {holds}; '
                'snapshot "out"', "east"))
    for high, twin in ((2, False), (3, True)):
        table.append((
            "part_piston_quasi" + ("_twin" if twin else ""), "piston",
            _intent("east", False),
            f"HERE {_piston('east')}; u tuff; (0,{high},0) smooth_stone; "
            f"(0,{high + 1},0) {LEVER['down']}",
            "sweep 2u; clear (0,1,0)",
            f'wake 0; use (0,{high + 1},0); still 20 "armed"; '
            'expect HERE {extended: false} 0; snapshot "armed"; wake 3; '
            'still 60; block 2u tuff 0; snapshot "moved"', "east"))
    for block, twin in (("obsidian", False), ("cobbled_deepslate", True)):
        table.append((
            "part_piston_jammed" + ("_twin" if twin else ""), "piston",
            _intent("east", False),
            f"HERE {_piston('east')}; -u redstone_block; u {block}",
            "sweep 2u",
            'snapshot "rest"; wake 0; unchanged "rest"; '
            'still 20 "settled"; snapshot "after"', "east"))
    out = 'wake 0; use -2u; still 20 "extended"; block u piston_head 0; snapshot "out"; '
    for twin in (False, True):
        block = "polished_granite" if twin else "magenta_glazed_terracotta"
        state = block if twin else block + "[facing=north]"
        table.append((
            "part_sticky_leaves_glazed" + ("_twin" if twin else ""),
            "piston", _intent("east", True),
            f"HERE {_piston('east', True)}; {FEED}; u {state}", "sweep 2u",
            A_OUT.format(block=block) + "; " + BACK
            + f'block 2u {block} 0 "left_out"; block u air 0; '
              'snapshot "back"', "east"))
    for twin in (False, True):
        table.append((
            "part_sticky_pulls_piston" + ("_twin" if twin else ""),
            "piston", _intent("east", not twin),
            f"HERE {_piston('east', not twin)}; {FEED}; u {_piston('up')}",
            "sweep 2u",
            A_OUT.format(block="piston") + "; " + BACK
            + 'block u piston 0 "pulled_piston"; block 2u air 0; '
              'snapshot "back"', "east"))
    for twin in (False, True):
        block = "diorite" if twin else "obsidian"
        table.append((
            "part_sticky_leaves_obsidian" + ("_twin" if twin else ""),
            "piston", _intent("east", True),
            f"HERE {_piston('east', True)}; {FEED}; 2u {block}", "sweep u",
            out + BACK + f'block 2u {block} 0 "left_ahead"; block u air 0; '
                         'snapshot "back"', "east"))
    for twin in (False, True):
        table.append((
            "part_sticky_pull_blocked" + ("_twin" if twin else ""),
            "piston", _intent("east", True),
            f"HERE {_piston('east', True)}; {FEED}; u slime_block; "
            "2u+up stone" + ("" if twin else "; u+up obsidian"),
            "sweep 2u" + ("; sweep u+up" if twin else ""),
            A_OUT.format(block="slime_block") + "; " + BACK
            + 'block 2u slime_block 0 "left_slime"; block 2u+up stone 0; '
              'block u air 0; snapshot "back"', "east"))
    for twin in (False, True):
        table.append((
            "part_sticky_pulls_nothing" + ("_twin" if twin else ""),
            "piston", _intent("east", True),
            f"HERE {_piston('east', True)}; {FEED}"
            + ("; 2u calcite" if twin else ""),
            "sweep u" + ("" if twin else "; sweep 2u"),
            out + BACK + 'block u air 0 "arm_gone"; '
                         'expect HERE {extended: false} 0; snapshot "back"',
            "east"))
    return table


def _plain(steps) -> list:
    """Steps with every mapping a dict, so two of them compare and print
    alike."""
    return [tuple(dict(item) if isinstance(item, (dict, MappingProxyType))
                  else item for item in step) for step in steps]


def probe_machines():
    """``tools/probe_machines.py``, imported with ``tools/`` on the path
    only while it imports, as its own tests import it."""
    tools = os.path.join(_ROOT, "tools")
    sys.path.insert(0, tools)
    try:
        return importlib.import_module("probe_machines")
    finally:
        sys.path.remove(tools)


class MotionRigTests(unittest.TestCase):
    """The 50 rigs, each as the hand table writes it, and what the harness
    makes of them."""

    @classmethod
    def setUpClass(cls):
        cls.cases = rigs.motion_cases()
        cls.by_id = {case.id: case for case in cls.cases}

    def test_fifty_cases_in_order_each_rig_beside_its_twin(self):
        self.assertEqual(tuple(case.id for case in self.cases), IDS)
        self.assertEqual(len(self.by_id), 50, "every id once")
        for index, case in enumerate(self.cases):
            self.assertIsInstance(case, rigs.RigCase)
            twin = case.id.endswith("_twin")
            self.assertEqual(case.outcome, "fail" if twin else "pass",
                             case.id)
            self.assertEqual(twin, index % 2 == 1, case.id)
            if twin:
                self.assertEqual(self.cases[index - 1].id + "_twin", case.id)
        self.assertIs(rigs.motion_cases(), self.cases, "built once and kept")

    def test_each_rig_is_the_hand_tables(self):
        table = expected()
        self.assertEqual([row[0] for row in table], list(IDS))
        for case_id, part, intent, blocks, volume, steps, face in table:
            with self.subTest(case=case_id):
                case = self.by_id[case_id]
                self.assertEqual(case.part, part)
                self.assertEqual(dict(case.intent), intent)
                self.assertEqual(
                    {cell: str(state) for cell, state
                     in case.circuit.blocks.items()},
                    blocks_of(blocks.format(lever=LEVER[face]), face))
                self.assertEqual(dict(case.circuit.volume),
                                 volume_of(volume, face))
                self.assertEqual(_plain(case.steps), _plain(steps_of(steps, face)))
                self.assertEqual(case.circuit.strokes, (),
                                 "no motion rig declares a stroke")

    def test_no_two_layouts_are_one_nor_one_of_the_part_rigs(self):
        seen: dict = {}
        for case in rigs.cases() + self.cases:
            seen.setdefault(case.circuit.layout_digest(), []).append(case.id)
        self.assertEqual([ids for ids in seen.values() if len(ids) > 1], [])
        self.assertEqual(len(seen), 146 + 50)

    def test_each_compiles_and_its_poses_are_the_snapshots_after_a_still(self):
        for case in self.cases:
            with self.subTest(case=case.id):
                scenario = sc.compile_rig_steps(case.steps)
                named = [step[1] for step in case.steps
                         if step[0] == "snapshot"]
                after_still = []
                for index, step in enumerate(case.steps):
                    if step[0] != "snapshot":
                        continue
                    before = index - 1
                    while before >= 0 and (
                            case.steps[before][0] in ("snapshot", "unchanged")
                            or (case.steps[before][0] in ("expect", "block")
                                and case.steps[before][3] == 0)):
                        before -= 1
                    if before >= 0 and case.steps[before][0] == "still":
                        after_still.append(step[1])
                self.assertEqual([pose[2] for pose in scenario.poses()],
                                 after_still)
                self.assertTrue(after_still, "every rig has a pose")
                self.assertTrue(set(after_still) <= set(named))
                self.assertEqual(
                    [pose for pose, _ in rigs.MOTION_TRAVELS[case.id]],
                    after_still, "MOTION_TRAVELS names every pose, in order")

    def test_the_harness_compiles_each_in_the_identity_frame_and_one_trace(self):
        """Each compiles through the harness at the game's own DataVersion,
        family ``motion``, in the identity frame alone, its pin its layout's
        digest; each is positional, since it holds a piston, and must leave
        one trace in every copy."""
        pm = probe_machines()
        compiled = pm.rig_cases(family="motion")
        self.assertEqual([case.rule for case in compiled], list(IDS))
        for case, rig in zip(compiled, self.cases):
            with self.subTest(case=rig.id):
                self.assertEqual(case.family, "motion")
                self.assertEqual((case.facing, case.mirrored), ("south", False))
                self.assertEqual(case.pin, rig.circuit.layout_digest())
                self.assertEqual(case.expect, rig.outcome)
                self.assertTrue(case.positional)
                self.assertTrue(pm.deterministic_required(case))
                self.assertEqual(case.local.digest(),
                                 sc.compile_rig_steps(rig.steps).digest())
                self.assertEqual(pm.runnable_faults(case, case.layout.data_version),
                                 [])

    def test_every_part_kind_but_found_has_a_rig_among_the_two_families(self):
        """A piston, slime and honey meet the game among the motion rigs,
        each through a rig of its own; with ``rigs.cases()`` every kind of
        part meets it, every kind but the plain block, whose rig is the
        lever's on east, through a rig -- but the observer, the daylight
        detector, the trapdoor, still water, the waxed copper bulb, the
        lectern, the painting, the note block, the crop, the rail, the
        villager, TNT, the stream, the bubble column, lava, the turf, the
        hive, the sapling, the bed and the portal, which no rig of either
        family holds:
        they are met in the catalog slices ``SLICE_MET`` names, and are the
        only kinds so met. A piston's every side and both of its kinds meet it
        in a rig that holds."""
        every = rigs.cases() + self.cases
        sliced = set(SLICE_MET)
        self.assertEqual({case.part for case in every},
                         set(PART_KINDS) - {"found"} - sliced)
        self.assertEqual({case.part for case in every if case.outcome == "pass"},
                         set(PART_KINDS) - {"found", "block"} - sliced)
        self.assertEqual(sliced, {"observer", "detector", "trapdoor",
                                  "water", "bulb", "lectern", "painting",
                                  "note", "crop", "rail", "villager",
                                  "tnt", "stream", "bubbles", "lava",
                                  "turf", "hive", "sapling", "bed",
                                  "portal"})
        self.assertLessEqual(sliced, set(PART_KINDS))
        self.assertEqual(dict(SLICE_MET),
                         {"observer": ("ObserverTap",),
                          "detector": ("NightLights", "DaylightClock"),
                          "trapdoor": ("HatchEntrance",),
                          "water": ("CaneFarm", "GourdFarm"),
                          "bulb": ("JebDoor",),
                          "lectern": ("BookKey",),
                          "painting": ("PaintingDoor",),
                          "note": ("NoteSequencer",),
                          "crop": ("PistonHarvester", "WaterHarvestField"),
                          "rail": ("CartStation",),
                          "villager": ("TradingHall",),
                          "tnt": ("Bomber",),
                          "stream": ("ItemStream", "BubbleLift"),
                          "bubbles": ("BubbleLift", "BubbleElevator"),
                          "lava": ("ChickenCooker",),
                          "turf": ("ShearStation",),
                          "hive": ("HoneyStation",),
                          "sapling": ("TreeFarm",),
                          "bed": ("IronFarm",),
                          "portal": ("PortalGoldFarm",)})
        self.assertEqual({case.part for case in self.cases
                          if case.outcome == "pass"},
                         {"piston", "slime", "honey"})
        found = {"pushing": set(), "sticky": set()}
        for case in self.cases:
            if case.part == "piston" and case.outcome == "pass":
                for key, value in case.intent:
                    found[key].add(value)
        self.assertEqual(found, {"pushing": set(FACES),
                                 "sticky": {False, True}})

    def test_every_block_entity_a_rig_writes_is_a_contents_case(self):
        """The one block entity a motion rig writes, the chest that holds a
        piston back, is by value a case the contents corpus gives the
        game."""
        from fixtures import contents_cases
        corpus = {case.make() for case in contents_cases.BLOCK_ENTITY_CASES}
        written = [(case.id, part.contents) for case in self.cases
                   for part in case.circuit.parts
                   if part.contents is not None]
        self.assertEqual([case_id for case_id, _ in written],
                         ["part_piston_blocked_chest"])
        for case_id, contents in written:
            self.assertIn(contents, corpus, case_id)
        self.assertEqual([case.id for case in self.cases
                          if case.circuit.occupants], [])

    def test_the_part_rigs_are_the_hundred_and_forty_six_vendored(self):
        """``rigs.cases()`` is the 146 the game ran, by id, layout digest and
        scenario digest, in the vendored fixture's records."""
        records = {record.rule: record for record in sc.read_cases(
            os.path.join(_ROOT, "fixtures", "machines", "parts.json"))}
        cases = rigs.cases()
        self.assertEqual(len(cases), 146)
        self.assertEqual(sorted(case.id for case in cases), sorted(records))
        for case in cases:
            with self.subTest(case=case.id):
                record = records[case.id]
                self.assertEqual(record.pin, case.circuit.layout_digest())
                self.assertEqual(record.scenario,
                                 sc.compile_rig_steps(case.steps).digest())


#: The judge's sentence for a wake that changed other than it asked
#: (``tools/probe_machines.py``'s ``_wake_failure``).
WAKE_SENTENCE = re.compile(
    r"the wake changed (?P<count>\d+) cells"
    r"(?:, first \((?P<at>-?\d+, -?\d+, -?\d+)\) from (?P<was>\S+) "
    r"to (?P<now>\S+))?"
    r"(?:, where (?P<asked>\d+) were asked)?"
    r"(?:, and left \d+ scheduled ticks pending)?")

#: Each wake twin's deciding wake, by its place among the twin's wakes:
#: the quasi twin's second, after the first has found it at rest, and the
#: jammed twin's only one.
WAKE_DECIDES = {"part_piston_quasi_twin": 1, "part_piston_jammed_twin": 0}


class TableTests(unittest.TestCase):
    """The three hand tables, held to the rigs they describe."""

    @classmethod
    def setUpClass(cls):
        cls.by_id = {case.id: case for case in rigs.motion_cases()}

    def test_the_travels_name_each_rigs_poses_and_only_its_pistons(self):
        self.assertEqual(tuple(rigs.MOTION_TRAVELS), IDS)
        travels = empty = 0
        for case_id, poses in rigs.MOTION_TRAVELS.items():
            blocks = self.by_id[case_id].circuit.blocks
            for pose, seen in poses:
                if not seen:
                    empty += 1
                for cell, word in seen:
                    travels += 1
                    self.assertIn(word, sc.TRAVELS)
                    self.assertIn(blocks[cell].name,
                                  ("minecraft:piston", "minecraft:sticky_piston"),
                                  (case_id, pose, cell))
        self.assertEqual((travels, empty), (79, 7))

    def test_the_travels_written_out(self):
        out = ("out", (((0, 0, 0), "extend"),))
        back = ("back", (((0, 0, 0), "retract"),))
        written = {}
        for case_id in IDS[:24] + IDS[40:]:
            written[case_id] = (out, back)
        written.update({
            "part_piston_pushes_12": (out,),
            "part_piston_pushes_12_twin": (("out", ()),),
            "part_piston_blocked_obsidian": (("held", ()),),
            "part_piston_blocked_obsidian_twin": (("held", out[1]),),
            "part_piston_blocked_chest": (("held", ()),),
            "part_piston_blocked_chest_twin": (("held", out[1]),),
            "part_piston_quasi": (("armed", ()), ("moved", out[1])),
            "part_piston_quasi_twin": (("armed", ()), ("moved", ())),
            "part_piston_jammed": (("after", ()),),
            "part_piston_jammed_twin": (("after", out[1]),),
        })
        for case_id in IDS[30:36]:
            written[case_id] = (out,)
        self.assertEqual(dict(rigs.MOTION_TRAVELS), written)

    def test_the_held_travels_name_a_rig_and_a_cell_it_holds(self):
        self.assertEqual(dict(rigs.MOTION_HELD), {
            "part_piston_pushes_12_twin": ("limit", (13, 0, 0)),
            "part_piston_blocked_obsidian": ("start", (1, 0, 0)),
            "part_piston_blocked_chest": ("start", (1, 0, 0)),
            "part_piston_jammed": ("start", (1, 0, 0)),
        })
        for case_id, (reason, cell) in rigs.MOTION_HELD.items():
            with self.subTest(case=case_id):
                partner = (case_id[:-len("_twin")] if case_id.endswith("_twin")
                           else case_id + "_twin")
                self.assertIn(partner, self.by_id)
                self.assertNotIn(partner, rigs.MOTION_HELD)
                self.assertIn(reason, ("start", "blocked", "limit"))
                self.assertIn(cell, self.by_id[case_id].circuit.blocks)
                self.assertTrue(all(not seen for _, seen
                                    in rigs.MOTION_TRAVELS[case_id]),
                                "a held piston shows no travel")

    def test_each_twin_fails_at_a_step_its_rig_names_on_that_cell(self):
        twins = [case_id for case_id in IDS if case_id.endswith("_twin")]
        self.assertEqual(tuple(rigs.MOTION_TWIN_FAILS), tuple(twins))
        for case_id, (step, cell, found) in rigs.MOTION_TWIN_FAILS.items():
            with self.subTest(case=case_id):
                twin = self.by_id[case_id]
                rig = self.by_id[case_id[:-len("_twin")]]
                self.assertEqual([s[0] for s in twin.steps],
                                 [s[0] for s in rig.steps],
                                 "a twin takes its rig's steps")
                if step == "the wake":
                    self.assertIsNone(cell)
                    self._hold_wake(twin, found)
                    continue
                named = [s for s in twin.steps
                         if s[0] in ("expect", "block") and len(s) == 5
                         and s[4] == step]
                self.assertEqual(len(named), 1, "the step is named once")
                self.assertIn(step, [s[-1] for s in rig.steps
                                     if s[0] in ("expect", "block")
                                     and len(s) == 5])
                verb, at, asked = named[0][:3]
                self.assertEqual(at, cell)
                state = BlockState.parse(found)
                self.assertEqual(str(state.canonical()), found,
                                 "found as the judge words a state")
                if verb == "block":
                    self.assertNotEqual(state.name, asked)
                else:
                    self.assertNotEqual(
                        {key: state.canonical().properties.get(key)
                         for key in asked}, dict(asked))

    def _hold_wake(self, twin, found):
        """A wake twin's finding is the judge's sentence: the cells it
        changed against the ``wake n`` it asked, that wake the one
        :data:`WAKE_DECIDES` names among the twin's wakes, and a first
        cell changed, where it names one, a cell of the twin changing
        from the state it was laid in to another state of its block."""
        match = WAKE_SENTENCE.fullmatch(found)
        self.assertIsNotNone(match, f"not the judge's words: {found!r}")
        count = int(match["count"])
        if match["asked"] is not None:
            asked = int(match["asked"])
        else:
            # The judge says how many were asked wherever it changed none
            # or some were asked, so a sentence without it asked none.
            self.assertGreater(count, 0)
            asked = 0
        self.assertNotEqual(count, asked)
        wakes = [s[1] for s in twin.steps if s[0] == "wake"]
        self.assertEqual(wakes[WAKE_DECIDES[twin.id]], asked,
                         "the wake asked is the one the twin fails at")
        self.assertTrue(all(n == 0 for n in wakes[:WAKE_DECIDES[twin.id]]),
                        "every wake before it asks the rig at rest")
        if match["at"] is None:
            self.assertEqual(count, 0)
            return
        at = tuple(int(v) for v in match["at"].split(", "))
        laid = twin.circuit.blocks[at]
        was = BlockState.parse(match["was"])
        now = BlockState.parse(match["now"])
        self.assertEqual(was, laid.canonical())
        self.assertEqual(str(was.canonical()), match["was"])
        self.assertEqual(str(now.canonical()), match["now"])
        self.assertEqual(now.name, was.name)
        self.assertNotEqual(now, was)

    def test_each_wake_twin_fails_at_the_wake_its_rig_holds(self):
        """The rig of each wake twin asks the same wakes, so the wake the
        twin fails at is one its rig holds."""
        for case_id, index in WAKE_DECIDES.items():
            with self.subTest(case=case_id):
                self.assertEqual(rigs.MOTION_TWIN_FAILS[case_id][0],
                                 "the wake")
                twin = self.by_id[case_id]
                rig = self.by_id[case_id[:-len("_twin")]]
                self.assertEqual(
                    [s for s in twin.steps if s[0] == "wake"],
                    [s for s in rig.steps if s[0] == "wake"])
        self.assertEqual(
            sorted(WAKE_DECIDES),
            sorted(k for k, v in rigs.MOTION_TWIN_FAILS.items()
                   if v[0] == "the wake"))

    def test_the_twin_failures_written_out(self):
        air = "minecraft:air"
        written = {}
        for face, two in (("down", (0, -2, 0)), ("up", (0, 2, 0)),
                          ("north", (0, 0, -2)), ("south", (0, 0, 2)),
                          ("west", (-2, 0, 0)), ("east", (2, 0, 0))):
            written[f"part_piston_pushing_{face}_twin"] = ("pushed", two, air)
            one = tuple(v // 2 for v in two)
            written[f"part_sticky_pushing_{face}_twin"] = ("pulled", one, air)
        written.update({
            "part_piston_pushes_12_twin": (
                "went_out", (0, 0, 0),
                "minecraft:piston[extended=false,facing=east]"),
            "part_piston_blocked_obsidian_twin": (
                "held_back", (0, 0, 0),
                "minecraft:piston[extended=true,facing=east]"),
            "part_piston_blocked_chest_twin": (
                "held_back", (0, 0, 0),
                "minecraft:piston[extended=true,facing=east]"),
            "part_slime_carries_twin": ("carried", (2, 1, 0), air),
            "part_honey_carries_twin": ("carried", (2, 1, 0), air),
            "part_slime_leaves_honey_twin": ("left", (2, 1, 0),
                                             "minecraft:slime_block"),
            "part_piston_quasi_twin": (
                "the wake", None,
                "the wake changed 0 cells, where 3 were asked"),
            "part_piston_jammed_twin": (
                "the wake", None,
                "the wake changed 3 cells, first (0, 0, 0) from "
                "minecraft:piston[extended=false,facing=east] to "
                "minecraft:piston[extended=true,facing=east]"),
            "part_sticky_leaves_glazed_twin": ("left_out", (2, 0, 0), air),
            "part_sticky_pulls_piston_twin": ("pulled_piston", (1, 0, 0), air),
            "part_sticky_leaves_obsidian_twin": ("left_ahead", (2, 0, 0), air),
            "part_sticky_pull_blocked_twin": ("left_slime", (2, 0, 0), air),
            "part_sticky_pulls_nothing_twin": ("arm_gone", (1, 0, 0),
                                               "minecraft:calcite"),
        })
        self.assertEqual(dict(rigs.MOTION_TWIN_FAILS), written)

    def test_the_tables_are_read_only(self):
        for table in (rigs.MOTION_TRAVELS, rigs.MOTION_HELD,
                      rigs.MOTION_TWIN_FAILS):
            self.assertIsInstance(table, MappingProxyType)


if __name__ == "__main__":
    unittest.main()
