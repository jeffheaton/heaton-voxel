"""Write the redstone machines as schematic files, with a guide to them.

    python tools/make_machine_pack.py DIR            # the files and the guide
    python tools/make_machine_pack.py DIR --zip      # and DIR.zip beside it
    python tools/make_machine_pack.py --check        # paste each and read it

``heaton_voxel.craft`` builds its machines from Python. This writes them for
somebody who does not: one Sponge ``.schem`` a machine, which the Heaton
Voxel app imports, and ``Machines.html``, one page that says of each what it
does, how to work it, what to bring to it and how deep it sits in the
ground, beside a picture with its controls marked.

**What a file is.** The very layout the catalog's verdict was given for:
``Circuit.to_schematic`` at the verdicts' DataVersion, so a cell the machine
does not claim is a ``structure_void``, which a paste leaves as the world
has it, and a cell it keeps clear is air. The one file that holds more is
the iron farm's, whose three villagers and zombie its rule only makes room
for (``Stock``). A paste makes none of ``Builder.machine``'s checks of the
site, so the guide says in words what a writer would have refused.

**Which machines.** Every rule of the catalog is in :data:`PACK` or, with
why, in :data:`LEFT_OUT`; ``tests/test_machine_pack.py`` fails on a rule in
neither, and on a file no verdict of the game covers in all eight turns and
hands.

``--check`` pastes every file into a scratch world in each of the eight,
through ``import_schem`` as the app does -- by its low corner, its air laid
-- and reads the machine back with ``Circuit.verify``. It starts no game.
"""

from __future__ import annotations

import argparse
import html
import os
import shutil
import sys
import tempfile
import zipfile
from dataclasses import dataclass, field

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

from heaton_voxel.craft.build import machines  # noqa: E402
from heaton_voxel.craft.build.machines import catalog, proven  # noqa: E402
from heaton_voxel.craft.build.machines.alu import FUNCTIONS  # noqa: E402
from heaton_voxel.craft.build.machines.proof import (  # noqa: E402
    proof_of, unit_fillings)
from heaton_voxel.craft.geometry import Frame  # noqa: E402
from heaton_voxel.craft.render import ColorMap  # noqa: E402
from heaton_voxel.nbt import NBTError, TagIntArray  # noqa: E402
from heaton_voxel.schem import Schematic  # noqa: E402
from heaton_voxel.snbt import parse_snbt  # noqa: E402

#: The guide's file name.
GUIDE = "Machines.html"

#: The game the files are for, and its DataVersion: the verdicts' own.
GAME = proven.GAME_VERSION
DATA_VERSION = proven.DATA_VERSION

#: The catalog's rules, by name.
_RULES = {entry.rule: entry for entry in catalog.RULES}

#: The proof levels a file's layout may have. Both are the game's own run,
#: of the layout itself or of the tiling it is a longer row of.
GROUNDS = ("run", "tiled")

#: The eight ways a paste can lay a file, as the app turns one: degrees
#: clockwise seen from above, and whether it is flipped along x first.
TURNS = tuple((degrees, flipped) for flipped in (False, True)
              for degrees in (0, 90, 180, 270))


@dataclass(frozen=True)
class Entry:
    """One file: its name, the rule and what it is made with, and what the
    guide says -- ``does``, ``use``, and ``care``, what a builder's checks
    would have asked of the site or the owner has to keep."""

    title: str
    group: str
    rule: str
    does: str
    use: str
    care: str = ""
    #: What it is made with, over the options of the catalog's first sample.
    options: dict = field(default_factory=dict)
    #: False where a flipped copy works and reads backward.
    flips: bool = True
    #: True for one that hangs in the sky, where no ground takes its floor.
    hangs: bool = False

    @property
    def file(self) -> str:
        return f"{self.title}.schem"

    def made(self):
        """The rule, made as the catalog's first sample of it is but for
        this entry's options."""
        rule = catalog.rule_class(_RULES[self.rule])
        first = dict(_RULES[self.rule].samples[0])
        options = {name: getattr(rule, value.name)
                   if isinstance(value, catalog.Own) else value
                   for name, value in first.items()
                   if name not in self.options}
        return rule(**options, **self.options)

    def circuit(self):
        return self.made().circuit()


DOORS = "Doors and entrances"
ITEMS = "Moving and storing items"
CROPS = "Crop and tree farms"
ANIMALS = "Animals and villagers"
MOBS = "Mob farms"
RIDES = "Bridges, elevators and rides"
CLOCKS = "Lights and clocks"
LOGIC = "Logic and memory"
SHOWS = "Music and fireworks"
PARTS = "Small building blocks"

GROUPS = (DOORS, ITEMS, CROPS, ANIMALS, MOBS, RIDES, CLOCKS, LOGIC, SHOWS,
          PARTS)

_SKY = "It needs open sky straight above it."
_LEVER = "Pull the lever to shut it, and push it back to open it."
_FIELD_USE = (
    "Pull the lever and wait until nothing floats, push it back, pull it "
    "again to take the water up, and push it back. The chest fills over "
    "about two minutes. Then replant by hand.")
_FIELD_CARE = (
    f"{_SKY} Never leave it flooded: in a cold biome the water freezes and "
    f"the dispensers cannot take it back. Climb in by the glass step, and "
    f"do not jump on the bed, which tramples the farmland.")


