"""The two tiers, held apart by a test rather than a promise.

``heaton_voxel`` proper is the deterministic editing library: one correct
answer per question, twin-ported to C#, gated by the conformance corpus.
``heaton_voxel.craft`` is the judged tier above it: palettes, roofs, road
mixes, block colors — game knowledge and taste, Python-only by policy.

The rules this file enforces are the ones that keep that split real:

* the dependency arrow points down and only down — no module below the
  line imports ``craft``;
* the top-level namespace re-exports nothing from ``craft``, so taste is
  always imported explicitly and visibly;
* the conformance corpus generator never touches ``craft``, because the
  corpus defines what the C# twin must reproduce and the judged tier is
  deliberately outside that contract.

Imports are read with ``ast``, not regex: prose mentions a module's name
in docstrings freely, and only an actual import is a violation.
"""

from __future__ import annotations

import ast
import importlib
import os
import re
import shutil
import subprocess
import sys
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _ROOT)

PACKAGE = os.path.join(_ROOT, "heaton_voxel")


def _imports_of(path: str) -> set[str]:
    """Every module name a file imports, absolute or relative."""
    with open(path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=path)
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            # Relative imports keep their dots so ".craft" and
            # "..craft.build" stay recognizable as craft-bound.
            found.add("." * node.level + (node.module or ""))
    return found


def _lower_tier_files() -> list[str]:
    """The deterministic library's modules — not its entry points.

    ``__main__.py`` and the ``cli.py`` files are consumers standing beside
    the tiers, like ``examples/`` and ``tools/``: PORTING.md already scopes
    them out of the twin contract, and the render subcommand is exactly a
    CLI reaching up into the judged tier on a user's behalf.
    """
    files = []
    for base, dirs, names in os.walk(PACKAGE):
        dirs[:] = [d for d in dirs if d not in ("craft", "__pycache__")]
        files.extend(os.path.join(base, n) for n in names
                     if n.endswith(".py")
                     and n not in ("__main__.py", "cli.py"))
    return sorted(files)


def _mentions_craft(module: str) -> bool:
    stripped = module.lstrip(".")
    return stripped == "craft" or stripped.startswith("craft.") \
        or "heaton_voxel.craft" in module


