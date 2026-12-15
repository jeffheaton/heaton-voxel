"""A dropper's pass in the item routes (``redstone.item_routes``,
``unreached_items``): a dropper among the cells makes an edge that is never
judged -- into the container it faces, inside the cells or out of them, or
into the open where it faces none -- since a dropper passes an item on only
when it is fired (a tick ``DispenserBlock.neighborChanged`` schedules at a
rising signal, ``DispenserBlock.tick`` calling ``dispenseFrom``, and
``InsertIntoContainerDispenseBehavior.execute`` over
``HopperBlockEntity.getContainerAt``; javap, 26.4), and what fires it is
not followed. So a sink only such an edge might reach is unjudged, never
unreached, and the dropper is never stranded. The pass is named only where
it can matter to the net, never at a dropper that is the net's own sink or
one a judged route already carries on from: a dispenser makes no edge, and
nothing a hopper's route says moves. The model claims nothing of the pass,
so nothing here asks the game: the words are this library's own."""

import unittest

from heaton_voxel.craft._plan import PlanView
from heaton_voxel.craft.redstone import (
    ItemRoute,
    Unknown,
    item_routes,
    unreached_items,
)

CHEST = "minecraft:chest[facing=north,type=single,waterlogged=false]"
FURNACE = "minecraft:furnace[facing=north,lit=false]"
STONE = "minecraft:stone"

#: The words every finding about a dropper's pass ends with.
FIRED = ("a dropper passes an item on only when it is fired, and what fires it "
         "is not followed")


def dropper(facing: str) -> str:
    return f"minecraft:dropper[facing={facing},triggered=false]"


def dispenser(facing: str) -> str:
    return f"minecraft:dispenser[facing={facing},triggered=false]"


def hopper_into(into: str) -> str:
    return f"minecraft:hopper[enabled=true,facing={into}]"


def report_of(cells: dict, net, *, inside=None):
    """``item_routes`` over ``cells`` (or ``inside`` of them, the rest
    standing in the world), and ``unreached_items`` beside it."""
    view = PlanView.of(cells)
    asked = list(inside or cells)
    return item_routes(view, asked, [net]), unreached_items(view, [net], cells=asked)


def kinds(findings) -> list:
    return [(each.kind, each.cell) for each in findings]