PACK = (
    # -- doors and entrances ----------------------------------------------
    Entry("Piston door 2x2", DOORS, "PistonDoor",
          "A doorway two wide and two high that four sticky pistons shut.",
          f"It starts open. {_LEVER}"),
    Entry("Piston door 3x3", DOORS, "PistonDoor3",
          "A doorway three wide and three high that shuts flat.",
          f"It starts open. {_LEVER} It takes a little over half a second.",
          "Keep the honey block and the obsidian beside it as they are."),
    Entry("Piston door 4x4", DOORS, "PistonDoor4",
          "A doorway four wide and four high, sixteen pistons, buried "
          "machinery above and below.",
          f"It starts open. {_LEVER}",
          "The obsidian in the threshold and over the doorway has to stay: "
          "the slime and honey would drag any other block there."),
    Entry("Bookshelf door", DOORS, "HiddenDoor",
          "A gap in a wall of bookshelves, one wide and two high, that "
          "closes with more bookshelves.",
          f"It starts open. {_LEVER}"),
    Entry("Flush door with buttons", DOORS, "JebDoor",
          "A two by two door that leaves no trace in the wall, floor or "
          "ceiling when open.",
          "Press either button, one on each side, to shut it or open it. A "
          "press while it moves does nothing."),
    Entry("Vault door", DOORS, "VaultDoor",
          "Two layers of piston door in a thick wall. The inner layer shuts "
          "first and opens last.",
          f"It starts open. {_LEVER}"),
    Entry("Painting door", DOORS, "PaintingDoor",
          "A doorway hidden behind paintings on both sides. Nothing moves.",
          "Walk straight through the paintings.",
          "Break the wall around it and the paintings fall."),
    Entry("Book lock door", DOORS, "BookKey",
          "A bookshelf door that is open only while the book on the front "
          "lectern is at page 7 of 15.",
          "Turn the page of the front lectern. Page 7 opens the door and "
          "any other page shuts it.",
          "The second lectern, at the back, holds the key page. Wall it in, "
          "and leave its book where it is."),
    Entry("Item frame lock", DOORS, "CombinationLock",
          "Two item frames, a dial and a key, and a lamp that lights only "
          "when both items are turned the same way.",
          "Use an item in its frame to turn it one eighth. It starts with "
          "the two alike and the lamp lit.",
          "Hide the key's side behind a wall, and take the signal from the "
          "lamp."),
    Entry("Trapdoor hatch", DOORS, "HatchEntrance",
          "An iron trapdoor flush in the floor over a ladder.",
          "Pull the floor lever to open the hatch, and push it back to shut "
          "it.",
          "The ladder goes two blocks below the hatch. Dig the room it leads to."),

    # -- moving and storing items -----------------------------------------
    Entry("Item sorter, three kinds", ITEMS, "ItemSorter",
          "Sorts iron ingots, gold ingots and redstone into a chest each, "
          "and everything else into an overflow chest.",
          "Drop or hopper items into the open hopper at the start of the "
          "top line.",
          "Each filter hopper holds 41 of its kind and four renamed sticks, "
          "and the hopper under it holds one more. Leave them. To sort "
          "another item that stacks to 64, put that item in place of the 41 "
          "and the one, and keep the sticks. Empty the chests before they "
          "fill.",
          options={"items": machines.ItemSorter.SAMPLE}),
    Entry("Storage hall with minecart", ITEMS, "StorageHall",
          "A chest minecart carries a mixed load to the far end, is emptied "
          "into a three-kind sorter, and comes home by itself.",
          "Fill the cart, then press the button at the home end. It arrives "
          "with a small load in it to try. An empty cart stays at the far "
          "end until you press the button there.",
          "Leave what the filter hoppers hold, as with the item sorter.",
          options={"kinds": machines.ItemSorter.SAMPLE}),
    Entry("Unloading station", ITEMS, "UnloadStation",
          "A chest minecart runs down the line, is emptied into a chest, "
          "and comes home by itself.",
          "Fill the cart, then press the button at the home end. It arrives "
          "with a small load in it to try. An empty cart stays at the far "
          "end until you press the button there.",
          "Keep the chest from filling up, or the cart is not sent home.",
          options={"count": 3}),
    Entry("Minecart station", ITEMS, "CartStation",
          "A straight line between two stops with a minecart that waits at "
          "either.",
          "Get in and press the button beside the cart. It stops at the "
          "other end and stays there until its button is pressed.",
          options={"count": 3}),
    Entry("Hopper line", ITEMS, "HopperRun",
          "Five hoppers carry items around a corner into a chest.",
          "Put items in the first hopper."),
    Entry("Dropper elevator", ITEMS, "DropperElevator",
          "Lifts items nine blocks straight up into a chest.",
          "Put a stack in the bottom dropper, pull the lever, and push it "
          "back when the stack is up. A stack takes about 40 seconds.",
          "Reach the bottom dropper from the gap between the clock and the "
          "column. Keep other redstone two blocks away from the column.",
          options={"count": 3}),
    Entry("Bubble lift for items", ITEMS, "BubbleLift",
          "Floats items five blocks up a glass shaft and into a chest.",
          "Stand at the iron trapdoor, face it, and throw a stack in over "
          "it.",
          "Break the glass and the water runs out.", options={"rise": 5}),
    Entry("Water item stream", ITEMS, "ItemStream",
          "Water carries items down a glass channel, over two drops, into a "
          "chest.",
          "Drop items into the open cell at the top of the channel, from "
          "above.",
          "Break the glass and the water runs out.", options={"count": 3}),
    Entry("Furnace array", ITEMS, "SmelterArray",
          "Three furnaces in a row, with one line of hoppers that carries "
          "what they make to a chest.",
          "For each furnace, put raw iron, gold or copper in the hopper on "
          "top and coal in the hopper behind it, one coal for every eight.",
          "Put nothing in the top hoppers that a furnace cannot smelt: it "
          "sticks there and stops that furnace.", options={"count": 3}),
    Entry("Piston bolt", ITEMS, "PistonBolt",
          "Plain pistons throw a chest minecart eight blocks down a "
          "diagonal, faster than rails, onto a hopper.",
          "Pull the lever. It runs once. To send it again, push the lever "
          "back, break the used cart and place the file over itself.",
          options={"length": 8}),

    # -- crops and trees --------------------------------------------------
    Entry("Sugar cane farm", CROPS, "CaneFarm",
          "Cuts three columns of cane as they grow and stores it in a chest.",
          "Nothing to do. Empty the chest.",
          "Do not break the bottom cane of a column.", options={"count": 3}),
    Entry("Bamboo farm", CROPS, "BambooFarm",
          "Seven stalks of bamboo, cut all at once into a chest.",
          "When every stalk is two high, pull the lever and push it back.",
          "The lever is on top: climb onto the glass roof. Do not break the "
          "bottom of a stalk.", options={"count": 7}),
    Entry("Pumpkin farm", CROPS, "GourdFarm",
          "Three stems. Each pumpkin is cut as it grows and goes into a "
          "chest.",
          "Nothing to do. Empty the chest.",
          "A broken stem has to be replanted by hand.", options={"count": 3}),
    Entry("Melon farm", CROPS, "GourdFarm",
          "Three stems. Each melon is cut as it grows and goes into a chest.",
          "Nothing to do. Empty the chest.",
          "A broken stem has to be replanted by hand.", options={"count": 3, "gourd": "melon"}),
    Entry("Wheat field, water harvested", CROPS, "WaterHarvestField",
          "Sixty-four wheat, ripe, that a flood breaks and floats into a "
          "chest.", _FIELD_USE, _FIELD_CARE, options={"plant": "minecraft:wheat"}),
    Entry("Carrot field, water harvested", CROPS, "WaterHarvestField",
          "Sixty-four carrots, ripe, that a flood breaks and floats into a "
          "chest.", _FIELD_USE, _FIELD_CARE, options={"plant": "minecraft:carrots"}),
    Entry("Potato field, water harvested", CROPS, "WaterHarvestField",
          "Sixty-four potatoes, ripe, that a flood breaks and floats into a "
          "chest.", _FIELD_USE, _FIELD_CARE, options={"plant": "minecraft:potatoes"}),
    Entry("Nether wart harvester", CROPS, "PistonHarvester",
          "Fourteen nether wart in a row, cut by pistons into a chest.",
          "When it is ripe, pull the lever and push it back. Then replant: "
          "break the glass beside a plant, set wart on the soul sand and "
          "put the glass back.", options={"count": 14}),
    Entry("Birch tree farm", CROPS, "TreeFarm",
          "Pistons push each birch, as it grows, into a rack that holds "
          "three trunks.",
          "It comes with a sapling. When a tree has been felled, plant "
          "another birch sapling on the coarse dirt. Take the logs out of "
          "the rack from its open sides.",
          "Birch only. Put no other block within one of the trunk, and no "
          "flowers within three. If the rack fills, empty it, then break "
          "the standing trunk's lowest log and put a birch log back."),

    # -- animals and villagers --------------------------------------------
    Entry("Chicken cooker", ANIMALS, "ChickenCooker",
          "Hens lay, the eggs hatch, and the grown chickens become cooked "
          "chicken in a chest.",
          "Bring hens in from above, into the glass cell over the hopper. "
          "Or drop eggs in there. A chick takes twenty minutes to grow.",
          "The lava is real. Do not break the glass, and keep wood and "
          "leaves at least four blocks away."),
    Entry("Cow pen", ANIMALS, "CrammingPen",
          "A one-block glass pen. When it holds more than the game allows, "
          "a cow dies and its beef and leather go into a chest.",
          "Let cows in from above and breed them with wheat. The 25th "
          "starts it.",
          "Keep the top open."),
    Entry("Sheep shearing station", ANIMALS, "ShearStation",
          "Shears one sheep every time its wool grows back, into a chest.",
          "Bring one sheep in from above and take the lead off. White wool "
          "from a white sheep; dye it for another color.",
          "The dispenser holds one pair of shears, good for 238 fleeces. "
          "Add more, up to nine. It does nothing with the game rule "
          "mob_griefing off."),
    Entry("Honeycomb station", ANIMALS, "HoneyStation",
          "Cuts three honeycomb from the hive whenever it is full, into a "
          "chest, and angers no bee.",
          "The hive comes empty. Bring up to three bees, and plant flowers "
          "near it.",
          "Keep the hive's front clear. Bees stay in at night and in rain. "
          "The dispenser holds one pair of shears; add more, up to nine."),
    Entry("Villager trading hall", ANIMALS, "TradingHall",
          "Twelve villagers behind their workstations, one of each trade "
          "but the cleric.",
          "Walk along the row and trade over each workstation. They take "
          "their jobs a few seconds after you arrive.",
          "The game treats it as a village, so light the ground around it "
          "and expect zombies. If a villager never takes its job, break its "
          "workstation and put it back.", options={"professions": machines.TradingHall.TWELVE}),

    # -- mob farms --------------------------------------------------------
    Entry("Iron farm", MOBS, "IronFarm",
          "Three villagers, frightened by a zombie, call iron golems that "
          "water carries into lava. The iron goes into a chest.",
          "The villagers and the zombie come with it. Iron starts after the "
          "villagers' first night's sleep. Some days bring none.",
          "Overworld only, and never on peaceful. Keep it at least 64 "
          "blocks from any other bed, bell, workstation or villager. Leave "
          "the ground around it flat and clear, or golems stand there "
          "instead. The zombie and the lava are real."),
    Entry("Dark room mob tower", MOBS, "MobTower",
          "Two dark platforms where monsters appear. Water sweeps them off "
          "every 51 seconds, the fall kills them, and what they drop goes "
          "into a chest.",
          "Pull the lever on the roof and leave it on, then wait on the "
          "deck. Stay there: nearer nothing appears, and farther everything "
          "vanishes.",
          "Hang it in the sky, at least 128 blocks above any dark cave or "
          "forest, by typing a Y in the Place structure panel. Near the "
          "ground it gives almost nothing. You need your own way up to it. "
          "The monsters are real, and the deck is open at night.",
          hangs=True),
    Entry("Nether portal gold farm", MOBS, "PortalGoldFarm",
          "A sealed tower around a lit portal 21 blocks wide. Zombified "
          "piglins walk out, fall and die, and leave gold nuggets and "
          "rotten flesh in a chest.",
          "Stay within about 128 blocks of it. One comes about every three "
          "minutes. It never gives ingots.",
          "Overworld only, and never on peaceful. It does nothing with the "
          "game rule mob_griefing off. The portal is real: do not break in.",
          options={"width": 21}),

    # -- bridges, elevators and rides -------------------------------------
    Entry("Retractable bridge", RIDES, "RetractableBridge",
          "One block of walkway that rises into a gap and sinks again.",
          "Pull the lever to raise it, and push it back to lower it."),
    Entry("Piston elevator", RIDES, "PistonElevator",
          "A slime block engine that carries you between two floors, three "
          "blocks apart.",
          "Stand on the deck and press the button there. A button at each "
          "floor calls it. Wait for it to stop before pressing again.",
          "One side of the shaft is open at the upper floor. Build nothing "
          "against the shaft: slime drags what it touches.", options={"rise": 3}),
    Entry("Bubble elevator", RIDES, "BubbleElevator",
          "Two glass shafts of water. One carries you up five blocks and "
          "the other brings you down.",
          "Walk into the opening over the soul sand to go up, and the one "
          "over the magma block to come down. Hold sneak as you land.",
          "The landing at the top has no rail.", options={"rise": 5}),
    Entry("Flying machine", RIDES, "FlyingMachine",
          "A slime block engine that flies eight blocks between two docks "
          "and back.",
          "Use the lever at the dock where it stands. Each flip, on or off, "
          "sends it to the other dock.",
          "Keep the path and the blocks beside it empty: it pushes and "
          "drags what it meets, and can get stuck.", options={"distance": 8}),

    # -- lights and clocks ------------------------------------------------
    Entry("Automatic night lights", CLOCKS, "NightLights",
          "Five lamps around a daylight detector that come on by "
          "themselves at dusk.",
          "Nothing to do. They come on in storms too.", _SKY, options={"lamps": 5}),
    Entry("Hidden ceiling lights", CLOCKS, "SwitchedLights",
          "Four lamps in a ceiling with a lever on the wall, and the wiring "
          "out of sight above.",
          "Pull the lever."),
    Entry("Repeater clock", CLOCKS, "RepeaterClock",
          "A lamp that blinks steadily, once every 1.8 seconds.",
          "Pull the lever to start it, and push it back to stop it. Take "
          "the signal from the lamp.", options={"delays": (4, 4)}),
    Entry("Hopper clock", CLOCKS, "HopperClock",
          "A slower clock: two hoppers pass five nuggets back and forth, "
          "and a lamp blinks once every 4.2 seconds.",
          "Pull the lever to start it, and push it back to stop it. More "
          "nuggets make it slower.", options={"items": 5}),
    Entry("Dusk and dawn clock", CLOCKS, "DaylightClock",
          "A lamp that blinks once at dusk and once at dawn.",
          "Nothing to do. Take the signal from the lamp. Storms set it off "
          "too.", _SKY),

    # -- logic and memory -------------------------------------------------
    Entry("Button toggle", LOGIC, "TFlipFlop",
          "Turns a button into a switch: one press lights the lamp, the "
          "next puts it out.",
          "Press the button."),
    Entry("Memory cells", LOGIC, "MemoryArray",
          "Three lamps that each remember whether you last pressed set or "
          "reset.",
          "Each lamp has two buttons, one to light it and one to put it "
          "out.", options={"count": 3, "cell": "latch"}),
    Entry("RAM, four words", LOGIC, "Ram",
          "A memory that stores four numbers from 0 to 15.",
          "Two levers choose which of the four to show on the lamps. To "
          "store one, set the four data levers and press the button, then "
          "wait two seconds before touching a lever."),
    Entry("Calculator", LOGIC, "Calculator",
          "Adds two numbers from 0 to 15 and shows the answer on five "
          "lamps.",
          "Each row of four levers is one number, worth 8, 4, 2 and 1 from "
          "the left. The lamps are worth 16, 8, 4, 2 and 1, and settle in "
          "about three seconds.",
          "Turn it as you like, but do not flip it: it would read "
          "backward.", flips=False),
    Entry("Seven-segment display", LOGIC, "SevenSegment",
          "Shows a digit from 0 to 9 in lamps.",
          "The four levers are worth 8, 4, 2 and 1 from the left. Throw "
          "them one at a time, a second apart.",
          "Turn it as you like, but do not flip it: the digits would read "
          "backward.", flips=False),
    Entry("Arithmetic unit", LOGIC, "Alu",
          "Adds, subtracts, and combines two numbers from 0 to 255 bit by "
          "bit, on eight lamps.",
          "Each upper lever is a bit of the first number, and the lower "
          "lever to its right is the same bit of the second. Use the lower "
          "one from in front of the upper one. The four levers at the right "
          "end choose what it does, as the table below says; as built it "
          "adds. Set both numbers, wait seven seconds and read the lamps. "
          "The carry lamp lights when a sum passes 255, and for a "
          "subtraction unless the second number is the larger. The zero "
          "lamp is lit while the answer is 0.",
          "Turn it as you like, but do not flip it: the numbers would read "
          "backward.", options={"bits": 8}, flips=False),

    # -- music and fireworks ----------------------------------------------
    Entry("Note block tune", SHOWS, "NoteSequencer",
          "Plays a three-second tune on eleven note blocks.",
          "Pull the lever to play it. Push it back to get ready for the "
          "next time.",
          "Keep the space over every note block empty, or it is silent."),
    Entry("Firework show", SHOWS, "FireworkShow",
          "Ten dispensers fire five volleys of rockets in about two "
          "seconds.",
          "Pull the lever to fire it. Push it back to get ready for the "
          "next time. It holds sixteen shows.",
          "Open sky all the way up, over every dispenser. Watch from the "
          "lever: a burst hurts anything within five blocks."),

    # -- small building blocks --------------------------------------------
    Entry("Lamp and lever", PARTS, "LampSwitch",
          "A lever that lights a lamp at the far end of twenty blocks of "
          "wire, with a repeater to carry the signal.",
          "Pull the lever."),
    Entry("Observer light", PARTS, "ObserverTap",
          "An observer that blinks a lamp whenever the lever in front of it "
          "moves.",
          "Move the lever. The lamp blinks, and does not stay lit."),
)