class TierBoundaryTests(unittest.TestCase):
    def test_the_arrow_points_down(self):
        """No deterministic module imports the judged tier."""
        offenders = {
            os.path.relpath(path, _ROOT): sorted(
                module for module in _imports_of(path)
                if _mentions_craft(module))
            for path in _lower_tier_files()
        }
        offenders = {path: found for path, found in offenders.items() if found}
        self.assertEqual(
            offenders, {},
            "the editing library must never import heaton_voxel.craft: "
            f"{offenders}")

    def test_top_level_reexports_no_taste(self):
        """``from heaton_voxel import Builder`` must stay impossible —
        the judged tier is imported explicitly or not at all. Not only
        ``craft.__all__``: most of the vocabulary lives in its modules
        (``geometry.line``, ``noise.cell_hash``, ``style.ROLES``), so the
        top level's own source must import nothing from craft, no top-level
        name may be an object craft defines, and no name any craft module
        exports may be the same object at the top level."""
        import importlib
        import pkgutil

        import heaton_voxel
        from heaton_voxel import craft

        for name in craft.__all__:
            self.assertFalse(
                hasattr(heaton_voxel, name),
                f"heaton_voxel re-exports {name!r} from craft")

        init = os.path.join(PACKAGE, "__init__.py")
        self.assertEqual(
            sorted(m for m in _imports_of(init) if _mentions_craft(m)), [],
            "heaton_voxel/__init__.py imports from the judged tier")

        for name, value in vars(heaton_voxel).items():
            if name == "craft" or name.startswith("__"):
                continue                  # the subpackage itself, once loaded
            home = getattr(value, "__module__", None)
            if isinstance(value, type(heaton_voxel)):
                home = value.__name__
            self.assertFalse(
                isinstance(home, str)
                and home.startswith("heaton_voxel.craft"),
                f"heaton_voxel.{name} is craft's ({home})")

        modules = [craft] + [
            importlib.import_module(info.name)
            for info in pkgutil.walk_packages(craft.__path__,
                                              "heaton_voxel.craft.")
            if not info.name.endswith(".cli")]
        for module in modules:
            for name in getattr(module, "__all__", ()):
                value = getattr(module, name)
                home = getattr(value, "__module__", None)
                lower = (isinstance(home, str)
                         and home.startswith("heaton_voxel.")
                         and not home.startswith("heaton_voxel.craft"))
                self.assertFalse(
                    getattr(heaton_voxel, name, None) is value and not lower,
                    f"heaton_voxel re-exports {name!r} from "
                    f"{module.__name__}")

    #: The lower tier's private names the judged tier imports, each by the
    #: craft file that imports it. They are not the lower tier's contract
    #: -- the C# twin has no such names, and a refactor below the line may
    #: move them -- so a new one is a choice to be made in review, here,
    #: and not by an import nobody notices.
    PRIVATE_DOORS = {
        ("connect", "_candidate"): {"craft/build/builder.py"},
        ("connect", "_derived_state"): {"craft/build/_common.py",
                                        "craft/build/machines/circuit.py"},
        ("place", "_cells_for"): {"craft/build/builder.py",
                                  "craft/build/furniture.py"},
        # The water a placement takes, read by a plan before its first
        # write as place_block reads it before its own.
        ("place", "_with_water"): {"craft/build/builder.py"},
    }

    def test_the_judged_tier_reaches_below_only_through_named_private_names(self):
        """The arrow points down, and through public names but for the ones
        :attr:`PRIVATE_DOORS` lists."""
        found: dict = {}
        craft_root = os.path.join(PACKAGE, "craft")
        for base, dirs, names in os.walk(craft_root):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for file in sorted(n for n in names if n.endswith(".py")):
                path = os.path.join(base, file)
                rel = os.path.relpath(path, PACKAGE).replace(os.sep, "/")
                package = rel.split("/")[:-1]
                with open(path, encoding="utf-8") as handle:
                    tree = ast.parse(handle.read(), filename=path)
                for node in ast.walk(tree):
                    if not isinstance(node, ast.ImportFrom):
                        continue
                    module = (node.module or "").split(".") if node.module else []
                    if node.level:
                        if node.level - 1 > len(package):
                            continue
                        target = package[:len(package) - node.level + 1] + module
                    elif module[:1] == ["heaton_voxel"]:
                        target = module[1:]
                    else:
                        continue
                    if not target or target[0] == "craft":
                        continue
                    for alias in node.names:
                        if alias.name.startswith("_"):
                            key = (".".join(target), alias.name)
                            found.setdefault(key, set()).add(rel)
        self.assertEqual(found, self.PRIVATE_DOORS,
                         "craft imports a private name of the lower tier "
                         "that PRIVATE_DOORS does not list: make it public, "
                         "or list it here on purpose")

    def test_corpus_generator_stays_below_the_line(self):
        """The conformance corpus defines what the C# twin must match;
        judged code is outside that contract by design."""
        generator = os.path.join(_ROOT, "fixtures", "make_conformance.py")
        craft_bound = sorted(
            module for module in _imports_of(generator)
            if _mentions_craft(module))
        self.assertEqual(
            craft_bound, [],
            f"make_conformance.py imports the judged tier: {craft_bound}")


class DownstreamApiTests(unittest.TestCase):
    """What the Unity app reads from the judged tier, held public.

    The app lives in a repo of its own and bakes its color tables and its
    block list out of ``craft`` with generators of its own, which its own
    tests hold to these public names and nothing private. This side holds
    the names to existing, so a rename here fails in this suite rather
    than the next time somebody regenerates the app's tables.
    """

    NAMES = {
        "heaton_voxel.craft.colors": (
            "block_palette", "block_heuristics", "WOOD_SPECIES",
            "WOOD_FALLBACK", "BLOCK_UNKNOWN", "biome_palette",
            "biome_heuristics", "BIOME_UNKNOWN", "BIOME_COLORS"),
        "heaton_voxel.craft.biomes": ("FREEZING_BIOMES", "client_biomes", "color_for"),
        "heaton_voxel.craft.blockinfo": ("cut_shapes",),
        "heaton_voxel.craft.block_registry": (
            "BLOCK_IDS", "properties_of", "GAME_VERSION", "DATA_VERSION"),
        "heaton_voxel.craft.item_registry": (
            "ITEM_IDS", "VERSIONS", "DATA_VERSION", "GAME_VERSION", "max_stack_size"),
        "heaton_voxel.block_defaults": ("default_properties",),
    }

    def test_the_names_the_app_reads_exist(self):
        """Every name the app's generators read is there, and listed in its
        module's ``__all__`` wherever the module keeps one."""
        for module_name, names in self.NAMES.items():
            module = importlib.import_module(module_name)
            exported = getattr(module, "__all__", None)
            for name in names:
                with self.subTest(name=f"{module_name}.{name}"):
                    self.assertTrue(hasattr(module, name),
                                    f"{module_name} has no {name}")
                    if exported is not None:
                        self.assertIn(name, exported)

    def test_the_color_tables_are_a_leaf(self):
        """``craft.colors`` imports nothing from the package, so render can
        stand on it and an app can vendor it whole."""
        path = os.path.join(PACKAGE, "craft", "colors.py")
        inward = sorted(module for module in _imports_of(path)
                        if module.startswith(".")
                        or module.split(".")[0] == "heaton_voxel")
        self.assertEqual(inward, [], "craft/colors.py imports the package")