class DropperRouteTests(unittest.TestCase):

    def test_a_dropper_column_to_a_chest_is_unjudged_in_the_words(self):
        """Three droppers firing up under a chest: the chest is not judged,
        naming the bottom dropper's pass, and nothing is unreached or
        stranded."""
        cells = {(0, y, 0): dropper("up") for y in range(3)}
        cells[(0, 3, 0)] = CHEST
        net = ("lift", [(0, 0, 0)], [(0, 3, 0)])
        report, findings = report_of(cells, net)
        words = (f"the dropper at (0, 0, 0) would pass items into the dropper at "
                 f"(0, 1, 0), but {FIRED}")
        self.assertEqual(kinds(report.findings),
                         [("unjudged", (0, 0, 0)), ("unjudged", (0, 3, 0))])
        self.assertEqual([each.reason for each in report.findings], [
            words,
            f"whether items from (0, 0, 0) reach the chest at (0, 3, 0) cannot be "
            f"said: {words}"])
        (route,) = report.routes
        self.assertEqual((route.source, route.sink, route.path),
                         ((0, 0, 0), (0, 3, 0), ()))
        self.assertIsInstance(route.reached, Unknown)
        self.assertEqual(route.reached.reasons, (words,))
        self.assertEqual((route.reached.low, route.reached.high), (0, 1))
        self.assertEqual(kinds(findings), kinds(report.findings))
        self.assertEqual(repr(report), "<RouteReport 1 net, 1 route, 0 unreached, "
                         "0 escapes, 0 joins, 0 stranded, 2 not judged>")

    def test_a_dropper_facing_a_chest_outside_the_cells_is_unjudged_not_escapes(self):
        """A dropper passing into a chest that is not the machine's: not
        ``escapes``, which a hopper's push says, but not judged, and the
        sink it cannot reach by any judged edge is not judged either."""
        cells = {(0, 0, 0): dropper("east"), (1, 0, 0): CHEST, (0, 0, 3): CHEST}
        net = ("n", [(0, 0, 0)], [(0, 0, 3)])
        report, findings = report_of(cells, net, inside=[(0, 0, 0), (0, 0, 3)])
        words = (f"the dropper at (0, 0, 0) would pass items into the chest at "
                 f"(1, 0, 0), which is not among the machine's cells, but {FIRED}")
        self.assertEqual(kinds(findings), [("unjudged", (0, 0, 0)), ("unjudged", (0, 0, 3))])
        self.assertEqual(findings[0].reason, words)
        self.assertEqual(report.routes[0].reached.reasons, (words,))

    def test_a_dropper_facing_nothing_drops_into_the_open_unjudged(self):
        """A dropper facing air: it would drop what it passes into the open,
        which is not judged, and it is not stranded."""
        cells = {(0, 0, 0): dropper("west"), (0, 0, 3): CHEST}
        net = ("n", [(0, 0, 0)], [(0, 0, 3)])
        report, findings = report_of(cells, net)
        self.assertEqual(kinds(findings), [("unjudged", (0, 0, 0)), ("unjudged", (0, 0, 3))])
        self.assertEqual(findings[0].reason, (
            f"the dropper at (0, 0, 0) faces (-1, 0, 0), where it finds no container, "
            f"and would drop items into the open, but {FIRED}"))

    def test_a_dropper_facing_a_furnace_is_unjudged_naming_its_slots(self):
        """A dropper facing a container whose slots a route does not follow:
        not judged, in the words a hopper's push there says, and the
        dropper's pass after them."""
        cells = {(0, 0, 0): dropper("up"), (0, 1, 0): FURNACE, (0, 0, 3): CHEST}
        net = ("n", [(0, 0, 0)], [(0, 0, 3)])
        _report, findings = report_of(cells, net)
        self.assertEqual(kinds(findings), [("unjudged", (0, 0, 0)), ("unjudged", (0, 0, 3))])
        self.assertEqual(findings[0].reason, (
            f"the dropper at (0, 0, 0) would pass items into a furnace at (0, 1, 0), "
            f"whose slots a route here does not follow before M3, but {FIRED}"))

    def test_a_dispenser_makes_no_edge(self):
        """A dispenser column under a chest is as it was: the chest
        unreached, the dispenser the items reach stranded, in the words
        those findings have always had."""
        cells = {(0, y, 0): dispenser("up") for y in range(3)}
        cells[(0, 3, 0)] = CHEST
        net = ("lift", [(0, 0, 0)], [(0, 3, 0)])
        report, findings = report_of(cells, net)
        self.assertEqual(kinds(findings), [("stranded", (0, 0, 0)), ("unreached", (0, 3, 0))])
        self.assertEqual([each.reason for each in findings], [
            "the net's items reach the dispenser at (0, 0, 0) and can go on from there "
            "neither to a sink nor out of the machine",
            "items from (0, 0, 0) reach (0, 0, 0) and never the chest at (0, 3, 0): "
            "no hopper takes them on from there"])
        self.assertEqual(report.routes,
                         (ItemRoute("lift", (0, 0, 0), (0, 3, 0), False, ()),))

    def test_a_hopper_into_a_dropper_into_a_chest(self):
        """A hopper's push into the dropper is judged as it always was; the
        dropper's pass on into the chest is not, so the chest is not judged
        and neither the hopper nor the dropper is stranded."""
        cells = {(0, 0, 0): hopper_into("east"), (0, -1, 0): STONE,
                 (1, 0, 0): dropper("up"), (1, 1, 0): CHEST}
        net = ("n", [(0, 0, 0)], [(1, 1, 0)])
        report, findings = report_of(cells, net)
        words = (f"the dropper at (1, 0, 0) would pass items into the chest at "
                 f"(1, 1, 0), but {FIRED}")
        self.assertEqual(kinds(findings), [("unjudged", (1, 0, 0)), ("unjudged", (1, 1, 0))])
        self.assertEqual([each.reason for each in findings], [
            words,
            f"whether items from (0, 0, 0) reach the chest at (1, 1, 0) cannot be "
            f"said: {words}"])
        self.assertEqual(report.routes[0].reached.reasons, (words,))

    def test_a_hopper_route_past_a_dropper_moves_nothing(self):
        """A hopper line into a chest with a dropper standing beside it, on
        no net: the route and its findings are what they are without the
        dropper."""
        line = {(0, 0, 0): hopper_into("east"), (1, 0, 0): hopper_into("east"),
                (2, 0, 0): CHEST}
        net = ("items", [(0, 0, 0)], [(2, 0, 0)])
        bare, _ = report_of(line, net)
        beside, _ = report_of({**line, (0, 0, 2): dropper("west")}, net)
        self.assertEqual(beside.routes, bare.routes)
        self.assertEqual(beside.routes[0].reached, True)
        self.assertEqual((beside.findings, bare.findings), ((), ()))

    def test_a_dropper_whose_target_cannot_be_read_is_unjudged(self):
        """A dropper facing a cell the view does not read: where it would
        pass items cannot be said, not judged, and the dropper's pass after
        it."""
        cells = {(0, 0, 0): dropper("east"), (0, 0, 3): CHEST}
        net = ("n", [(0, 0, 0)], [(0, 0, 3)])
        view = PlanView.of(cells, elsewhere=None)
        report = item_routes(view, list(cells), [net])
        words = (f"where the dropper at (0, 0, 0) would pass items cannot be said "
                 f"((1, 0, 0) is not in the plan, and a view of a plan alone reads "
                 f"nothing else), but {FIRED}")
        self.assertEqual(kinds(report.findings),
                         [("unjudged", (0, 0, 0)), ("unjudged", (0, 0, 3))])
        self.assertEqual(report.findings[0].reason, words)
        self.assertEqual(report.routes[0].reached.reasons, (words,))