#: The rules no file is written for, and why.
LEFT_OUT = {
    "Bomber": "It carries lit TNT, and where the blast lands has to be "
              "checked against the world first, which a paste cannot do.",
    "SpawnerGrinder": "It is built around a dungeon's own spawner and takes "
                      "the dungeon down first, so it has no meaning without "
                      "one.",
}

#: What :meth:`Stock.added` puts in the iron farm's pens.
_STOCK_TAGS = 'CanPickUpLoot:0b,PersistenceRequired:1b,Rotation:[0f,0f]'


class Stock:
    """The mobs a rule makes room for and never lays, put in its file."""

    @staticmethod
    def of(entry: Entry) -> tuple:
        """``((cell, entity type, SNBT), ...)`` for ``entry``, local cells;
        ``()`` for every rule but the iron farm."""
        if entry.rule != "IronFarm":
            return ()
        return tuple(
            (cell, kind, snbt) for cell, kind, snbt in entry.made().stock())

    @staticmethod
    def added(schematic: Schematic, entry: Entry) -> None:
        """Set ``entry``'s stock down in ``schematic``, each at the floor
        center of its cell, as a paste moves an entity: by its ``Pos``."""
        held = Stock.of(entry)
        ox, oy, oz = schematic.offset
        for k, ((a, u, o), kind, snbt) in enumerate(held):
            tag = parse_snbt(snbt)
            tag["id"] = kind
            x, y, z = a - ox, u + 1 - oy, o - oz
            tag["Pos"] = parse_snbt(f"[{x + 0.5}d,{y + 0.0}d,{z + 0.5}d]")
            tag["UUID"] = TagIntArray([1752592248, 1701604705, 1667760128,
                                       len(schematic.entities) + k + 1])
            schematic.entities.append(tag)