def _imported_names(path: str) -> list[str]:
    """The names a file's top-level imports bind, in order, but
    ``__future__``'s: ``from .x import a as b`` binds ``b``, ``import a.b``
    binds ``a``, and a star import binds ``*``, which no ``__all__`` lists."""
    with open(path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=path)
    found: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.ImportFrom) and node.module != "__future__":
            found.extend(alias.asname or alias.name for alias in node.names)
        elif isinstance(node, ast.Import):
            found.extend(alias.asname or alias.name.split(".")[0]
                         for alias in node.names)
    return found


class ExportTests(unittest.TestCase):
    """What a package lists in ``__all__``, held to what it imports and to
    the module each name comes from.

    ``craft/__init__.py`` imported ``render_elevation`` and listed it in
    neither ``__all__``, its own or ``render.py``'s: a name a session could
    import, missing from ``import *`` and from any listing read off
    ``__all__``, with nothing to say so.
    :meth:`TierBoundaryTests.test_top_level_reexports_no_taste` reads each
    name ``__all__`` lists, so it fails on a name listed and not there,
    never on one there and not listed, and never on one dropped from both.
    So a package whose ``__init__`` gathers its modules' names imports
    exactly the names its ``__all__`` lists, and each name :attr:`NAMES`
    gives is listed by its package and is the very object its module
    defines.
    """

    #: Names held one by one, each by the module that defines it, as
    #: :class:`DownstreamApiTests` holds the app's: the contents values and
    #: the item refusal, the elevation picture, the item route, the kinds a
    #: net carries, the tiles a circuit declares, the six rules of the core
    #: set's lighting and clocks, the rules of its doors and lock and those
    #: of its smelter and farms, and the flying machine, the flight it
    #: declares and the display of its fourth group, each from the module
    #: the catalog names for it. Only a list finds a name
    #: dropped from a package whole, its import and its listing both.
    NAMES = {
        "heaton_voxel.craft": {
            "Contents": "heaton_voxel.craft.contents",
            "Occupant": "heaton_voxel.craft.contents",
            "Stack": "heaton_voxel.craft.contents",
            "IllegalItem": "heaton_voxel.craft.errors",
            "render_elevation": "heaton_voxel.craft.render",
        },
        "heaton_voxel.craft.render": {
            "render_elevation": "heaton_voxel.craft.render",
        },
        "heaton_voxel.craft.build.machines": {
            "CaneFarm": "heaton_voxel.craft.build.machines.canes",
            "CombinationLock": "heaton_voxel.craft.build.machines.locks",
            "DaylightClock": "heaton_voxel.craft.build.machines.timing",
            "Flight": "heaton_voxel.craft.build.machines.circuit",
            "FlyingMachine": "heaton_voxel.craft.build.machines.flying",
            "GourdFarm": "heaton_voxel.craft.build.machines.gourds",
            "HatchEntrance": "heaton_voxel.craft.build.machines.hatches",
            "HiddenDoor": "heaton_voxel.craft.build.machines.hidden",
            "HopperClock": "heaton_voxel.craft.build.machines.itemways",
            "HopperRun": "heaton_voxel.craft.build.machines.itemways",
            "NET_KINDS": "heaton_voxel.craft.build.machines.circuit",
            "NightLights": "heaton_voxel.craft.build.machines.amenities",
            "ObserverTap": "heaton_voxel.craft.build.machines.sensors",
            "PistonDoor3": "heaton_voxel.craft.build.machines.door3",
            "RepeaterClock": "heaton_voxel.craft.build.machines.timing",
            "RetractableBridge": "heaton_voxel.craft.build.machines.pistons",
            "SevenSegment": "heaton_voxel.craft.build.machines.displays",
            "SmelterArray": "heaton_voxel.craft.build.machines.smelters",
            "Stroke": "heaton_voxel.craft.build.machines.circuit",
            "SwitchedLights": "heaton_voxel.craft.build.machines.amenities",
            "Tiles": "heaton_voxel.craft.build.machines.circuit",
        },
    }

    #: The packages whose ``__init__`` gathers its modules' names and lists
    #: every one it imports. ``craft.build``'s is not one: it also imports
    #: names it does not list, its modules' private helpers among them.
    GATHERING = ("heaton_voxel.craft", "heaton_voxel.craft.build.machines")

    def test_each_name_is_listed_and_is_the_object_its_module_defines(self):
        for package_name, names in self.NAMES.items():
            package = importlib.import_module(package_name)
            for name, home in names.items():
                with self.subTest(name=f"{package_name}.{name}"):
                    self.assertIn(name, package.__all__,
                                  f"{package_name}'s __all__ leaves {name} out")
                    module = importlib.import_module(home)
                    self.assertTrue(hasattr(module, name),
                                    f"{home} has no {name}")
                    value = getattr(module, name)
                    self.assertIs(getattr(package, name, None), value,
                                  f"{package_name}.{name} is not {home}'s")
                    listed = getattr(module, "__all__", None)
                    if listed is not None:
                        self.assertIn(name, listed,
                                      f"{home}'s __all__ leaves {name} out")
                    # A class or a function records the module that defined
                    # it; a constant records none, and the identity above,
                    # with its module's own __all__, stands for it.
                    if hasattr(value, "__qualname__"):
                        self.assertEqual(value.__module__, home,
                                         f"{name} is defined in "
                                         f"{value.__module__}, not {home}")

    def test_a_gathering_package_imports_exactly_the_names_it_lists(self):
        for package_name in self.GATHERING:
            package = importlib.import_module(package_name)
            listed = list(package.__all__)
            imported = set(_imported_names(package.__file__))
            with self.subTest(package=package_name):
                self.assertEqual(
                    sorted({name for name in listed if listed.count(name) > 1}),
                    [], f"{package_name}'s __all__ lists a name twice")
                self.assertEqual(
                    sorted(imported - set(listed)), [],
                    f"{package_name} imports names its __all__ leaves out")
                self.assertEqual(
                    sorted(set(listed) - imported), [],
                    f"{package_name}'s __all__ lists names it does not import")