class UnchangedTests(unittest.TestCase):
    """Nets a dropper stands on but whose answer no dropper's pass can
    change: each comes out as it did before droppers made edges, a judged
    route and no finding."""

    def assertClean(self, cells, net, path):
        report, findings = report_of(cells, net)
        (route,) = report.routes
        self.assertEqual((route.reached, route.path), (True, path))
        self.assertEqual((report.findings, tuple(findings)), ((), ()))
        self.assertEqual(repr(report), "<RouteReport 1 net, 1 route, 0 unreached, "
                         "0 escapes, 0 joins, 0 stranded, 0 not judged>")

    def test_a_hopper_into_a_dropper_that_is_the_sink(self):
        """The dropper is where the net's items end, whatever it faces."""
        for ahead in ({}, {(1, 1, 0): STONE}, {(1, 1, 0): CHEST}):
            with self.subTest(ahead=ahead):
                cells = {(0, 0, 0): hopper_into("east"), (1, 0, 0): dropper("up"),
                         **ahead}
                self.assertClean(cells, ("n", [(0, 0, 0)], [(1, 0, 0)]),
                                 ((0, 0, 0), (1, 0, 0)))

    def test_a_chest_down_a_hopper_into_a_dropper_sink(self):
        cells = {(0, 2, 0): CHEST, (0, 1, 0): hopper_into("down"),
                 (0, 0, 0): dropper("north")}
        self.assertClean(cells, ("n", [(0, 2, 0)], [(0, 0, 0)]),
                         ((0, 2, 0), (0, 1, 0), (0, 0, 0)))

    def test_a_dropper_source_a_hopper_pulls_on_to_the_sink(self):
        """A judged route already carries the dropper's items to the sink:
        its pass, into the open, is one more way out, as a second hopper
        under a chest would be, and is not named."""
        cells = {(0, 1, 0): dropper("up"), (0, 0, 0): hopper_into("east"),
                 (1, 0, 0): CHEST}
        self.assertClean(cells, ("n", [(0, 1, 0)], [(1, 0, 0)]),
                         ((0, 1, 0), (0, 0, 0), (1, 0, 0)))

    def test_a_dropper_off_the_net_drained_into_the_sink(self):
        """A dropper over a hopper that feeds the sink, which the net's own
        items never reach: not named."""
        cells = {(0, 0, 0): hopper_into("east"), (1, 0, 0): CHEST,
                 (1, 2, 0): dropper("up"), (1, 1, 0): hopper_into("down")}
        self.assertClean(cells, ("n", [(0, 0, 0)], [(1, 0, 0)]),
                         ((0, 0, 0), (1, 0, 0)))

    def test_a_dropper_a_route_carries_on_is_named_where_a_sink_falls_short(self):
        """The same dropper source with a second sink no judged edge
        reaches: that sink is not judged, as any edge not judged leaving
        the source makes it, and the dropper's pass is named."""
        cells = {(0, 1, 0): dropper("west"), (0, 0, 0): hopper_into("east"),
                 (1, 0, 0): CHEST, (0, 0, 4): CHEST}
        net = ("n", [(0, 1, 0)], [(1, 0, 0), (0, 0, 4)])
        report, _ = report_of(cells, net)
        words = (f"the dropper at (0, 1, 0) faces (-1, 1, 0), where it finds no "
                 f"container, and would drop items into the open, but {FIRED}")
        self.assertEqual(kinds(report.findings),
                         [("unjudged", (0, 0, 4)), ("unjudged", (0, 1, 0))])
        self.assertEqual(report.findings[1].reason, words)
        reached = {route.sink: route.reached for route in report.routes}
        self.assertIs(reached[(1, 0, 0)], True)
        self.assertEqual(reached[(0, 0, 4)].reasons, (words,))


if __name__ == "__main__":
    unittest.main()