def rows_in_the_ground(circuit) -> int:
    """How many of the file's lowest layers go into the ground: 0 for a
    machine that stands on it, 1 where its floor course takes the ground's
    own top block."""
    return max(0, -circuit.bounds()[0][1])


def schematic_of(entry: Entry) -> Schematic:
    """``entry``'s file: the circuit's own schematic, with its stock."""
    schematic = entry.circuit().to_schematic(DATA_VERSION)
    Stock.added(schematic, entry)
    return schematic


# -- the proof ----------------------------------------------------------------

def frame_of(degrees: int, flipped: bool, origin=(0, 0, 0)) -> Frame:
    """The frame that lays what a schematic flipped along x (where
    ``flipped``) and then turned ``degrees`` clockwise holds."""
    facing = {0: "south", 90: "west", 180: "north", 270: "east"}[degrees]
    return Frame(origin, facing, mirrored=flipped)


def proofs(entry: Entry) -> dict:
    """The proof level of ``entry``'s layout in each of :data:`TURNS` it may
    be laid in, at a site no hash seam crosses."""
    circuit = entry.circuit()
    return {(degrees, flipped):
            _proof(_interior(circuit, degrees, flipped)).level
            for degrees, flipped in TURNS if entry.flips or not flipped}


def _interior(circuit, degrees: int, flipped: bool):
    """``circuit`` turned, its cells' box half way between two hash seams
    (``Vec3i.hashCode``, ``(y + 31 z) * 31 + x``, a seam each 2 ** 16)."""
    low, high = circuit.turned(frame_of(degrees, flipped)).box(volume=False)
    span = sum((b - a) * step for a, b, step in zip(low, high, (1, 31, 961)))
    z = (65536 - span) // 2 // 961 - low[2]
    return circuit.turned(frame_of(degrees, flipped, (0, 0, z)))