def _absolute(module: str, package: str) -> str:
    """``module`` as :func:`_imports_of` gives it, resolved against the
    dotted ``package`` of the file that imports it."""
    level = len(module) - len(module.lstrip("."))
    if not level:
        return module
    parts = package.split(".")
    rest = module[level:]
    return ".".join(parts[:len(parts) - level + 1] + ([rest] if rest else []))


class MachineImportTests(unittest.TestCase):
    """The machine program's import rules. The Builder imports the machine
    writer, so a machine module that imported the Builder -- or the build
    package, which imports it -- would be a cycle; and the layout text and
    the generated verdict table are leaves, so every part of the program
    can read them."""

    DOTTED = "heaton_voxel.craft.build.machines"
    FOLDER = os.path.join(PACKAGE, "craft", "build", "machines")

    def imports(self, name: str) -> set[str]:
        return {_absolute(module, self.DOTTED)
                for module in _imports_of(os.path.join(self.FOLDER, name))}

    def imported(self, name: str) -> set[str]:
        """Every module a file imports and every name it imports from one,
        resolved: ``from ... import survey`` gives ``heaton_voxel.craft``
        and ``heaton_voxel.craft.survey``, where :meth:`imports` keeps the
        module alone and would let the second through."""
        path = os.path.join(self.FOLDER, name)
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), filename=path)
        found: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                module = _absolute("." * node.level + (node.module or ""),
                                   self.DOTTED)
                found.add(module)
                found.update(f"{module}.{alias.name}" for alias in node.names)
        return found

    def test_no_machine_module_imports_the_builder(self):
        barred = ("heaton_voxel.craft.build", "heaton_voxel.craft.build.builder")
        offenders = {}
        for name in sorted(os.listdir(self.FOLDER)):
            if name.endswith(".py"):
                found = sorted(m for m in self.imported(name)
                               if m in barred or m.startswith(barred[1] + "."))
                if found:
                    offenders[name] = found
        self.assertEqual(offenders, {}, "a machine module imports the Builder")

    def test_the_layout_text_and_the_verdict_table_are_leaves(self):
        self.assertLessEqual(self.imports("layout.py"),
                             {"__future__", "functools", "hashlib",
                              "heaton_voxel.blocks", "heaton_voxel.nbt",
                              "heaton_voxel.schem.structure"})
        self.assertLessEqual(self.imports("proven.py"), {"__future__", "typing"})

    def test_the_scenarios_and_verdicts_stand_apart_from_the_world_checks(self):
        barred = ("heaton_voxel.craft.build.builder",
                  "heaton_voxel.craft.build._common",
                  "heaton_voxel.craft.survey", "heaton_voxel.craft.redstone",
                  "heaton_voxel.craft.motion")
        for name in ("scenario.py", "proven.py"):
            found = sorted(m for m in self.imported(name) if m.startswith(barred))
            self.assertEqual(found, [], f"{name} reaches the world checks")