def _proof(placed):
    tiles = placed.tiles
    given = {} if tiles is None else dict(
        tiling=placed.tiling_digest(),
        placed_tiling=placed.placed_tiling_digest(),
        tiles=(tiles.count, unit_fillings(placed)))
    low, high = placed.box(volume=False)
    return proof_of(placed.layout_digest(), facing=placed.frame.facing,
                    mirrored=placed.frame.mirrored,
                    placed=placed.placed_digest(), reference=low,
                    size=tuple(b - a + 1 for a, b in zip(low, high)),
                    world_version=DATA_VERSION, **given)


# -- the pictures -------------------------------------------------------------

def _ports(circuit) -> tuple:
    return tuple(circuit.ports.values())


_HAND = (244, 132, 20)
_ITEMS_IN = (52, 120, 246)
_THIN = {"redstone_wire", "repeater", "comparator", "rail", "powered_rail",
         "activator_rail", "detector_rail"}
_CLEAR = {"glass", "water", "bubble_column", "nether_portal"}


def _box(name: str, props) -> tuple:
    """How a block is drawn: ``(x0, y0, z0, x1, y1, z1)`` in its cell."""
    bare = name.partition(":")[2]
    face = props.get("facing", "")
    if bare in _THIN:
        return (0.0, 0.0, 0.0, 1.0, 0.12, 1.0)
    if bare in ("lever", "redstone_torch", "redstone_wall_torch") or \
            bare.endswith("_button"):
        return (0.3, 0.1, 0.3, 0.7, 0.7, 0.7)
    if bare.endswith("_slab"):
        return ((0, 0.5, 0, 1, 1, 1) if props.get("type") == "top"
                else (0, 0, 0, 1, 0.5, 1))
    if bare.endswith("trapdoor"):
        return ((0, 0.82, 0, 1, 1, 1) if props.get("half") == "top"
                else (0, 0, 0, 1, 0.18, 1))
    if bare == "ladder" or bare.endswith("_wall_fan"):
        return {"south": (0, 0, 0, 1, 1, 0.18), "north": (0, 0, 0.82, 1, 1, 1),
                "east": (0, 0, 0, 0.18, 1, 1)}.get(face,
                                                   (0.82, 0, 0, 1, 1, 1))
    if bare == "nether_portal":
        return ((0, 0, 0.4, 1, 1, 0.6) if props.get("axis") == "x"
                else (0.4, 0, 0, 0.6, 1, 1))
    if bare in ("wheat", "carrots", "potatoes", "nether_wart", "sugar_cane",
                "bamboo", "birch_sapling", "pumpkin_stem", "melon_stem",
                "turtle_egg"):
        return (0.25, 0.0, 0.25, 0.75, 0.9, 0.75)
    if bare in ("chest", "daylight_detector", "lectern") or \
            bare.endswith("_bed"):
        return (0.06, 0.0, 0.06, 0.94,
                0.5 if bare.endswith(("_bed", "detector")) else 0.88, 0.94)
    return (0.0, 0.0, 0.0, 1.0, 1.0, 1.0)


def _whole(name: str, box) -> bool:
    return box == (0.0, 0.0, 0.0, 1.0, 1.0, 1.0) and \
        name.partition(":")[2] not in _CLEAR


#: Blocks drawn in a color of their own: on a map a hopper or a piston is
#: stone's gray, and a picture of a machine is made of telling them apart.
_DRAWN = {"hopper": (66, 70, 78), "piston": (176, 142, 92),
          "sticky_piston": (126, 160, 84), "observer": (92, 92, 104),
          "dispenser": (120, 112, 104), "dropper": (120, 112, 104),
          "furnace": (104, 96, 92), "bookshelf": (156, 112, 62),
          "note_block": (112, 70, 48), "repeater": (190, 120, 112),
          "comparator": (196, 160, 150), "redstone_lamp": (150, 92, 48),
          "smooth_stone": (196, 196, 200)}

#: The four corners a machine is looked at from, each by the turn that
#: brings it to the front: ``(x, z) -> (right, toward you)``.
_VIEWS = {
    "south-east": lambda x, z: (x, z), "north-west": lambda x, z: (-x, -z),
    "south-west": lambda x, z: (z, -x), "north-east": lambda x, z: (-z, x)}


def _turned_box(box, view: str) -> tuple:
    x0, y0, z0, x1, y1, z1 = (v - 0.5 if i % 3 != 1 else v
                              for i, v in enumerate(box))
    a, b = _VIEWS[view](x0, z0), _VIEWS[view](x1, z1)
    (r0, r1), (t0, t1) = sorted((a[0], b[0])), sorted((a[1], b[1]))
    return (r0 + 0.5, y0, t0 + 0.5, r1 + 0.5, y1, t1 + 0.5)


def picture(entry: Entry, *, width: int = 420) -> str:
    """``entry`` as an SVG drawing, looked at from above one corner: the one
    of the four that shows the most of what is worked by hand, those cells
    in orange and where items go in, in blue."""
    circuit = entry.circuit()
    marks = {}
    for port in _ports(circuit):
        if port.kind == "hand":
            marks[port.cell] = _HAND
        elif port.kind == "item_in":
            marks[port.cell] = _ITEMS_IN
    solid = {}
    for cell, state in circuit.blocks.items():
        box = _box(state.name, state.properties)
        solid[cell] = (state.name, box)
    extra = {cell: (0.12, 0.05, 0.12, 0.88, 0.8, 0.88)
             for cell in circuit.occupants if cell not in solid}
    best = max(_VIEWS, key=lambda view: (_shown(solid, marks, view),
                                         view == "south-east"))
    return _svg(solid, extra, marks, best, width)


def _seen(cell, view):
    x, y, z = cell
    right, toward = _VIEWS[view](x, z)
    return right, y, toward


def _shown(solid, marks, view) -> int:
    """How many marked cells a look from ``view``'s corner meets."""
    whole = {_seen(cell, view) for cell, (name, box) in solid.items()
             if _whole(name, box)}
    if not whole:
        return len(marks)
    reach = max(max(c) for c in whole) - min(min(c) for c in whole) + 2
    count = 0
    for cell in marks:
        r, y, t = _seen(cell, view)
        count += not any((r + k, y + k, t + k) in whole
                         for k in range(1, reach))
    return count


def _svg(solid, extra, marks, view, width) -> str:
    colors = ColorMap()
    cells = {}
    for cell, (name, box) in solid.items():
        cells[_seen(cell, view)] = (name, _turned_box(box, view),
                                    marks.get(cell))
    for cell, box in extra.items():
        cells[_seen(cell, view)] = ("", box, marks.get(cell))
    whole = {at for at, (name, box, _) in cells.items()
             if name and _whole(name, box)}
    reach = max(max(at) - min(at) for at in cells) if cells else 1
    reach = max(reach, max(max(at[i] for at in cells) - min(at[i] for at in cells)
                           for i in range(3))) + 2

    def flat(r, y, t):
        return ((r - t) * 0.866, (r + t) * 0.5 - y)

    faces = []
    for at in sorted(cells, key=lambda c: (c[0] + c[1] + c[2], c[1], c[0])):
        r, y, t = at
        if any((r + k, y + k, t + k) in whole for k in range(1, reach)):
            continue
        name, (r0, y0, t0, r1, y1, t1), mark = cells[at]
        color = mark or _DRAWN.get(name.partition(":")[2]) or (
            colors(name) if name else (196, 150, 118))
        clear = name.partition(":")[2] in _CLEAR and mark is None
        for shade, hidden, corners in (
                (1.0, y1 == 1.0 and (r, y + 1, t) in whole,
                 ((r0, y1, t0), (r1, y1, t0), (r1, y1, t1), (r0, y1, t1))),
                (0.82, t1 == 1.0 and (r, y, t + 1) in whole,
                 ((r0, y1, t1), (r1, y1, t1), (r1, y0, t1), (r0, y0, t1))),
                (0.64, r1 == 1.0 and (r + 1, y, t) in whole,
                 ((r1, y1, t0), (r1, y1, t1), (r1, y0, t1), (r1, y0, t0)))):
            if hidden:
                continue
            faces.append((tuple(int(c * shade) for c in color), clear,
                          [flat(r + a, y + b, t + c) for a, b, c in corners]))
    xs = [p[0] for _, _, points in faces for p in points]
    ys = [p[1] for _, _, points in faces for p in points]
    x0, y0 = min(xs), min(ys)
    span, tall = max(xs) - x0, max(ys) - y0
    scale = 1000 / max(span, tall)
    line = min(3.0, scale / 14)
    out = [f'<svg viewBox="-6 -6 {span * scale + 12:.0f} '
           f'{tall * scale + 12:.0f}" width="{width}" role="img" '
           f'stroke="#000" stroke-opacity=".28" stroke-width="{line:.1f}" '
           f'stroke-linejoin="round">']
    for color, clear, points in faces:
        path = " ".join(f"{(x - x0) * scale:.0f},{(y - y0) * scale:.0f}"
                        for x, y in points)
        fill = "#%02x%02x%02x" % color
        out.append(f'<polygon points="{path}" fill="{fill}"'
                   + (' fill-opacity=".35"' if clear else "") + "/>")
    out.append("</svg>")
    return "".join(out)


# -- the guide ----------------------------------------------------------------

_STYLE = """
:root{color-scheme:light dark;--ink:#1d2329;--soft:#5b6670;--page:#f6f5f1;
--card:#fff;--line:#dcdad2;--mark:#c4620a}
@media (prefers-color-scheme:dark){:root{--ink:#e8e6e0;--soft:#a3abb3;
--page:#16191c;--card:#1f2327;--line:#343a40;--mark:#f59a43}}
*{box-sizing:border-box}
body{margin:0;background:var(--page);color:var(--ink);
font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
main{max-width:1080px;margin:0 auto;padding:40px 20px 80px}
h1{font-size:34px;line-height:1.15;margin:0 0 8px}
h2{font-size:23px;margin:48px 0 12px;padding-top:12px;
border-top:1px solid var(--line)}
h3{font-size:18px;margin:0 0 4px}
p{margin:0 0 10px;max-width:70ch}
ol,ul{max-width:70ch;padding-left:22px}
li{margin:4px 0}
nav{display:flex;flex-wrap:wrap;gap:4px 18px;margin:20px 0}
a{color:var(--mark)}
article{display:grid;grid-template-columns:minmax(0,300px) minmax(0,1fr);
gap:24px;background:var(--card);border:1px solid var(--line);
border-radius:8px;padding:20px;margin:14px 0}
article svg{width:100%;height:auto;max-height:300px}
.facts{color:var(--soft);font-size:14px;margin-bottom:10px}
.facts b{color:var(--mark)}
.care{border-left:3px solid var(--mark);padding-left:12px}
.map{grid-column:1/-1;overflow-x:auto}
article .map svg{min-width:640px;max-height:none}
.map text{fill:var(--ink);font-size:14px}
.map .b{font-weight:600}
.map .m{text-anchor:middle}
.map .e{text-anchor:end}
.map text.k{fill:#412402}
.map .lamp{fill:#fac775;stroke:#854f0b}
.map .one{fill:#5dcaa5;stroke:#0f6e56}
.map .two{fill:#afa9ec;stroke:#534ab7}
.map .many{fill:var(--page);stroke:var(--mark)}
.map table{border-collapse:collapse;margin-top:12px}
.map th,.map td{padding:4px 18px 4px 0;text-align:left;
border-bottom:1px solid var(--line)}
code{font:14px ui-monospace,Menlo,Consolas,monospace}
@media (max-width:720px){article{grid-template-columns:1fr}}
"""