class SignalModelImportTests(unittest.TestCase):
    """_plan <- redstone <- motion <- survey: the signal model stands below
    survey, and the plan reader below both."""

    ALLOWED = {
        "craft/_plan.py": {"..blocks", "..block_defaults", "..nbt",
                           ".block_facts", ".block_registry", ".errors",
                           # STRUCTURE_VOID, the one constant for the void
                           # an overlay refuses
                           "..schem.structure",
                           # loads_as reads RENAMED from it at first use,
                           # inside the function (_loaded)
                           ".blockinfo",
                           # the plan-entry leaf it re-exports (as_state,
                           # read_overlay, refuse_many), which geometry and
                           # blockinfo read without the rest of _plan
                           "._plan_entry",
                           # stored_items reads each stack's item and stack
                           # size from the generated item registry, at
                           # first use, inside the function
                           ".item_registry"},
        "craft/_plan_entry.py": {"..blocks"},
        "craft/redstone.py": {"..blocks", "..nbt", "._plan", ".block_facts",
                              ".block_registry", ".errors"},
    }

    def test_the_signal_model_imports_only_what_stands_below_it(self):
        for rel, allowed in self.ALLOWED.items():
            found = {m for m in _imports_of(os.path.join(PACKAGE, rel))
                     if m.startswith(".")}
            self.assertLessEqual(found, allowed, rel)

    #: What ``craft/motion.py`` may import: the signal model, which holds
    #: the ported bodies its public names answer by, and what stands below
    #: that. Never ``survey``, which stands above it.
    MOTION = frozenset({"..blocks", "..nbt", "._plan", ".block_facts",
                        ".block_registry", ".errors", ".redstone"})

    def test_the_motion_model_imports_only_what_stands_below_it(self):
        """Every module of the package it imports, by a relative name or
        an absolute one, is one of ``MOTION``, each named whole: ``from .
        import survey`` reads as ``.`` and ``import
        heaton_voxel.craft.survey`` by its full name, and neither is
        listed, so each import is written ``from .module import name``.
        The module must be there: a rule over a file that is not there
        checks nothing, so a motion model renamed or moved fails by name."""
        path = _present(self, "motion.py")
        self.assertLessEqual(_inward(path), self.MOTION, "craft/motion.py")


def _present(test, *parts) -> str:
    """The path of a craft module, failing the test where there is none: an
    import rule over a module that is not there checks nothing, so a module
    renamed or moved must fail by name rather than drop out of the rule."""
    path = os.path.join(PACKAGE, "craft", *parts)
    test.assertTrue(os.path.exists(path),
                    f"{os.path.relpath(path, _ROOT)} does not exist: an import "
                    f"rule names it")
    return path


def _imports_at_import(path: str) -> set[str]:
    """Every module name a file imports when it is itself imported. An
    import inside a function waits for the call; every other runs with the
    module, under a module-level ``if`` or ``try`` or in a class body as
    much as at the top."""
    with open(path, encoding="utf-8") as handle:
        tree = ast.parse(handle.read(), filename=path)
    found: set[str] = set()
    pending: list[ast.AST] = [tree]
    while pending:
        for node in ast.iter_child_nodes(pending.pop()):
            if isinstance(node, ast.Import):
                found.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                found.add("." * node.level + (node.module or ""))
            elif not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                pending.append(node)
    return found