#: The arithmetic unit's function levers from its left, and its functions as
#: the guide's table lists them, by the rule's own names for them.
_LINES = ("sub", "and", "xor", "carry")
_FUNCTIONS = (("add", "Add"), ("subtract", "Subtract"), ("and", "AND"),
              ("or", "OR"), ("xor", "XOR"))


def controls(entry: Entry) -> str:
    """Where an arithmetic unit's levers and lamps are, and what each setting
    of its function levers does: drawn at the cells the rule gives them, from
    the front, where its lamps face you. Empty for every other machine, whose
    picture is enough."""
    if entry.rule != "Alu":
        return ""
    unit = entry.made()
    step, left = 14.6, 22.0

    def across(cell) -> float:
        return left + cell[0] * step

    out = ['<svg viewBox="0 0 1000 330" role="img"><title>Where its levers '
           'and lamps are</title>',
           '<text x="22" y="22" class="b">From the front</text>']

    def lamp(x: float, y: float, said: str) -> None:
        out.append(f'<circle cx="{x:.1f}" cy="{y}" r="17" class="lamp"/>'
                   f'<text x="{x:.1f}" y="{y + 5}" class="m k">{said}</text>')

    def lever(x: float, y: float, kind: str) -> None:
        out.append(f'<rect x="{x - 7:.1f}" y="{y - 9}" width="14" '
                   f'height="18" rx="3" class="{kind}"/>')

    for bit in range(unit.bits):
        lamp(across(unit.lamps[f"r{bit}"]), 64, str(1 << bit))
        lever(across(unit.levers[f"a{bit}"]), 104, "one")
        lever(across(unit.levers[f"b{bit}"]), 130, "two")
    for name, y in (("carry", 64), ("zero", 104)):
        x = across(unit.lamps[name])
        out.append(f'<circle cx="{x:.1f}" cy="{y}" r="12" class="lamp"/>'
                   f'<text x="{x + 18:.1f}" y="{y + 5}">{name}</text>')
    for name in _LINES:
        lever(across(unit.levers[name]), 117, "many")
    out += [f'<text x="{across(unit.levers["carry"]) + 7:.1f}" y="156" '
            f'class="e">function levers</text>',
            '<rect x="22" y="186" width="14" height="18" rx="3" '
            'class="one"/><text x="44" y="200">first number</text>',
            '<rect x="22" y="214" width="14" height="18" rx="3" '
            'class="two"/><text x="44" y="228">second number</text>',
            '<circle cx="29" cy="253" r="9" class="lamp"/>'
            '<text x="44" y="258">answer</text>',
            '<text x="520" y="186" class="b">The function levers, from '
            'above</text>']
    low = min(unit.levers[name][0] for name in _LINES)
    back = min(unit.levers[name][2] for name in _LINES)
    laid = FUNCTIONS["add"]
    for name in _LINES:
        x, _, z = unit.levers[name]
        x, y = 520 + (x - low) * 92, 200 + (z - back) * 50
        out.append(f'<rect x="{x}" y="{y}" width="84" height="42" rx="4" '
                   f'class="many"/><text x="{x + 42}" y="{y + 18}" '
                   f'class="m b">{name}</text><text x="{x + 42}" '
                   f'y="{y + 35}" class="m">'
                   f'{"on" if name in laid else "off"} as built</text>')
    out.append('<text x="750" y="316" class="m">you stand on this side'
               '</text></svg>')
    rows = "".join(
        f"<tr><th>{said}</th>" + "".join(
            f"<td>{'<b>on</b>' if name in FUNCTIONS[function] else 'off'}"
            f"</td>" for name in _LINES) + "</tr>"
        for function, said in _FUNCTIONS)
    heads = "".join(f"<th>{name}</th>" for name in _LINES)
    return (f'<div class="map">{"".join(out)}<table><tr><th></th>{heads}'
            f"</tr>{rows}</table></div>")


def _depth(rows: int, hangs: bool) -> str:
    if hangs:
        return "<b>Hangs in the sky</b>"
    if rows == 0:
        return "Stands on the ground"
    return (f"<b>Page Down {rows}&times;</b> "
            f"({'its floor replaces' if rows == 1 else 'it reaches into'} "
            f"the ground)")


def guide() -> str:
    """``Machines.html``: how to place a file, then every machine."""
    out = ["<!doctype html><html lang=\"en\"><meta charset=\"utf-8\">",
           "<meta name=\"viewport\" content=\"width=device-width\">",
           "<title>Heaton Voxel machines</title>",
           f"<style>{_STYLE}</style><main>",
           "<h1>Heaton Voxel machines</h1>",
           f"<p>{len(PACK)} working redstone machines for Minecraft Java "
           f"Edition {html.escape(GAME)}, ready to place with the Heaton "
           f"Voxel app. Each design was tested in Minecraft's own test "
           f"server, facing every way.</p>",
           "<h2 style=\"border:0;margin-top:28px\">Placing one</h2><ol>",
           "<li>Quit the world in Minecraft, and open it in Heaton "
           "Voxel.</li>",
           "<li>Choose <b>Import&hellip;</b> and pick the machine's "
           "file.</li>",
           "<li>Look at flat, solid ground and click to drop it there. Turn "
           "it with <b>Rotate left</b> and <b>Rotate right</b>.</li>",
           "<li>Press <b>Page Down</b> as many times as the machine's entry "
           "says. This matters: a machine left too high does not work.</li>",
           "<li>Leave <b>Include empty space</b> on, press Enter to place "
           "it, and save.</li></ol>",
           f"<p>The world has to be saved by Minecraft {html.escape(GAME)} "
           f"or later. The app keeps a backup of each file it changes, and "
           f"nothing is written until you save.</p>",
           "<p>Give each machine clear space of its own. Another lever, "
           "torch or wire within two blocks can switch it on.</p>",
           "<p>In the pictures, <b style=\"color:#f48414\">orange</b> is "
           "what you use by hand, and <b style=\"color:#3478f6\">blue</b> is "
           "where items go in.</p><nav>"]
    out += [f'<a href="#g{i}">{html.escape(group)}</a>'
            for i, group in enumerate(GROUPS)]
    out.append("</nav>")
    for i, group in enumerate(GROUPS):
        out.append(f'<h2 id="g{i}">{html.escape(group)}</h2>')
        for entry in (e for e in PACK if e.group == group):
            circuit = entry.circuit()
            schematic = schematic_of(entry)
            out.append(
                f"<article><div>{picture(entry)}</div><div>"
                f"<h3>{html.escape(entry.title)}</h3>"
                f"<p class=\"facts\">{schematic.width} &times; "
                f"{schematic.length} blocks, {schematic.height} high. "
                f"{_depth(rows_in_the_ground(circuit), entry.hangs)}.</p>"
                f"<p>{html.escape(entry.does)}</p>"
                f"<p>{html.escape(entry.use)}</p>"
                + (f"<p class=\"care\">{html.escape(entry.care)}</p>"
                   if entry.care else "") + f"</div>{controls(entry)}"
                "</article>")
    out.append("<h2>Not included</h2><ul>")
    out += [f"<li><b>{html.escape(_plain(rule))}.</b> {html.escape(why)} "
            f"The Python library builds it.</li>"
            for rule, why in LEFT_OUT.items()]
    out.append("</ul></main></html>")
    return "\n".join(out)


def _plain(rule: str) -> str:
    return {"Bomber": "TNT flying machine",
            "SpawnerGrinder": "Dungeon spawner farm"}[rule]


# -- writing and checking -----------------------------------------------------

def write(directory: str) -> list[str]:
    """Write every file and the guide into ``directory``, which must be new
    or empty; the paths written."""
    if os.path.isdir(directory) and os.listdir(directory):
        raise NBTError(f"{directory} is not empty: the pack is written into a "
                       f"new directory, so nothing there is mistaken for "
                       f"part of it")
    os.makedirs(directory, exist_ok=True)
    written = []
    for entry in PACK:
        path = os.path.join(directory, entry.file)
        schematic_of(entry).save(path)
        written.append(path)
    path = os.path.join(directory, GUIDE)
    with open(path, "w", encoding="utf-8") as out:
        out.write(guide())
    return written + [path]


def zipped(directory: str) -> str:
    """``directory`` as a zip beside it, one folder inside."""
    directory = os.path.abspath(directory)
    path, stem = directory + ".zip", os.path.basename(directory)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in sorted(os.listdir(directory)):
            archive.write(os.path.join(directory, name), f"{stem}/{name}")
    return path


def placed_by(entry: Entry, degrees: int, flipped: bool, corner):
    """The circuit a paste of ``entry``'s file lays with its box's low corner
    at ``corner``."""
    circuit = entry.circuit()
    trial = circuit.turned(frame_of(degrees, flipped))
    low = trial.box()[0]
    shift = tuple(c - at for c, at in zip(corner, low))
    return circuit.turned(frame_of(degrees, flipped, shift))


def pasted(save, entry: Entry, schematic, degrees: int, flipped: bool,
           corner) -> list:
    """Paste ``schematic`` as the app does and read the machine back: every
    finding ``Circuit.verify`` makes of it, at rest."""
    save.import_schem(schematic, corner, anchor="min", rotate=degrees,
                      flip="x" if flipped else None)
    return placed_by(entry, degrees, flipped, corner).verify(
        save, at_rest=True)


def check(out=print) -> int:
    """Paste every file in every turn into a scratch world; how many came
    back other than their rule."""
    from tests import machine_scene
    from heaton_voxel.world import MinecraftSave
    bad = 0
    with tempfile.TemporaryDirectory() as parent:
        master = os.path.join(parent, "master")
        machine_scene.build(master, DATA_VERSION)
        # Air past the scene's own ground, for a machine longer than it.
        save = MinecraftSave.load(master)
        files = [(entry, schematic_of(entry)) for entry in PACK]
        end = -5 + max(size for _, schematic in files
                       for size in schematic.size)
        save.create_chunks((-4, 0, -4), (end, 0, end))
        save.save()
        for entry, schematic in files:
            folder = os.path.join(parent, "pack")
            os.makedirs(folder, exist_ok=True)
            path = os.path.join(folder, entry.file)
            schematic.save(path)
            floor = machine_scene.FLOOR + 1 - rows_in_the_ground(
                entry.circuit())
            wrong = []
            for degrees, flipped in TURNS:
                world = os.path.join(parent, "world")
                shutil.copytree(master, world)
                found = pasted(MinecraftSave.load(world), entry,
                               Schematic.load(path), degrees, flipped,
                               (-4, floor, -4))
                if found:
                    wrong.append(f"{degrees}{' flipped' if flipped else ''}: "
                                 f"{found[0]}")
                shutil.rmtree(world)
            levels = proofs(entry)
            weak = {turn: level for turn, level in levels.items()
                    if level not in GROUNDS}
            if weak:
                wrong.append(f"no verdict at {weak}")
            bad += bool(wrong)
            out(f"{entry.title:32} {'/'.join(sorted(set(levels.values())))} "
                f"{'ok' if not wrong else wrong}")
    out(f"{len(PACK)} files, {bad} wrong")
    return bad


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0])
    parser.add_argument("directory", nargs="?",
                        help="a new directory for the files and the guide")
    parser.add_argument("--zip", action="store_true",
                        help="write DIRECTORY.zip beside it too")
    parser.add_argument("--check", action="store_true",
                        help="paste every file into a scratch world, every "
                             "way it turns, and read it back")
    args = parser.parse_args(argv)
    if args.directory is None and not args.check:
        parser.error("name a directory to write, or --check")
    try:
        if args.check and check():
            return 1
        if args.directory is not None:
            written = write(args.directory)
            print(f"wrote {len(written) - 1} machines and {GUIDE} to "
                  f"{args.directory}")
            if args.zip:
                path = zipped(args.directory)
                print(f"wrote {path}, {os.path.getsize(path):,} bytes")
    except (NBTError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