def _inward(path: str, *, at_import: bool = False) -> set[str]:
    """The package's own modules a file imports, relative or absolute; with
    ``at_import``, only those it imports when it is itself imported."""
    found = _imports_at_import(path) if at_import else _imports_of(path)
    return {module for module in found
            if module.startswith(".") or module.split(".")[0] == "heaton_voxel"}


class ItemImportTests(unittest.TestCase):
    """The item registry is a leaf, as the color tables are, and the item
    checks stand on it, the block registry and the refusals alone, so the
    contents values, the writer and the scenarios all read them without a
    cycle."""

    def test_the_item_registry_is_a_leaf(self):
        path = _present(self, "item_registry.py")
        self.assertLessEqual(_imports_of(path), {"__future__"})

    def test_the_item_checks_stand_on_the_registries_alone(self):
        path = _present(self, "iteminfo.py")
        self.assertLessEqual(_inward(path), {".block_registry", ".errors",
                                             ".item_registry"})


class ContentsImportTests(unittest.TestCase):
    """What a block or an entity holds is a value with no world in it,
    below the build package: it reads the game's container arithmetic from
    the static model (``craft.redstone``), the generated tables and the item
    checks, and nothing of ``craft.build``, so the parts, the writer and the
    scenarios all import it. A value holds an id the registry holds without
    calling the item checks, and imports them inside the function that
    refuses any other, so the values stand on the generated registry alone
    when they are imported. The generated contents table is a leaf over
    the SNBT reader."""

    #: What ``contents.py`` imports when it is imported: all it may import
    #: but the item checks.
    AT_IMPORT = frozenset({"..nbt", "..snbt", "..blocks", ".errors",
                           ".block_facts", ".block_registry", ".item_registry",
                           ".contents_facts", ".redstone"})

    def test_the_contents_values_import_only_what_stands_below_them(self):
        path = _present(self, "contents.py")
        self.assertLessEqual(_inward(path), self.AT_IMPORT | {".iteminfo"})
        self.assertLessEqual(
            _inward(path, at_import=True), self.AT_IMPORT,
            "contents.py imports the item checks when it is imported, not "
            "inside the function that refuses")

    def test_the_contents_table_is_a_leaf(self):
        path = _present(self, "contents_facts.py")
        self.assertLessEqual(_inward(path), {"..snbt", "..nbt"})


class PackagingTests(unittest.TestCase):
    """A package that is not shipped, or not committed, exists only here.

    Splitting ``craft/build.py`` into a package found both at once: the
    package list in ``pyproject.toml`` is written by hand, so an installed
    heaton-voxel would have had no ``craft.build``, and ``.gitignore``'s
    ``build/`` -- meant for packaging output -- ignored every directory
    of that name, so a clone would have had none either. Every test still
    passed, here, where the files were.
    """

    def _packages(self) -> list[str]:
        found = []
        for base, dirs, names in os.walk(PACKAGE):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            if "__init__.py" in names:
                found.append(os.path.relpath(base, _ROOT).replace(os.sep, "."))
        return sorted(found)

    def test_every_package_is_in_the_package_list(self):
        with open(os.path.join(_ROOT, "pyproject.toml"), encoding="utf-8") as f:
            text = f.read()
        listed = re.search(r"^packages\s*=\s*\[(.*?)\]", text, re.S | re.M)
        self.assertIsNotNone(listed, "pyproject.toml lists no packages")
        listed = set(re.findall(r'"([^"]+)"', listed.group(1)))
        missing = [p for p in self._packages() if p not in listed]
        self.assertEqual(missing, [], "packages an install would leave out")

    def test_heaton_voxel_is_the_whole_command_line(self):
        """``heaton-voxel`` once ran the ``world`` command alone, while the
        README taught ``render``, ``schem``, ``audit`` and the rest through
        ``python -m heaton_voxel``: an install put the narrowest of them on
        PATH under the package's own name. Each script must also name a
        function that is there, which nothing short of an install checks.
        """
        with open(os.path.join(_ROOT, "pyproject.toml"), encoding="utf-8") as f:
            text = f.read()
        table = re.search(r"^\[project\.scripts\]\n(.*?)(?=^\[|\Z)", text, re.S | re.M)
        self.assertIsNotNone(table, "pyproject.toml declares no scripts")
        scripts = dict(re.findall(r'^([\w-]+)\s*=\s*"([^"]+)"', table.group(1), re.M))
        self.assertEqual(scripts.get("heaton-voxel"), "heaton_voxel.__main__:main")
        for name, target in scripts.items():
            module, _, attr = target.partition(":")
            with self.subTest(script=name):
                found = getattr(importlib.import_module(module), attr, None)
                self.assertTrue(callable(found), f"{name} names {target}, which is not there")

    def test_the_two_packages_are_one_release(self):
        """The twins ship as ``heaton-voxel`` on PyPI and ``HeatonVoxel`` on
        NuGet, and the corpus makes them one library, so they carry one
        version. The C# one was once unset, which packs as 1.0.0 beside a
        Python 0.1.0. The two version files a running program reads --
        ``heaton_voxel/version.py`` (``__version__``) and its twin
        ``Version.cs`` -- are the third and fourth copies, and move with
        them: the build workflows stamp a date and a build number into
        them, never a version.
        """
        def read(*parts, pattern):
            with open(os.path.join(_ROOT, *parts), encoding="utf-8") as f:
                found = re.search(pattern, f.read(), re.M)
            self.assertIsNotNone(found, f"{'/'.join(parts)} carries no version")
            return found.group(1)

        python = read("pyproject.toml", pattern=r'^version\s*=\s*"([^"]+)"')
        csharp = read("csharp", "HeatonVoxel", "HeatonVoxel.csproj",
                      pattern=r"<Version>([^<]+)</Version>")
        runtime = read("heaton_voxel", "version.py",
                       pattern=r'^VERSION\s*=\s*"([^"]+)"')
        twin = read("csharp", "HeatonVoxel", "Version.cs",
                    pattern=r'const string Version = "([^"]+)";')
        self.assertEqual(csharp, python)
        self.assertEqual(runtime, python)
        self.assertEqual(twin, python)
        import heaton_voxel
        self.assertEqual(heaton_voxel.__version__, python)

    def test_the_types_ship_and_the_whole_lower_tier_is_checked(self):
        """``py.typed`` is what makes a caller's type checker read the
        annotations at all, and only an install carries it, so it must be in
        the package data the wheel is built from. What it vouches for is the
        deterministic tier, which ``[tool.mypy]`` checks clean: a module of
        that tier left off its list would ship annotations nobody checked.
        """
        self.assertTrue(os.path.isfile(os.path.join(PACKAGE, "py.typed")))
        with open(os.path.join(_ROOT, "pyproject.toml"), encoding="utf-8") as f:
            text = f.read()
        data = re.search(r"^\[tool\.setuptools\.package-data\]\n(.*?)(?=^\[|\Z)",
                         text, re.S | re.M)
        self.assertIsNotNone(data, "pyproject.toml ships no package data")
        self.assertRegex(data.group(1), r'^heaton_voxel\s*=\s*\[[^]]*"py\.typed"', )
        table = re.search(r"^\[tool\.mypy\]\n(.*?)(?=^\[|\Z)", text, re.S | re.M)
        self.assertIsNotNone(table, "pyproject.toml has no [tool.mypy]")
        listed = re.findall(r'"(heaton_voxel[^"]*)"', table.group(1))
        lower = []
        for base, dirs, names in os.walk(PACKAGE):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", "craft")]
            lower += [os.path.relpath(os.path.join(base, n), _ROOT).replace(os.sep, "/")
                      for n in names if n.endswith(".py")]
        unchecked = [path for path in sorted(lower)
                     if not any(path == entry or path.startswith(entry + "/")
                                for entry in listed)]
        self.assertEqual(unchecked, [], "lower-tier modules mypy does not check")

    def test_no_source_file_is_ignored(self):
        if shutil.which("git") is None or not os.path.isdir(os.path.join(_ROOT, ".git")):
            self.skipTest("not a git checkout")
        sources = []
        for base, dirs, names in os.walk(PACKAGE):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            sources += [os.path.relpath(os.path.join(base, n), _ROOT)
                        for n in names if n.endswith(".py")]
        run = subprocess.run(["git", "check-ignore", "--no-index", *sorted(sources)],
                             cwd=_ROOT, capture_output=True, text=True)
        self.assertEqual(run.stdout.split(), [],
                         "source files .gitignore keeps out of every clone")


if __name__ == "__main__":
    unittest.main(verbosity=2)
