# Working in this repo

Heaton Voxel — a from-scratch Minecraft (Java Edition) save toolkit,
distributed as the `heaton-voxel` package (import name `heaton_voxel`).
**Two tiers.** The lower tier is *deterministic editing*: for every question
it answers (what bytes encode this chunk, what state a block update derives)
there is one correct answer, the C# twin must agree to the bit, and the
conformance corpus enforces it. The upper tier, `heaton_voxel.craft`, is
*judged construction*: palettes, roofs, road mixes, block colors — game
knowledge and taste, where answers are choices. Choices get renders and
judgment, not corpus artifacts, so `craft` is **Python-only by policy** and
outside the port by definition. The dependency arrow points down and only
down; `tests/test_architecture.py` fails the build if the lower tier ever
imports `craft`, or the top-level namespace ever re-exports it.

The deterministic tier — three layers, each built on the one below, plus
interchange and semantics:

| module | what it owns |
| --- | --- |
| `heaton_voxel/nbt.py` | the NBT and Anvil region **file formats**; `snbt.py` beside it is NBT's **text form**, `parse_snbt`/`to_snbt`, read as the game's `TagParser` reads it and written as `Tag.toString()` writes it, held case by case to the game's own answers in `fixtures/snbt.json` (`tools/probe_snbt.py` asks them), with three refusals it names: `\N{...}`, nesting past 512, a non-ASCII `uuid()` digit |
| `heaton_voxel/blocks.py` | one chunk's **contents** — paletted, bit-packed blocks, biomes, heightmaps, stored light. `block_defaults.py` beside it is the **generated** default-state table (`tools/generate_block_defaults.py`) the 26.3 palette codec needs, and `heightmap_blocks.py` the **generated** table (`tools/generate_heightmap_blocks.py`, from `craft`'s probe output) of what the game's heightmaps count, so `rebuild_heightmaps` writes all four maps exactly. A chunk 26.4 saved (DataVersion 5116 on, `BLOCK_BIOMES_DATA_VERSION`) keeps each section's biomes one a block, 4096 in the blocks' own order, where every game before kept one a 4x4x4 cell, and its status under `status`, not `Status`: both are read by the chunk's DataVersion, never guessed from what is stored, a container packed at a width its count is never written at refused, and a chunk before the game's biomes step answering no biome (`noise_biomes` read alone, by `get_noise_biome`) -- held to `fixtures/v26_4/`, four chunks 26.4 saved, by `tests/test_v26_4.py`, and to `fixtures/v26_4_1/`, the same four as 26.4.1 saved them in 26.4's form, by `tests/test_block_biomes.py`, and both twins by `fixtures/conformance/v26_4.json`. A chunk Minecraft 1.13 to 1.17 saved reads through the same accessor, read-only: everything under `Level`, y 0..255 whatever it stores, the sections it left out read as air, before 1.16 its indices and heightmaps run on across longs, before 1.15 a biome a column, before 1.14 its finished stage `postprocessed` or `fullchunk`, before 1.17 its entities in its own `Level`, its blocks under the names it stored them by, and its numbered biomes named as the game's own upgrade names them -- `legacy_biomes.py` beside it, **generated** with its C# twin by `tools/probe_legacy_chunks.py`, which also writes `fixtures/legacy/upgraded.nbt` and `fixtures/legacy/older.nbt`, the game's upgrade of the 1.17 fixture and of the 1.13 to 1.16 ones (OldWorld's 1.15.2 and 1.16.5 chunks, and chunks it stamps as 1.13 and 1.14 saved them, each palette state upgraded alone too), that `tests/test_legacy.py` holds the reader to cell by cell, and its stored heightmaps to maps rebuilt from the upgraded blocks, since from 26.4.1 (DataVersion 5141) the game's upgrade clears all four (`ClearLevelChunkHeightmapsFix`) and the game reckons them again on load |
| `heaton_voxel/world/` | the whole **save** — a package, one concern per file: `save.py` (`MinecraftSave` core) with mixins `player.py`, `settings.py`, `editing.py`, `aftercare.py`, `interchange.py`, `history.py`, plus `dimension.py`, `results.py`, `cli.py`. The layout mirrors the C# port's partial classes file-for-file (PORTING.md has the map). `save.begin_edit` is undo: a record of every file the save holds or opens before `complete()`, as it stood and as it was left, so `undo`/`redo` take any writer's edit back whole, before a save or after one, in memory only and never a backup (`tests/test_history.py` holds the writers to it, those that came after it included); a backup is `save(before_write=)`, which offers every file a save is about to replace, create or remove before touching it and stops the save on an exception, each file written having been offered first (both twins, `save_hook.json`) -- the Unity app's backups are built on it. `save.create_chunks` builds finished chunks of air where the world has none (`blocks.empty_chunk`, held key for key to all four fixtures' game-written chunks -- `status` last of its keys from 26.4, where `Status` was first -- stamped by `blocks.empty_chunk_stamp` with the newest DataVersion read off the game not newer than the world's: 26.2's, 26.3's, 26.4's or 26.4.1's, 26.4.1's for a newer world, refusing a world older than 26.2), leaving every chunk the world holds as it stands. A save in the layout before 26.1 opens read-only (`save.layout == "old"`, `ReadOnlySave` from every write), its settings and player read from `level.dat` and `playerdata/` as the game's own `FileFixerUpper` would move them -- `tools/probe_old_layout.py` asks it, `fixtures/old_layout.json` is its answer for five worlds from 1.13.2 to 4671, and `tests/test_old_layout.py` holds every reader to it |
| `heaton_voxel/schem/` | **interchange** — Sponge `.schem` files (v2 + v3), vanilla structure `.nbt` (`structure.py`, held to the game's own `StructureTemplate` through `tools/probe_structures.py`'s `fixtures/structures.json`) and Litematica `.litematic` (`litematic.py`, held to litemapy by `tools/check_litematic.py` and `fixtures/litematic/`), one `Schematic` for all three, a cell a structure or litematic leaves out read as `structure_void`, which paste leaves as the world has it; also a package: `schematic.py`, `transforms.py` (the direction vocabulary), `copy.py` (world↔schematic), `support.py`, `results.py`, `cli.py` |
| `heaton_voxel/connect.py` | **derived states** — `save.connect_blocks`: fence/wall/pane/bar connections, gate `in_wall`, stair corner shapes, as a vanilla block update would set them (validated: 0 disagreements in 22,616 vanilla blocks). `wall_cover.py` beside it is the **generated** table (`tools/generate_wall_cover.py`) of what every block state's underside shows a wall below it, which is how a wall's sides and post are derived, and `connect_faces.py` the **generated** table (`tools/generate_connect_faces.py`) of which sides of every state are full, which is what any of them joins |
| `heaton_voxel/place.py` | **placement semantics** — `save.place_block`: like placing an item, not writing a state — beds/doors/tall plants get both halves atomically, connections settle on placed cells and neighbors, a water source waterlogs and flowing water does not (the game's `getStateForPlacement`; corals and the conduit also take falling water, the small dripleaf any water, the light block and a double slab none, and a campfire placed into water is out) |

The judged tier — `heaton_voxel/craft/`, for AI building sessions and any
human driving a REPL. The Unity app, which lives in a repo of its own, never
imports it, but its generators bake `craft.colors` (and
`craft.biomes.FREEZING_BIOMES`, `craft.blockinfo.cut_shapes()`, and the
block list off `craft.block_registry` and `block_defaults`) into the app's
source, through public names only -- the app's own tests hold its
generators to that, and `tests/test_architecture.py`'s `DownstreamApiTests`
holds the names to existing here:

| module | what it owns |
| --- | --- |
| `heaton_voxel/craft/build/` | **construction** — a package (its docstring tables where every default came from: the first town's materials, the JeffWorld nave's vault and lamps, the Stronghold link's boosters — builds, or choices made with them, never the game's rules), one family per file with each rule beside its writer: `stairs.py` (`Ladder` beside the stairs, named by the wall it hangs on), `vault.py`, `railway.py`, `lighting.py`, `site.py`, `water.py` (`WaterMixin`: `basin` and its `BasinResult`, below), `planting.py` (`PlantingMixin`: `scatter`, with `Tree` and `ScatterResult`, below), `approach.py` (`ApproachMixin`: `approach`, with `ApproachResult`, below), `extrude.py` (`ExtrudeMixin`: `extrude`, with `CrossSection`, `Merlon` and `ExtrudeResult`, below), `shells.py`, `walls.py` (`Wall`, where a run stands -- its along coordinate the world's own x or z, its rows, stories and thickness, `Wall.ring` the four closing a rectangle and `Wall.perimeter` the corner path its parapet and a battlement share; `Facade`, the rule its face follows -- corner, pier and bay columns by the congruence `(along - phase) % pitch`, plinth, band and head courses, a window in every bay of every story -- held cell for cell in `tests/test_walls.py` to the secret lab's HQ and main hall, its stables as they were meant, the Roman insula's courses and the m4 insula's mass and hollow; `Opening`, a rect, a round one by geometry's disc, or an arch springing from its jambs on a vault's profile, round or pointed; `Footprint`, a plan that is no rectangle, rectangles joined and others taken out, its walls the runs of its outline, named by the way they face, `shell(footprint=)` building on one; and what crowns a wall: `merlon_offsets`, the castle example's rule promoted and held equal to its copy, and `battlement`), `elevation.py` (`Elevation`, a wall's face as `Band`s bottom up, each some rows, a `Rhythm` across -- named columns from the wall's low end, added, repeated, reversed and mirrored -- and what each role holds: a block, a `Glazing`, the rows a bay holds up each story from its floor, a `spandrel` for a punched window or none for a curtain wall run past the floors, `Doors`, every state of which follows from where they hang, or `Layers`, its cells front to back, which may reach past the wall's own thickness; beside `Facade` and replacing nothing, `wall`, `shell` and `cut_opening` taking either through `walls._FaceRule`; a plinth, a belt, a crown and a head course are bands like any other, one band may stretch to the wall's height, and `examples/elevations.py`'s `OFFICE_NORTH`, `OFFICE_SOUTH` and `OFFICE_EAST_WEST` were replayed against the building they were read off; `Elevation.read`, the rule of a wall that stands, proposed and replayed over it, refused unless it reproduces every cell, with `floors_behind` finding the stories from the rows of full cubes behind a wall, two together a ceiling and the floor on it and three a mass, and `describe` saying a rule in words; `python -m heaton_voxel elevation` is both over a building's four walls; `Rhythm.spaced`, the bays a width asks for, mirrored and within a column of one another, where a drawn rhythm the wrong width is still refused, `Fitted`, a rule composed for each wall it is laid over, and `recolored`, any rule in other blocks with its pattern untouched), `massing.py` (`Massing`, a tower as a stack of `Tier`s bottom up, each a rectangle or, by `Tier.over`, a `walls.Footprint`, its rows, stories, rule and the `terrace` it leaves open, each standing on the nearest tier under it that holds it, so tiers side by side are two towers on one base with a `Core` each; `Massing.read`, the tiers of a building from a box alone, a row's outline the rectangle whose edges hold most of its solid blocks, so piers, signs and fins fall outside it, each tier's walls read by `Elevation.read`, and a tier that will not read saying why in `unread`; `Core`, the wall round what climbs a tower, which no floor crosses, its doors where a `SwitchbackStair` lands, a floor the stair does not land on refused; and `MassingMixin.tower`, the tiers, floors, terraces, core and crown planned as one call and written whole or not at all, walked from a `doorstep` to every floor and back before its first write, with `_plan_shell` the plan `shell` itself makes), `design.py` (`design_tower`, a whole building worked out from a lot, a height and a `TowerStyle`: its `Scheme` of colors, plan, tiers and roof rolled with `noise.cell_hash` on the lot's corner and a seed, never the session's `rng`, every face a `Fitted` rule; a plan is a rectangle with parts out of its back, each tier that plan `Footprint.eroded`, and a `TowerDesign` is held to `tower`'s walk when it is laid; styles are taste, so `examples/tower_styles.py` has them and `examples/skyline.py` lays a row), `streets.py` (`StreetNetwork`, every street of a place drawn once as axis-aligned `Street` polylines, its nodes found at ends, bends and wherever two meet; `StreetSection`, a roadway and raised pavements; `Builder.streets`, one plan: crossing heights first, by the midpoint of the highest and lowest functions the streets' climb allows, each street's half-block profile between them by `_profile`, then every check any writer is held to and a no-jump walk over every column on `extrude._OnTheBand`, and every street and crossing a keep-out afterwards; `Builder.street_lamps`, `line_lamps` a street at a time, posts on its pavements and its crossings' corners, every roadway closed by `avoid=`), `city.py` (`SiteMap`, what stands over an area, sampled and no world in it after; `plan_city`, a city worked out from one: a loose grid of uneven blocks whose stretches of street are each judged alone, kept if dry, unbuilt and able to follow the ground, blocks kept with two such sides and grown from the cheapest near the site's center, lots or a park or left alone by what is on them, stories falling away from downtown; `CityPlan` with `describe`, `picture` and `avoiding`, `CityBlock`, `CityLot`; and `Builder.city`, streets first since they settle every height, each lot leveled to the pavement at its door and its tower designed there, a lot that turns out to be taken giving way to a `spare`, a street that meets what the samples missed drawing the plan again, then `blend`, parks and lamps, and a walk to every doorstep; `examples/city.py` is the whole of it), `crown.py` (`Crown`: rings one inside another counted in from the rectangle, fins up the diagonals, a cornice on brackets, read off the Palace Hotel's crown, 470 of its 474 cells, the other four a hatch; and `CrownMixin.crown`), `roof.py` (`Roof`, the one roof rule -- a half-block rise over distance from the outline, from its eaves or from square or round rings, square rings over a rectangle or any footprint, a set of columns whose rings are `field.chessboard`'s and whose holes are courtyards left open (an overhang that would close one is refused) -- with `rise_of` turning a vault's profile into a rise; `Wings`, several Roofs joined where they meet, every column the highest top any wing gives it and the first wing listed owning a tie, a valley a plain block and a wing's end closed only where it faces out of the plan, and each wing keeping what it is alone where a join of tops would undo it -- its building under its walls from its own springing, which no column reaches below, an overhang over open ground an eave, and its eave, where a higher wing roofs it over, still closing its attic; `Builder.roof` laying either, and `gable_roof` moved beside it as a `Roof` at pitch 2, byte for byte as it always wrote every roof it wrote before (sizes 1 to 12 on both axes pinned by digest) -- its corners now taken in either order, where reversed ones once wrote nothing, and a one-block-long roof's planks written once; its columns are laid by the loop `Vault` lays its own with, `vault._lay_column`), `furniture.py` (`Piece`, a small rule of `(dx, dy, dz)` cells to blocks with one height convention for every piece -- `dy=0` is the cell your feet stand in, on the floor block a frame's origin names (`piece.at(x, floor_y, z)`), the suburban house's `fy` -- in a vocabulary of seats named by their back, tables on the floor or on legs, beds, stacks, standing lamps and pendants, a bed, a door or a tall plant one placement given by either half or both, water in a piece -- a tub's, a fountain's -- held by the water check, its `spill` the piece's own cells placed with it, and lava and flowing water no furniture; `Piece.turned(frame)` turning its cells and states through a `Frame`, defaults included, as a framed write does; and `Builder.furnish`, which places every cell through `place`, refuses two pieces in one cell, a taken cell (`overwrite=`), a flight's or an approach's claim, what `_audit_plan` says the game would not keep, and a room that walks worse after than before -- floor sealed behind a shelf, made one-way, or left to a jump, in a `room` that must hold every piece -- with a room from each vocabulary that came before, the suburban dining room, a yellow tower flat and the Roman triclinium, reproduced cell for cell in `tests/test_furniture.py`), `framed.py` (`b.framed(frame)`: the Builder seen through a `geometry.Frame`, its `set`/`place`/`fill` taking a component's own cells and states and writing them turned through the Builder's own `_commit` — byte for byte the build written by hand at `frame.cell` with `frame.state`, except that the properties a state leaves at their defaults turn too (a bare stair faces north, so framed west it faces east; `Frame.state`, like a schematic's turn, turns only what a state carries), with a `Mix` picked at the *world* cell and the pick then turned, so a component framed four ways lays the same stones), `journal.py` (the write journal: every cell the Builder asked for, once, counted under the `stage()` that wrote it — a record, never an undo, and never a diff: what changed is `Worksite.diff`'s to say), `_common.py` (what they share, among it `_empty` — any of the game's airs, for the writers and the readers alike — the two halves of the one seal rule (`Builder._seal_state`) that `_contain_plan`'s seals and a railway's are held to -- `_walls_off_water`, whole to water and nothing it can enter, which a basin's rim is held to as well, and `_seal_gives_way`, a wall that stays one -- `_falls_through`, the ground writers' void-under test, which is the survival audit's own falls test, `survey._falls_into`, and nothing past the world's floor (the game's `FallingBlock.isFree`: `survey._FALLS_THROUGH`, a hand copy of the `replaceable` tag the probe does not yet vendor -- any air, water, lava, fire, a snow layer, grass, roots, leaf litter, a light block; kelp holds sand up -- with an old name read as the block it became and an id the game loads as air), `_takes`, what an earthwork writer takes without `overwrite=` (air, cover, natural ground, ores, trees, and with `wet` the water, freeze ice and lily pads -- never what somebody built), `basin`'s, `approach`'s, `extrude`'s and, through `Builder._refuse_built`, `grade`'s, `level_pad`'s and `road`'s one occupancy rule, and the stair and vault writers' refusals: where a continuation starts, what is in the way, head room), and `builder.py` whose `Builder` is assembled from their mixins, the way `world/` assembles `MinecraftSave`, and whose `_commit` every multi-write writer hands its planned call to, so a call reaching an ungenerated or unfinished chunk, or past the world, or naming a malformed state, or a block, property or value the game does not have (`IllegalBlock`, every such state at once; `Builder(allow=)` passes modded ids), is refused whole before its first write (the primitives check their own cells the same way), and whose `_audit_plan` is the one survival audit a writer runs over its plan before writing: `unsupported` over the plan's cells and two blocks round them, with the plan laid over the world and without it, refusing only the faults the plan would add — a block it writes that the game will not keep, and a door counted where it is shut further: two-way to one-way, one-way to sealed, or a door hung that opens from one side or none (stricter than `finish`, which never refuses a one-way door) — and never one somebody else left; both it and `_contain_plan`, the one water check, read the plan through `_plan_cells`, a placement into water taking the water its rule takes as `place_block` writes it, and `_contain_plan` runs `survey.contained` over it, refusing every `Leak` unless `seal=` walls each one's water off where it stands (railway's way) -- a full block that stays a wall, over water alone, never over a block standing in it -- checked again with its seals, and never sealing lava or a chunk that is not there, its `spill` world cells the plan's own water may run into (an aqueduct's fall into its basin, a fountain's spout); `grade` (`level_pad` through it), `road`, `basin`, `approach` and `extrude` run it, and `furnish` with no seal. `Builder`: the ground it builds on (`probe`/`ground` through the column reader — under the snow, never on a canopy or a torch — with `set_ground`/`known_ground`/`forget_ground` for what a session shaped and `stand_below` for the floor under a roof), earthwork (`grade`, the one earthwork writer, with `level_pad` a thin call to it that builds every pad it still builds byte for byte as it always did (a payload pin in `tests/test_grade.py`), refusing what these checks refuse and a clearance that is no whole number: cut, fill and drain over a rectangle or any columns to a target, a dry column taken by `cut=`/`fill=` and every wet one by `drain=True`, filled from the bed the column reader finds -- or, where the target lies under the bed, cut down to it bed and all, whatever `cut=` says -- and never a lid, the fill under its edge the retaining wall or `retain=None`; what somebody built in any cell it would take refused without `overwrite=`, since a keep-out lasts a session and the column reader stands on a roof as on a hill, a fill that starves flowing water refused unless `allow_dam=True`, a cut that lets water out unless `seal=` walls it off, and what the cut leaves hanging by `_audit_plan`; the outline consults no keep-out, its seals do; a `GradeResult` counting every column once and naming the water left `beside_drained`, since a grade may split a pond as its caller drew it), basins (`basin`: water over any outline, every cell a source, each column `max(1, round(slope * d))` deep from the shore -- `d` `field.distance_to_edge`'s, `slope` `SHORE_SLOPE`, the big lake's 0.75, any slope up to 1 taken as cliff-free and no more -- or a tank, a mapping such as `park_plan.depth_map`, which lays the park's 499 beds where `build_park.py` laid them by hand, or a profile of the distance; a floor over air, water, ice or anything a falling block falls through, or over sand or gravel standing on one, lined with one course, and low ground built up, both refused without `lining=` -- after the chunks and heights, so a floor under the world is past the world, not a lid; what somebody built in its cut refused without `overwrite=`; a pond it lowers that fed a flow refused without `allow_dam=True`; a gap in its bank walled by `rim=`, never over anything built, and another water let in walled off by `seal=`, or refused; lamps, `lamp=` with `light_level=`, set in the floor or the lowest water and placed by the flood, every ice lid within their reach -- by the taxicab bound, from the places a lamp could go -- held at 10, one the world already lights past it, and would still with the basin laid, named in `melting` rather than held or refused, and one the basin's own floor, rim or cut would light past it refused; and every column's ground learned at the surface, so it is water to the writers after it), planting at scale (`scatter`: flowers, grass, saplings, tall plants, azaleas, dead bushes, sugar cane, ornamental `Tree`s and boulders over any area, every die `noise.cell_hash` at the column's `y = 0` keyed on `seed=` and a CRC of what is planted -- never the session's `rng`, so a call that draws from it moves nothing and the same area, things and seed roll the same dice in any session, while what the dice land on is read: the world, the session's ground, keep-outs, paths and claims, so an earlier call that writes or plants there changes the planting -- thinned by `density=` per column and `cover=` per `noise.patch` of `clump=` columns, one kind per patch, and spaced by dart throwing in a keyed total order, maximal, `apart_from=` an earlier call's columns; each on the footing `survey.unsupported` holds it to -- the four `supports_*` tags, cane with water beside its block, a `Tree` on its sapling's soil, a block sturdy on every face that does not melt anywhere (ice, frosted ice and snow layers refused) -- and never on water, in a keep-out or on a path the session paved (`_paved`, which `road` and `pave` record; an earlier session's go in `avoid=`), a tree by every column its canopy reaches, nor into a flight's or an approach's claim; the ground's `snowy` flag written as the planting on it sets it; anything whose footing craft does not copy, or copies for the survival audit alone -- a cactus, bamboo, a crop, a stem, a mushroom, a nether `Tree` -- refused before a column is read, the whole plan held to `_audit_plan`, and a call that plants nothing refused), approaches (`approach`: steps or a ramp from a cell, or a column's ground, to another along x or z, `kind=` and `material=` always named -- stairs where a row rises or half a block a row in slabs and blocks -- every row level across its width and the profile the least earthwork of the monotone ones, the last row flush with the high end and the first held level with a low end under a lintel, the latest-rising on a tie, the earthwork counted as the cells the cut and fill really move; `HEAD_ROOM` cut over every row, a bank cut open to the sky and a row under an overhang -- a ledge, a tunnel's roof, whose top the column reader stands on -- cut to its head room only, the overhang left; what nobody built taken by `_takes` and anything else refused without `overwrite=`, water refused unless `over_water=` speaks for its column, lava in the plan or beside a cell it opens refused outright (the water check follows water), a cut that opens a pond refused unless `seal=` walls it off, `_audit_plan` over it, its surface and head room claimed beside the flights' so neither is laid in the other's -- a refusal naming whose claim it is -- its run a path the session paved, and the plan walked both ways with `allow_jump=False`, over the run's own columns only, before it is written: the park's whole-block gate steps were a jump at every step; with as many rows as it climbs its treads are a `StraightStair`'s, and over the park's own bank it lays the park's profile, cut and fill, a stair where the park left a block to jump), extrusions (`extrude` + `CrossSection`: a section of `(across, up)` pieces drawn once facing south -- blocks, a `Mix` picked at the world cell, a cut, a `Merlon` -- swept along waypoints, one line per across value mitered exactly at each corner and rasterized by `geometry.line`, a run free to bend within its heading but turning only at a right angle between straight runs, a closed path a rectangle, and a turn beside a diagonal, a fold, a turn back or a hairpin refused by name; each run's states turned by its heading through a `Frame`, defaults and all, so a log drawn `axis=z` lies along every run; at `follow="terrain"` -- the highest ground under each centerline cell through `smoothed_profile`, road's window and its clamp, every turn then laid level over the section's reach so no two cells side by side differ by more than a block -- at a level, or on a caller's profile level through its turns (a road's surface along its centerline, `[r.top(*cell) for cell in r.line]` -- not its `heights`, the profile, laid `width // 2` cells further along -- for a road with no turns); `pier=` at the world-locked congruence `(u - phase) % pitch`, a footing `bury` blocks into the ground, nothing founded in a keep-out named in `through`, and under `"terrain"` every column founded or refused; every column read first and each whose ground the terrain or a footing needs and lacks named in one `NoSurface`, where the lab's wall assumed its plane; water refused unless `over_water=` speaks for it -- under the terrain everywhere, at a height given only where the section reaches the waterline -- and water it never reaches refused as water; the keep-outs and the band come back over itself judged on the cells laid, so a pier wider than its deck reaches past it only at a pier; what nobody built taken by `_takes`, a flight's or an approach's claim refused, lava refused, starved or split water unless `allow_dam=True`, and water the plan lets out -- a cut opening a pond, a channel's open end -- unless `spill=` names where it runs or `seal=` walls somebody else's off (`_contain_plan`), `_audit_plan` over it, and a `walk` walked both ways on the band's own columns, never round a gap over the ground beside; a `Merlon` counted per run from its line's corners, so on level ground it lays what `battlement` lays and up a slope each tooth stands on its course; written in one total order, a cell already as planned left as it stands; each column's ground learned as the column reader will find it with the plan laid -- a wall's top, a ditch's floor, never a hedge's leaves -- a span excepted, and so a terrain-following call over an extrusion this session laid refused, since it would stand a second on the first, as is a cut following it down a ditch an extrusion cut, which would dig as deep again; a section holding water a channel, laid level -- `"terrain"` or a stepping profile refused -- and `examples/sections.py`'s `ROMAN_WALL`, `LAB_WALL`, `AQUEDUCT` and `HEDGE` held to the scripts they were read off), smoothed roads (which refuse to cross registered pads, or the keep-outs `reserve` registers without leveling; pads, roads and `pave` refuse water before writing unless `over_water=` bridges it or fills it from the bed -- a fill from the bed refused where it starves flowing water (`survey.starved`), and so a build bridged at the waterline or under it, which takes the water it stands in, `pave`'s and `light_cells`' refusals pointing at `grade(drain=True, allow_dam=True)` -- and `light_cells` unless it bridges; a road returns a `RoadResult` -- its points and width to follow it by, its centerline, the profile it rides, one height per cell, a high anchor's step among them, its swath and the height each column was cut to, and what `RoadRule`, `examples/road.py`'s classifier promoted and held equal to it, says the ground called for: grade, cut, a tunnel it still cuts open, or a bridge -- and refuses a fill deeper than the rule's `shallow_fill` of 3 as a dam unless `allow_dam=True`, a side-hill's fill under a cut included, and so a fill across water that starves a flow or cuts the water in two -- `Builder._split_faults`, the one split check, refused for routed fills and never for a grade -- while a cut that lets water in is refused unless `seal=`; its swath and a pave's rectangle are recorded as the session's paths), `blend` (the ground over any columns eased into what stands round them at no more than a block in `run` columns, a column within that left exactly where it is, its surface kept: water and what somebody built are heights to meet, and a column whose move would take something built, let hidden water out or leave sand over a cave stays put, counted `held`), `pave`/`light_cells` (plaza floors lit to the level asked for, which has no default and is named for the game's rule it meets — `MELT_SNOW` melts snow, `NO_SPAWNS` lets nothing spawn: a lattice derived from the light budget proposes the lamps and `plan_lights` checks every cell by the game's flood, crediting the light already in the world and patching behind walls and bumps), `line_lamps` (lamp posts beside a road, the post and the lamp named by the caller, stood wherever the same flood needs them — never in the road's swath or a keep-out, nor on water unless bridged — and audited so the lamp stays on its post; `road(lanterns=True)`, one build's post every twelve cells, was removed for it, a `TypeError` naming it), shells (each material a caller leaves out read from the Builder's `palette=`; `window(block=)` joins a pane or bars along its wall and writes plain or tinted glass as it is), `wall`/`shell`/`cut_opening` (a run of a `Facade`; a whole building's walls, stories, floors, deck and parapet or a `Roof`, planned as one call; and a hole cut in a wall that stands -- each refusing what stands in its way but the wall's own fabric an opening cuts, keeping a door hung in an opening, never writing into a flight's or an approach's claim, and audited by `_audit_plan`, so a cut that strands a torch or an iron door's button, or a floor that shuts a chest, is refused; doors are hung after with `doorway(*wall.door(a))` and flights built after, through the floor they climb to, which leaves their stairwell open), `furnish` + `Piece` (the rooms furnished last, each piece placed as an item is and the room walked from its doorstep before and after, both ways), `roof` + `Roof` (any roof over a rectangle, a disc or a plan -- gable, shed, hip, mansard, tiers, upturned eaves, cone, dome, spire, a vault's course, a hip over an L, a T or a courtyard -- as one rule, and roofs that meet joined as `Wings`; the hand-written ones it covers are reproduced cell for cell in `tests/test_roof.py` -- the Roman hip, low hip, pediment and cones, JeffWorld's baths dome and macellum cone, the castle's spire, the suburban rear gable, `gable_roof` and a `Vault` course, with the Roman shed's down-facing stairs turned on purpose -- and the suburban main roof, a cross gable, in shape as three `Wings` held to a grid read off JeffWorld, while the Roman `common.dome` (exact radius, an oculus) is not this rule, and mansards, tiers and upturns are settings no script wrote: the attic a required choice, hollow or filled, a stair facing up its slope, a `Mix` picked at the world cell in the whole-block roles, and `verify` holding it to what stands; there is no `read`, since a roof read off a building reproduces only when nothing is cut through it), entity/villager spawning (a villager typed by the biome at its feet, as the game types one), `shaft`/`spiral_stair` + `SpiralStair` and `switchback_stair` + `SwitchbackStair` (winding and dogleg stairs, and continuing one somebody else started; both share the read-then-verify half as `StairRule`), `arcade`/`vault` + `Vault` (half-block stepped vaults, read and extruded the same way, on a round `arch_profile` or a Gothic `pointed_arch_profile`; `close_ends=` walls a fresh run off at both ends from its `springing` up, every top slab over the wall made whole), `battlement` (a parapet course and its merlons along straight runs, the teeth counted per run from its own corners so every corner is a merlon, or alternating round a `geometry.ring`; the block named at the call, never a palette's, and a course already laid taken as it is, a fence or wall crown that `finish` has joined up included; audited by `_audit_plan`, as a wall is, so `overwrite=` cutting a gap from behind a torch is refused), `hang_lamps` (lamps on chains, spaced from the floor they must light and checked by the same flood, so a pier or a partition gets a lamp on each side; hung only from what the game would hang a lantern from, with `anchor=` a block set above every lamp), `doorway` (a door hung whole, an iron one with a button on each side, audited by `_audit_plan` so a door over a hole is refused rather than dropped), `flight` + `StraightStair` (a straight run that cuts its own stairwell, refuses short head room and stacked flights -- or one in an `approach`'s claim -- and walks both ways first), `railway` + `Railway` (rail lines from waypoints: shapes, boosters, the bed and the tunnel, and a `verify` that refuses water and walks the line both ways; its seal held to the one seal rule), `stamp` (a schematic pasted whole by the lower tier's paste, so it encodes what `import_schem(rotate=, flip=)` encodes in all eight orientations, block entities and entities with it — after every Builder check over it, and two of its own: a state its turn cannot turn, and a block entity or an entity whose receiving chunk's DataVersion is not the schematic's, which `entities=False` drops for the entities and nothing excuses for a block entity; it and `machine`, both pasting through `_paste_of`, alone clear the stale block entities they write over), `machine` and `machines/` (redstone as checked rules, a package of its own whose modules are part of its contract, one concern a file: `layout.py`, the layout text and digest every verdict is pinned to -- the rule's cells, each state complete, counted from their own corner, so the same placed or unplaced, and in format 2 a line for each block entity and each entity carrying what it holds as its canonical intent, never the bytes a game renders from it, a layout holding neither written in format 1 byte for byte; `parts.py`, `Part`, one cell named by what it does and never by a raw facing (a repeater's and a comparator's `facing` is its input side, so `toward=`), a lone dust a cross unless `dot=True`, a piston by the side its arm pushes out of (`Part.piston(at, pushing=, sticky=)`, the game's own `facing`, written retracted: no part writes an arm or a moving piston, and `Circuit.read` refuses them), slime and honey their own parts, an observer by the side it watches (`Part.observer(at, watching=)`, the game's own `facing`, its signal leaving by the side opposite, the repeater's trap, and written unpowered, since nothing clears one stored powered in a chunk) and a daylight detector inverted or not at a declared `power` (`Part.detector`), and a trapdoor by the side of its cell its panel stands against once open, which is where a ladder under it hangs (`Part.trapdoor(at, block, against=, top=True)`, any whose own class is `TrapDoorBlock`, its `facing` the side opposite `against`, the repeater's trap again, written shut, unpowered and dry, a copper trapdoor that is not waxed refused by its own class, `WeatheringCopperTrapDoorBlock`, which no family judges and each stage of which but the oxidized one weathers into the next on a random tick), none of the three with a rig of its own -- each meets the game in the catalog rules built on it (`SLICE_MET`: the observer in `ObserverTap`, the detector in `NightLights` and `DaylightClock`, and the trapdoor only in `HatchEntrance`, whose iron and oak traces taught `proven.PLAYED` a trapdoor's `open` and `powered`, block id by block id) -- a casing cell naming its role (`Part.block(casing="line")`, `Part.role`), the hopper, dropper, dispenser, chest, barrel, furnace and comparator holding their contents (`Part.contents`, a hopper's at `TransferCooldown` 0, what the game leaves an idle hopper holding) and the item frame and the minecart writing no block, an entity in their cell (`Part.occupant`), and `Part.water`, one still source, the one fluid a circuit holds; and, with the later track's fifth group, a lectern by the side its reader stands on, which is the game's own `facing`, holding a `Contents.lectern` or none, its `has_book` written from that and written unpowered, since nothing clears one stored powered (`Part.lectern(at, contents=, reader=)`), a waxed copper bulb, its `lit` its rest value and written unpowered, the game setting `powered` as it flips the light where the signal rises, an unwaxed one refused by its own class, `WeatheringCopperBulbBlock` (`Part.bulb`), and a painting one block square hung as a frame hangs on a side of the compass (`Part.painting(at, variant=, on=)`), none of the three with a rig of its own -- the bulb meets the game in `JebDoor`, the lectern in `BookKey` and the painting in `PaintingDoor`; and, with the eighth group, a note block holding its `pitch`, 0 to 24, and the `instrument` the block under it gives, which the rule lays, written unpowered and a head's instrument refused (`Part.note(at, pitch=, instrument=)`), with no rig of its own, meeting the game in `NoteSequencer`; and, with the ninth group, a crop, one plant of `parts.CROPS` -- nether wart on soul sand, ages 0 to 3, and for tranche C's fields wheat, carrots, potatoes and beetroots on farmland -- planted ripe unless `age=` says otherwise and known on reading back by its block id, never its class (`Part.crop(at, plant, age=None)`), the one part a machine's own work takes away: its cell grows its own plant without being told, a stroke may cut it, and its cell found empty, the row after a harvest, is at rest, which `verify(at_rest=True)` and `finish()` each say in one `cut:` line, `cut: <cell> is empty, where its rule plants <plant>`, and which the writer plants again as the part says, a cutting stroke expected back with its cut cell empty and still a stroke that returns -- with no rig of its own, meeting the game in `PistonHarvester`, and its farmland crops -- wheat, carrots and potatoes, beetroots never run -- in the thirteenth group's `WaterHarvestField`, a crop on farmland needing light where it stands (`("light", cell)`, below); and, with the tenth group, a rail lying flat, plain or powered, by the two sides of its cell it joins and never a shape word, a powered one straight alone and at the `powered` the rail chain gives it at rest, written dry, a waterlogged rail having no rest rule and a circuit read back refusing one, an activator or a detector rail refused, since no rule here builds one yet (`Part.rail(at, joins, kind=, powered=)`), a minecart in its cell a cart on a rail, written 0.0625 over it, where the game leaves one at its first tick; and a villager, no block, of one of the seven types the game gives one, written unemployed by `Occupant.villager`, its cell and the cell over it kept clear (`Part.villager(at, type=)`) -- the rail meeting the game in `CartStation` and the villager in `TradingHall`, neither with a rig of its own; and, with the eleventh group, a charge, `minecraft:tnt[unstable=false]`, with no side and no intent (`Part.tnt(at)`), a part its machine's own work takes away, as a crop is, since set down beside a signal it is primed and its cell found empty is the charge spent, `unstable=` refused, a circuit holding one `destructive` whether it flies or not, `Circuit.read` reading a TNT as this part and `Part.block` handed one pointing to it -- with no rig of its own, meeting the game in `Bomber`; and, with the twelfth group, a stream, a cell of flowing water written as the game settled it, naming the captured unit and the cell of it it is (`Part.stream(at, unit=, cell=)`), its state read from the captured table, `machines.captured`, as the part is made and refused there where the table does not hold it, so a level is never worked out here, and a bubble column, `drag=False` over soul sand or `True` over a magma block, written as its floor gives it, which the writer holds the cell under it to (`Part.bubbles(at, drag=)`), each with no rig of its own, meeting the game in `ItemStream` and `BubbleLift`, and a column that drags, over magma, in the thirteenth group's `BubbleElevator`, which carries a body down it, `Circuit.read` reading a column as `Part.bubbles` and refusing flowing water, which a schematic's `Streams` alone names as a stream (`from_schematic`); and, with the fifteenth group, a beehive by the side its bees fly in and out by, which is the game's own `facing`, laid at `honey_level` 0 and holding the empty hive's block entity, neither an argument, since the bees are the owner's to bring: a hive they live in, its `bees` and `flower_pos` play to `Contents.read`, reads as the empty one and is left standing with them, byte for byte, a bee nest, the same class, refused by name (`Part.hive(at, front=)`); and a sapling of `parts.SAPLINGS`, birch alone, its table the sapling, its log, its leaves, the soil a rule plants it on and a trunk of 5 to 7, which stands to its tree as a crop to its plant: its cell grows the sapling at any stage and the tree's log without being told, found holding the log or the sapling's next stage it is grown and left as it stands, and found empty, the tree felled, it is at rest, `cut: <cell> is empty, where its rule plants minecraft:birch_sapling`, and planted again, no light declared as a need, since a sapling survives in the dark and only its growth asks for light (`Part.sapling(at, tree="birch")`) -- neither with a rig of its own, the hive meeting the game in `HoneyStation` and the sapling in `TreeFarm`; and, with the seventeenth group, a half of a red bed by the side its pillow lies on, which is the game's own `facing` for both halves, a plain block with no block entity and `occupied` never an argument, since who sleeps there is play (`Part.bed(at, head=, half="foot", color="red")`, `BEDS`), and one cell of a lit portal by the way its sheet runs (`Part.portal(at, axis=)`), a circuit refusing as it is made a half with no other half and a sheet that is no whole rectangle in obsidian of its own, corners and all -- neither with a rig of its own, the bed meeting the game in `IronFarm` and the portal in `PortalGoldFarm`; `circuit.py`, `Circuit`, parts with the ports they are met by, the nets their signal or their items must reach (`Net.kind`), the space they keep clear, the strokes its pistons are declared to make (`Stroke(name, piston, moves, returns)`, intent that no digest reads, with `pose` and `world_pose` the cells with a stroke out and a closure rule held as it is made, which admits a crop's or a sapling's cell, the stroke cutting the plant there, `cuts` and `world_cuts` naming those cells each stroke enters), the flights a machine that moves itself is declared to make (`Flight(name, port, cycle, step, cycles, carries=, after=)`: the travels of one cycle of its engine, each `extend`, `drop` or `retract`, the unit step a cycle carries its blocks on, how many cycles to its stop and the hand port that starts it, intent no digest reads, held as it is made to its own cells alone, with `flight_pose` and `world_flight_pose` the cells `k` cycles along, a circuit declaring one `destructive`, carried by `turned`, `mirrored`, `moved` and `relabeled` and refused by `joined` and `tiled`, and written in a schematic's intent as `Flights` only where declared, so every schematic written before keeps its bytes, and since the later track's eleventh group the charges a flight spends (`Flight.spends`, a last field, the rest cells of carried charges its last cycle leaves primed, so no later pose holds them, each a carried cell holding a `Part.tnt`, written as `Spends` only where not empty)) and the hand ports nobody walks to (`Port(..., walked=False)`, a hand port with no stand, said in a schematic as `Walked` only where false) and the roles its casing plays (`roles`, held to `casing.unfit`, and `placed_class_digest`, the class text as placed), with what its blocks hold and the entities standing in it (`block_entities`, `occupants`) and what it needs of where it stands (`needs`, `("sky", cell)` for each daylight detector, `("fall", cell)` for each cell a charge is spent in and, since the later track's thirteenth group, `("light", cell)` for each crop on farmland, which asks raw brightness 8 at its own cell (`CropBlock.canSurvive`), a kind of its own and never the detector's `sky`, since nothing about it is the sky's or the clock's to give and the writer keys a detector's words and a clock's borders on a sky need, nether wart asking none, and `world_needs`), its bench's form where it holds a charge (`Circuit.shelled(falls=None)`: the circuit unplaced in a hollow box of obsidian, the bounds of its claim reaching `SHELL_SHAFT`, 3, cells under its lowest fall cell and grown one cell on every side, each cell inside it the circuit leaves unclaimed kept `clear`, named `"<name>, shelled"`, its flights, ports, nets and tiles kept, `shell` true and written as `Shell` only where true -- what the game runs and never what a Builder writes) and a container cart holding items over an enabled hopper refused as it is made, naming both cells, settling its own shapes by the lower tier's rule and its dust by the game's wire rule, placed by a `Frame` whose origin is the floor block under its `(0, 0, 0)` (`up=-1` its floor course, which a machine may write), composed by `mirrored`, `moved`, `joined`, `tiled` and `relabeled`, what may grow in its cells besides what it lays (`grows`, intent no digest reads), the tracks and stalls its parts make -- a minecart on a rail part's cell the run of rails through it and that run's dead ends its stops (`Track`), a villager its own cell (`tracks`, `stalls`, `world_tracks`, `world_stalls`), derived and never declared, so no schematic key holds one -- each claiming the cell over every rail of a track and over each villager as `access`, held as made, a block there, another kind or a cell left out of the volume refused by name, as are a ring with no stop, two carts on one run and a cart mid-track, a claim a schematic written with `void=True` keeps only through its intent (a voided claim read with `intent=False` refused, naming the cell) and `read` only where its box reaches the claimed cell over a rail or a villager (a box stopping short refused, saying to read a row taller), and the copies of one unit it is made of (`Tiles`, held as made, with a tiling text one at every count and its digests, `tiling_digest` and `placed_tiling_digest`), written as a `.schem` that carries its intent while its cells are the ones written, its block entities and entities rendered at the schematic's DataVersion (`to_schematic`, `from_schematic`), and read off a world with its dust replayed and what it holds read at each chunk's own DataVersion (`read`); `stock.py`, the item ids the rules and rigs carry, the one hand-written machine file that names them, one id a name -- the sorter's six among them: `SORTED_FIRST`, `SORTED_SECOND` and `SORTED_THIRD` (an iron ingot, a gold ingot, redstone), `STRAY` and `STRAY_ELSE` (a coal, a flint) and `FILTER` (the stick a filter holds four of), and `COUNTER` (the iron nugget a hopper clock passes), each stacking to 64 and no block's id, and `WART`, nether wart, what PistonHarvester's chest gathers, the item a cut plant drops and the plant's own block id, and, since the later track's thirteenth group, `WATER_BUCKET` and `BUCKET`, what WaterHarvestField's dispensers hold at rest and after they have fired, `WHEAT`, `WHEAT_SEEDS`, `CARROT`, `POTATO` and `POISONOUS_POTATO`, what its chest gathers, and one entity type, `RIDER`, the pig BubbleElevator's scenario spawns and carries up and down its columns, the first id of the file that is no item, the fourteenth group's `HEN`, `COW` and `SHEEP`, the fifteenth's `BEE`, which HoneyStation's pens name beside its item `HONEYCOMB`, and the sixteenth's twenty-one, seventeen monsters and what a mob farm leaves about, a loose item, an arrow, an orb of experience and a bat, the others, and the seventeenth's `VILLAGER`, `IRON_GOLEM` and `ZOMBIFIED_PIGLIN`, twenty-nine in all; `ecology.py`, what a machine asks of the lava and the mobs round it: `lava_faults`, a lava source's box, `spawner_at`, the mob the spawner in a cell will try next or why that cannot be said, `MONSTERS` and `LEAVINGS`, what a farm's catches may hold and what it leaves, `golem_floors`, every cell a villager may summon an iron golem into, the game's own rule (`Villager.spawnGolemIfNeeded`, `IronGolem.checkSpawnObstruction`) asked of every column it might draw, and `PORTAL_FRAME`; `analog.py`, the comparator's arithmetic as a machine is built on it, the signal model's own; `casing.py`, the roles a casing plays -- `line`, `course`, `leaf` -- and whether a block fits one, the one home of a casing's fitness (`unfit`, `keep`, `at_cell` and `cross_of`, the second member of a casing's class a rule's cross-run stands on), its three name-list rows read off the bytecode and asked of no run; `catalog.py`, the plan's fifty requests and each written rule's entry -- fifty-five entries since the later track's eighteenth group, answering forty-five of the rows, its `Alu` in the module `alu` and the family `alus` answering "ALU, redstone computer" by the first of that row's two rules, its `Computer` not written and the row half open, the seventeenth's `IronFarm` in the module `ironfarm` and the family `ironworks` and its `PortalGoldFarm` in `goldfarm` and `portals`, the gold farm row's `NetherGoldFarm` not written and still open, and the sixteenth's `SpawnerGrinder` in the module `grinder` and the family `grinders` and its `MobTower` in `mobtower` and `towers`, the fifteenth's `HoneyStation` in the module `apiary` and the family `apiaries` and its `TreeFarm` in `timber` and `timbers`, the tree row's TNT form still open, and the fourteenth group's `ChickenCooker` in the module `cooker` and the family `cookers`, its `CrammingPen` in `pens` and `pens` and its `ShearStation` in `shears` and `shears`, the pen and the station answering "cow and sheep farms" together -- which imports `stock`'s sorted kinds and no rule, and `ANSWERS`, where a written rule answers a row that writes it under another name -- `PistonDoor3` the 3×3 row's `PistonDoor(3,3)`, `PistonDoor4` the 4×4 row's `PistonDoor(4,4)`, `CombinationLock` the item-frame keys row's `FrameLock`, `BambooFarm` the "sugar cane, bamboo" row's `CaneFarm`, which the two answer together -- since the rows are the plan's text and do not move, `row()` finding such a class by it, and `Own`, a sample's value its rule holds as a class attribute (`Own("SAMPLE")`), which `samples()` reads off the class, so a raw `RuleEntry.samples` may hold one and samples are read through `samples()`, never off the entry, an `Own` naming no public data attribute of the rule's class -- one it does not hold, a private name, or a method, a class or a descriptor -- refused with an `NBTError` naming the entry; `rigs.py`, the part rigs and their twins, 146 cases, and the 50 piston rigs of `motion_cases()`, family `motion`, beside the three hand tables the probe and the suite hold them to (`MOTION_TRAVELS`, `MOTION_HELD`, `MOTION_TWIN_FAILS`), in fourteen step verbs; `scenario.py`, the steps the game is asked -- format 2's `Put`, `Holds` and `Lying`, and format 3's `Still`, two still readings running whose `Snapshot` after it is a pose, and format 4's `Grow`, a box handed the random ticks the bench otherwise holds at none, until a cell holds a block where it is told to stop, and format 5's (the harness change H1) entities, a player, the world and the clock -- `Spawn`, `Present`, `Entities`, `Follow`, `Discard`, `Stand`, `Hurt`, `UseItem`, `Ride`, `Effect`, `Raid`, `Place`, `Biome`, `Structure`, `AwaitClock` and `Read`, ranges where a count is chance, and a scenario's `Plan` (environment, dimension, reach, explosive, leaves, trips), digested only where it is not the default -- among them -- cases in eight turns and hands, hash classes, the ticker order no hash class covers (`ticker_ordered`) and the tap and the furnace fed on its three faces it passes over, read off a schematic's stored block entities, a case's clock set at most once and as its first step (`_at_rest_rule`: its executions run staggered in one level with one clock), the verdict lookup and a bench's local verdict files (`read_local_verdicts`), with no world and none of the world checks in it; `proven.py`, **generated** by `tools/probe_machines.py`, the verdicts and the play table, 26.4.1's since the rerun of 2026-12-22 (`python tools/probe_machines.py --version 26.4.1 --all --heap 24G`), every verdict as it was at 26.4 but for its game, its seamed residues and its chance fields, as at 26.4's rerun of 2026-12-10 every verdict had been as at 26.3; `proof.py`, `proof_of`'s eight steps to `run` or `static`, each naming its `reason` (`REASONS`), the tiled path to `tiled` -- a rule made of copies of one unit (`Tiles`) whose tiling the game ran at 1, 2 and 3 units in the generated `proven.TILINGS`, at any other count, its item class open on a second filling as a casing class opens on a second member -- and the class path to `equivalent` -- a casing class open in the generated `proven.CLASSES` once two layouts of it passed at the frame, a rule's cross-run the second, a closed class one with a member that failed, and a `Mix` earning `equivalent` at most -- over the shipped table with any verdict file a Builder was handed merged in (`merged_verdicts`, `Builder(verdicts=)`), and `refuse_proof`, the one home of a proof refusal's words, by reason, a world a newer game saved pointed at `proof='static'` and the steps after a game update below, never at opening it in the newer game, and since the later track's eleventh group `proof_subject(placed)`, the layout whose proof stands for a placed circuit -- itself, or, where a flight of it spends a charge, its shelled form placed by the same frame, so the site's hash class, its seam and the shifts `nearest_interior` names are the shell's box's while the chunks asked are the machine's own -- with `proof_of(..., shell=True)` setting `Proof.shell`, said `, in an obsidian shell`; `standing.py`, play (`played`), the signal check with its surroundings rule -- what a machine's items reach among it, what a stroke moves away from beside it, and a jammed piston of its own refused -- the motion check (`motion_check`, check 13: each piston's extension and return replayed by `craft.motion` from the rule's rest and held to its declared stroke, a crop's or a sapling's cell the stroke cuts expected empty after its return and every other cell as the rest has it, a block an extension pushes that is no block of the machine a fault whatever the proof but, since the later track's fifteenth group, one its rule lets grow where it stands (`world_grows()`, the very cells a pop is let in), so a trunk grown beside the rams that fell it is no stranger while a stone in its place still is, and a declared stroke held to its `moves` all the same, `stroke_poses` reading each stroke `rest`, `out`, `moving` or `neither`), and `Circuit.verify`, each block entity and entity held at rest to what its rule's holds -- but never a stall's villager, at rest whatever it holds, its type, profession, level and trades never compared by `verify(at_rest=True)`, as the writer leaves any villager it finds in its stall, nor a cart carrying a passenger, which gives only its mid-trip line and is not held to its occupant -- a stroke read by its pose -- one mid-stroke held to its blocks conserved, each carried block read by its `blockState` alone -- a flying machine by the whole pose its engine stands in (`flight_poses`: at rest, `k` cycles along a flight, moving, or in none), and `motion=` asking check 13, which judges a flying machine by its flights, each chain from rest by `motion.flight`: torn, stopped short, never stopped, stopped by a block of the world's, pushing a block it does not carry, popping one, sweeping outside its claim, off its declared pose after a cycle, or not home after out and back, each a fault whatever the proof; and since the later track's eleventh group two ways a machine stands at rest but for what its work spends, each one line from `verify(at_rest=True)`, the second named by `finish()` in `machines_not_at_rest` too: a container cart on its track holding fewer of what its rule loads and nothing else (`delivered: the cart at <cell> holds <n> of the <m> its rule loads`, what the sinks of the item net from the hopper under a stop of its track hold play and never compared, while a filter or a gate off its count stays a finding), and an engine home again at the last pose of its chain, the rest less the charge its flight spent (`spent: <cell> is empty, where its rule hangs its charge`); `mixin.py`, `Builder.machine` -- checks 0 to 14 over the whole plan (a cell its rule lets grow found holding what grows there left as it stands at 9, before `dig=` is asked, a void in the paste, and its piston's cut or push of it no fault at 13, so a farm written again keeps its harvest; what the static checks leave unjudged passed at `tiled` as at `run` and `equivalent`; a piston written retracted and its strokes judged at 13, a stroke found out left as it stands and one mid-stroke refused at 9, `MachineResult.strokes` saying which; a flying machine written only with `allow_destruction=True` from a worksite's builder (checks 1 and 2), its engine found whole in a pose of a flight left as it stands at 9 and found moving or half out of place refused there, `MachineResult.flights` saying where, its flights judged at 13 and what starts each travel, each chunk border its flight crosses and entities and a rider named not judged whatever the proof, so `proof="static"` never writes one; a hand port nobody walks to left out of the walk at 14 and named in `unjudged`; the sky over each daylight detector judged at 5 -- the overworld, and every cell over it to the world's top empty, stricter than the game, whose sky light passes glass -- and, since the later track's thirteenth group, the light each farmland crop asks by the same column scan (`_over_column`), in the crop's own words, `the crop at <cell> needs light, raw brightness 8 at its own cell (CropBlock.canSurvive), which this writer gives it only by open sky`, stricter than the game, which keeps a crop under glass and one a lamp lights to 8, with no not-judged line and no clock made of it, since open sky is raw brightness 15 at every hour, and asked again by `finish()`; each chunk border a clock's box crosses named in `unjudged`, a clock known by structure, a loop the signal model finds or a daylight detector, since the test server force-loads every chunk a case stands in), then (15) one paste a chunk at that chunk's DataVersion, each block entity in that version's form, and one paste an entity chunk for its item frames and minecarts; and, for a circuit holding a charge, since the later track's eleventh group: a shelled circuit refused by name at 1, whatever the proof; the proof asked of `proof_subject` at 3; the world's `tnt_explodes` read at 4 from `data/minecraft/game_rules.dat` with the lower tier's NBT reader -- off refused, since `TntBlock.prime` reads it first and nothing would be primed, absent taken as the game's default, on, and named in `unjudged`, a file that does not read refused naming the cause; at 5 rule S, labeled S wherever it is said and never run -- in the nine columns round each fall cell the 9 cells under its level empty, air as the game loads it -- and the blast (`MachineResult.blast`, the box 8 round where the charge bursts, the first block under it or `FUSE_FALL`, 80, cells down, since in its 80 ticks it falls 79.8), refused where it leaves the worksite's snapshot, meets a protected zone or meets another worksite's box, with no fire within reach of a charge's cell at any pose and no lava within its random tick's (`_burn_faults`, since a signal is not all that primes one) and no signal source of the world's within two blocks of the engine's corridor (`_corridor_faults`); at 13 `motion.flight` priming exactly the cells the flights declare spent, at their last cycle and none earlier, and `motion.flight_signals` finding nothing; and at 9 an engine found home spent laid again at rest, every cell of its rule, its levers off and its charge hung, `MachineResult.flights` saying `rearmed`, while a cart found on its track and the sinks of its item net are left as they stand and counted in `MachineResult.holding`; and, for a circuit holding a `Part.stream` or a `Part.bubbles`, since the later track's twelfth group, at 2 every stream cell passed only where its state is the captured table's, looked up again, and refused naming the captures run otherwise, and at 11 `survey.settled` over the whole plan with its volume emptied, each cell it names refused by cell and what it becomes, and, since `settled` judges none of the world's own water, the world's water source directly over a cell the plan lays as a bubble column, soul sand or a magma block refused by that cell, naming the column it becomes (`LiquidBlock.tryScheduleBubbleBlockColumn`, `BubbleColumnBlock.getColumnState`, javap 26.4), and so a world column of the other drag there and a cell there that cannot be read -- the whole plan read, written or standing already, so a rerun that writes nothing is held to it as the first write is -- and `MachineResult`; `amenities.py`, `LampSwitch`, the phase-1 slice, its casing of role `line` -- a block, a Material, or a Mix picked at the world cell -- with its cross-run on its class's second member (`cross()`, andesite on stone) among its cases, which `examples/lamp_switch.py` lays the guarded way, refusing a `--name` that is not one plain directory under the world's `worksites` on every system -- no separator, colon, NUL or other character Windows refuses, no trailing space or period, no Windows device name, no leading `.retiring-` -- and leaving a directory there with no manifest alone, its `lay` every machine example's session -- which writes with `dig=True`, so natural ground and cover in a machine's cells or the space it keeps clear, a flyer's corridor and flight among them, stone or short grass, are taken out and listed (`taken out of its way`) and only what somebody built there is refused, and hands its `allow_destruction=` (False) to the writer as it is, `examples/flying_machine.py` alone passing True -- its first line naming the casing only where the rule has one (`casing` None, as `NightLights`' is, says none), `then_result=` a line on the writer's `MachineResult`, never beside `then=`, `before=`, since the later track's sixteenth group, the work a site needs that is no part of the machine, a dungeon taken down or a ladder hung, done through the session's Builder before the machine is written, its boxes audited, counted and read back from the disk as the machine's own is, a `doorstep` then allowed to be a function of the placed circuit, and never a way past `dig=True` to `overwrite=True`, and `crossings()` what that result names of each chunk border a clock crosses, in the writer's words -- through which `examples/night_lights.py`, `switched_lights.py`, `repeater_clock.py`, `hopper_clock.py` and `daylight_clock.py` lay group 1's five rules, each its `use()` line and those crossings; and `itemways.py`, `HopperRun`, the phase-2 slice, its casing of role `course` and a cross-run likewise, five hoppers carrying what is put in the first round a corner into a chest, one item each 8 game ticks, the first in the chest 29 ticks after the put and all 64 by 533 in each of its eight turns (`fixtures/machines/itemways.json`), which `examples/hopper_run.py` lays through `lamp_switch.lay`, and `ItemSorter`, the catalog's "item sorter, overflow, chained" at one, two and three kinds of `ItemSorter.SAMPLE` on stone, each slice a filter hopper read by a comparator that unlocks the gate hopper under it through dust, a repeater and a torch, each stream hopper a tap, its casing of role `line`, written keeping 42 of each kind -- 41 in its filter beside four sticks named `filter`, one in its gate -- so what goes in is what its chest gains, its twin every repeater turned round, which no static check refuses, the three passing in each of their eight turns at all 256 hash classes and 16 seamed residues, 2,720 copies a turn, every measure the bytecode's arithmetic to the tick (three kinds: the first iron ingot in its chest 32 ticks after the put, the overflow's strays all in at 38, the last redstone at 870), and its twin failing in every copy (`fixtures/machines/sorters.json`), which `examples/item_sorter.py` lays through `lamp_switch.lay`; and `pistons.py`, `RetractableBridge`, the phase-3 slice, a sticky piston lifting one block into the gap of a walkway and pulling it back, fed by a floor lever through a dot of dust and a block of casing beside the piston, its deck of role `leaf`, its twin a piston that is not sticky, which the motion check refuses, and `crossing` the walk it is laid for, which `examples/retractable_bridge.py` lays through `lamp_switch.lay`, the bridge passing in each of its eight turns at all 256 hash classes and 16 seamed residues, 2,720 copies a turn, out 3 ticks after the lever and back 3 after it is pushed back, and its twin failing in every copy, its deck left out (`fixtures/machines/pistons.json`, written by `python tools/probe_machines.py --version 26.3 --all` on 2026-11-29), and `PistonDoor`, the catalog's "piston door 2×2" at that one size, four sticky pistons pushing two leaves each side into a doorway two wide and two high, open at rest since a piston is written retracted, the upper pistons fed from one lintel line of dust and the lower by quasi-connectivity alone, its leaves of role `leaf`, its twin its lower west piston not sticky, which the motion check refuses, and `passage` the walk through its doorway, which `examples/piston_door.py` lays through `lamp_switch.lay`, the door passing in each of its eight turns at every class and residue, 2,720 copies a turn, shut 3 ticks after the pull and open 3 after the second, and its twin failing in every copy (`fixtures/machines/doors.json`; the doors and sorters families each written by its own run, `python tools/probe_machines.py --version 26.3 --family doors` and `--family sorters`, on 2026-11-29, leaving the six families before them byte for byte) -- each of the two written only at `run`, since the static checks leave its net unjudged; and the core set's first group, lighting and clocks, its three families each written by its own run on 2026-11-30 (`python tools/probe_machines.py --version 26.3 --family sensors`, `--family lights` and `--family clocks`), leaving the eight before them byte for byte: `sensors.py`, `ObserverTap`, a slice, a floor lever in the cell an observer watches and a lamp behind it, watching north, up or down, which proves `Part.observer` in the game -- the lamp dark at 1 and lit at 2 after either throw, lit at 7 and dark at 8, 10 copies of 10 in each of its eight turns, its twin the observer turned round (`fixtures/machines/sensors.json`); in `amenities.py`, `NightLights`, the catalog's "automatic lighting", one or five lamps round an inverted daylight detector, no casing and no port, its stimulus the sky, which it declares as its need, dark at the bench's noon and lit with the detector at 11 and at 6, 21 ticks after the clock is set to 18000 or 13000, its twin the detector not inverted, and `SwitchedLights`, the catalog's "concealed lighting with observers" -- with none, since an observer's output is a pulse and never a level -- a lever on a wall carrying its level up through blocks and two torches to dust on top of a ceiling of lamps, 1 to 14 built and 4 run, dark at 3 and lit at 4 after the pull, lit at 7 and dark at 8 after the push back, 2,720 copies of 2,720 a turn, its twin the lever's block glass (`fixtures/machines/lights.json`); and the family `clocks` (`fixtures/machines/clocks.json`): `timing.py`, `RepeaterClock`, the catalog's "repeater-loop clock", a torch and two repeaters in a ring of dust held dark by a second torch the enable lever puts out, period `4 (1 + d1 + d2)`, run at delays (1, 1) and (4, 4), and `DaylightClock`, "daylight clock, dusk and dawn", an inverted detector, a repeater making any power of it a full signal and an observer watching that repeater blinking the lamp behind it once as the repeater turns each way, no enable, `night()` the same circuit at its night stand, which its `dawn` case runs from -- the one case shape allowed to start away from rest -- the repeater 2 ticks and the lamp 4 after the detector's own change in every copy; and in `itemways.py`, `HopperClock`, the catalog's "hopper clock", two hoppers passing `items` iron nuggets (`stock.COUNTER`) back and forth, each read by a comparator in subtract mode whose side input is its own hopper's lock line, the two comparators the latch, a torch the enable lever puts out holding A's lock line so every item drains home, period `16 items + 4`, run at 1 and 5 items, its lock repeaters at delay 3 so the latch never meets an item in the tick its side rises; each lever clock passing at every class and residue, 2,720 copies of 2,720 a turn, every edge at its arithmetic's tick, and stopped mid phase coming to rest -- the hopper clock with every item home -- and each twin failing in every copy; every one of the six written only at `run`, since the static checks leave a clock's net, an observer's pulse and a detector's cell unjudged, each sample on stone (the night lights on none), and `examples/night_lights.py`, `switched_lights.py`, `repeater_clock.py`, `hopper_clock.py` and `daylight_clock.py` laying the five catalog rules through `lamp_switch.lay` with a `use()` line; and the core set's second group, doors and lock, its three families each written by its own run on 2026-11-30 (`python tools/probe_machines.py --version 26.3 --family entrances`, `--family doors3` and `--family locks`), leaving the eleven before them byte for byte: `hatches.py`, `HatchEntrance`, the catalog's "trapdoor and lever", a trapdoor flush in a floor over a ladder shaft, shut at rest and opened by a floor lever beside it -- through the lever's block at width 1, through dust on the far rim at width 2 -- in the tick of the pull, and shut in the tick of the push back, iron at widths 1 and 2 and oak at width 1, the one rule of the group whose net the static checks judge, its twin the blocks that carry the lever's power glass, and its `passage` walked with a ladder standing in each open trapdoor's cell, the game's own rule for climbing one; `hidden.py`, `HiddenDoor`, the catalog's "bookshelf door" (the row's `HiddenDoor("bookshelf")`), an opening one wide and two high in a wall face, two leaves pushed across its back by two stacked sticky pistons, the lower powered by quasi-connectivity from the face block the lever hangs on, open at rest and recessed a block, shut 3 ticks after the pull and open 3 after the push back, its twin the lower piston not sticky, which the motion check refuses; `door3.py`, `PistonDoor3`, the catalog's "piston door 3×3", which `PistonDoor(3, 3)` now refuses naming, every other size's refusal as it was but (4, 4)'s, which since the seventh group names `PistonDoor4`: nine sticky pistons, eight leaves and a honey block in the west middle cell that carries the center leaf two cells on a double extender, between four obsidian anchors it cannot drag, sequenced by repeaters of delay 1, 2 and 4 and an observer's pulse, 113 blocks, shut 13 ticks after the pull and open 14 after the push back, declaring no stroke, so its scenario's `Expect`s are its proof and the game alone fails its twin, the front piston not sticky; and `locks.py`, `CombinationLock`, the catalog's "combination locks" and "item-frame keys", a dial frame and a key frame each read by a comparator and compared by two cross-fed subtracting comparators round one block, a torch on it lighting a lamp where the two stand at one turn, twelve comparators and no dust, proven as a truth table of seventeen written (dial, key) pairs -- equal at 0, 3 and 7, and every adjacent pair both ways -- since no bench step turns a frame, its twin the last relay of the dial's way turned round; the hatch of width 1 and the lock holding no dust, 10 copies of 10 in every case, the rest at every class and residue, 2,720 copies of 2,720 a turn, every twin failing in every copy (`fixtures/machines/entrances.json`, `doors3.json` and `locks.json`); the hatch writable at `proof="static"`, both piston doors and the lock only at `run`, every sample on stone; and `examples/hatch_entrance.py`, `hidden_door.py`, `piston_door_3x3.py` and `combination_lock.py` laying the four through `lamp_switch.lay`, each door's `use()` line walking its passage first; and the core set's third group, smelter and farms, its three families each written by its own run on 2026-12-01 (`python tools/probe_machines.py --version 26.3 --family smelters`, `--family canes` and `--family gourds`) once `--all` had run the fourteen before them again under the driver its growth step changed, and `--family sorters` giving ItemSorter its tiles, each leaving every other family byte for byte: `smelters.py`, `SmelterArray`, the catalog's "auto-smelters", a row of furnaces each fed at its own hoppers over it and behind it, its output pulled by a line of hoppers under the row into a chest, 1 to 25 units (`MOST`, past which the line carries less than the furnaces make), fed one of `stock.SMELTS` (raw iron, gold or copper), since a furnace takes any item and one it cannot smelt stops it, the first ingot in the chest 210 ticks after the puts and all of them by `610 + 7 or 8 (n - 1)` by frame, in every copy, its twin unit 0's ore hopper turned away; `canes.py`, `CaneFarm`, the catalog's "sugar cane, bamboo" for sugar cane alone, a column of cane on mud beside still water (`Part.water`) cut at its third cell by a piston its observer fires through one dust, the canes falling onto the mud into the hopper under it, an empty buffer column at each end of the row so a cane squeezed by the arm has an open side to leave by, and a lamp over each column's water against spawns, its cane grown three high 31 ticks after its `Grow` and 24 in `staggered`, its twin every observer turned away; and `gourds.py`, `GourdFarm`, the catalog's "melon, pumpkin", a stem at age 7 on moist farmland whose one open side is mud, an observer on the stem, not the fruit, firing a piston beyond the fruit through dust that stops at the next unit, the fruit's drop pushed toward the stem's cell onto hoppers under the mud and the farmland, one shell of glass the sky reaches the stem through and a lamp beside it, each stem grown `until` it attaches, its twin every observer watching up; each a tiling at 1, 2 and 3 units, longer rows `tiled`, the first cane and the stems laid by the writer, nothing planted by hand, every rule case passing in every copy of its eight turns -- 10 for the array, 2,720 at every class and residue for each farm -- and each twin failing in every copy (`fixtures/machines/smelters.json`, `canes.json`, `gourds.json`), the two farms written at `run`, `equivalent` or `tiled` only, since with no declared net what reaches what is not judged, and the array, which holds no signal source and has no net to declare, refused in a casing the game did not run by the default `proof=` and written at `proof="static"`, its result naming the route from a furnace to the chest as not judged, every sample on stone; and `examples/smelter_array.py`, `cane_farm.py` and `gourd_farm.py` laying the three through `lamp_switch.lay` with a `use()` line; and the core set's fourth group, flying machine and display, its two families each written by its own run, `python tools/probe_machines.py --version 26.3 --family flyers` on 2026-12-01 and `--family displays` finishing on 2026-12-02, leaving the seventeen before them byte for byte, since no driver step was added: `flying.py`, `FlyingMachine`, the catalog's "slime and honey flying machines", an engine of eight blocks -- two observers, two sticky pistons, four slime or four honey, each observer directly behind its own piston so that no sticky block is ever powered -- that flies `distance` blocks between two docks of obsidian, a lever at each dock sending it to the other, level (its eight frames the four compass headings in both hands), `up` or `down`, the upright's top lever lighting a lamp the top observer watches and hanging `distance + 6` up with no stand, its port not walked to; no net and no stroke, its two flights `out` and `back` (each cycle a piston's extension and dropped return, then the other's extension and return), a tiling of one block of corridor at distances 1, 2 and 3 and `tiled` at any other, destructive, its twin the lead half's piston plain, which `motion.flight` tears at the first travel of cycle 2; every heading in both sticky blocks at 1, 2 and 3 passing in each of its eight turns at all 256 hash classes and 16 seamed residues, 2,720 copies a turn, each leg still `4 + 10 d` ticks after its lever and 4 more for the leg the top lever's push back starts, and its twin failing at `out_1` in every copy (`fixtures/machines/flyers.json`); and `displays.py`, `SevenSegment`, the catalog's "7-segment displays", one digit of four floor levers (8, 4, 2, 1) and seven lamps decoded by twenty torches -- four inverters, nine terms, seven outputs -- 1,165 blocks on stone from a literal table, its truth table held with no game, codes 10 to 15 showing 2 to 7, its twin segment `g`'s output block of glass, which `unreached` refuses; the sixteen codes read along a Gray path `SETTLE`, 20 ticks, after each lever, so the blink a static hazard leaves on segment `f` between reads is no fault, passing in each of its eight turns at every class and residue and its twin failing at the read at rest in every copy (`fixtures/machines/displays.json`); the flyer written at `run` or `tiled` only, the display at `run` on stone and at `proof="static"` in another casing; and `examples/flying_machine.py` and `seven_segment.py` laying the two through `lamp_switch.lay` with a `use()` line, the first passing `allow_destruction=True`; and the later track's fifth group, the rest of the doors, its four families each written by its own run on 2026-12-09 (`python tools/probe_machines.py --version 26.3 --family jebs`, `--family vaults`, `--family paintings` and `--family bookkeys`), leaving the nineteen before them byte for byte, since no driver step was added: `flush.py`, `JebDoor`, the catalog's "vault and Jeb doors, repeater cascade" for its Jeb half, a flush door two wide and two high across a passage two high, four sticky pistons buried under the floor and over the ceiling drawing its leaves into both, toggled by a stone button on each side through one waxed copper bulb two comparators read, the high pistons fed at once and the low through a repeater each, 85 blocks, shut 6 ticks after a press, its doorway's lower cells air 4 after the next and its leaves home at 6, a press while it moves changing nothing since a stone button holds its line 20 ticks, its twin its low west piston not sticky, which the motion check refuses; `staged.py`, `VaultDoor`, the same row's vault half, two layers of `PistonDoor`'s geometry in a wall three thick, one lever driving both through a cascade of repeaters -- a short way to the inner layer, a long way round to the outer and on to the inner -- so shutting the inner layer is shut at 4 and the outer at 10, and opening the outer is open at 10 and the inner at 18, 109 blocks, at two layers alone, its twin a repeater of the long way turned round, which opens the inner layer first and which no static check refuses; `gallery.py`, `PaintingDoor`, the catalog's "painting door", a doorway one wide and two high hidden by two paintings one block square on each face, each hung on a dead coral wall fan in the doorway (`FANS`, the five), which is solid and has no collision, so a walker passes through both, 34 blocks and four paintings over a floor two cells round the doorway so that a dropped painting lands on it, no redstone and nothing moving, judged statically -- what keeps a painting hung the circuit and the writer hold -- so the sample, `kebab` under `aztec` on dead tube coral, is written at `run` and any other casing, fan or pair at `proof="static"`, neither positional nor chiral, its twin the upper fan a repeater standing on the lower, which the game removes at its first neighbor update and the writer's footing audit refuses; and `bookkey.py`, `BookKey`, the book half of the "bookshelf door" row and a lectern for a dial in the "combination locks" row, `HiddenDoor`'s door shut by `CombinationLock`'s core with a lectern where each frame hung, the dial in the room read through the face and the key behind it, open only while the dial stands at the key page, the door refused at any book but 15 pages and key 7 (`RUN_DOOR`) and at any dial page but its key since no bench step turns a page, and `BookKey("lamp", ...)` the lock alone at any pages, key and page, its cases the lamp's seventeen (page, key) pairs, its twin, and the door at rest, the door shut by the arithmetic 8 ticks after a page turned up past the key and 16 after one turned down, which no run shows; every rule case passing in every copy of its eight turns -- the three doors at all 256 hash classes and 16 seamed residues, 2,720 copies a turn, the painting door and the lamp 10 copies, one an execution -- and every twin failing in every copy (`fixtures/machines/jebs.json`, `vaults.json`, `paintings.json`, `bookkeys.json`); the three doors written only at `run`, the static checks leaving a net through a bulb's flip or a settling piston unjudged, the lamp and the painting door at `run` on stone and `proof="static"` otherwise; and `examples/jeb_door.py`, `vault_door.py`, `painting_door.py` and `book_key.py` laying the four through `lamp_switch.lay` with a `use()` line, each door walking its passage first, the lamp having none; and the later track's sixth group, memory and arithmetic, its four families each written by its own run on 2026-12-09 (`python tools/probe_machines.py --version 26.3 --family flipflops`, `--family memories`, `--family rams --heap 24G` and `--family adders --heap 24G`), leaving the twenty-three before them byte for byte, since no driver step was added, each rule exported from `machines` as well as its module: `flipflops.py`, `TFlipFlop`, the catalog's "T flip-flops", a stone button on a block, a waxed copper bulb beside it, a comparator reading the bulb and a lamp, six cells, the lamp lit 2 ticks after the press that lights the bulb and dark 6 after the press that puts it out, or with `lamp=False` the bulb the read-out, its "(bulb; dropper)" answered by the bulb alone since a bare pair of droppers does not toggle, and with its lamp `toggle_row(1)`, whose layout it owns and whose tiling it declares at a count of 1, its twin the mount of glass; `memory.py`, `MemoryArray`, the "memory cells, T flip-flop arrays, RAM" row's cells and arrays, a row of `count` toggle cells (the flip-flop's unit at a step of 5) or latch cells (a ring of three repeaters and a subtracting comparator at a step of 7, set and reset by two buttons, lit 2 ticks after its set and dark 10 after its reset; set and reset pressed in one tick leave a pulse going round the ring, on 4 ticks and off 4, until reset is pressed again), declared as tiles and run at toggle counts 2 and 3 and latch counts 1, 2 and 3, `tiled` past them, its twin the latch of one with its reset repeater turned round; `ram.py`, `Ram`, the same row's RAM, four words of four bits, 1,325 blocks in a box 32 by 5 by 28, each bit a repeater locked by a repeater facing into its side, a word's lock line the OR of its not-selected line and the not-writing bus, so a word is unlocked only while it is addressed and the write button held, a torch a bit gating the read onto four lamps, every read 24 ticks after a lever and 40 after the button, its twin one lock repeater turned round and its latch written unlocked, seamed at 42.9% of sites facing south or north and 48.7% east or west; and `adders.py`, `Calculator`, the catalog's "calculators", a four-bit ripple adder of six subtracting comparators a bit and no torch, every comparator's side fed by a repeater facing into it, 572 blocks in a box 42 by 3 by 15, eight floor levers and five lamps showing 0 to 30, every lamp settled 66 ticks after a lever, a lamp blinking up to three seconds while a carry ripples, its twin bit 1's carry repeater turned round, which no static check refuses; every rule case passing in every copy of its eight turns -- the flip-flop and the rows 10 copies, one an execution, the RAM and the calculator at all 256 hash classes and 16 seamed residues, 2,720 copies a turn, the calculator reading all 256 sums along a Gray path -- and every twin failing in every copy (`fixtures/machines/flipflops.json`, `memories.json`, `rams.json`, `adders.json`); the flip-flop, the rows and the RAM written only at `run` (or `tiled`), the static checks leaving a net a button starts unjudged, and the calculator at `run` on stone and `proof="static"` otherwise; what any of them holds play, kept in the world like a lever's position; and `examples/t_flip_flop.py`, `memory_array.py`, `ram.py` and `calculator.py` laying the four through `lamp_switch.lay` with a `use()` line, none with a `--proof` -- `tests/test_group6_examples.py` lays the flip-flop and the row at `--at 8 8`, class 0, and at the seamed `--at 8 -1`, which their verdicts cover, the RAM at `--at 12 2`, class 4, refused at the seamed `--at 12 -6`, and the calculator at `--at -5 8`, class 4, refused at the seamed `--at 8 -6`, the calculator's scene tests in the stone scene with a column of finished air chunks west of it (x -32..-17, z -16..47), since the writer reads the chunks 16 blocks round each lever and without them refuses even a dry run, chunk (-2, 1) not generated); and the later track's seventh group, elevators, bolts and the big door, its three families each written by its own run on 2026-12-10 at 26.4 (`python tools/probe_machines.py --version 26.4 --family lifts`, `--family doors4` and `--family bolts`), leaving the twenty-seven before them byte for byte, since no driver step was added, each rule exported from `machines` as well as its module, and nothing the group's design made conditional dropped: `lifts.py`, `PistonElevator`, the catalog's "piston elevators", `FlyingMachine`'s upright slime engine with a deck stuck to its lowest slime, flown between two obsidian docks `rise` blocks apart by four stone buttons, a go and a call at each floor, each powering a block of casing and the block a dust a trigger observer watches, so no observer watches a button, a deck of slime refused by name (a moving slime block sets what it carries going a block a tick, `moveCollidedEntities`) and of honey, which slime does not stick to, the two floor cells beside the resting slime obsidian plugs, 51 blocks at rise 3, two flights declared, so destructive, and a tiling of one slice of shaft, run at rises 1, 2 and 3 and `tiled` past them, below rise 3 the deck boarded from the side since the upper landing stands over the lower, `go_up` `6 + 10 d` ticks from rise 2 and 24 at rise 1, seamed at 7.86% of sites facing south or north and 10.79% east or west at rise 3, its twin a deck of glazed terracotta the engine leaves behind; `door4.py`, `PistonDoor4`, the catalog's "piston door 4×4", which `PistonDoor(4, 4)` now refuses naming and `ANSWERS` records as `PistonDoor(4,4)`, sixteen sticky pistons -- eight side pistons and four of `PistonDoor3`'s double extenders, two honey and two slime carriers -- shutting a doorway four wide and four high at one lever's pull, 15 ticks, and opening it 16 after the push back, 220 blocks in a box 11 by 15 by 5, the threshold and face round its middle columns and the blocks under its bottom back pistons obsidian whatever the casing, since honey and slime drag any other block there, declaring no stroke, its twin the lower east front piston not sticky; and `bolts.py`, `PistonBolt`, the catalog's "piston bolts", rail-less, a chest minecart pushed down a diagonal staircase of plain pistons, a block east and a block south in turn, one pusher a game tick from one floor lever, the hopper under the last cell taking its item `length + 1` ticks after the pull against a powered-rail diagonal's `1.25 length`, run at lengths 8, 12 and 16, its tiling's counts 1, 2 and 3, and `tiled` past them, going one way, once, and sent again by laying it again over itself, since a minecart is set down only on a rail, its twin the second east pusher turned away; every rule case passing in every copy of its eight turns at all 256 hash classes and 16 seamed residues, 2,720 copies a turn, and every twin failing in every copy (`fixtures/machines/lifts.json`, `doors4.json`, `bolts.json`); all three written only at `run` (or `tiled`), the static checks leaving every travel an observer's pulse starts unjudged, so `proof="static"` writes none; and `examples/piston_elevator.py`, `piston_door_4x4.py` and `piston_bolt.py` laying the three through `lamp_switch.lay` with a line after the result, the elevator passing `allow_destruction=True`, none with a `--proof` -- `tests/test_group7_examples.py` lays each at `--at 8 8`, the elevator at class 0, the door at 1 and the bolt at 9, and refuses each at the seamed `--at 8 -1`); and the later track's eighth group, music, fireworks and bamboo, its three families each written by its own run on 2026-12-11 at 26.4 (`python tools/probe_machines.py --version 26.4 --family notes`, `--family shows` and `--family bamboos`), leaving the thirty before them byte for byte, since no driver step was added, each rule exported from `machines` as well as its module: `sequence.py`, the spine two rules share, a floor lever and one line of repeaters in which each station stands as a block of the line -- the repeater before it powering it strongly, the stations beside it reading that in the same tick and the repeater after it carrying the line on -- station `k` changing `T_k = 2 (after_0 + ... + after_k)` game ticks after the lever, rising at the pull and falling at the push back, with no dust, piston or torch, so a verdict covers every site; `music.py`, `NoteSequencer`, the catalog's "note block music", a tune of `Beat`s, each `after` redstone ticks behind the one before and one to three `Note`s of an instrument and a pitch, each note block on the block that gives its instrument (`INSTRUMENTS`, twenty: waxed copper for the trumpets, soul sand for the cow bell, sand on a block of casing for the snare, no head's) and the cell over it kept clear, its sample eight beats of eleven note blocks on stone, every note block powered 2, 6, 14, 20, 32, 34, 50 and 60 ticks after the pull and unpowered as long after the push back, its twin the repeater before beat 4 turned round, silent from beat 4 on -- its sound never observed, since no run hears a note, the scenario reading each note block's `powered`; `fireworks.py`, `FireworkShow`, the catalog's "fireworks displays", the same spine with a dispenser where a note block stands, a show of `Volley`s, each `after` redstone ticks behind the one before and one to three stacks of firework rockets (`stock.ROCKET`, each a `Stack` holding a `contents.Fireworks`), its sample five volleys of ten dispensers of 16 rockets each, armed 4, 10, 20, 28 and 42 ticks after each of two pulls, each dispenser holding one rocket fewer 4 ticks later and disarmed as long after the push back, three cells over each dispenser kept clear, its twin the repeater before volley 3 turned round, a show with a volley one or two redstone ticks behind the one before refused as a sample of the game's; and `bamboo.py`, `BambooFarm`, the bamboo half of the catalog's "sugar cane, bamboo" beside `CaneFarm` (`ANSWERS`), 1 to 7 columns (`MOST`) of bamboo two high under a glass cap, each cut in the tick its stroke starts by a piston one floor lever's line of dust on glass powers by quasi-connectivity, the cut piece pushed into a drop shaft over one serpentine line of hoppers to one chest, a glowstone lamp a unit against spawns, run at 1, 2, 3 and 7 units and `tiled` at 4 to 6, each stroke out and back in 3 ticks in every copy and the chest gaining every piece within `60 + 32 count` ticks of each push back, its twin its line one dust short of the lever, so column 0's piston never fires; every rule case passing in every copy of its eight turns -- the sequencer and the show 10 copies, one an execution, the farm at all 256 hash classes and 16 seamed residues, 2,720 copies a turn -- and every twin failing in every copy (`fixtures/machines/notes.json`, `shows.json`, `bamboos.json`); the sequencer's and the show's samples written at `run` on stone and any other tune or show at `proof="static"`, whose net the static checks judge, and the farm at `run` (or `tiled`) on stone, `proof="static"` writing it at one unit alone, since from two units the static check leaves every piston's net unjudged; and `examples/note_sequencer.py`, `firework_show.py` and `bamboo_farm.py` laying the three through `lamp_switch.lay` with a line after the result, the sequencer and the show passing `proof="static"` themselves for a tune or a show not the sample's and saying so in their first line, the show refusing a site with anything over a dispenser -- `tests/test_group8_examples.py` lays each at `--at 8 8`, the farm at class 13); and the later track's ninth group, up and across a row, the first of tranche B and the first on the driver H1 froze, used as frozen, its two families each written by its own run on 2026-12-14 at 26.4 (`python tools/probe_machines.py --version 26.4 --family droppers` and `--family harvesters`), leaving the thirty-three before them byte for byte, each rule exported from `machines` as well as its module: `droppers.py`, `DropperElevator`, the item elevator of the catalog's "water streams, item elevators" (its `ItemStream` and `BubbleLift` the twelfth group's), a column of `3 count` droppers firing up into a chest, 1 to 20 units of three levels (`MOST`, a choice), fed by a held `RepeaterClock((1, 1))` whose square wave, 6 ticks on and 6 off, climbs a chain round the column 8 ticks a level -- at each level a repeater powering one block of casing beside the dropper, its tap, and a second repeater reading the tap and handing the wave up -- so every dropper hears its own tap and nothing else, fires once a period, and passes an item up a level every 8 ticks, the first of a stack in the chest `8 H + 8` ticks after the pull and the sixteenth at `8 H + 188`, `H = 3 count`, the box still `8 H + 6` after the push back, the rule refusing as its circuit is made a diode facing into a dropper, a tap touching a second dropper or a stray diode facing a cell beside one, a torch or any dust within taxicab distance 2 of a dropper, a block of redstone beside one, and power reaching the chest's cell, which the top dropper reads, its twin unit 0's first chain repeater turned round, which leaves the stack in dropper 1 and which no static check refuses, run at 1, 2 and 3 units -- its `lift` at each and its `restart`, the clock stopped with items in the column and started again, at 2 -- and `tiled` at 4 to 20, written only at `run` or `tiled`, since its wave runs through the clock's loop and its items through droppers, neither of which the static checks follow; and `harvester.py`, `PistonHarvester`, the catalog's "piston over a row", 1 to 14 plants (`MOST`, plant 0's dust holding `15 - count`) of nether wart on soul sand (`Part.crop`) under a glowstone roof, each cut by a plain piston beside it that one floor lever's line of dust on glass powers by quasi-connectivity, as `BambooFarm`'s is, every piece pushed across the row into a gutter over one straight line of hoppers to one chest, one plant a tile, each piston's stroke `cut<k>` cutting its plant and coming back with the cell empty, still a stroke that returns, the row written ripe and replanted by laying it again over itself, a farmland crop refused by name since the arm turns its farmland to dirt, run at 1, 2, 3 and 14 plants and `tiled` at 4 to 13, two young rounds counted exactly, `2 n`, and a ripe one to a range, `4 n` to `6 n` in all, each read after a wait, its twin plant 0's piston pushing away from the row; every rule case passing in all 2,720 copies of each of its eight turns at all 256 hash classes and 16 seamed residues, and every twin failing in every copy (`fixtures/machines/droppers.json`, `harvesters.json`); the lift written at `run` (or `tiled`) on stone and never at `proof="static"`, the row at `run` (or `tiled`) on stone and at `proof="static"` at one plant alone, since from two plants the static check leaves every piston's net unjudged; and `examples/dropper_elevator.py` and `piston_harvester.py` laying the two through `lamp_switch.lay` with a line after the result, the lift's saying by world cells how its bottom dropper is reached, neither with a `--proof` -- `tests/test_group9_examples.py` lays the lift at `--at 20 20`, class 11, and the row at `--at 8 8`, class 13, and refuses each at a seamed site); and the later track's tenth group, a cart that comes home and villagers that stay, its two families each written by its own run on 2026-12-15 at 26.4 (`python tools/probe_machines.py --version 26.4 --family stations` and `--family halls`), leaving the thirty-five before them byte for byte, the driver used as frozen, each rule exported from `machines` as well as its module: `stations.py`, `CartStation`, the catalog's "minecart station, auto-return", a straight level line of `5 count + 2` rails, 1 to 12 units (`MOST`, since an unridden cart travels only through chunks that tick), between two stops, unpowered powered rails against end blocks of casing of role `line` that must carry a signal, a stone button on each end block and a booster a unit, a powered rail held on by a block of redstone under it, its plain minecart written on the home stop and a press of the button at the stop it rests at sending it to rest at the other -- a cart at rest on a powered rail pushed 0.02 a tick away from the conductor at the rail's end (`OldMinecartBehavior`), so a stop wants a conductor behind it -- a cart at rest standing anywhere in its stop's cell, the far button acting only in the last second before arrival, its two nets a button starts not judged statically, so written at `run` or `tiled` alone, its tiling of one unit of five rails run at 1, 2, 3 and 12 and `tiled` at 4 to 11, its twin its away stop held powered over a block of redstone, which sends the cart back; and `halls.py`, `TradingHall`, the catalog's "villager trading hall", a row of up to 24 stalls one cell wide (`MOST`), each a villager written unemployed behind its workstation (`contents.JOB_SITES`), the window over it one cell high so a villager 1.95 tall stays in, glowstone behind each, casing of role `course`, the aisle open to the sky, the cleric refused (its owner question 4), one hand port a stall and no net, a librarian row's tiling run at 1, 2, 3 and 8 and `tiled` at any other length, a hall holding a farmer or a leatherworker (`RUN_ONLY`, a composter and a cauldron having no rest rule) or a librarian (`NO_NET`, a lectern a signal source in a hall declaring no net) written only as a sample the game ran or, a librarian row on stone with plains villagers, at `tiled`, and any other hall, casing or type at `proof="static"`, so the twelve on another casing or type is refused (its owner question 5), naming no feature flag, since nothing its verdict claims reads one (`proof.py`'s docstring left for the owner, its question 9), its twin the middle stall's workstation moved into the aisle, whose villager never takes its profession; every rule case passing in 10 copies of 10 in each of its eight turns at ten interior classes, one copy an execution since neither holds dust, a torch or a piston, so a verdict covers every site, and every twin failing in every copy (`fixtures/machines/stations.json`, `halls.json`); and `examples/cart_station.py` and `trading_hall.py` laying the two through `lamp_switch.lay` with a line after the result, neither spelling an entity's or a profession's id: the station's `--count` 3 by default (1 to 12, a count above 12 and a casing that carries no signal refused in the rule's words, no `--proof`, so another casing is the writer's refusal), its doorstep `(-1, -1, -1)`, the ground one out of the floor course's corner beside the home end, its line naming the stops, the buttons and their stands by world cells, each chunk border the track crosses, and the `--y` a second session names, the low corner of the box the first line printed; the hall's `--professions` the twelve by default, written at the writer's default proof where it is a sample on stone with plains villagers or a librarian row there, at `proof="static"`, said in its first line, where it is any other hall, casing or type holding none of `TradingHall.run_only` -- a librarian, a farmer or a leatherworker, `RUN_ONLY` and `NO_NET` both -- and refused before anything is laid, exit 2 and nothing written, where it holds one, the twelve on another casing or type among them, so another casing or type is written only for a hall of the other nine professions -- wider than the group's design planned (its owner question 5) -- the refusal naming only the halls written with what it holds, its line saying `the aisle runs <compass> from <first floor cell> to <last floor cell>, two cells high`, and its rerun needing no `--y`, since its aisle is open to the sky -- `tests/test_group10_examples.py`, 21 tests in 0.41 s run alone, lays each at `--at 8 8`, the station at class 0 and the hall at class 1, and neither holding dust or a piston, a verdict of either covers every site); and the later track's eleventh group, unload, store and the bomber, its three families each written by its own run on 2026-12-20 at 26.4 (`python tools/probe_machines.py --version 26.4 --family unloads`, `--family stores --heap 24G` and `--family bombers --heap 24G`), leaving the thirty-seven before them byte for byte, the driver used as frozen, each rule exported from `machines` as well as its module: `unload.py`, `UnloadStation`, the unloading station of the catalog's "storage hall, unloading station", `CartStation`'s line of `5 count + 2` rails, 1 to 12 units (`MOST`), a chest cart written on its home stop holding `SAMPLE` -- 16, 8 and 3 of the sorter's three kinds, 27 items, and no parameter, since a cart's contents are in the layout text and another load would be another layout with no verdict -- and at its far stop a hopper under the rail emptying the cart into a chest an item every 8 ticks, read by an edge detector of three comparators, four repeaters and one wall torch under the far end block, no dust and no piston, which powers the stop for 10 ticks once the hopper has passed its last item, so the cart comes home empty and an empty cart sent out waits for the far button; its nets the two buttons' and `cargo`, items from the hopper to the chest, judged over its own two containers and not over the whole circuit, where the comparator reading the hopper is unknown, so written at `run` or `tiled` alone, its tiling of CartStation's unit run at 1, 2, 3 and 12, `arithmetic()` a table of the ticks the game gave by count (19, 31, 44 and 156 to arrive; the last item in the chest 216 after that; home 268, 291, 317 and 541 after the press), its twin the late repeater turned round, which leaves the emptied cart at the far stop; `storage.py`, `StorageHall`, the hall of that row, `UnloadStation`'s unloading stop joined to `ItemSorter`'s slices by one loop of parts -- the stop's hopper the sorter's lead, the track of seven rails on a deck four over the hall's floor, since a hopper never lifts an item to the sorter's stream, the detector on a deck west of the lead, an item frame a bay showing its kind -- its cart written holding `LOAD`, `SAMPLE` and 3 coal (`stock.STRAY`), at every number of bays, so the tiling's head is one text at every count, a load item with no bay going to the overflow chest and a bay whose kind the load lacks gaining nothing, with `read()`, read then verified, each bay's kind read off its filter and held to its frame, its twin the sorter's, every repeater of the slices turned round, which fails at its first bay's chest; and `bomber.py`, `Bomber`, the catalog's "TNT payloads", `FlyingMachine`'s level slime engine with one TNT (`Part.tnt`) hung under its lead slime, flown `distance` blocks, 2 or more, to a far dock beside which a powered obsidian fuse primes it as it is set down, the charge falling away under the engine and the engine coming home without it, its `out` flight spending the charge (`Flight.spends`) and its fall cell a need, the recall lever over the drop walked to by nobody; proven in its obsidian shell (`bench()`, `Circuit.shelled`), the charge over 3 cells of air (`drop()`), under `Plan(explosive=True)` each case alone in its batch, the primed charge counted under the landing and discarded with its fuse above 10, so its proof is the shell's, read at the shell's site (`proof_subject`) and said `in an obsidian shell`, while where the charge falls and what its blast reaches are rule S, a static rule on the bytecode's numbers never run; written only with `allow_destruction=True` from a worksite's builder in a world whose `tnt_explodes` is on, laid again at rest when found home spent (`rearmed`), its twin the fuse's repeater turned round, whose `out` flight spends nothing, so no static or motion check refuses it and the game alone fails it, at `primed`; every rule case passing in every copy of its eight turns -- the station 10 copies of 10, one an execution, since it holds no dust or piston and a verdict covers every site, the hall and the bomber at all 256 hash classes and 16 seamed residues, 2,720 copies a turn -- and every twin failing in every copy (`fixtures/machines/unloads.json`, `stores.json`, `bombers.json`); all three written at `run` or `tiled` alone, the hall at `equivalent` too for one, two or three bays of other kinds, and `proof="static"` writing none of them; and `examples/unload_station.py`, `storage_hall.py` and `bomber.py` laying the three through `lamp_switch.lay` with a line after the result, none with a `--proof`, the bomber passing `allow_destruction=True` and saying first that the charge is real -- `tests/test_group11_examples.py` lays each at `--at 8 8`, the station of 3 and the hall of the sample's kinds at `run` and the station of 4 and a hall of four kinds at `tiled`, the bomber at distance 3 at `run` and 6 at `tiled` over a pit dug under its landing); and the later track's twelfth group, streams and bubble lifts, the first of tranche C, its three families each written by its own run on 2026-12-20 at 26.4 (`python tools/probe_machines.py --version 26.4 --family captures`, then `--family bubbles` and `--family streams`), leaving the forty before them byte for byte, the driver used as frozen, each rule exported from `machines` as well as its module: the family `captures` first, alone and never by `--all`, each rule of `probe_machines.CAPTURE_RULES` laid as its sources -- every `Part.stream` left out and every `Part.bubbles` a plain source, as a player lays it -- and the game left to settle them, held by gate 10 to one trace, water only where the layout left air or laid a source, none in the margin, every frame frame 0's turned and each count the least count's tiled, and written to `fixtures/machines/captured/captures.json`, a directory no family scan lists, and `machines/captured.py`, `GAME` and `UNITS`, `{digest: (rule, step, counts, {cell: state text})}`, generated, a leaf, never `proven.py`, since a sources layout that passes its capture is not at rest; every run compiling either rule refused before its launch until the capture names its game and driver; `streams.py`, `ItemStream`, the stream of the catalog's "water streams, item elevators", a channel one wide between glass stepping down from one source to a hopper and a chest, 1 to 16 units (`MOST`, a choice) of a fall and seven flows on a bed of the casing, of role `course`, refusing a bubble column tag, a collision that does not close every face, a `waterlogged` property, blue ice and brittle ice, each in its own words, a fall under every row so one unit is one tile, `33 n + 9` blocks, fed at its top flow from above, its inlet `n + 2` over the ground, since a hopper facing an open cell ejects nothing, its twin the source over the well, its levels running back up, which no static check refuses, the first of a stack of 64 in the chest 35, 52 and 69 ticks after the drop at 1, 2 and 3 units and all 504 later, run at 1, 2 and 3 and `tiled` at 4 to 16 on stone and written at `proof="static"` on another bed; and `bubbles.py`, `BubbleLift`, the bubble lift of the same row, a shaft of `rise` bubble columns over soul sand, 3 to 48 (`MOST`, a choice), an iron trapdoor's sill a block over the ground in the wall of its foot for an inlet, thrown into from the floor before it, and at its head a source and one flow under a glass ceiling carrying what rises onto a hopper into a chest `rise` over the ground, no casing, `5 rise + 19` blocks, its twin on magma, its columns dragging down, the first of a stack of 64 dropped in its foot in the chest 22, 24 and 25 ticks after at rises 3, 4 and 5 and all 504 later, run at 3, 4 and 5 and `tiled` at 6 to 48, and written at `proof="static"` too, the ride named not judged; neither holding dust or a piston, so every case ran one copy an execution at ten interior classes, 10 copies of 10 in each of its eight frames, one trace a case though they drop (`probe_machines.ONE_TRACE_DROPS`), and every twin failing in every copy at `first` (`fixtures/machines/streams.json`, `bubbles.json`); and `examples/item_stream.py` and `bubble_lift.py` laying the two through `lamp_switch.lay` with a line after the result, neither with a `--proof`, the stream's `--count` 3 by default and the lift's `--rise` 3, each line naming the floor a second session names as `--y`, one under the low corner of the box, and the lift's the sill, the floor block to throw from and the way to face, which the session holds to the walk -- `tests/test_group12_examples.py` lays each at `--at 8 8`, the stream at class 14 and the lift at 13; and the later track's thirteenth group, a water elevator and a field the water harvests, the rest of tranche C's water, its two families each written by its own run on 2026-12-22 at 26.4.1 (`python tools/probe_machines.py --version 26.4.1 --family elevators`, then `--family fields --heap 24G`), leaving the forty before them byte for byte, the driver used as frozen and nothing queued for it, each rule exported from `machines` as well as its module, neither holding flowing water at rest, so nothing captured, no `Part.stream` laid and `contained`, `starved`, `settled` and checks 9 and 11 as they were: `shafts.py`, `BubbleElevator`, the catalog's "water elevator", two glass shafts one wide side by side, bubble columns over soul sand carrying a body up and over a magma block taking it down, each opening two ladders hung on the jamb between the shafts -- a ladder takes only a water source and the one column cell beside it never makes one, so it stays dry, and a body walks through it, where the plan sketched signs or doors, which have no part -- `rise` 3 to 32 (`MOST`, a choice: the walk's fall scan is 40 cells), `11 rise + 38` blocks, no casing, no redstone and no net, four entity ports, a tiling of one level of both shafts run at rises 3, 4 and 5 and `tiled` to 32, its landing the stub of an upper floor with no rail, its edge a drop of `rise` blocks, its exit the cell over the magma, so `use()` says to hold sneak (`MagmaBlock.stepOn`), its `passage` the walk with the new row up from its doorstep to the landing and home again in the rule's own three columns, `_ride_faults`, since a walk that counts a fall comes home off any open edge, its scenario `ride` a pig, the entity type `stock.RIDER` names, spawned with no free will at each shaft's entry and counted at its exit, `risen` 9, 11 and 13 and `sunk` 12, 15 and 19 ticks at rises 3, 4 and 5 (`arithmetic()`) in every copy, `bound()` `40 + 8 rise`, its twin the up shaft on magma, which fails at `risen`, written at `run`, `tiled` and `proof="static"`, the ride named not judged; and `fields.py`, `WaterHarvestField(plant, casing)`, the catalog's "wheat, carrot, potato by water", 8 by 8 ripe crops on a raised bed of moist farmland between glass walls two high -- in the design's `field1` 22 of 32 fields between walls one high lost a thrown drop -- the south wall one high over a row of hoppers into a chest, the way in over a glass step, eight dispensers behind the first row each holding a water bucket fired by one floor lever and one line of dust on the casing, of role `line`, behind them, the flood breaking every crop (`washed_away_by_fluids`) and floating the drops onto the hoppers and the next pull taking the eight sources back, dry 44 ticks later, fixed size and no tiling, 273 blocks and 17 block entities, two sources in the side strips keeping the bed moist, each under a wall's cell so none freezes, `("light", cell)` needed for each of its 64 crops, its `passage` a walk with a jump over the step onto the bed and back in the step's own column, nether wart refused by name and a casing of either bubble column tag or blue ice refused in ItemStream's words, its scenarios opening `SetTime(6000)` and `AwaitClock(6000, 0)`, met at once, so each case stands alone in its batch and its five executions take turns -- 1,360 fields draining in one tick are 76,160 fluid ticks a step, past the 65,536 a level runs, which the driver reports as overdue -- `flooded` 4, `reached` 39, `taken` 4 and `dry` 44 ticks in every copy, the chest read once 3,200 ticks on, wheat 64 wheat and 64 to 256 seeds, carrots and potatoes 128 to 320, run in wheat, carrots and potatoes on stone and in wheat again under `no_conversion`, its twin every dispenser holding an empty bucket, which fails at `flooded`, written at `run` on stone and at `proof="static"` in another casing that carries a signal or in beetroots, the flood named not judged; and the writer's three lines for them, never a fault: the ride and each chunk border its water crosses in a body's words for a circuit with an `entity_in` port and no items net, and, below `run`, `equivalent` and `tiled`, the flood for a circuit whose dispenser holds `stock.WATER_BUCKET`; the elevator's 32 cases 10 copies of 10, one an execution, and the field's 40 at all 256 hash classes and 16 seamed residues, 2,720 copies a frame, every rule case passing in every copy of every frame and each twin failing in every copy (`fixtures/machines/elevators.json`, `fields.json`); and `examples/bubble_elevator.py` and `water_harvest_field.py` laying the two through `lamp_switch.lay` with a line after the result, neither with a `--proof`, the elevator's `--rise` 3 by default and the field's `--crop` wheat, each holding its `passage` before anything is saved and refusing a second session with no `--y` in its own words, the field also a biome that freezes, a bed found flooded, in the lever's words, and a dispenser found holding anything but one water bucket -- `tests/test_group13_examples.py` lays each at `--at 8 8`, the elevator at class 15 and the field at 13; and the later track's fourteenth group, chickens, cows and sheep, the first of tranche D, its three families each written by its own run on 2026-12-23 at 26.4.1 (`python tools/probe_machines.py --version 26.4.1 --family pens`, then `--family shears --heap 24G` and `--family cookers --heap 24G`), after `probe_contents.py` for the livestock and `--family captures` again for the cooker's trough, leaving the forty-four before them byte for byte, the driver used as frozen and nothing queued for it, each rule exported from `machines` as well as its module, and no layout holding a mob -- each machine is written empty and the owner brings the animals, a mob reaching a case only by a scenario's `Spawn` with no free will, in a stage: the groundwork `Part.lava`, one still source, the only lava a circuit holds, `Part.block` refusing lava naming it, `Circuit.read` reading a source as it and refusing flowing lava, a circuit holding one needing `("box", cell)` where it stands, passed at check 2 only where the circuit's own cells wall it on four sides and under (`ecology.unwalled`) and judged at check 11 over the plan laid over the world by `ecology.py`'s `lava_faults` whatever the proof -- every side and the cell under it a block lava cannot enter, no water over, beside or under it, no blue ice by it over soul soil, which makes basalt, and, three across each way and three up, no air cell fire could reach with a neighbor lava lights (`LavaFluid.randomTick`), a cell that cannot be read a fault -- and asked again by `finish()`; `Part.turf`, `grass_block[snowy=false]`, the grass a sheep bites, its cell found dirt the turf bitten, at rest (`bitten: <cell> is dirt, where its rule lays grass`), which the writer lays again as grass, a schematic naming it as `Turf`; a **bin**, a track of one rail whose cart is a hopper cart, claiming no cell over its rail, so a slab or turf stands there and the cart, which acts every tick and is not grid aligned, takes what lies on it through the block; and **pens**, `Circuit(pens={cell: entity type})`, intent no digest reads, `Pens` in a schematic only where declared, the cells the owner's own animals may stand in, an animal of its pen's kind found there left as it stands and counted in `MachineResult.livestock`; the writer reading two game rules at check 4 from `data/minecraft/game_rules.dat` as `tnt_explodes` is read, `max_entity_cramming`, an int, for a circuit penning cows, refused at 0 or below, and `mob_griefing`, a byte, for a circuit holding turf, refused off, since a sheep's bite then never changes its turf, each absent the game's default and each named in `unjudged`; and **staged proof**, built here first, a rule's `stages()` declaring which of its scenarios are stages, `{name: (the steps its mobs stand for, ...)}`, never derived from a scenario's steps, each stage run one copy an execution at ten interior classes and marked `"stage": true`, its stimuli matched by its layout's signal scenarios, which run at every class and residue (`scenario.STAND_INS` and `unmet_stand_ins`: a `Put` by cell and item, a `Place` by cell and canonical state, the rest by cell, count and slot ignored), a positional scenario that is no stage refused holding a `Spawn`, a `Stand`, a `Raid` or a `Structure` (`scenario.STAGE_ONLY`), the probe composing `proven.STAGED`, `{pin: ((facing, mirrored, (stage names, ...)), ...)}`, only where a record is a stage, so no committed verdict moved, gate 11 refusing to vendor a staged frame unless every stage passed and every signal case passed leaving one trace, and `proof_of`'s `staged=` giving the level `run` with `Proof.staged` the stage names, a tuple before `shell`, said `run, staged, 26.4.1`, `PROOF_LEVELS` and `_TRUSTED` as they were; and its rules: `cooker.py`, `ChickenCooker`, the catalog's "chicken cooker", 42 blocks and a hopper cart in a box 4 by 6 by 5, hens standing in a hopper's bowl over a dispenser that a subtracting comparator's ring of two repeaters fires down an egg every 12 ticks while it holds one, into a run of water one wide under that dispenser, a source and one flow, a `Part.stream` of the captured trough `3de37f6e9d37` (its water and what bounds it, no redstone and no lava, `water[level=1]` at its one flow cell), which carries what hatches, one throw in eight, south onto a bottom slab under a `Part.lava` boxed in glass and the dispenser, the grown chick burning and a hopper cart under the slab taking its cooked chicken and feathers into a hopper and a chest, its casing of role `line` refused where it carries no signal, holds a bubble column tag, is blue ice or does not close every face (mud), every wake over it settling 40 since lava schedules its fluid tick 30 ticks after a neighbor update, its twin its first repeater turned round, failing at `first_fire`, its signal scenarios `fires` and `loaded`, 16 eggs put in its hen hopper or its dispenser, the dispenser `triggered` 5 and 4 ticks after the put, the hen hopper empty at 179 and the dispenser at 189 and 188, and its four stages `lays` (a hen spawned laying in one tick, the dispenser firing at 13), `cooks` (a chick 400 ticks from grown spawned in the flow, on the slab at 9 and gone 392 after that, one cooked chicken in the chest), `brood` (nine stacks of eggs, at least one cooked chicken in every copy) and `boxed` (the lava given 600 random ticks with a player by, nothing changed), `lays` standing for `fires`' put; `pens.py`, `CrammingPen`, half of "cow and sheep farms", a glass cell one wide over a hopper into a chest, ten blocks and no casing or redstone, where the game culls the 25th cow at the world's `max_entity_cramming` of 24, a verdict covering every site, its scenario `crammed` 24 cows and then a 25th, 24 left within 11 to 13 ticks over the copies and 1 to 3 beef in the chest, its twin its hopper turned away from the chest, which `item_routes` names unreached, written at `run` and at `proof="static"`, the cull named not judged, but laid again over its own stock refused below the game's proof, since its cows stand over the hopper its item routes read, which the static check does not judge; and `shears.py`, `ShearStation`, the other half, 26 blocks and a hopper cart in a box 3 by 5 by 4, a sheep on a `Part.turf` ringed by seven grass blocks, an observer watching the turf powering a dispenser of 1 to 9 pairs of shears through one block and one dust, the bite firing it, the wool lying on the turf for the bin under it, the ring regrowing the turf under a glowstone lamp, its casing of role `line` refused where it carries no signal or is plain dirt, which the ring's grass grows over, its twin the observer turned away, failing at `armed`, its signal scenario `fires`, the turf placed dirt and grass again, the dispenser `triggered` 2 ticks after each, and its stages `shears` (a sheep spawned, the turf placed dirt, shorn 6 ticks on, 1 to 3 wool) and `grazes` (a shorn sheep with its goals, bitten 39 to 5,322 ticks in, shorn again, the turf regrown in 1 to 15), `grazes` standing for `fires`' two `Place`s; the cooker's and the station's `fires` at all 256 hash classes and 16 seamed residues, 2,720 copies a frame, one trace a frame, their stages and the pen 10 copies of 10 at ten interior classes, every rule case passing in every copy of every frame and every twin failing in every copy (`fixtures/machines/cookers.json`, `pens.json`, `shears.json`); the cooker written at `run, staged` on stone alone, the station on stone with one pair alone, `proof="static"` writing neither; and `examples/chicken_cooker.py`, `cramming_pen.py` and `shear_station.py` laying the three through `lamp_switch.lay` with a line after the result, none with a `--proof`, each saying first that the machine is laid empty and how its animals come in, the cooker that its lava is real and the station to take the lead off, `--shears` refusing any count but 1, which no run made, and each refusing a second session with no `--y` that finds a machine laid before at `--at` in its own words, naming the floor -- `tests/test_group14_examples.py` lays each at `--at 8 8`, the cooker at class 15, the station at 0 and the pen at 14, and refuses the cooker and the station at a seamed site; and the later track's fifteenth group, honey and timber, the second pair of tranche D, its two families each written by its own run on 2026-12-23 at 26.4.1 (`python tools/probe_machines.py --version 26.4.1 --family apiaries`, then `--family timbers --heap 24G`), leaving the forty-seven before them byte for byte, the driver used as frozen and nothing queued for it, each rule exported from `machines` as well as its module, no case holding a mob and neither rule declaring a stage, on `Part.hive` and `Part.sapling`, a hive's bees read as play and a grown block no stranger to the motion check: `apiary.py`, `HoneyStation`, the harvest half of the catalog's "honey and bee farms", 19 blocks in a box 3 by 2 by 5, a comparator reading a hive's `honey_level` and five dusts carrying it on, the last holding the level less 4, so the dispenser beside the hive fires at level 5 and at none below, its shears dropping 3 honeycomb in the hive's own cell with no bee angered (`ShearDispenseBehavior`), a hopper taking them through the hive into a chest, `shears` 1 to 9 pairs, its pens bees in every open cell of its claim, while a bee beside it refuses a second session by the surroundings rule, which is every machine's and left alone, so one is best run at night, its casing of role `line` refused where it carries no signal, holds a bubble column tag or is blue ice, its twin the line one dust too long, failing at `armed_1`, its scenario `fills` the hive placed at levels 1 to 4 and left alone, then twice at 5, `armed` 2, `cut` 6, `dark` 8 and `comb` 30 ticks after, bees at work the owner's hand test and never run, since they stay in at night and while it rains anywhere in the overworld; and `timber.py`, `TreeFarm`, the catalog's "tree farm" in its piston form, its TNT form open, 86 blocks in a box 9 by 10 by 7, its floor course written into the floor: a birch on coarse dirt whose grown base log hands an always-lit repeater's signal on where a sapling hands on none, a subtracting comparator making one pulse of it, seven pistons pushing the whole trunk one column west into a rack three trunks deep and going home, six of them sticky behind the **rams**, crimson stems beside the trunk, since a birch grows beside logs and beside no piston or observer, the rack full leaving the next tree standing with every piston home, at rest, started again by emptying it and breaking and setting back the trunk's lowest log, a glowstone giving 12 where the sapling wants 9, what grows named by `grows` and left by a later session, a loose sapling in the farm refusing one, no net and no stroke declared, its twin the receiver turned round, failing at `out_0`, its scenarios `fells` (trunks of 5, 7 and 6 placed, `out` 6, `stored` 8, `cut` 12 and `home` 14 ticks after each base log), `full` and `grows`, three trees grown by random ticks in every copy, 65,280 in all; both at all 256 hash classes and 16 seamed residues, 2,720 copies a frame, one trace a frame, every rule case passing in every copy of every frame and each twin failing in every copy (`fixtures/machines/apiaries.json`, `timbers.json`), both written at `run` on stone alone, the station with one pair of shears, `proof="static"` writing neither; and `examples/honey_station.py` and `tree_farm.py` laying the two through `lamp_switch.lay` with a line after the result, neither with a `--proof`, a `--casing` or a `--shears`, the station's first line saying it is laid empty and the bees are the owner's, each refusing in its own words a second session with no `--y`, the station where one of any facing and either hand stands at `--at`, the farm where a birch does -- `tests/test_group15_examples.py` lays each at `--at 8 8`, the station at class 0 and the farm at 11, and refuses each at a seamed site; and the later track's sixteenth group, the spawner and the tower, its two families each written by its own run on 2026-12-24 at 26.4.1 (`python tools/probe_machines.py --version 26.4.1 --family grinders`, then `--family towers --heap 24G`), after `--family captures` again for the grinder's sump, leaving the forty-nine before them byte for byte, the driver used as frozen and nothing queued for it, each rule exported from `machines` as well as its module, and no layout holding a mob or a spawner, on two intents no digest reads: `Circuit(spawners={cell: (entity type, ...)})`, a **need** and never a part, the cells where a spawner of the world's must already stand and the kinds it may be of, `("spawner", cell)` in `needs`, judged at check 5 off the world and left byte for byte, refused where none stands, where it is of another kind and where its mob cannot be said (`ecology.spawner_at`), whatever `overwrite=` says; and `Circuit(catches=)`, the cells the farm's own work brings monsters into, kept clear, water or a hopper's, `Spawners` and `Catches` in a schematic only where declared, a monster of `ecology.MONSTERS` found in a catch left as it stands and counted in `MachineResult.caught`, and a loose item, an arrow, an orb or a bat in a claimed cell that stands as the rule has it in `.leavings`, while a monster anywhere else is refused, and neither `verify` nor `finish()` holding the farm at work to anything but its spawner; the writer reading at check 4 `spawner_blocks_work` for a circuit that needs a spawner, `spawn_mobs` and `spawn_monsters` for one that catches monsters and needs none, `mob_drops` for either, each refused off, `max_entity_cramming` said and never refused, and the difficulty, refused peaceful or absent, each named in `unjudged`; and its rules: `grinder.py`, `SpawnerGrinder`, the catalog's "spawner XP farm", 561 blocks and 70 flows in a box 12 by 30 by 15 round a zombie's or a skeleton's dungeon spawner, its room swept by nine sources to a trench and down a hole 22 blocks onto a hopper, a fall of 21.31 or 22.31 that leaves a mob of 20 health 2 or 1, behind a slit under a top slab over the chest, its flows `Part.stream`s of the captured sump `57ea8b244b5f` (ten at each level 1 to 7, settled at 35 ticks), a landing halfway up the ladder where a player is within 16 blocks of the spawner, and a window chamber where one is not, struck from its **near** floor block `(8, -1, 10)`, against the slit, or the next behind it, since from the far one a survival player's reach of 3 blocks meets nothing, no run having struck through the slit, its casing of role `course` refused where it gives light in any state, redstone ore among them, or lets it through, its twin its drop two blocks deeper, which none survives, its scenarios `falls` (ten mobs in the window at 260 ticks), `grinds_zombie` and `grinds_skeleton` (12 in the window 723 to 2,914 ticks after a player's egg) and `kept`; and `mobtower.py`, `MobTower`, the catalog's "dark-room platforms", 1,419 blocks and 27 block entities in a box 11 by 39 by 22, 96 dark cells on two platforms of three lanes, twelve dispensers of one water bucket each fired at both edges of `HopperClock(64)` by two comparators through a repeater of delay 4, so that the water laid at a rise is taken back at the next fall and the tower rests dry whenever its lever is pushed back, a drop of 29 blocks or more over eight hoppers and a chest, a deck where a player stands and a ladder to the lever on the roof, refused as made where anything but the feed powers a dispenser's cell or the one over it, its `competition()` and `clear_height()` counting the other dark cells within 128 of a post, its twin the falling comparator turned round, its signal scenario `flushes` (`flood` 24, `far` 59, `back` 536, `dry` 571, `again` 1,052, `stopped` 26) and its stages `sweeps`, `noon` and `midnight`, whose yields, never a promise, were 3 to 63 items in 12,000 ticks, mean 31.8 at noon and 31.7 at midnight over 80 copies each in two launches, with a clock of 64 items, one player at its post, the ground filled to `mushroom_fields` for 128 round it and the tower near the floor of the bench's flat world; the grinder and the tower's stages 10 copies of 10 a frame, `flushes` at all 256 hash classes and 16 seamed residues, 2,720 copies a frame, one trace a frame, every rule case passing in every copy of every frame and each twin failing in every copy (`fixtures/machines/grinders.json`, `towers.json`); the grinder written at `run` on stone at every site and at `proof="static"` in another casing, the tower at `run, staged` on stone alone, `proof="static"` writing none; and `examples/spawner_grinder.py` and `mob_tower.py` laying the two through `lamp_switch.lay` with a `before=`, a `doorstep` function and a line after the result, neither with a `--proof`: the first by `--spawner X Y Z`, moving the dungeon's chests whole into an alcove off the landing, taking the dungeon's own stone down and hanging the ladder to the surface, the second by `--at` and a required `--y`, hanging its ladder on a pier to the ground, counting its competition and, past 1,000 other dark cells, saying the site is a poor one, each writing nothing in a second session over itself, and the tower refusing one while it runs -- `tests/test_group16_examples.py` lays the grinder in a dungeon under a hill made in the 26.4.1 scene, at hash class 14, and the tower at `--at 8 8 --y 99`; and the later track's seventeenth group, the iron farm and the portal, its two families each written by its own run on 2026-12-27 at 26.4.1 (`python tools/probe_machines.py --version 26.4.1 --family ironworks`, then `--family portals`), after `--family captures` again for the iron farm's sluice and the portal farm's race, leaving the fifty-one before them byte for byte, the driver used as frozen and nothing queued for it, each rule exported from `machines` as well as its module, and no layout holding a mob, on two intents no digest reads: `Circuit(quarry=)`, what its catches hold in `MONSTERS`' place, an iron farm's golems or a portal's piglins and the chickens they may ride, and `Circuit(summons=)`, the feet cells the villagers it pens may summon a golem into, held as it is made to be exactly what `ecology.golem_floors` finds over its own cells, `Quarry` and `Summons` in a schematic only where declared, a pen admitting villagers where the circuit lays no `Part.villager`, and `("golems", cell)` a need for each cell it pens one in; the writer refusing at check 5 either machine anywhere but the overworld, since only its day and night send a villager to bed and only its type makes piglins of a portal, and every floor of the world's with the plan laid that a villager could summon a golem onto and that is none of its summons (`mixin._golem_faults`), whatever the proof, as it refuses a world that leaves it none of its own, while one that takes some is said in one line, all asked again by `finish()`; reading at check 4 `mob_drops` and the difficulty for both and `spawn_mobs`, `spawn_monsters`, `mob_griefing` and `random_tick_speed` for a portal, the last refused at 0 and otherwise said with the rate it gives; and its rules: `ironfarm.py`, `IronFarm`, the catalog's "iron farm", 435 blocks in a box 6 by 16 by 12, three villagers in a closed room of three beds, a zombie in a cell behind a slot one wide, a platform over them of four lanes of water, the middle two on casing and the outer two on glass so that 16 cells can take a golem, which the water carries off its edge down past eight `Part.lava` held on dead tube coral fans onto eight hoppers and a chest, its flows `Part.stream`s of the captured sluice `db63c5c09ce6`, glass over its chamber and over its walls too, its casing of role `course` refused where a golem is not summoned on it, lava lights it or a footstep does, its twin the slot's first cell shut, failing at `made`, its scenarios `golems`, three rested villagers with the first held in sight of the zombie by three blocks of glass the rule never lays, which proves the summoning, the water and the kill of such a pod, `made` 39 to 546 ticks and three ingots at 361 to 932 over 80 copies, and `nights`, plain villagers under a turning clock, which proves the pod as written, every one of 240 sleeping and a golem within 11,669 ticks of the third day's start; and `goldfarm.py`, `PortalGoldFarm`, the overworld form of the catalog's "gold farm", its `NetherGoldFarm` open, a lit portal 2 to 21 wide and 21 high in a closed tower, 459 blocks at 2 and 3,176 at 21, whose zombified piglins walk off its beam after a turtle egg across the way onto a sheet of water (the captured race `ec4646fbd06e`, one lane a tile) that carries them off a fall of 24 blocks, 21 damage, onto a row of hoppers, a gold nugget half the time and never an ingot, its rate arithmetic said as such, its twin the sheet two lower, which leaves every one alive at 1 health, its scenarios `falls`, `walks`, from the portal's columns furthest from the egg, and `spawns`, the portal given random ticks with a player by, run at 2, 3, 4 and 21 wide and `tiled` at 5 to 20; both 10 copies of 10 a frame, every rule case passing in every copy of every frame and each twin failing in every copy (`fixtures/machines/ironworks.json`, `portals.json`), both written at `run` on stone at every site, the portal at `tiled` too, and at `proof="static"` in another casing, the summoning or the portal's spawns named not judged; and `examples/iron_farm.py` and `portal_gold_farm.py` laying the two through `lamp_switch.lay` with a line after the result, neither with a `--proof`: the first bringing what its pens lack of three villagers, typed by the biome and stored as having slept at the save's own time, and a zombie with no AI, unless `--empty`, and refusing a bed, a bell or a villager of the world's within 64 blocks, the second saying first that its portal is real and sealed in, and after the result a `/summon` command that tries it without waiting on chance, each refusing in its own words a second session with no `--y` -- `tests/test_group17_examples.py` lays both at `--at 8 8`, the portal 21 wide at `run` and 6 at `tiled`; and the later track's eighteenth group, the arithmetic unit, its one family written by its own run on 2026-12-31 at 26.4.1 (`python tools/probe_machines.py --version 26.4.1 --family alus`), leaving the fifty-three before it byte for byte, the driver used as frozen and nothing queued for it, no part, contents, survey, writer or probe change under it, `Alu` and the module `logic` exported from `machines`: `logic.py`, which holds no rule but what a layout with no dust is drawn with and held to -- `deck`, one level of a layout read out of rows of glyphs (`GLYPHS`, each part lit and unlit apart); `faults`, what breaks such a layout's rules, dust or a piston among them, a diode with no rigid top under it or facing into a repeater's side, anything at a comparator's side the game reads there but a diode facing in, a block over a torch that is not declared its output, and a lamp something undeclared could light; `longest`, the slowest way from some cells to others in ticks and in elements; `sight`, whether a player at a stand sees a cell; and `turnoffs`, a tick-by-tick replay by the parts' own delays, a model and never the game, of how often each torch goes out in 60 ticks -- and `alu.py`, `Alu(bits=8, casing="minecraft:stone")`, the first half of the catalog's "ALU, redstone computer", whose `Computer` is not written: two numbers of `bits` bits on two rows of levers, four function levers, a lamp a bit, and a carry lamp and a zero lamp, with `carry` and `xor` on adding, `sub` with them subtracting (the carry lamp then lit where there was no borrow), `xor` alone XOR, `and` alone AND, `and` with `xor` OR and none 0 (`FUNCTIONS`, `shown`), 1 to 8 bits (`MOST`, the widest whose slowest way the static settle follows, "How wide a ripple is built" below), `230 bits + 127` blocks in a box `7 bits + 10` by 6 by 16, 1,967 at 8, no dust and no piston in it, so no case is positional and a verdict covers every site; **laid adding**, its `carry` and `xor` levers written on, the one rule of the catalog written with a lever on, since from every lever off no one lever lights a lamp and the static check, which throws one at a time, would find no net reached; a slice nine subtracting comparators on three levels, laid once a bit between a head and a tail, a carry crossing it in 8 ticks, every lamp settled `settle(bits)`, `68 + 8 bits`, ticks after a setting's levers go in one tick, 132 at 8 bits; its casing of role `line`, refused where it carries no signal or a comparator reads it as itself; `inputs()` and `outputs()` what another machine drives and reads in place of its levers and lamps; its twin bit 0's result block of glass, which `unreached` names as `r0` and `zero`, so no proof writes it, and which the game failed in every copy at step 7, the first read that asks `r0` lit, at tick 96 of each trace; its scenarios `table` at 1, 2 and 3 bits -- every setting of its levers at 1, every pair under the five functions at 2, and at 3 every pair added and subtracted and eight pairs under each other function -- and `vectors` at 8, 29 directed pairs, every lever of a setting thrown in one tick and every lamp read a settle after, 10 copies of 10 in each of its eight frames, one trace a case, every wake 0, the carry lamp lit `34 + 8 bits` ticks after `b0` is thrown with every `a` lever on and the zero lamp `48 + 8 bits`, 42 and 56 at 1 bit to 98 and 112 at 8, as `arithmetic()` gives them (`fixtures/machines/alus.json`); written at `run` on stone at 1, 2, 3 and 8 bits, `tiled` at 4 to 7 and at `proof="static"`, whose check judges every net it declares, in another casing; and `examples/alu.py` laying it through `lamp_switch.lay` with a line after the result for each row of controls by world cells, no `--proof`, another `--casing` at `proof="static"` and said in its first line, refusing in its own words a session that would lay another unit into one that stands -- `tests/test_group18_examples.py` lays 3 bits at `run`, 5 at `tiled` and 2 on andesite at `--at 8 8`, and 8 dry, and `finish()` running the whole aftercare litany over what the journal holds, chunk by chunk — connections one block past each chunk's writes, heightmaps and POI on the chunks written, lighting on those and their neighbors — and auditing what the game will not keep two blocks past them, then checking every machine the session wrote again over the world as it then stands (`BuildFinish.machines`), since no other writer reads a machine's claim yet, and naming a machine that stands away from rest -- a stroke out, or mid-stroke, or a flying machine's engine away from its rest dock or mid-flight, a cell grown, or a crop's cell cut empty or a sapling's, its tree felled (`not at rest: cut: <cell> is empty, where its rule plants <plant>`), or, since the later track's eleventh group, an engine home again with its charge spent (`spent: <cell> is empty, where its rule hangs its charge`), or, since the later track's fourteenth group, a turf bitten (`bitten: <cell> is dirt, where its rule lays grass`) -- in `BuildFinish.machines_not_at_rest`, never a fault |
| `heaton_voxel/craft/survey.py` | **reading the ground** before touching it — `walk_surface` (the block you stand on, with snow, water and ice sheets reported rather than folded into the height — read from the game's maps, or from the blocks of a finished chunk that lost them, with the same answer), `survey` (that over a rectangle, plus the character map, the height field, and why each hole is one), `reachable`/`StepSpace`/`step_kind` (walking a build the way the player does, forwards *and* back again, through iron doors only where something opens them, up and down the game's `climbable` tag, `_CLIMBABLE`, held to the vendored tag, and, since the later track's thirteenth group, up a bubble column over soul sand and never down it, `StepSpace.rises`, a rising cell under a rising cell a footing and the row up asked of the cell at the walker's feet, whatever it stands on, as a rung is, while a column over magma stays a fall onto its floor), `unsupported` (every block the game will not keep: lone halves, torches and ladders with nothing to hang on, sand over a hole -- through what the game's `FallingBlock.isFree` lets it, its `replaceable` tag (a hand copy, `_FALLS_THROUGH`, not yet vendored by the probe and so held only to the block list), hanging roots and leaf litter as much as air, an id the game loads as air and an old name as what it became, and never kelp -- plants off the footing their block class asks the game's own tag for -- `supports_vegetation`, `supports_azalea`, `supports_dry_vegetation`, `supports_sugar_cane`, each copied and held to the vendored tag, so cane on farmland and a dead bush on glazed terracotta go -- and cane with no water beside its block by the game's `#water` (`holds_water`: seagrass, kelp and a bubble column water it) or frosted ice, the farm's blocks off theirs -- a crop (wheat, carrots, potatoes, beetroots, the torchflower crop, a pitcher crop's lower half) off `supports_crops`, a melon or pumpkin stem, attached or not, off its `supports_*_stem` tag, bamboo and its shoot off `supports_bamboo`, which takes sand, gravel and dirt and never farmland, and nether wart off `supports_nether_wart`, soul sand alone, since the later track's ninth group, whose generated `block_facts.footing` stays unmodeled, so the copy is what judges it, each copied in `_FARM_FOOTING` and held to the vendored tag, which `unsupported` alone reads (`scatter` decides by `_footing` and `_fragile`, which name none of them, so it plants none), a crop's light, which its `canSurvive` reads before its tag, not judged, and a melon or a pumpkin asking nothing of what is under it -- farmland under a solid block the game's `maintains_farmland` does not name (`"covered farmland"`, its copy `_KEEPS_FARMLAND`: the crops, the stems, a torchflower, a moving piston and the fence gates keep it), which turns to dirt at its next update from above, taking what grows on it, while dry bare farmland, which a random tick turns to dirt, is no finding and `near_water` answers for it (the game's `FarmlandBlock.isNearWater`: any cell of the 9 by 2 by 9 box round it, at its level or one above, that `holds_water`; `None`, never `False`, where a cell of the box could not be read), chests under a block that conducts power — which the game will not open, by conduction and not opacity — and iron doors nothing opens -- and redstone dust, a repeater and a comparator off the footing their own `canSurvive` gives them (`block_facts.footing`, a named adoption in `_FOOTING_ADOPTED`: dust on what dust stands on, a sturdy top or a hopper; a diode on a rigid top, a hopper's rim among them), judged by `_holds_by`, which reads those two footings of the block under it and raises naming any other kind or side, so `tests/test_survey.py` fails as stale on a footing the probe moves rather than anything being judged untested), `spawnable` + `SpawnCell` (every cell a monster can spawn in at night, by the light that lasts and the game's own floor, room and collision, asked per monster — a stray spawns in powder snow, a wither skeleton in a wither rose or a fire — and per dimension by `MONSTER_SPAWN_LIGHT`, which `craft.light` keeps), `water_body` + `WaterBody` (every cell joined to a seed through cells that hold water, 3-D, so pools that meet under their surfaces are one body -- the big lake takes in the fortress moat -- with the freeze ice on it crossed, its lids, its flows, its dry shore, lazy per-column probes, and what `within=` clipped and which chunks it could not read; past `limit=` a `Refused`), and `contained` + `Containment`/`Leak` and `starved` on one water model, the game's `getNewLiquid` (falling water amount 8 at every level, walls by `block_facts`' collision faces, two sources making a third under `WATER_SOURCE_CONVERSION`, taken as on): every cell a plan's water would enter by the game's first step of spread, every side its rules allow and so never a leak missed, with the leaks standing today kept apart from the plan's (lava, or a block the plan puts where water already runs, stays the plan's) -- every side it reports from the cells of JeffWorld's big lake, city moat and frozen lake, read-only, accounted for by the game's own `getSpread` -- and every flow a removal cuts off from its feed; and, from 26.4, water beside blue ice, which the game turns to brittle ice that breaks to air under a step (a `Leak` of kind `"blue_ice"`, and water `starved` counts as removed where a plan lays the ice or the water); and, since the later track's twelfth group, `settled` + `Unsettled`, imported from the module, whether a plan's own water is at rest: each of its cells of water and bubble column the game would change at its next update -- a flow off `getNewLiquid`'s amount (falling water being level 8), a plain source over a column or a block of either bubble column tag (`_BUBBLES_UP`, soul sand, and `_BUBBLES_DOWN`, the magma block, held to the vendored tags), a column off its floor, and a cell whose neighborhood cannot be read -- naming what each becomes, judging none of the world's own water, which the machine writer's check 11 asks itself |
| `heaton_voxel/craft/audit.py` | **a build already standing, judged in one call** — `audit` and `Audit`, and `python -m heaton_voxel audit`: what the game will not keep (`survey.unsupported`), water still moving (`survey.water_body`, since a settled flood has nowhere left to go and `contained` passes it), water that runs at the next block update (`survey.contained`), stored heightmaps against the blocks, and a walk both ways from a doorstep the caller names. Read-only, and nothing refuses: a finding is a thing to look at. A standing `ItemStream`'s flows and a `BubbleLift`'s head flow are moving water to it (`Audit.flowing`), a finding to look at and no fault, and the machine examples' own check passes over moving water whose cells are all the machine's. It is the check a paste from the app or a schematic never ran |
| `heaton_voxel/craft/render.py` | **pictures** of any of it — area maps, floor plans, cutaways and `render_elevation`, a box as you see it from outside, recess and all; the eyes every build must be checked with. `render_area` reads every finished chunk it touches against its blocks and names what its map misdraws in `ColorMap.stale_maps`, which the command line prints as a warning; and the text view, `machine_text`: one height of a machine, or of a plan laid over it, at two characters a cell, since what decides a machine is not a color -- `kind` by the game's own block classes (`MACHINE_GLYPHS`) with an arrow for the way each points, `power` the signal each cell shows by `craft.redstone`, `fault` what that model says would change at its next update, and `#` a piston powered and held back (`RestReport.jammed`), which the writer refuses, its footer's `held back` count and each jam's legend line written only where there is one, the last two saying what they read and did not judge and that nothing here has run it; `Circuit.text` draws a circuit alone the same way |
| `heaton_voxel/craft/colors.py` | **the colors** — every block and biome color, in one public place: `block_palette()`, `block_heuristics()`, the wood fallback and the unknown gray, `BIOME_COLORS` and `biome_color()`. A leaf of literals importing nothing from the package; `render.ColorMap` draws from it -- a stair, slab or wall the game has in the color of the block it is cut from, by `blockinfo.cut_shapes()` between the exact table and the substring rules, so the expansion over the game's registry lives in blockinfo and this file stays literals; a modded stair keeps the rules' gray, and a cut whose block has no color is unknown, counted under that block -- `craft.biomes` answers for the biome half under its older names, and the Unity app's generators read it and nothing private (the block one `cut_shapes()` too, as `CutFrom`) |
| `heaton_voxel/craft/biomes.py` | **biome facts that are not colors** — `pretty(name)`, `FREEZING_BIOMES`/`freezes()` (what freezes back after a thaw; the Unity app's biome palette generator bakes it into the app and audits it against the jar), and `VILLAGER_TYPES`/`villager_type()` with `VILLAGER_KINDS`: the villager type the game gives a villager standing in a biome — its `VillagerType.BY_BIOME`, and plains (`VILLAGER_TYPE_DEFAULT`) for any biome it does not name — curated here and held entry for entry to `fixtures/block_shapes.json`, which `tools/probe_block_shapes.py` reads out of the jar. It still answers for the biome colors under their older names |
| `heaton_voxel/craft/light.py` | **derived block light** — `simulate_block_light`: the flood the game will run once it relights (stopped at the faces shapes close — a slab's solid half, a stair's back, a snow layer's underside — and held to the light the game stored in both fixtures, cell by cell), over a box with an `overlay=` of what a plan would add, so "does this melt / freeze / spawn" is answered before a block is written; `durable_emission` (only the light that lasts: a lit furnace or redstone lamp is dark, an unwaxed copper bulb is the 4 it weathers to) and `plan_lights` + `LightPlan` (where the lamps go so every target reaches a level by that flood and no `at_most` cell passes its limit — dark is a result, `require()` the refusal; what `pave`, `light_cells`, `hang_lamps`, `line_lamps`, `shaft` and `basin` plan their lamps with); and the levels the game has a rule for, each read off the jar, which those six writers require one of (or a plain 1..15) -- `basin` only when it is given a `lamp=`, and a lit `shaft` only: `NO_SPAWNS` (one past `MONSTER_SPAWN_LIGHT`, kept here: 1 in the overworld and the end, 8 in the nether, and deliberately not an int), `NO_NEW_SNOW_OR_ICE` (10), `MELT_ICE` (11), `MELT_SNOW` (12) |
| `heaton_voxel/craft/redstone.py` | **the static signal model** — what the game's own redstone code says of a plan laid over a world, worked out without running the game, for fifteen families each known by its block's own class (`FAMILIES`): dust, the repeater, the standing and the wall redstone torch, the lamp, the lever, the comparator, the hopper, the dispenser, the dropper, the piston (`PistonBaseBlock`, the plain and the sticky one: powered by its private `getNeighborSignal`, ported as `quasi_powered`, its neighbor update the block event `("event", n, facing)` that `checkIfExtend` queues, and a powered piston whose structure does not resolve `Jammed`, at rest by the game and asked again only by an update), the trapdoor (`TrapDoorBlock`: the iron trapdoor, the wooden ones and the four waxed coppers, its `open` and `powered` both set at its neighbor update, in that tick, to whether anything powers it wherever its `powered` is not, so one a hand opened rests open while nothing powers it; a waterlogged one an `Unknown`, and the four copper trapdoors that are not waxed, whose own class is `WeatheringCopperTrapDoorBlock`, unjudged as the copper chests are) and the note block (`NoteBlock`: its `powered` set at its neighbor update, in that tick and with no tick scheduled, to whether anything powers it wherever its `powered` is not, its note sounding (`playNote`) only where the signal rises and the cell over it is air or its instrument a head's, and otherwise powered silently, the sound play and never followed; its `instrument` set at a shape update from above or below to the one the blocks there give it, a head over it, else the block under it, so one stored with another is a `RestFault`), and since the later track's tenth group the powered and the activator rail (`PoweredRailBlock`, `"powered rail"`, one rule for both: at rest where its `powered` is a neighbor signal or a chain of rails of its own block, in line, lying along it and powered, carrying it one through at most `RAIL_CHAIN_DEPTH`, 8, either way -- `rail_chain(view, cell, forward)`, the game's `findPoweredRailSignal` at depth 0, forward the game's `true`, reading the rails' stored `powered` -- else set at its neighbor update in that tick with no tick scheduled, so neither block carries the other's power) and the plain rail (`RailBlock`, `"rail"`: at rest but where three rails stand beside it and a signal source within two blocks of it, which may turn it by the rail state's whole rule, which nothing here ports, an `Unknown`), either removed where `BaseRailBlock.shouldBeRemoved` says, a waterlogged rail of either an `Unknown`, since its updates schedule the water's tick, and the detector rail (`DetectorRailBlock`) no family, unjudged, its power the carts on it, which nothing here follows, and no rule here building one yet; since the later track's eleventh group the TNT (`TntBlock`) in a table of its own (`CHARGE_RESTS`), so `FAMILIES` stays fifteen: at rest where no neighbor signal reaches its cell (`has_neighbor_signal`, now public, the port of `SignalGetter.hasNeighborSignal` the rail rule asks first), and a `RestFault` `"primed"` where one does, since its next update takes it away, the primed entity play and never followed -- fire beside it, an explosion and a burning projectile, which prime one too (`FireBlock.checkBurnOut` calls `TntBlock.prime`, javap 26.4), read nowhere here and judged by the writer's surroundings check alone; a piston's arm and a moving piston, which read no signal, in a table of their own (`ARM_RESTS`), with `PISTONS`, `ARM` and `MOVING` the three ids; the observer and the daylight detector, which read none either, in a fourth (`SENSOR_RESTS`): an observer at rest whatever its neighbors -- an unpowered one's shape update from the side it watches scheduling its pulse (`Update.watch`), which only a change of that cell sends -- but for one stored powered, a `"stuck"` fault, since nothing clears it once written into a chunk, and whatever an observer feeds whose watched cell settles otherwise than at rest unjudged, since a pulse is play; a daylight detector at rest by every update, its power the sky's and the clock's, which the model names as the world's (`"world"`), never judges, tried as a net's source at its other reading (`other_reading`: power 1, the weakest night, where it is written at 0), and ticking by itself where its dimension type has sky light (`ticker`: the overworld and the end, not the nether); and beside them, in a table of their own (`CONTAINER_RESTS`), the rest of five containers -- a single dry chest, a barrel open or shut, and a furnace, a smoker or a blast furnace unlit with an empty input or fuel slot and no time left to count down, any other chest or furnace `Unjudged` -- so no trapped or copper chest is ever taken for a chest; and in two more (`LECTERN_RESTS`, `BULB_RESTS`), the lectern, at rest by every update but stored powered, a `"stuck"` fault no update clears, and what a comparator reads of it the game's float32 arithmetic of its page (`ANALOG_RULES`' `"lectern"`: `floor(14 f) + 1`, 14 with no book, 0 where the state holds none), tried as a net's source at every other reading a page gives (`other_pages`), its page-turn pulse play; and the waxed copper bulb, at rest where its `powered` is what reaches it whatever its `lit`, a rising signal in a settle flipping it, which is play, so the bulb and all it feeds are a sticky `Unknown`, an unwaxed bulb unjudged at rest. `_plan.py` beside it is `PlanView`, the one reader of a plan over the world (`PlanView.over` a save, `PlanView.of` a plan alone, which states its own world with `y_range=` and `border=` or has no floor, top or border): every cell as the game loads it (`loads_as`: no namespace is minecraft's, a retired name the block it became, an id the game lacks air, every property the value given where its block takes it and its default otherwise, a number as `Integer.parseInt` reads it, a value that is no text refused), the plan's first; the block entity a cell holds once written, by the paste's rule, and why it is not read where it is not (`block_entity_why`); what a container holds as the game loads it (`stored_items`: its stacks, what the game drops and why, and what cannot be said, `unread`, never a part of it) and the DataVersion of each cell's chunk (`chunk_version`); the world's bounds the piston's `isPushable` reads (`y_range`, the level's floor and top, the dimension's by `Dimension.section_range` and a chunk's own only where the dimension's cannot be had; `in_border`, the game's half-open `isWithinBounds` over `save.world_border`, `None` with `border_why` where the border is on the move or holds a figure the game's reading refuses; and `border_walls`, the one home of where a border's walls stand, which the machine writer's item-frame check reads too, clamped at `BORDER_REACH`, the game's default, since a dedicated server's lower `max-world-size` is in no save and is not read); the entities in a box; and what `level.dat` turns on (`read_flags`, `WorldFlags.experimental`) -- survey's and light's older readings, `_as_loaded` and `_game_reads`, moved into it; and `_plan_entry.py` beside that is the plan-entry leaf `_plan` re-exports (`as_state`, `read_overlay`, `refuse_many`), importing only the lower tier's blocks, which keeps `geometry` and `blockinfo` leaves. Local power is the game's `SignalGetter` defaults ported line by line, a signal named by its emitter and `toward`, the side of it the receiver is on, so the game's direction is `OPPOSITE[toward]`; the wire rule is `RedstoneWireBlock` and its default evaluator (`wire_sides`, and `settle_wires`, the one power every dust comes to whatever order the game updates it in); rest state is what one round of updates does to a cell (`next_update`, and `rest_state`'s `RestFault` for each cell that would change and `Unjudged` for each no rule judges, never a yes or no; a headless piston and a moving piston faults no update changes, each `Update.note` saying it, and a jammed piston in `RestReport.jammed`, named and never passed over); and steady state and nets settle a circuit with its levers thrown, a comparator's output carried as its block entity would hold it (`settle`, `Settled.outputs`, `rest_states`, `rest_outputs`, `reach`, `unreached`), a trapdoor the settling opens or shuts read again: every family cell over the cells with it moved -- what stands on it, hangs on it or joins it, and a dust within a cell of what it drops -- and each that reads otherwise a sticky `Unknown` naming the trapdoor, with all it feeds, since what the game then does to it is play. The analog half is the game's own arithmetic: what a comparator reads of a container, float32 at every step and in slot order (`container_strength`; `least_count`, the fewest items that read a level), what it reads of any block (`analog_signal`, by `ANALOG_RULES`), and the comparator's own methods (`comparator_output`, `turns_on`, `stored_output`, `comparator_tick`, `comparator_reads`); and item routes follow a declared item net's items through the hoppers at rest (`item_container`, `item_routes`, `unreached_items`: `unreached`, `escapes`, `joins` and `stranded` faults, and `unjudged` past a container whose slots take items by side or an entity, and past a dropper, whose pass into the container it faces, or into the open where it faces none, is an edge never judged, since a dropper passes an item on only when it is fired and what fires it is not followed, so a sink only a dropper leads to is `unjudged` and the dropper is never `stranded`, nor one facing a container outside the cells `escapes` -- the later track's ninth group's, designed round and probed by no sweep, while a dispenser makes no edge), never counting items or ticks (`ticker` names the block entities that move them on their own). `Unknown` stands wherever the game would read what the model cannot -- any entity a block's rule asks the level for among it -- and refuses to be read as a number; a world that enables `redstone_experiments` is refused; and every report ends saying that nothing here has run it. Held to the game by `tools/probe_redstone.py`, which asks the jar's own code the same questions over a grid `Level` with no server, its block entities the game's own `loadStatic` makes from each case's tiles and every entity query answered with none and recorded: on 2026-11-24 the model gave the game's answer to all 1,425,496 of them over 56,849 cases in ten sweeps, of which `fixtures/redstone.json` keeps 1,400 that `tests/test_redstone.py` answers again. That fixture holds no piston: the piston's cases are `fixtures/level_stage.json`'s, which `tools/probe_level.py` writes, and it asks again inside the game's test server the committed `update`, `item_update` and `analog` cases of `fixtures/redstone.json` -- each through a recorder that hands the server's level its reads and keeps its writes, and each question that writes nothing of the server's level itself -- and records it under `reask`: on 2026-11-29 (`python tools/probe_level.py --version 26.3 --older 26.2`) 672 cases and 7,058 answers, 2,651 of them of the server's level itself, every one as committed; and again later that day over the model as phase 3 left it, in a `--check` that asked the same 672 cases and found every answer as committed, while `python tools/probe_redstone.py --version 26.3 --check` gave the game's answer to all 56,849 of its cases once more. On 2026-11-30 two sweeps of the observer and the daylight detector joined the ten (`sensor_update`, 4,096 cells, and `sensor_settle`, 256 circuits in 582 configurations), and `python tools/probe_redstone.py --version 26.3`, after its `--check`, gave the game's answer to every question over all 61,527 cases of the twelve, the ten committed sweeps coming out as committed, and wrote `fixtures/redstone.json` with 1,570 cases, 100 and 70 of them the new sweeps'; `python tools/probe_level.py --version 26.3 --older 26.2 --check` then asked the same 672 cases again inside the test server, every answer as committed. Later that day two sweeps of the trapdoor joined the twelve (`trapdoor_update`, 4,096 cells, and `trapdoor_settle`, 256 circuits in 858 configurations, 64 of them standing a dust of the line on a top trapdoor the line opens: thrown, the model must refuse each, and the game's `survives` of that dust over the open trapdoor is false), and `python tools/probe_redstone.py --version 26.3 --check`, then the same without it, gave the game's answer to every question asked over all 66,481 cases of the fourteen, the twelve committed sweeps coming out as committed, leaving unasked the 1,024 of 4,096 neighbor updates where a trapdoor's `open` and `powered` would both change, since the game plays a sound there through `level.getRandom()`, which the grid refuses as a read, and wrote `fixtures/redstone.json` with 1,704 cases, 96 and 38 of them the new sweeps'; `python tools/probe_level.py --version 26.3 --older 26.2 --check` then asked the same 672 cases inside the test server once more, every answer as committed. On 2026-12-09 three sweeps of the lectern and the waxed copper bulb joined the fourteen (`lectern_analog`, 2,400 cases; `lectern_settle`, 256 circuits in 768 configurations; `bulb_update`, 4,096 cells, never asked a neighbor update, since `CopperBulbBlock.neighborChanged` acts only on a `ServerLevel`, which the grid is not -- 1,370 of its cells rise and would flip, 678 fall and 2,048 rest, which the run counts and prints), and `python tools/probe_redstone.py --version 26.3`, after its `--check`, 35 s each, gave the game's answer to every question asked over all 73,745 cases of the seventeen, the fourteen committed sweeps as committed, and wrote `fixtures/redstone.json` with 2,064 cases, 100, 180 and 80 of them the new sweeps', 3,648,487 bytes; `python tools/probe_level.py --version 26.3 --older 26.2 --check` then asked the 672 cases inside the test server once more, every answer as committed, in 33 s. On 2026-12-10, at 26.4, `python tools/probe_redstone.py --version 26.4` gave the game's answer to all 73,745 cases again and wrote the fixture naming 26.4, its 2,064 cases as committed and three premises' digests moved, and `python tools/probe_level.py --version 26.4 --older 26.3 --older 26.2` asked the 672 cases inside 26.4's test server, every answer as committed. On 2026-12-11 two sweeps of the note block joined the seventeen (`note_update`, 4,096 cells, a note block at the center of a ball in all four of its `powered` and its `instrument` the one the blocks over and under it give it or another, asked its six shape updates and `hasNeighborSignal` at every cell and its neighbor update only where the model reads it at rest, 2,048 of them; the 1,302 that rise and the 746 that fall left unasked, which the run counts and prints, since `NoteBlock.neighborChanged` writes `powered` through `Level.setBlockAndUpdate`, which the grid does not answer, and a rise whose stored instrument is a head's, or under air, sounds the note first through `Level.blockEvent`, which it refuses; and `note_settle`, 256 circuits in 768 configurations, each twin's lamp flipped, never a note block), and `python tools/probe_redstone.py --version 26.4 --check`, 37 s, gave the game's answer to every question asked over all 78,609 cases of the nineteen, the seventeen committed sweeps as committed, and wrote nothing; then the same without `--check`, 36.9 s, the game answering in 8.1 s, wrote `fixtures/redstone.json` with 2,216 cases, 80 and 72 of them the new sweeps', 3,852,977 bytes, and `python tools/probe_level.py --version 26.4 --older 26.3 --older 26.2 --check` asked the 672 cases inside 26.4's test server, every answer as committed, in 36.8 s. So the note block's write -- `powered` set in the tick of its neighbor update, with no tick scheduled -- is asked of no grid: it is held by the premises' digests of `NoteBlock.neighborChanged`, `playNote`, `updateShape`, `setInstrument` and `triggerEvent` (`GROUP8_PREMISES`) and by the `notes` family's game run. On 2026-12-14, with the dropper's pass in, `python tools/probe_redstone.py --version 26.4 --check`, 41 s, gave the game's answer to all 78,609 cases again, the nineteen sweeps as committed, and wrote nothing. Later that day three sweeps of the powered and the activator rail joined the nineteen (`rail_update`, 4,096 cells, a powered or activator rail at the center of a ball, asked its shape updates, `hasNeighborSignal`, its chain forward and back -- `PoweredRailBlock.findPoweredRailSignal` at depth 0 -- and whether it survives at every cell, and its neighbor update only where the model reads it at rest or removed, since `PoweredRailBlock.updateState` writes `powered` through `Level.setBlockAndUpdate`, which the grid does not answer: 2,269 asked, 1,827 at rest and 442 removed, and 1,039 rising and 788 falling left unasked, which the run counts and prints; `rail_settle`, 256 circuits in 768 configurations; and `rail_turn`, the 92 states of the four rail blocks, each asked the game's `rotate` and `mirror` against the schematic vocabulary), never a waterlogged rail's update, and `--check`, 37 s, gave the game's answer to every question asked over all 83,565 cases of the twenty-two, the nineteen committed sweeps as committed, composed 4,038,877 bytes and wrote nothing. On 2026-12-15 the same without `--check`, 38 s, the game answering in 8.0 s, wrote `fixtures/redstone.json` with 2,480 cases, 100, 72 and 92 of them the new sweeps', 4,038,877 bytes, its `--check` after it, 40 s, writing nothing, and `python tools/probe_level.py --version 26.4 --older 26.3 --older 26.2`, 35 s, wrote `fixtures/level_stage.json` again, its every count and answer as before and the 672 re-asked cases as committed, the probe's digest alone moved, 337,828 bytes, its `--check` after it 35 s. So the powered rail's write is asked of no grid, nor a waterlogged rail's update at all: it is held by the premises' digests (`GROUP10_PREMISES`) and by the `stations` family's game run, where a stop's `powered` is read in the tick of the press. On 2026-12-20 a sweep of the TNT joined the twenty-two (`tnt_update`, 4,096 cells, a TNT stable or unstable at the center of a ball, asked its six shape updates and `hasNeighborSignal` at every cell and its neighbor update only where the model reads it at rest, 1,388 of them, the 2,708 a neighbor signal reaches left unasked, which the run counts and prints, since `TntBlock.prime` acts only on a `ServerLevel` and takes the block away through `Level.removeBlock`, neither of which the grid answers -- through the three questions `RedstoneProbe.java` already answered, so no Java moved and `fixtures/level_stage.json` stood), and `python tools/probe_redstone.py --version 26.4 --check`, 61 s, gave the game's answer to every question asked over all 87,661 cases of the twenty-three, the twenty-two committed sweeps as committed, and wrote nothing; then the same without `--check`, 68 s, the game answering in 16.4 s, wrote `fixtures/redstone.json` with 2,544 cases, 64 of them the new sweep's, 4,067,918 bytes, its `--check` after it, 79 s, writing nothing, and `python tools/probe_level.py --version 26.4 --older 26.3 --older 26.2 --check`, 81 s, asked the 672 cases inside 26.4's test server, every answer as committed. So a TNT's priming is asked of no grid: it is held by the premises' digests of `TntBlock.onPlace`, `neighborChanged`, `prime` and `wasExploded` and `PrimedTnt.tick` and `explode` (`GROUP11_PREMISES`) and by the `bombers` family's game run, where the charge is primed in the tick it is set down beside the fuse. On 2026-12-20, at 26.4.1, `python tools/probe_redstone.py --version 26.4.1` gave the game's answer to all 87,661 cases again and wrote the fixture naming 26.4.1, its 2,544 cases as committed and its stamps alone moved, 4,067,922 bytes. A refused run lists its first 30 disagreements (`LISTED`), more than one a sweep. `examples/redstone_rest.py` reads a box of a world through it |
| `heaton_voxel/craft/motion.py` | **what a piston's travel moves** -- the motion model, imported by name (`from heaton_voxel.craft import motion`), on neither `craft` nor `craft.build`, importing only the lower tier's blocks and NBT, `_plan`, the generated facts and registry, `errors` and `redstone`, whose private ports of the game's piston code it gives their public names: `pushable`, `PistonBaseBlock.isPushable` (the world's heights and border first, `PlanView.y_range` and `in_border`); `structure`, the raw `PistonStructureResolver` over the view as given, both lists in the game's order on failure too, the reorder a line that walks into a cell already listed makes among it (`reorderListAtCollision`, `redstone._Resolver.reorder`); and `arm_of`. On them the travel, one extension or one retraction of one piston (`Travel(piston, extending, dropping=False)`; a rule declares strokes, and a stroke is one travel or two; `dropping` a return whose power ended while its own extension was under way, which takes the arm and pulls nothing, the caller's word since the model keeps no tick): `resolve`, what `triggerEvent` and `moveBlocks` do with the resolver's answer -- a return always takes its arm, and a sticky one pulls only the block two before it that the pull test passes, else `PushSet.unpulled` says why -- a `PushSet`, a `Blocked` in the words a jammed piston's note says (`redstone._blocked_words`, one home) or an `Unknown`; `apply`, the cells a `PushSet` writes once its moving pistons set down what they carry, which moves each block as carried and models no update on arrival; `replay`, `working_volume`, `check` (the writer's check 13's model half: blocked, unjudged, unclaimed and popped), `flight` (a cycle of travels replayed, each time a step further on, until a cycle's first travel is blocked, `Flown(cycles, replayed, view, stop, torn)`, a later travel blocked, unjudged or finding no piston tearing it, never an `NBTError`) and `describe`, every report ending with `D7`; and, since the later track's eleventh group, a charge primed in a replayed flight -- after each travel each cell it set a `minecraft:tnt` down in asked `redstone.has_neighbor_signal` over the view, and where powered made air and named in `Flown.primed`, `(cycle, travel, cell)`, `apply` still modeling no update on arrival -- and `flight_signals(view, flown)`, the signal check at every pose, each cell an engine piston stands in between two travels and the cell over it asked `has_neighbor_signal` with the engine's own signal sources taken out and its other blocks kept, so a source of the world's beside the corridor, or under a slime the engine carries, is found, which the writer's check 13 asks of every flight carrying a charge. Not promised: which travels a signal starts, and when, and so whether a return drops; tick timing, the order a travel clears its cells (a `HashMap`'s, which a hash class fixes), entities, a block's updates on arrival, a travel in progress, a signal that changes while the block event waits. Held to the game by `tools/probe_level.py`, the level stage: the game's own `isPushable` over every block state, its resolver over 20,480 configurations -- U shapes built to reach the reorder among them, at least 256 `reordered` -- and a piston's updates and quasi-power over 4,096, with 48 hand cases, over the probe's grid level and again inside the test server through `tools/gametest/LevelStage.java`, written to `fixtures/level_stage.json` only where model, grid and server agree on every answer, which they did on 2026-11-29 (`python tools/probe_level.py --version 26.3 --older 26.2`, and its `--check` four times more that day, the last over the model as phase 3 left it): 914,134 answers of 60,659 cases over the grid and 920,984 inside the test server, 887,888 of them of the `ServerLevel` itself, and 914 of the resolver's cases `reordered`, every run alike -- the last printing 35,723 states and 857,352 push answers agreeing three ways and 20,480 configurations agreeing on the result and on both lists in order; and 26.2 by the five piston classes' bytecode compared method by method (javap) and `--older 26.2`'s record of the three values `isPushable` reads of every 26.2 state (`older` in that fixture). On 2026-12-10 the fixture was written again at 26.4 (`python tools/probe_level.py --version 26.4 --older 26.3 --older 26.2`): 37,840 states and 908,160 push answers, 26.3's and 26.2's records under `older`, and every sweep agreeing though the digests of `moveBlocks`, the resolver's constructor and `reorderListAtCollision` moved from 26.3's. On 2026-12-20 it was written again at 26.4.1 (`python tools/probe_level.py --version 26.4.1 --older 26.4 --older 26.3 --older 26.2`), every sweep agreeing three ways, 26.4's, 26.3's and 26.2's records under `older` -- 26.4's `isPushable`, read off its jar, naming no block but the pistons, so its `OLDER_NAMED` entry is `()` -- 337,983 bytes. `tests/test_motion.py` holds the hand vectors, the U through the reorder among them, and `tests/test_level_stage.py` the committed sample and a mutation that swaps the reorder out |
| `heaton_voxel/craft/block_facts.py` | **generated** game facts — every block state's sturdy faces, solidity, redstone conduction, light emission and dampening, the faces its shape closes to light, whether a monster can stand on it, and whether it passes the game's per-cell test of room to spawn in (the mob's box must also clear collision, which no one state answers); how water moves through it, in a table of its own: whether water can enter the cell at all (`enters`, the game's `canHoldAnyFluid` -- a container, or a block tagged `washed_away_by_fluids`, which holds water and lava themselves), whether it is a container (`container`) that takes a water source (`takes_source`; none takes a flowing one), and the faces of its collision shape that water's wall test sees (`collision`, held to the game's `canPassThroughWall` pair by pair); per state `holds_fluid` (water or lava; a bare sea pickle is wet: an omitted `waterlogged` takes its default) and `holds_water` (the game's `#water`, a flow as much as a source, never lava: the one wetness test survey's reader and cane check and render's depth shade read); by block `in_heightmap` and `known`. Beside those, in tables of their own so none of theirs moved, how every state takes part in a redstone machine: `mechanics()` -- signal source; the weak and strong signal toward each face, asked through a getter that throws on any read of the world, so dust, a powered comparator, a trapped chest, a jukebox and the test block read `WORLD` and never a number; which dust joins it (`connects[i]` is `shouldRedstoneWireConnectTo` toward `WIRE_SIDES[i]`, the direction from the dust to the block, so it is about dust on the opposite side -- an observer facing west joins the dust east of it -- and None is the climb check); whether a comparator reads it; its push reaction under the game's own names (`IMMOVEABLE` is the game's spelling), which is not the whole of `PistonBaseBlock.isPushable`: that asks a piston by a branch of its own (an extended one refused, a retracted one pushed), then refuses an unbreakable block, then `IMMOVEABLE`, pops a `POPPED` block where the piston may destroy whatever it holds, passes `PUSH` only where it is pushed, never pulled or dragged, and refuses a block entity only under `PUSH_PULL` and `IGNORE_ENTITY`; block entity, unbreakable, sticky, rigid top (the shape table's column, promoted), random ticks, lit by lava, friction, and what dust makes of it. `analog_of()` -- what a comparator reads where the state alone says, `getAnalogOutputSignal` asked with no level (a cake's bites, a composter's level, a respawn anchor's charge, an end portal frame's eye), `WORLD` where it reads the world (a container's contents, a lectern's book, a copper bulb's own cell), which the probe knows by a `NullPointerException` naming the `level` it was not given, and None where no comparator reads it. `footing()` -- what it stands on by its own `canSurvive`, held to the game neighbor by neighbor, as `()`, `(side, kind)` pairs or `"unmodeled:<why>"`; a rule a block keeps in `neighborChanged` or `updateShape` is outside it unless named, and three are -- an ascending rail, a bell between two walls and a nether portal -- each unmodeled on a premise the probe reads out of the jar's bytecode every run, the two in `updateShape` asked of every state they name besides; and every modeled state was updated from each side, which turns none into another block but a lone bed half, a door's or a tall plant's lower half with no upper half over it, and an attached stem whose fruit is gone -- the reshapes its docstring lists, with what else `updateShape` does that no footing says. Per block: `block_entity_of` (type, and slots read off one made or off the class its type is declared to make, so a vault and a moving piston are -1), `classes_of` and `family_of` (against `SIGNAL_READERS`, the 27 classes whose bytecode calls one of `SignalGetter`'s propagation methods -- the default methods it declares, read off the class -- on a getter, never a block state's own `getSignal`, so an observer's family is None), `instrument_of` and `works_above_note_block`, with `MAX_PUSH_DEPTH` and `SIGNAL_MAX`. An id the game lacks answers as a plain cube (`CUBE_MECHANICS`, standing anywhere), and `analog_of` None for it. Written by `tools/probe_block_shapes.py` from the jar; what the audit, the iron-door check, the light simulation and the machines read |
| `heaton_voxel/craft/block_registry.py` | **generated** block list — every block id the game has, the values each of its properties takes (`properties_of`: None for an id the game lacks, `{}` for a block with no properties), which blocks fall and which are always fluid (`FLUIDS`) or always water (`WATER_FLUIDS`, every one but lava). Same probe, same run; craft's alone, since the lower tier writes whatever it is given |
| `heaton_voxel/craft/blockinfo.py` | **block knowledge**, hand-written over the two generated tables — `check_state` (refuses an id the game lacks, naming its replacement if it was renamed (`RENAMED`) or else the cuts its block does come in and the nearest real spellings, and refuses every property or value the block does not take; it returns the state as given, defaults unfilled, and `allow=` passes modded ids), `is_block`, `is_air`, `falls`, and the categories a builder judges by: `is_tree`, `is_vegetation`, `subsoil_of`/`is_natural_ground`, `material_of` (the full block a stair, slab or wall is cut from, and `cut_shapes()`, every one the game has to that block: what render draws one in the color of) and `form_of` (that, plus the panes: which of `FORMS` — block, stairs, slab, wall, pane — of which block an id is). Each category is a copy of the game's own block tags, held to them by `tests/test_blockinfo.py`, and every departure is a named choice with its reason that fails as stale once it excuses nothing. The one `holds_fluid` and the one `holds_water` are `block_facts`', re-exported (`holds_water` by `craft` too). The builders judge by these: `clear_vegetation` fells and strips by `is_tree`/`is_vegetation`, `smooth_terrain` raises ground with `subsoil_of`, `Vault` reads its material by `material_of`, and a railway's water and falling supports are `holds_fluid` and `falls`, as is `unsupported`'s falls audit |
| `heaton_voxel/craft/item_registry.py` | **generated** — every item a stack can hold with its stack size (`max_stack_size`, the item's default component; `EMPTY_ITEM`, the item registry's default air, is no item a stack holds), every entity type (`UNSAVED_ENTITIES` the game never saves), block entity type and data component (`TRANSIENT_COMPONENTS` it never saves), the item each block makes (`item_of`), and what each older game read lacks of them (`lacks`, `last_held`); by `tools/generate_item_registry.py`, for 26.4.1, 26.4, 26.3 and 26.2, 26.4.1's registry the same as 26.4's. A leaf |
| `heaton_voxel/craft/iteminfo.py` | **item knowledge**, hand-written over it — `check_item`, `check_entity`, `check_block_entity`, `check_component` (`check_id` under them) refuse as `IllegalItem` an id the game lacks (nearest spellings in `.suggestions`), a block named as an item (told the item it makes), the empty stack's air, a component or entity type the game never saves, an id only an older game had, and, given a chunk's DataVersion, one that game lacks; `stack_size` |
| `heaton_voxel/craft/contents.py` | **what a block or an entity holds**, as values with no world in them — `Stack` (`Stack("iron_ingot", 64)`, `.named(...)`, `for_signal`, and a firework rocket's `Stack("firework_rocket", 16, fireworks=Fireworks(flight, stars))`: `flight` one of `FIREWORK_FLIGHTS`, 1 to 3, and `stars` none or more `Star(shape, colors, fade=, trail=, twinkle=)`, at most `ROCKET_STARS`, 256, the component written only where it differs from the item's own default, flight 1 and no star), `Contents` (what one block entity holds, one constructor a kind: `hopper(items, cooldown=)`, `chest`, `barrel`, `dropper`, `dispenser`, `furnace(input=, fuel=, output=, kind=)`, `brewing_stand`, `comparator(output)`, `lectern(book, page=)` -- `Book(pages, title=, author=)`, a written book of 1 to 100 pages each holding its own number, written `resolved`, or `Book.writable`, `Book` imported from `craft.contents` -- and `empty(kind)`) and `Occupant` (an item frame hung on its cell's `on` side, a painting one block square hung on one of the compass's (`painting(variant, on=)`, `PAINTING_VARIANTS` the eight the bench can place), or a minecart, `MINECART_KINDS`, standing in it, on its floor or, `on_rail=True`, 0.0625 over it and off the ground, where the game leaves a cart on a rail at its first tick; or, since the later track's tenth group, a villager of one of the seven types the game gives one (`villager(type=)`), written unemployed, level 1, at its cell's center and with `CanPickUpLoot:1b`, as the game makes one, since one loaded without it picks nothing up, a type the game lacks refused since the game reads it as plains without a word (the witnesses `w.villager_loot` and `w.villager_type`), what it takes and does once loaded -- profession, level, trades, memories, place in its cell -- play when read back, its type alone compared; `JOB_SITES` the thirteen professions' workstations by word, read off the 26.4 jar, `PROFESSIONS` `("none", *JOB_SITES)` and `profession_id(word)` the id joined from a word, so no hand-written file spells one; and, since the later track's fourteenth group, livestock, `LIVESTOCK`: a chicken (`chicken(age=, lays_in=, variant=)`), a cow (`cow(age=, variant=)`) and a sheep (`sheep(color=, sheared=, age=)`), each written at its cell's center with its `Age`, a chicken's `EggLayTime`, a variant of `ANIMAL_VARIANTS` or a color of `SHEEP_COLORS`, and `CanPickUpLoot:0b`, as the game makes one, so a written one is a fixed point -- the game draws `EggLayTime` afresh where none is stored and sets a chicken or a cow stored with no variant to the temperate (the witness `w.chicken_variant`) -- with `summon()`, the SNBT a scenario's `Spawn` makes one from, its place, motion, age, wait, health and fire play when read back, one the bench spawns with no free will read raw, and no `Part` laying one; `Placed`, one read back), each immutable and on `craft`. `.nbt(data_version)` -- an occupant's given the `cell=` it stands in as well -- is the game's own empty block entity or entity of its kind at that DataVersion with the intent laid over it, so a 26.2 chunk is given a 26.2 block entity and a save by the game changes nothing; `canonical()` the intent alone, which a layout's line carries; `.signal()` what a comparator reads, by the game's float32 arithmetic (`redstone.container_strength`); `.missing(dv)` and `.describe()`; and `Contents.tag()`, the block entity a plan carries before a DataVersion renders it. `Contents.read` and `Occupant.read` read a stored one back as the game rewrites it -- a frame's yaw and pitch from its `Facing`; a cart's motion, footing, rotation and place in its cell, and what a furnace, a smoker or a blast furnace keeps of what it has burned (its last fuel's burn time and speed, its cook time, the recipes it has used), and, since the later track's fifteenth group, a beehive's or a bee nest's bees (`bees`, a list of compounds, and `flower_pos`, three ints), as play, so a hive the owner's bees live in reads as the empty one its rule laid and `.nbt` writes that empty one, never the bees -- and anything else as raw, kept as stored, never refused but for a tag that is no compound or names no type, a DataVersion that is no whole number, and an entity that stands in no cell. Refused before a write: a kind, a component or a DataVersion no case read from the game, an item the game lacks (`iteminfo`'s words), a slot past the container, a stack past its size, and a rocket's flight past 3 or star past 256, which the game drops (`w.flight_past_byte`, `w.stars_past_cap`). Imports nothing of `craft.build` |
| `heaton_voxel/craft/contents_facts.py` | **generated** by `tools/probe_contents.py` from 26.2, 26.3, 26.4 and 26.4.1 — each block-entity kind's empty block entity at each DataVersion read (`PROBED_VERSIONS`), as the game loads and saves it, its slots, and whether the newest game's own chunk fixer carries every older case into its own (`carried`); each entity kind's empty entity, read inside 26.4.1's test server alone (`ENTITY_VERSIONS`), so an item frame, a minecart, a painting, a villager, a chicken, a cow or a sheep is written at 26.4.1's DataVersion and refused at any other, 26.4's among them; and `BENCH`, the sha256 of the `tools/gametest/Bench.java` the entity answers were read through. A leaf over the SNBT reader |
| `heaton_voxel/craft/geometry.py` | **shape, with no world in it** — the one compass (`COMPASS`, `CLOCKWISE`, `OPPOSITE`, `turn`, `axis_of`, and `heading_of`, whose diagonal tie is named at the call: `ties="z"` is the castle's, `"x"` the secret lab's), round shapes by one rule at a named rounding (`disc`, `ring` in order around its center; `ROUNDINGS` `"inside"`/`"quarter"`/`"half"` are the park's, the lab's and the castle's and Roman city's three disc rules), `line` (road's rasterization, and the one road walks: half to even, so a line is not its reverse), `smoothed_profile` (the ground along a path averaged over a named window either side -- `ROAD_WINDOW` road's 3, `WALL_WINDOW` the Roman wall's 5 -- then lowered to the lower envelope that steps at most `max_step`, anchors pinned before and after; one sweep each way reaches it, so the three or four passes road and the two walls ran never did anything; `closed=True` wraps window and envelope round a loop; it only lowers, so a high anchor stays a step; road rides it) and `Frame` (a component's local across/up/out placed facing any way, mirrored or not, its states turned by the schematic's own vocabulary so a frame and `Schematic.flipped`/`rotated` agree; a state that vocabulary cannot turn is refused; `Builder.framed` writes through one and `Builder.stamp` lands a schematic exactly as one would; no other writer is built on it). A leaf: the builders' and survey's compass tables are derived from it. `examples/castle.py` keeps its own disc, ring and facing, and `tools/` its own disc, ring and facing functions, all pinned to it cell for cell by `tests/test_geometry.py`; `line` is pinned to road's loop as it stood and held to be the package's only one, and the two `tools/` copies of that loop, inside scripts that write a world when run, to its step expressions by their source; `smoothed_profile` to road's smoothing as it stood, and to the Roman wall's `smoothed_line` and the lab wall's `_wall_tops`, compiled out of the tools' own source and run |
| `heaton_voxel/craft/noise.py` | **dice keyed on a cell** — `cell_hash(x, y, z, seed)` (a 32-bit roll in whole-number arithmetic, no `hash()` and no `random`, the same on every run and platform; at `y = 0` it is `tools/lake/noise.py`'s `_hash` bit for bit, held to it by loading that file by path) and `patch` (a jittered grid's nearest feature: the clump a cell falls in, by floor division, ties broken by a stated total order; a bad size is an `NBTError`, as a Mix's `clump` is). A leaf: nothing from the judged tier, and only `NBTError` from below |
| `heaton_voxel/craft/field.py` | **distance fields over a set of columns** — `distance_to_edge(cells)` (the exact Euclidean distance from each column to the nearest one not in the set, the lake bed's metric and `Builder.basin`'s: `edt` square-rooted, each 4-connected piece on its own box padded by one, the padding the lake had to learn) and `chessboard(cells)` (how many king steps it is out, the hip roof's metric: a straight 45-degree valley where a Euclidean distance puts a bump), one convention for both -- center to center, 1 on the edge, a hole is outside, a dict in sorted `(x, z)` order -- and `edt` and `blur` promoted verbatim from `tools/lake/field.py`, held to it node for node and output for output by loading it by path. A leaf: nothing from the judged tier, and only `NBTError` from below |
| `heaton_voxel/craft/style.py` | **materials as a builder names them** — `Mix` (weighted blocks picked by position: `pick(x, y, z)` is a pure function of the Mix and the cell, keyed on its seed folded with a CRC of its entries so two mixes on one seed are two fields, and `clump=` picks whole `noise.patch`es, keeping the weights), `Material` (a family named by any of its blocks or its stem — `brick`, `bricks` and `brick_stairs` are one — with its forms checked against the registry, `form()` refusing one the game lacks by name with the nearest real ones), `Palette` + `ROLES` (the thirteen materials the eight legacy writers read, each defaulting to what that writer wrote before it read a palette, so `Palette()` is the defaults and not a style -- the two sample styles, read off the Roman town and the secret lab, are `examples/palettes.py`'s, and `examples/craft_session.py` is a whole guarded session built in either; a role it lacks is a `TypeError`, never a fallback) and the `FROM_PALETTE` sentinel those writers' material arguments default to, read from `Builder(palette=)` (`site.builder(palette=)` too) through `Builder._materials`/`_surface`: an argument given always wins, a Material becomes the form the writer writes (block, stairs and slab, or pane — refused by name where the family lacks it), and a Builder with no palette writes today's bytes. `ROAD_MIX`, `LANE_MIX` and `PLAZA_MIX` live here, the same objects under `craft.build`. Values with no world in them: a Builder's `set`, `fill`, `level_pad`, `road` and `pave` write a Mix as each cell's pick (`Builder._sweep` for a fill, in `y, z, x` order), while a Mix handed to any lamp, and a Mix or a Material handed to `check_state`, a plan overlay, a stair, vault or railway rule (`SpiralStair`, `SwitchbackStair`, `StraightStair`, `Vault`, `Railway`), a placement or a lamp outside the palette's two (`pave(light=)` and `light_cells(light=)`, which read a Material as its block), is a `TypeError` naming what it is (`_plan.refuse_many`, by the `_craft_style` each class carries, since `_plan` cannot import this, or `Builder._materials` for the palette's writers); the newer rule objects -- `Roof`, `Facade`, `Opening`, `battlement`, `Piece` -- take a Material as the form each role needs and a Mix in their whole-block roles, picked at the world cell |
| `heaton_voxel/craft/worksite.py` | **session safety** — `Worksite`: byte-exact snapshot of the files a build box can touch, a resume refused on drift and on a snapshot whose own copies have rotted (checked before a build is made on it, not by the restore meant to undo it), a name held to `worksite_directory` wherever it becomes a path -- `open` (even with `directory=` elsewhere), `rollback` (unless `directory=` makes it a label), `retire` (a `.retiring-<name>` held to the rest), `render` (its label, a picture's file name, held to all but the retiring prefix) and `list_worksites`, which lists a directory failing it `misnamed` and never reads it -- the rule being one plain directory directly under `<world>/worksites` on every system: no separator, colon or other character Windows refuses, no trailing space or period, none of Windows' device names (the table held to `ntpath.isreserved`), no `.retiring-` in any case; and no write taking its snapshot into, or removing, a directory that holds no manifest (an empty one is taken, a first snapshot that stops short takes back what it made), protected zones (`protect`/`check`) that trip on one flipped block, `check().uncovered` naming every file `save()` would write that the snapshot does not hold, `builder()` (a `Builder` whose every write is admitted first: refused whole before it lands in a region file the snapshot does not hold, reaches one through the chunks `finish()` settles around it, or touches a protected zone; `restore()` ends it), `diff()` (what the build changed, block by block, `before` read from the snapshot's own copies — the content truth the journal is not), before/after renders, `restore()` making the build never have happened, `rollback()` doing it from a later session, and `list_worksites` reading every manifest a save holds without loading it. `retire()` removing an accepted worksite's own snapshot and never a file of the world, and a dry run unless told otherwise, whose result names the earlier cut-short `.retiring-<name>` it clears first (`leftover`). `craft/cli.py` is the command line over them, `python -m heaton_voxel worksite list|rollback|retire`, and it only looks, but for `retire --delete`. Use it for every real-world build; it is the jw_snapshot / verify_paths pattern, promoted |

The package lives under `heaton_voxel/`; layers import from each other with
relative imports (`from .nbt import ...`). The deterministic tier is
re-exported from `heaton_voxel/__init__.py`; `craft` never is — taste is
imported explicitly (`from heaton_voxel.craft import Builder`) so its
presence in a script is visible. `pyproject.toml` defines the build and the
`heaton-voxel` / `heaton-voxel-nbt` console scripts.

`examples/`, tests and `fixtures/` sit at the repo root and import the package
by name (`from heaton_voxel.world import ...`). See [API.md](API.md) for the
contract they code against; `fixtures/` holds vendored real game data.

## Hard rules

1. **Standard library only.** No Minecraft libraries — the formats are parsed
   from the binary directly. If a package ever becomes necessary, use a venv
   and produce a `requirements.txt`.
2. **Current Minecraft, and the old formats read-only.** `blocks` reads and
   writes DataVersion >= 2825 (1.18), reads chunks Minecraft 1.13 to 1.17.1
   saved (1519..2730: 1.17 decided 2026-10-23, 1.13 to 1.16 on 2026-11-03)
   and refuses every write to one (`ReadOnlyChunk`, every writer asking
   `Dimension.writable_blocks`), and refuses anything else with a clear
   error -- older than 1.13, whose blocks are numbers, 1.13's own snapshots,
   and the 1.18 snapshots' formats in between. The save layout written is
   the current one only (every dimension under `dimensions/`); a save in the
   layout before 26.1 (DataVersion 4772: `region/`, `DIM-1/`, `DIM1/`,
   settings and the single player in `level.dat`) is read where it stands
   and every write to it refused (`ReadOnlySave`, `save.layout == "old"`),
   whatever version its chunks are, and both layouts at once are refused.
   Do not widen either range, or write an old chunk or an old-layout save,
   without being asked: older formats differ in ways that would yield
   plausible-looking nonsense instead of an obvious failure, and the game
   rebuilds an old chunk when it loads one, and moves an old save's files
   when it opens it, which nothing here can do for it.
3. **Byte-exact round-tripping is the core promise.** `load()` then `save()`
   must reproduce the input byte for byte. If you change encoding, re-run the
   round-trip checks below.
4. **Nothing is hardwired to one save.** Every tool and example takes a world
   path. Tests run from `fixtures/`; `MINECRAFT_SAVE=<path>` additionally
   exercises a live world.
5. **American spellings, everywhere.** Code, comments, prose, docs and
   commit messages: color, center, neighbor, gray, behavior, serialize,
   initialize, analyze, canceled, labeled, modeling, license, defense, and
   *story* for a building level. Minecraft's own ids and NBT keys are
   already American -- `center_x`, `center_z`, `light_gray`, `armor_stand`
   -- so this keeps our words and the game's words matching, which is the
   point. The one exception is an external API that dictates the spelling:
   mirror those exactly and never "fix" them (Unity's `MonoBehaviour`,
   .NET's `CancellationToken`). See "A spelling sweep is four words away
   from breaking the build" below before running one.
6. **Refuse rather than damage.** When input is corrupt or unsupported, raise
   with a message naming the cause. Never silently coerce, and never let
   "could not read" be indistinguishable from "nothing there".

## Verifying

```bash
python tools/run_tests.py                                          # the whole suite, a file at a time on several processes, ~1 min
python -m unittest discover -s tests                               # the same tests in one process, 6 min
python -m heaton_voxel nbt <file.mca> --verify --check             # byte-exact round trip
MINECRAFT_SAVE=~/path/to/world python -m unittest discover -s tests # also hit a real save
python -m venv /tmp/mypy && /tmp/mypy/bin/pip install mypy && /tmp/mypy/bin/mypy  # types
```

CI runs the same checks on every push that can change them:
`.github/workflows/test-lib.yml` runs the suite under pytest on Linux, macOS
and Windows, under Python 3.10 to 3.14, with mypy beside it, and
`test-lib-dotnet.yml` runs the conformance suite on all three, checks the C#
against `dotnet format` and packs the NuGet package. One run of each
measures coverage for Codecov (`codecov.yml`; the flags are `python` and
`dotnet`), which is where the README's badges come from. `.gitattributes`
turns off line-ending conversion for every file, because the corpus and
fixtures are compared byte for byte.

Releases follow the release convention in `~/.claude/CLAUDE.md`, which
dynaface follows too: two manual steps per language.
- A **build** tests and stamps `heaton_voxel/version.py` or `Version.cs`
  with the date and run number. It stages the packages on S3 with a
  `<name>-<version>-build.json` naming the commit (`build-lib.yml`,
  `build-lib-dotnet.yml`).
- A **deploy** publishes what was staged, by version, and tags
  `v<version>` at that commit. `deploy-lib.yml` goes to PyPI and
  `deploy-lib-dotnet.yml` to NuGet.org, both by Trusted Publishing. [RELEASING.md](RELEASING.md) has the one-time
setup and the steps. A version bump touches four files together:
`pyproject.toml`, the csproj, `heaton_voxel/version.py` and
`csharp/HeatonVoxel/Version.cs`.

The package ships `py.typed`, which tells a caller's type checker to read
its annotations, and what that vouches for is the deterministic tier:
`[tool.mypy]` in `pyproject.toml` lists it, a bare `mypy` from the root
checks it, and it stood at no issues on 2026-11-03. Keep it there when you
change the lower tier, and add a new lower-tier module to that list
(`tests/test_architecture.py` fails naming one that is missing). mypy is a
development tool from a venv, never a dependency. `craft` ships its
annotations too, partial and unchecked (712 issues at mypy's defaults on the
same day), which a caller's checker reads as they are. The world mixins share
`MinecraftSave`'s own state through `world/_state.py`, a class that declares it
for the checker and is empty at run time.

The suite is 11,424 tests, 2 of them skipped from Python 3.13 on and 4
before it, where the two that hold the device table to `ntpath.isreserved`
skip: phase 2's `6af1d6b` held 4,779, the commits after it added 6 for
copper bars, 10 for a structure's entities and riders and 34 for worksite
names, which made `1eae6ce`'s 4,829, phase 3 added 900 (both counts
unittest's own loader's, over `git archive 1eae6ce` and the phase-3
checkout, on 2026-11-29), which made `d8520f9`'s 5,729, and the first two
machines, ItemSorter and PistonDoor, added 134 (over `git archive d8520f9`
and that work's checkout, the same evening), which made `c750a46`'s 5,863,
and the core set's first group, lighting and clocks, added 279 (over `git
archive c750a46` and that group's checkout, on 2026-11-30), which made the
6,142 of the tree it left, `13dbc1d`, and the second, doors and lock,
added 293 (over `git archive 13dbc1d` and that group's checkout, the same
evening), which made `ca6a3e7`'s 6,435, and the third, smelter and farms,
added 310 (over `git archive ca6a3e7` and that group's checkout, on
2026-12-01), which made the 6,745 of the tree it left, `9e12c8a`, and
the fourth, flying machine and display, added 201 (over `git archive
9e12c8a` and that group's checkout, on 2026-12-02), which made 6,946,
and the `floors_behind` fix added 4 (2026-12-06), which made 6,950, and
the later track's fifth group, the rest of the doors, added 391 (over `git
archive e30c43f` and the checkout, on 2026-12-09), which made 7,341, and
the sixth, memory and arithmetic, added 226 (over `git archive 197dce6`
and the checkout, the next day), which made 7,567, and the 26.4 update
added 59 (the whole suite run under Python 3.11 and 3.14 on 2026-12-10,
280.6 s and 238.0 s), which made 7,626, and the later track's seventh
group, elevators, bolts and the big door, added 193 (over `git archive
2f77735` and the checkout, on 2026-12-11), which made 7,819, and the
eighth, music, fireworks and bamboo, added 296 (over `git archive 17181ae`
and the checkout, the same day), which made 8,115, and harness H1 added
411 (unittest's own loader over the checkout, 2026-12-14: 410 in its six
new test modules and one in `tests/test_block_ids.py`), which made 8,526,
and the later track's ninth group, up and across a row, added 221 (over
`git archive ff04dd2` and the checkout, on 2026-12-14), which made 8,747,
and the tenth, a cart that comes home and villagers that stay, added 321
(over `git archive 0a9147a` and the checkout, on 2026-12-15), which made
9,068, and the eleventh, unload, store and the bomber, added 381 (over
`git archive 3c378f1` and the checkout, on 2026-12-20), which made 9,449,
and the twelfth, streams and bubble lifts, added 275 (over `git archive
29b49c5` and the group's own modules, the same day), which made 9,724 --
and 9,822 over `6cd5338`, the owner's entity, inventory and block detail
editing, which had added 98 to 9,449 -- and the 26.4.1 update added 8
(unittest's own loader over `git archive 6cd5338`, group 12's tree and the
checkout, on 2026-12-22; among them the two calibration tests of
`tests/test_probe_machines.py`), which made 9,830: run whole that day
under Python 3.12, 3.11 and 3.14, 486.8 s, 341.3 s and 289.7 s, the last
two run side by side, no measure of anything. The later track's thirteenth
group, a water elevator and a field the water harvests, added 220
(unittest's own loader over `git archive 774ecb4` and the checkout, on
2026-12-23), which made 10,050, and the owner's protection of newer saves
and the release checks of `5f398e3` added 34, which made 10,084. The
later track's fourteenth group, chickens, cows and sheep, added 358
(unittest's own loader over `git archive 5f398e3`, `git archive 799ca7a`
and the checkout, on 2026-12-23), which made 10,442, and the size checks on
schematic files added 9 (over `git archive 9846598` and the checkout, the
same day), which made 10,451. The later track's fifteenth group, honey and
timber, added 186 (over `git archive a1ff2fb` and the checkout, the same
day), which made 10,637, and the Craft skill of `b69f4c9` added 5, which
made 10,642. The later track's sixteenth group, the spawner and the tower,
added 269 (over `git archive b306f2f`, `git archive b69f4c9` and that tree
with the group's own files over it, on 2026-12-27), which made 10,911, and
the undo of a player move of `c2b7a56` and the skill's preview of `1410944`
added 2 each, which made 10,915. The later track's seventeenth group, the
iron farm and the portal, added 292 (over `git archive 1410944` and the
checkout, the same day), which made 11,207, and the machine pack
(`tools/make_machine_pack.py`), the test runner and the tiled line's own test
added 19 (2026-12-31), which made 11,226. The later track's eighteenth group,
the arithmetic unit, added 198 (over `git archive 6815b3e` and the checkout,
the same day), which made 11,424.
`6af1d6b`'s 4,779 took 190.7 s by unittest's own
clock, measured on 2026-11-28 on 18 cores beside `4739fa6`'s 3,711 tests at
182.9 s, the best matched of seven pairs run alternately under a runner that also
logs each test's time (a load average of 4.9 to 8.7 during both, the 58
modules phase 2 did not touch taking within 0.2% of each other); over the
seven, at loads of 3.9 to 16.8 from other work on the machine, the checkout
took 190.7 to 249.2 s against 182.1 to 204.7 s. Phase 1's suite, measured on
2026-11-23 at a load of 5 to 7, was 3,711 tests and 184.4 s, straight after
`eb4cec8`'s 2,718 took 178.7 s. A busy machine can take two or three times as long, in CPU
time as much as on the clock: earlier that evening, at a load of 10 to 36
from other work, `eb4cec8`'s suite took 631 s and the checkout's, run next,
380 s -- the larger suite the faster. So time a change against the code
before it, run side by side and alternating, read the load beside each run,
and never time against a number. When the suite was 2,615 tests and about 120 s on an
idle machine, a pass that dropped no case and weakened no assertion found a
quarter of what it spent going into rebuilding its own scenes: the block-state table expanded afresh by every
test that read it (`fixtures.block_shapes` expands it once per content of
the file now), the same few saves encoded and fsynced 1,173 times over
(`tests.test_world.make_save` writes the bytes it made the first time),
the hills on which two tests in `tests/test_grade.py` build four worlds,
raised all four times (now once, and copied), and one function of a tool
parsed out of its script for each of 500 trials (`tests/test_geometry.py`'s
`_tool_function`). A scene that costs and is wanted more than once is
built once and copied, and a memo is held to what it stands in for:
`MakeSaveTests` to the library's own write, directories, bytes and modes,
and `FixtureReadingTests` to the expansion uncached.

Unittest's `discover` loads a test file as `test_x`, and another file's `from
tests.test_x import ...` loads it again as `tests.test_x`, so a memo kept in a
test file is kept twice. Until 2026-12-31 one run compiled the catalog's 2,104
cases up to four times, judged the vendored records twice and parsed all 70 MB
of them afresh for each test that asked. They are in
`tests/machine_records.py` now, which no runner collects and so has one name;
what several test files share goes there, or beside `machine_scene.py`, never
in a `test_` file. `tools/run_tests.py` is the same suite on several
processes, a file whole in one of them.

Phase 1 of the machine program added 993 tests, whose own test modules took
10.2 s of that 184.4 s against the 13 s it was given: 1b's 2.2 (1.9 run
alone), 1c's 1.3, 1d's 2.5, and the writer's (`tests/test_machine.py`,
`test_lamp_switch.py` and `test_stamp.py`'s paste tests) the most, 4.2 s, on
scenes `tests/machine_scene.py` builds once a process and copies. Each scene
holds a player, so a read that names no dimension finds it once rather than
looking for a player file at every read, which brought the writer's tests
down from 5.5 s. A LampSwitch `machine()` call takes about 20 ms and its
`finish()` about 10 ms. Five committed corpora are read by 86 tests in
1.06 s of it (a test that reads several corpora is counted in each row, and
once in the 86):

| corpus | bytes | cases | the tests that read it, in the suite |
| --- | --- | --- | --- |
| `fixtures/machines/bench.json` | 77,061 | 12: the bench's self-tests | 19 tests, 0.21 s |
| `fixtures/machines/parts.json` | 184,975 | 54: the part rigs and their twins | 19 tests, 0.22 s |
| `fixtures/machines/amenities.json` | 431,229 | 16: LampSwitch and its twin in eight turns | 17 tests, 0.25 s |
| `fixtures/machines/canned/` | 13,656 in 8 files | 1: a small run captured whole for the parser tests | 16 tests, 0.03 s |
| `fixtures/redstone.json` | 1,462,171 | 1,108 of the signal model's 45,579 | 39 tests, 0.75 s |

When phase 1 was committed, the generated
`heaton_voxel/craft/build/machines/proven.py`, composed from the first
three, was 63,118 bytes, and `redstone.json` about two and a half times
what its design had estimated.

Phase 2 added 1,068 tests, and its own test modules took about 7.5 s of the
suite against the 5.7 s planned for them and the 4.0 s aimed at: 2a's 0.27
(its share 0.35), 2b's 0.71 (0.65), 2c's 1.08 (1.15), 2d's 3.20 (1.85) and
2e's 1.75 (1.70), and the three scans grew 0.48 s, reading more modules and
more text -- each part's modules, the checkout less `4739fa6`, the median
over the seven pairs of each pair's checkout scaled by how much slower or
faster its untouched modules ran (unscaled, 9.5 s, and 7.6 s in the best-matched
pair). Run alone, three times in each tree, so that each part pays its own
one-time costs, they took 0.24, 0.71, 1.31, 3.89 and 1.83 s, and the scans
0.43: 8.4 s. 2d's tests are the most of it --
`tests/test_machine_contents.py` 1.0 s, the widened `tests/test_circuit.py`
0.7 to 1.4 s, `tests/test_machine_parts.py` 0.55, `tests/test_hopper_run.py`
0.46 -- then `tests/test_bench_machine.py` 0.96 and
`tests/test_probe_machines.py` 0.73 more. The vendored records are judged
through `tests/test_probe_machines.py`'s `vendored_judgment`, once a process
and shared by `PinTests` and `tests/test_item_runs.py`, so a run of both
judges each of the four family fixtures' 200 records once, the time falling
on whichever test asks first, and so in every family's row below. The nine
committed corpora phase 2 adds or changes are read by 252 tests in 2.6 s of
it (found by hiding each in a copy of the checkout; a test that reads
several is counted in each row, and once in the 252):

| corpus | bytes | cases | the tests that read it, in the suite |
| --- | --- | --- | --- |
| `fixtures/items.json` | 148,599 | the item registry at two games: 26.3's 1,658 items, 161 entity types, 49 block-entity types and 122 components; 26.2's 1,537, 158, 49 and 111 | 12 tests, 0.02 s |
| `fixtures/contents.json` | 73,215 | 38 block-entity cases at each of two games, 8 stacks, 354 signal rows, 8 witnesses, 18 entity cases | 80 tests, 0.51 s |
| `fixtures/redstone.json` | 1,836,200 | 1,400 of the signal model's 56,849 | 79 tests, 1.14 s |
| `fixtures/machines/bench.json` | 130,622 | 22: the bench's self-tests | 27 tests, 0.43 s |
| `fixtures/machines/parts.json` | 557,514 | 146: the part rigs and their twins | 32 tests, 0.55 s |
| `fixtures/machines/amenities.json` | 442,605 | 16: LampSwitch and its twin in eight turns | 20 tests, 0.43 s |
| `fixtures/machines/itemways.json` | 138,384 | 16: HopperRun and its twin in eight turns | 18 tests, 0.37 s |
| `fixtures/machines/canned/` | 13,656 in 8 files | 1: a small run captured whole for the parser tests | 22 tests, 0.21 s |
| `fixtures/machines/seeded/` | 5,592 in 1 file | 1: a HopperRun and the frame-and-cart sample written by `Builder.machine`, seeded into the game and run in place | 5 tests, 0.02 s |

The generated `proven.py`, composed from the four family fixtures, is
148,409 bytes: 200 verdicts over 158 layouts. `redstone.json` came out at
1,836,200 bytes against the about 1.86 MB phase 2 planned for it.

`redstone.json` is the largest file under `fixtures/`; its sample is capped
per sweep by `tools/probe_redstone.py`'s `CAPS`, every stratum kept until a
cap falls below its count.

Phase 3 added 900 tests, and its own test modules took 5.5 s of the suite
against the 8 s planned for them under a ceiling of 9 s, timed on 2026-11-29
the way phase 2's were: the whole suite beside `git archive 1eae6ce` in seven
alternating pairs, the load read every 5 s beside each run (4.2 to 10.2),
then each part's modules alone, three times in each tree. The whole suite
took a median 198.3 s against 190.1 s, a median 7.0 s more a pair (4.3 to
21.2; the 21.2 pair ran into a load spike): the phase's own modules 5.8 s of
it, the craft modules phase 3 did not touch a median 1.3 s more (-1.4 to
11.9), since they run its code too (check 13 and `casing.keep` in every
`Builder.machine` call, a tenth family in `rest_state`), charged to the
phase in nobody's share, while the lower tier's modules, the measure of the
load, ran a median 0.10 s faster. Each part alone, the median of three runs
against the median of three: 3a 0.27 s (its share 1.0), 3b 1.74 (1.7), 3c
1.03 (2.3), 3d 1.19 (2.4), 3e 1.28 (1.1), and the three scans 0.27, charged
to nobody; 3b and 3e are over their shares and the sum is under the plan.
Its suite gates ran on this Mac, under Python 3.11 and
3.14, before it was pushed, and CI ran it on Linux, macOS and Windows once
it was, on 2026-11-29, green on every job. The committed corpora it adds or changes, and the tests
that read them, found
on 2026-11-29 by hiding each in a copy of the checkout and running the
suite, the seconds those tests took in a run of the whole suite under
Python 3.14 that day (5,729 tests, 219.4 s at a load of 7.5 to 10.5); a
test that reads several corpora is counted in each row, and the 321 that
read any took 3.7 s:

| corpus | bytes | cases | the tests that read it, in the suite |
| --- | --- | --- | --- |
| `fixtures/level_stage.json` | 336,660 | the level stage: every block state's `isPushable` as a table by block, and a committed sample of the `rows`, `resolver`, `piston` and `hand` sweeps (48 hand cases), with the re-ask's record and 26.2's under `older` | 26 tests, 0.49 s |
| `fixtures/machines/motion.json` | 337,045 | 50: the piston rigs and their twins | 29 tests, 0.54 s |
| `fixtures/machines/pistons.json` | 279,871 | 16: RetractableBridge and its twin in eight turns | 40 tests, 0.71 s |
| `fixtures/machines/amenities.json`, `itemways.json` | 659,005 and 200,704 | 24 each: the rule, its twin and its cross in eight turns; of phase 2's sixteen records in each, no verdict, trace, measure or digest moved, only the class keys added and, in `amenities.json`'s, the seamed residues the run stood LampSwitch's and its twin's copies at (`seams`, `seam_refs`, and the twin's `groups`) | 37 tests, 0.64 s |
| `fixtures/machines/bench.json` | 203,474 | 31: the bench's self-tests, `bench.clear_order` and `bench.ticker_race_2` among them | 32 tests, 0.55 s |
| `fixtures/machines/parts.json` | 557,514 | 146: the part rigs and their twins, as before: no verdict, trace or digest moved, and no class key, since no rig marks a casing cell; only its header's `bench` driver digest and the seamed residues of its 28 positional cases (`seams`, `seam_refs`, and a failing case's `groups`), which the run planned anew | 35 tests, 0.67 s |
| `fixtures/machines/seeded/away.json`, `slices.json` | 3,069 and 35,958 | the seeded frame and cart stood away from rest; the three slices written by `Builder.machine` and worked in place | 10 tests, 0.09 s |
| `fixtures/redstone.json` | 1,836,375 | its ten sweeps as committed, only its `stages` line moved | 112 tests, 1.67 s |
| `fixtures/contents.json` | 73,215 | as phase 2 left it, only its `bench` driver digest moved | 80 tests, 0.52 s |

The generated `proven.py`, composed from the six family fixtures on
2026-11-29, is 221,053 bytes: 291 verdicts over 214 layouts, `PLAYED` nine
entries (a piston's and a sticky piston's `extended` new among them), and
`CLASSES` two casing classes of two members each, LampSwitch and HopperRun
each with its cross, every one with its turned class digest at all eight
frames. `level_stage.json` came out at 336,660 bytes against the 345 KB
its design estimated under a cap of 450 KB.

The first two machines, ItemSorter and PistonDoor, added 134 tests, and the
fourteen test modules they add or change took 2.2 s more than the ten of
them `d8520f9` has, against the 3.5 s target their design set: run alone
on 2026-11-29, three times in each tree, alternating, at a load of 12 to
13 from other agents' work on the machine, the median of three against the
median of three -- `tests/test_first_machines.py` 0.38 s,
`test_first_machines_examples.py` 0.43, `test_piston_door.py` 0.13 and
`test_item_sorter.py` 0.06, new; `test_bench_machine.py` 0.48 more,
`test_probe_machines.py` 0.43, `test_motion_runs.py` 0.10 and
`test_scenario.py` 0.08, and the rest within a tenth of a second either
way. The whole suite, run once green beside `git archive d8520f9` that
evening, took 285.3 s against 296.9 s by the runner's own clock, at loads
of 12 to 15 falling through both runs (5,863 tests, 4 skipped, under
Python 3.12); the modules neither touched ran 4.6% faster in the second,
and the fourteen took 1.7 s more, 2.3 s scaled by those. Two earlier pairs
that evening, at loads of 20 to 70, gave 597.2 against 488.2 s and 706.2
against 323.5 s, and the fourteen 4.3 and 5.0 s scaled; neither was a fair
measure. The corpora the two add, and the tests that read them, found the
same day by hiding each in a copy of the checkout and running the suite,
then the modules changed since in those copies again, the seconds those
tests took in the green whole-suite run, and in brackets alone; a test
that reads several corpora is counted in each row, and the 35 that read
any took 1.2 s, 1.4 alone:

| corpus | bytes | cases | the tests that read it, in the suite |
| --- | --- | --- | --- |
| `fixtures/machines/doors.json` | 496,614 | 16: PistonDoor and its twin in eight turns, each at all 256 hash classes and 16 seamed residues | 30 tests, 1.21 s (1.41) |
| `fixtures/machines/sorters.json` | 911,743 | 32: ItemSorter's sorters of one, two and three kinds in eight turns, and the one-kind twin in eight | 25 tests, 1.05 s (1.26) |
| `fixtures/machines/seeded/machines.json` | 29,543 | the sorter of three kinds and the door, written by `Builder.machine` and worked in place | 5 tests, 0.03 s (0.03) |

No committed fixture moved: `--family doors` and `--family sorters` each
wrote its own family and `proven.py`, reading the six before them as they
stood. The generated `proven.py` that the two runs composed is 256,899
bytes: 339 verdicts over 220 layouts, phase 3's 291 over 214 each as it
was, the door's 16 over 2 and the sorter's 32 over 4, with `PLAYED` and
`CLASSES` as phase 3 left them.

The core set's first group, lighting and clocks, added 279 tests, and the
twenty test modules it adds or changes took 4.7 s more than the thirteen of
them `c750a46` has, against the 3.2 s its design set (its suite gate, run
after review fixes reached `tests/test_item_runs.py` and
`test_hopper_run.py` too, measured its 22 modules against `c750a46`'s 15
at 4.3 s more the same way): run alone on
2026-11-30, three times in each tree, alternating, at a load of 6.0 to 9.4
from other agents' work on the machine, the median of three against the
median of three -- `tests/test_group1_examples.py` 0.64 s,
`test_group1_runs.py` 0.57, `test_timing.py` 0.19, `test_clock_cases.py`
0.16, `test_lights.py` 0.14, `test_hopper_clock.py` 0.12 and
`test_observer_tap.py` 0.04, new; `test_probe_redstone.py` 0.75 more,
`test_probe_machines.py` 0.65, its pins judging the three families' 248
records, `test_redstone.py` 0.35, `test_machine_catalog.py` 0.35, compiling
those 248 cases, `test_bench_machine.py` 0.32, `test_circuit.py` and
`test_machine.py` 0.19 each, and the rest within a tenth of a second either
way; `tests/test_item_runs.py`, which it then did not change, took 0.19 s
more, judging the three new family fixtures with the rest. The whole suite was
not run for this measure. Most of the overrun is the two probes' tests
(1.4 s against the 0.25 and 0.35 s their segments were given) and the
examples' (0.64 against 0.40). The corpora it adds or changes, and the
tests that read them, found the same day by hiding each in a copy of the
checkout and running the 34 test modules that name a machine fixture or
the signal model's, the seconds those tests took run alone, the median of
three; a test that reads several corpora is counted in each row, and the
31 that read any of the four machine corpora took 2.0 s:

| corpus | bytes | cases | the tests that read it, alone |
| --- | --- | --- | --- |
| `fixtures/machines/sensors.json` | 246,729 | 48: ObserverTap watching north, up and down and its twins, in eight turns, 10 copies each | 16 tests, 1.62 s |
| `fixtures/machines/lights.json` | 544,992 | 96: NightLights of one and five lamps in three scenarios and their twins in two, and SwitchedLights of four lamps and its twin at all 256 hash classes and 16 seamed residues, in eight turns | 17 tests, 1.68 s |
| `fixtures/machines/clocks.json` | 1,709,647 | 104: RepeaterClock at (1, 1) and (4, 4) and HopperClock of one and five items, each with its twin, at every class and residue, and DaylightClock by day, at its night stand and its twin, in eight turns | 24 tests, 1.83 s |
| `fixtures/machines/seeded/clocks.json` | 235,380 | the five catalog rules written by `Builder.machine` and worked in place, 33 reads of each box | 6 tests, 0.14 s |
| `fixtures/redstone.json` | 2,542,595 | 1,570 of the signal model's 61,527, the two sensor sweeps' 170 new | 114 tests, 3.37 s |

No committed family fixture moved: `--family sensors`, `--family lights`
and `--family clocks` each wrote its own family and `proven.py`, reading
the eight before them as they stood. The generated `proven.py` the three
runs composed is 387,520 bytes: 523 verdicts over 243 layouts, the 339
before them each as it was, `sensors`' 48 over 6, `lights`' 48 over 6 and
`clocks`' 88 over 11; `PLAYED` fourteen entries, five of them new -- an
observer's `powered`, a daylight detector's `power`, a standing and a wall
torch's `lit` and a comparator's `powered` -- and `CLASSES` as phase 3 left
it. Every corpus came out larger than its design's estimate: `sensors.json`
247 KB against about 150, `lights.json` 545 KB against about 500,
`clocks.json` 1.71 MB against about 1 MB, `redstone.json` 706 KB larger
against about 200 KB, and `proven.py` 131 KB larger against about 110.

The core set's second group, doors and lock, added 293 tests, and the
twenty-one test modules it added or changed when they were timed -- before
the review added its last 8 tests and changed a twenty-second,
`tests/test_scenario.py` -- took 7.2 s more than the fifteen
of them group 1's tree has, against the 3.1 s its design set: run alone on
2026-11-30, three times in each tree, alternating, at a load of 3.8 to 5.7
from other agents' work on the machine, the median of three against the
median of three -- `tests/test_group2_runs.py` 1.06 s,
`test_hatch_entrance.py` 0.73, `test_group2_examples.py` 0.70,
`test_piston_door3.py` 0.57, `test_combination_lock.py` 0.42 and
`test_hidden_door.py` 0.24, new; `test_probe_machines.py` 1.08 more, its pins
judging the three families' 224 records with the rest,
`test_probe_redstone.py` 0.76, `test_item_runs.py` 0.57, judging them again,
`test_machine_catalog.py` 0.35, compiling those 224 cases,
`test_bench_machine.py` 0.33, `test_group1_runs.py` 0.28 and
`test_redstone.py` 0.23, and the rest within a tenth of a second either way
but `test_architecture.py`, 0.12 s less only because the archive is no git
checkout and one of its tests skips there. The whole suite was not run for
this measure. Most of the overrun is the pins' segment's -- `test_group2_runs.py`
and the pins of `test_probe_machines.py` and `test_item_runs.py`, 2.7 s
against its 0.45 -- and the redstone probe's tests, 0.76 s against 0.35.
The corpora it adds or changes, and the tests that read them, found the
same day by hiding each in a copy of the checkout and running the 45 test
modules that name a machine fixture, the signal model's or a machine tool
(3,530 tests), the seconds those tests took run alone in the checkout, the
median of three, at a load of 5.2 to 6.5; a test that reads several corpora
is counted in each row, and the 39 that read any of the four machine
corpora took 3.2 s:

| corpus | bytes | cases | the tests that read it, alone |
| --- | --- | --- | --- |
| `fixtures/machines/entrances.json` | 924,510 | 64: HatchEntrance of width 1 in iron and in oak and of width 2 in iron, and HiddenDoor, each with its twin, in eight turns; the width-2 hatch and the door at all 256 hash classes and 16 seamed residues | 33 tests, 3.10 s |
| `fixtures/machines/doors3.json` | 844,617 | 16: PistonDoor3 and its twin in eight turns, at every class and residue | 30 tests, 3.01 s |
| `fixtures/machines/locks.json` | 1,188,201 | 144: CombinationLock at seventeen (dial, key) pairs and its twin, in eight turns | 21 tests, 2.87 s |
| `fixtures/machines/seeded/doors.json` | 158,341 | the hatch, both piston doors and the lock written by `Builder.machine` and worked in place, 12 reads of each of 4 boxes | 6 tests, 0.16 s |
| `fixtures/redstone.json` | 2,789,469 | 1,704 of the signal model's 66,481, the two trapdoor sweeps' 134 new | 115 tests, 3.58 s |

No committed family fixture moved: `--family entrances`, `--family doors3`
and `--family locks` each wrote its own family and `proven.py`, reading the
eleven before them as they stood. The generated `proven.py` the three runs
composed is 528,751 bytes: 747 verdicts over 271 layouts, the 523 before
them each as it was, `entrances`' 64 over 8, `doors3`' 16 over 2 and
`locks`' 144 over 18; `PLAYED` sixteen entries, two of them new -- the iron
and the oak trapdoor's `open` and `powered` -- and `CLASSES` as phase 3
left it. Against its design's estimates: `entrances.json` 925 KB against
about 900, `doors3.json` 845 KB against about 600, `locks.json` 1.19 MB
against about 750 KB, `redstone.json` 247 KB larger against about 300, and
`proven.py` 141 KB larger against about 160.

The core set's third group, smelter and farms, added 310 tests, and the
twenty-two test modules it added or changed by its final review took 7.4 s
more than the seventeen of them `ca6a3e7` has, against the 4.9 s its
design planned and the 3 s it aimed at: run alone on 2026-12-01, after
that review, three times in each tree, alternating, at a load of 3.7 to
10.2 from other agents' work on the machine, the median of three against
the median of three -- `tests/test_group3_runs.py` 1.07 s,
`test_group3_examples.py` 0.82, `test_smelter_array.py` 0.57,
`test_gourd_farm.py` 0.56 and `test_cane_farm.py` 0.33, new;
`test_probe_machines.py` 1.10 more, its pins judging the three families'
136 records with the rest, `test_probe_tables.py` 0.44,
`test_machine_catalog.py` 0.35, compiling the 136 cases,
`test_item_sorter.py` 0.33, `test_architecture.py` 0.30, most of it
because the archive is no git checkout and one of its tests skips there,
`test_survey.py` 0.28, `test_bench_machine.py` 0.28, `test_machine.py`
0.25, `test_item_runs.py` 0.24, `test_circuit.py` 0.18 and
`test_first_machines.py` 0.14, and the rest within a tenth of a second
either way. One test added to `test_smelter_array.py` after it, and the
changes to `tests/test_scatter.py` and `test_group3_examples.py`, were not
timed. The whole suite was not run for this measure. Most of the overrun
is the pins' and the runs' -- `test_group3_runs.py` and the pins of
`test_probe_machines.py`, 2.2 s against the 0.65 planned for that segment
-- and the examples', 0.82 against 0.55. The corpora it
adds, and the tests that read them, found the same day by hiding each in a
copy of the checkout and running the 74 test modules that name a machine,
the signal model, a probe, the proven table or a farm (4,997 tests), the
seconds those tests took run alone in the checkout, the median of three, at
a load of 4 to 10, with the one test that makes the farms' world first,
since two of them read it from a cache its class fills; a test that reads
several corpora is counted in each row, and the 48 that read any of the
four took 3.8 s, nearly all of it one-time costs they share -- the
vendored records judged and the catalog's cases compiled:

| corpus | bytes | cases | the tests that read it, alone |
| --- | --- | --- | --- |
| `fixtures/machines/smelters.json` | 469,496 | 32: SmelterArray of one, two and three units and its twin, in eight turns, 10 copies each | 38 tests, 3.78 s |
| `fixtures/machines/canes.json` | 216,405 | 48: CaneFarm asked `harvest` at one, two and three columns and `staggered` at two and three, and its twin, in eight turns, at all 256 hash classes and 16 seamed residues | 38 tests, 3.74 s |
| `fixtures/machines/gourds.json` | 340,087 | 56: GourdFarm as a pumpkin and a melon farm of one, two and three units, and the pumpkin twin, in eight turns, at every class and residue | 29 tests, 3.74 s |
| `fixtures/machines/seeded/farms.json` | 55,877 | the array, the cane farm and the pumpkin farm written by `Builder.machine` and fed and grown in place, 8 reads of each of 3 boxes | 6 tests, 0.08 s |

Every committed family fixture moved, since the driver did: `--all`
rewrote the fourteen with the new driver's digest in each header, the
seams and groups each rerun plans anew, the bench's two new cases
(`bench.json` 203,474 bytes to 216,446) and the detector records' chance
fields, and moved no outcome; `--family sorters` then added the
sorter's tiling keys (`sorters.json` 918,567 bytes), and `--family canes`
ran again last, once the planner stood a second scenario's seamed copies
at the first's residues: the first run had stood `harvest` and
`staggered` of two and three columns at disjoint residues, so those
verdicts named none. The generated `proven.py` the runs composed is
620,355 bytes: 869 verdicts over 288
layouts, the 747 before them each with its outcome as it was -- their
seams planned anew, and of the NightLights twins at `midnight`, whose
trace is chance, eight moved a field: four their first failure, and five
their `deterministic` flag and the count of cells the wake changed -- the
bench's 2 over 2,
`smelters`' 32 over 4, `canes`' 32 over 4 and `gourds`' 56 over 7;
`PLAYED` seventeen entries, one of them new -- sugar cane's `age` --
`CLASSES` as phase 3 left it, and `TILINGS` five tilings, each at counts 1,
2 and 3. `fixtures/block_shapes.json` gained the two tags its probe
appended (565,072 bytes to 565,863), and `contents.json`,
`contents_facts.py` and `level_stage.json` the driver's digest alone.
Against its design's estimates: `smelters.json` 469 KB against about 250
(one trace a frame, as planned, and 10 copies a record), `canes.json` 216
KB against about 220, `gourds.json` 340 KB against about 150 -- after the
first run's 72.6 MB, cut by `CHANCE_GROUPS` -- `bench.json` 13 KB larger
against about 20, `proven.py` 92 KB larger against about 90, and
`seeded/farms.json` 56 KB against about 200.

The core set's fourth group, flying machine and display, added 201 tests,
and the fifteen test modules it added or changed took 16.3 s more than the
eleven of them `9e12c8a` has, against the 5.9 s its design planned and the
3 s it aimed at: run alone on 2026-12-02, each module in a process of its
own, three times in each tree, alternating, at a load of 1.2 to 1.4, the
median of three against the median of three -- `tests/test_seven_segment.py`
6.00 s, `test_group4_runs.py` 1.92, `test_group4_examples.py` 1.89 and
`test_flying_machine.py` 0.45, new; `test_probe_machines.py` 2.15 more,
its pins judging the two families' 168 records with the rest,
`test_bench_machine.py` 1.53, `test_item_runs.py` 0.79, judging them
again, `test_machine_catalog.py` 0.76, compiling the 168 cases,
`test_group3_runs.py` 0.48, `test_scenario.py` 0.20 and `test_circuit.py`
0.19, and the rest within a tenth of a second either way but
`test_architecture.py`, 0.14 s less only because the archive is no git
checkout and one of its tests skips there. The whole suite was not run
for this measure. Most of the overrun is the display's:
`test_seven_segment.py` settles a circuit of 1,165 blocks at sixteen codes
and writes it in eight frames, each write about 0.7 s and the first
frame's `finish()` 0.3 s more, 6.0 s against the 0.6 planned; then the pins' and the runs' --
`test_group4_runs.py` and the pins of `test_probe_machines.py` and
`test_item_runs.py`, 4.9 s against the 1.3 planned for that segment --
the examples', 1.9 against 0.8, and the seeded world's, 1.5 against 0.5.
The corpora it adds, and the tests that read them, found the same day by
hiding each in a copy of the checkout and running the 76 test modules that
name a machine, a motion, a scenario, a flyer or a display (5,375 tests),
the seconds those tests took run alone in the checkout, the median of
three, at a load of 1.7 to 2.6; a test that reads several corpora is
counted in each row, and the 37 that read any of the three took 7.2 s,
nearly all of it one-time costs they share -- the vendored records judged
and the catalog's cases compiled:

| corpus | bytes | cases | the tests that read it, alone |
| --- | --- | --- | --- |
| `fixtures/machines/flyers.json` | 3,068,517 | 152: FlyingMachine of every heading in slime and in honey at distances 1, 2 and 3, and the level slime twin at 3, in eight turns, at all 256 hash classes and 16 seamed residues | 35 tests, 7.45 s |
| `fixtures/machines/displays.json` | 4,190,530 | 16: SevenSegment on stone and its twin in eight turns, at every class and residue | 27 tests, 5.99 s |
| `fixtures/machines/seeded/flyers.json` | 972,141 | the level and the upright flyer and the display written by `Builder.machine` through a worksite's builder and worked in place, 20 reads of each of 3 boxes | 5 tests, 1.04 s |

No committed family fixture moved: `--family flyers` and `--family
displays` each wrote its own family and `proven.py`, reading the seventeen
before them as they stood, and `fixtures/redstone.json` and
`level_stage.json` stood as committed, every answer of `python
tools/probe_redstone.py --version 26.3 --check` (29 s) and `python
tools/probe_level.py --version 26.3 --older 26.2 --check` (32 s) as
committed on 2026-12-02. The generated `proven.py` the two runs composed
is 751,982 bytes: 1,037 verdicts over 309 layouts, the 869 before them
each as it was, `flyers`' 152 over 19 and `displays`' 16 over 2; `PLAYED`
and `CLASSES` as the third group left them, and `TILINGS` eleven tilings,
the flyers' six new, each at counts 1, 2 and 3. Against its design's
estimates: `flyers.json` 3.07 MB against about 2, `displays.json` 4.19 MB
against about 600 KB -- each of its 16 traces keeps three whole snapshots
of the display's box and margin, 7,440 cells each -- `proven.py` 132 KB
larger against about 110, and `seeded/flyers.json` 972 KB against about
150, nearly all of it the display's box of 5,104 cells stored at each of
its 20 reads.

The later track's fifth group, the rest of the doors, added 391 tests,
and the thirty test modules it adds or changes took 16.8 s more than
the nineteen of them `e30c43f` has, against the 3 s it aimed at: run alone
on 2026-12-09, each module in a process of its own, three times in each
tree, alternating (`git archive e30c43f` beside the checkout, under Python
3.12 at a load of 2.2 to 3.0), the median of three against the median of
three -- the eleven new ones 9.79 s, `tests/test_group5_examples.py` 2.20
s, `test_group5_runs.py` 2.00, `test_lectern_signal.py` 1.79,
`test_bulb_signal.py` 0.97, `test_book_key.py` 0.71, `test_vault_door.py`
0.57, `test_contents_lectern.py` 0.57, `test_jeb_door.py` 0.42,
`test_group5_parts.py` 0.23, `test_painting_door.py` 0.20 and
`test_painting.py` 0.14, and of those it changed 7.03 s more,
`tests/test_probe_machines.py` 1.77, `test_bench_machine.py` 1.44,
`test_item_runs.py` 0.52, `test_redstone.py` 0.50,
`test_machine_catalog.py` 0.42, `test_probe_redstone.py` 0.37, the four
earlier groups' runs about a third of a second each, `test_probe_contents.py`
0.29, `test_contents.py` 0.19, and the rest within 0.13. Midway through
the build, tests written before it that its changes outran -- the painting
and the lectern among the contents witnesses, the three new sweeps in the
sweep counts, the four new families in the pins, the new part kinds, the
bulb and the stone button in `PLAYED`, and the book ids the signal model
names -- failed by the score, and were brought up to it before the group
was committed; the whole suite at `197dce6`, 7,341 tests, passed under
Python 3.11 and 3.14 and in CI on all nineteen jobs. The new corpora, and the modules
that read them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/jebs.json` | 879,984 | 16: JebDoor and its twin in eight turns, at all 256 hash classes and 16 seamed residues | `tests/test_group5_runs.py`, `test_bench_machine.py` |
| `fixtures/machines/vaults.json` | 909,864 | 16: VaultDoor and its twin in eight turns, at every class and residue | `tests/test_group5_runs.py` |
| `fixtures/machines/paintings.json` | 94,173 | 16: PaintingDoor and its twin in eight turns, 10 copies each | `tests/test_group5_runs.py` |
| `fixtures/machines/bookkeys.json` | 2,615,936 | 152: BookKey's lamp at seventeen (page, key) pairs and its twin, 10 copies each, and its door at every class and residue, in eight turns | `tests/test_group5_runs.py` |
| `fixtures/machines/seeded/passages.json` | 243,634 | the four doors and a wrong-page lamp written by `Builder.machine` and worked in place, 12 reads of each of 5 boxes | `tests/test_bench_machine.py` |
| `fixtures/redstone.json` | 3,648,487 | 2,064 of the signal model's 73,745, the three lectern and bulb sweeps' new | the redstone tests |
| `fixtures/contents.json` | 128,145 | 54 block-entity cases at each of two games, 10 witnesses, 50 entity cases, the lectern's and the painting's among them | the contents tests |

No committed family fixture moved: `--family jebs`, `vaults`, `paintings`
and `bookkeys` each wrote its own family and `proven.py`, reading the
nineteen before them as they stood. The generated `proven.py` the four runs
composed is 874,356 bytes: 1,237 verdicts over 334 layouts, the 1,037
before them each as it was; `PLAYED` eighteen entries, the waxed copper
bulb's `lit` and `powered` and the stone button's `powered` among them,
`CLASSES` as phase 3 left it and `TILINGS` eleven, as the fourth group
left it. `contents_facts.py` is 13,341 bytes. Against the group's design's
estimates: `jebs.json` 880 KB against about 550, `vaults.json` 910 KB
against about 650, `paintings.json` 94 KB against about 120,
`bookkeys.json` 2.62 MB against about 1.4 MB, `seeded/passages.json` 244
KB against about 250, `redstone.json` 859 KB larger against about 260,
`contents.json` 55 KB larger against about 30, and `proven.py` 122 KB
larger against about 150.

The later track's sixth group, memory and arithmetic, added 226 tests, and
the thirteen test modules it adds or changes took 22.4 s more than the
seven of them `197dce6` has, against the about 10 s its design planned and
the 3 s it aimed at: run alone on 2026-12-10, each module in a process of
its own, three times in each tree, alternating (`git archive 197dce6`
beside the checkout, under Python 3.12 at a load of 2.8 to 3.3), the
median of three against the median of three -- `tests/test_group6_runs.py`
4.44 s, `test_group6_examples.py` 3.23, `test_calculator.py` 2.98,
`test_ram.py` 1.21, `test_memory_array.py` 0.40 and `test_t_flip_flop.py`
0.29, new; `test_probe_machines.py` 3.17 more, its pins judging the four
families' 104 records with the rest, `test_bench_machine.py` 2.10,
`test_machine_catalog.py` 1.31, compiling the 104 cases,
`test_item_runs.py` 1.23, judging them again, `test_group4_runs.py` 0.85,
`test_group5_runs.py` 0.85, whose pin of what stood before the fifth group
now counts the families named before it rather than everything not the
fifth's, and `test_scenario.py` 0.32. Run once in one process each, the
thirteen took 17.3 s more than the seven. The whole suite, run once green
that night under Python 3.11 and 3.14, was 7,567 tests (4 and 2 skipped)
in 262.4 s and 226.2 s. Most of the overrun is the runs' and the pins' --
`test_group6_runs.py` and the pins of `test_probe_machines.py`,
`test_item_runs.py`, `test_group4_runs.py`, `test_group5_runs.py` and
`test_scenario.py`, about 10.9 s against the 2.5 planned -- then the seeded
world's, 2.1 s against 1.0, the catalog's compile, 1.3 against 0.5, the
examples', 3.2 against 1.5, and the calculator's twelve settles of 572
blocks, 3.0 against 2.0. The new corpora, and the modules that read them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/flipflops.json` | 246,393 | 24: TFlipFlop with its lamp and without it, and the lamp's twin, in eight turns, 10 copies each | `tests/test_group6_runs.py`, and the family scans of `test_probe_machines.py`, `test_item_runs.py` and `test_scenario.py` |
| `fixtures/machines/memories.json` | 1,730,432 | 48: MemoryArray's toggle rows of 2 and 3 and latch rows of 1, 2 and 3, and the latch's twin at 1, in eight turns, 10 copies each | the same |
| `fixtures/machines/rams.json` | 4,045,143 | 16: Ram and its twin in eight turns, at all 256 hash classes and 16 seamed residues | the same |
| `fixtures/machines/adders.json` | 6,479,836 | 16: Calculator and its twin in eight turns, at every class and residue, 1,285 lamp reads a trace | the same |
| `fixtures/machines/seeded/memories.json` | 314,507 | the flip-flop, a latch row of three, the RAM and the calculator written by `Builder.machine` and worked in place, 37 reads over 6 boxes | `tests/test_group6_runs.py`, `test_bench_machine.py` |

No committed family fixture moved: `--family flipflops`, `memories`,
`rams` and `adders` each wrote its own family and `proven.py`, reading the
twenty-three before them as they stood. The generated `proven.py` the four
runs composed is 943,860 bytes: 1,341 verdicts over 347 layouts, the 1,237
before them each as it was, `flipflops`' 24 over 3, `memories`' 48 over 6,
`rams`' 16 over 2 and `adders`' 16 over 2; `PLAYED` its eighteen entries,
the repeater's `{"powered"}`, and `CLASSES` as phase 3 left it; `TILINGS`
thirteen, the toggle row's -- its count 1 from `flipflops`, 2 and 3 from
`memories` -- and the latch row's, at 1, 2 and 3, new. Against the
group's design's estimates: `flipflops.json` 246 KB against about 150,
`memories.json` 1.73 MB against about 350 KB, `rams.json` 4.05 MB against
about 4, `adders.json` 6.48 MB against 2 to 4, `seeded/memories.json` 315
KB against about 1 MB -- the RAM's and the calculator's boxes read whole
only at `first` and `last` -- and `proven.py` 70 KB larger against about
90.

The later track's seventh group, elevators, bolts and the big door, added
193 tests, counted by unittest's own loader over `git archive 2f77735` and
the checkout on 2026-12-11: `tests/test_piston_elevator.py` 38,
`test_piston_door4.py` 38, `test_piston_bolt.py` 36, `test_group7_runs.py`
29 and `test_group7_examples.py` 28, new, and `test_machine_catalog.py` 12,
`test_bench_machine.py` 11 and `test_piston_door.py` 1 more. The thirteen
test modules it adds or changes took 10.5 s more than the eight of them
`2f77735` has, against the about 8 s its design planned and the 3 s it
aimed at: run alone that night, each module in a process of its own,
three times in each tree, alternating (`git archive 2f77735` beside the
checkout, under Python 3.12 at a load of 4.2 to 5.3), the median of three
against the median of three -- `tests/test_group7_runs.py` 3.60 s,
`test_piston_bolt.py` 1.04, `test_group7_examples.py` 1.00,
`test_piston_door4.py` 0.96 and `test_piston_elevator.py` 0.46, new;
`test_probe_machines.py` 1.42 more, its pins judging the three families'
80 records with the rest, `test_item_runs.py` 0.54, judging them again,
`test_bench_machine.py` 0.47, `test_machine_catalog.py` 0.40, compiling
the 80 cases, `test_group4_runs.py` 0.22, `test_group6_runs.py` 0.21 and
`test_scenario.py` 0.18, and `test_piston_door.py` within a hundredth.
Most of the overrun is the runs' and the pins' -- `test_group7_runs.py`
and the pins of `test_probe_machines.py`, `test_item_runs.py`,
`test_group4_runs.py`, `test_group6_runs.py` and `test_scenario.py`,
about 6.2 s -- then the three rules' own tests, 2.5 s. The final review
then added one test each to `test_piston_elevator.py` and
`test_piston_door4.py`, which were not timed. The whole suite, run green
after them under Python 3.11 and 3.14 on 2026-12-11, was 7,819 tests (4
and 2 skipped) in 278.6 s and 235.8 s. The new corpora, and the modules
that read them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/lifts.json` | 2,528,581 | 32: PistonElevator at rises 1, 2 and 3 and its twin at 3, in eight turns, at all 256 hash classes and 16 seamed residues | `tests/test_group7_runs.py`, and the family scans of `test_probe_machines.py`, `test_item_runs.py` and `test_scenario.py` |
| `fixtures/machines/doors4.json` | 1,001,666 | 16: PistonDoor4 and its twin in eight turns, at every class and residue | the same |
| `fixtures/machines/bolts.json` | 2,045,195 | 32: PistonBolt at lengths 8, 12 and 16 and its twin at 8, in eight turns, at every class and residue | the same |
| `fixtures/machines/seeded/lifts.json` | 317,722 | the elevator at rises 3 and 8 and the 4x4 door written by `Builder.machine` through the worksite `seeded-lifts` and worked in place, 20 reads of each of 3 boxes | `tests/test_group7_runs.py`, `test_bench_machine.py` |

No committed family fixture moved: `--family lifts`, `doors4` and `bolts`
each wrote its own family and `proven.py`, reading the twenty-seven before
them as they stood. The generated `proven.py` the three runs composed is
1,003,046 bytes: 1,421 verdicts over 357 layouts, the 1,341 before them
each as it was, `lifts`' 32 over 4, `doors4`' 16 over 2 and `bolts`' 32
over 4; `PLAYED` still its eighteen entries and `CLASSES` as phase 3 left
it; `TILINGS` fifteen, the elevator's, its counts 1, 2 and 3 the rises,
and the bolt's, its counts 1, 2 and 3 the lengths 8, 12 and 16, new.

The later track's eighth group, music, fireworks and bamboo, added 296
tests, counted by unittest's own loader over `git archive 17181ae` and
the checkout on 2026-12-11: `tests/test_bamboo_farm.py` 50,
`test_note_sequencer.py` 42, `test_firework_show.py` 39,
`test_contents_fireworks.py` 32, `test_group8_runs.py` 30,
`test_group8_examples.py` 28, `test_group8_parts.py` 21 and
`test_note_signal.py` 20, new, and `test_probe_redstone.py` 12,
`test_machine_catalog.py` 11, `test_bench_machine.py` 10 and
`test_machine.py` 1 more. The thirty test modules it adds or changes
took 11.1 s more than the twenty-two of them `17181ae` has, against the
about 7.5 s its design planned and the 3 s it aimed at: run alone that
day, each module in a process of its own, three times in each tree,
alternating (`git archive 17181ae` beside the checkout, under Python
3.12 at a load of 5.0 to 11.8), every tree reading one bytecode cache
warmed first (`PYTHONPYCACHEPREFIX`), the median of three against the
median of three -- `tests/test_group8_runs.py` 4.37 s,
`test_bamboo_farm.py` 0.80, `test_group8_examples.py` 0.76,
`test_firework_show.py` 0.44, `test_note_sequencer.py` 0.29 and the
other three 0.05 or less, new, 6.72 s; `test_probe_redstone.py` 1.93
more, its sweeps two more, `test_probe_machines.py` 0.41, its pins
judging the three families' 72 records with the rest,
`test_item_runs.py` 0.33, `test_machine_catalog.py` 0.30,
`test_bench_machine.py` 0.28, the runs of groups 1, 2, 3, 5 and 7 0.14
to 0.26 each, `test_probe_contents.py` 0.21, `test_scenario.py` 0.12
and `test_contents.py` 0.11, and the rest within 0.05 s but
`test_group6_runs.py`, 0.50 s less from the load, 4.35 s. The shell
here sets `PYTHONDONTWRITEBYTECODE`, so without the shared cache every
process compiles the 1 MB `proven.py` afresh, and a first measure that
way gave 13.6 s. The whole suite, run green under Python 3.11 and 3.14
on 2026-12-11, was 8,115 tests (4 and 2 skipped) in 291.6 s and 257.0
s. The new corpora, and the modules that read them
by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/notes.json` | 519,509 | 16: NoteSequencer's sample and its twin in eight turns, 10 copies each | `tests/test_group8_runs.py`, and the family scans of `test_probe_machines.py`, `test_item_runs.py` and `test_scenario.py` |
| `fixtures/machines/shows.json` | 867,585 | 16: FireworkShow's sample and its twin in eight turns, 10 copies each | the same |
| `fixtures/machines/bamboos.json` | 304,047 | 40: BambooFarm at 1, 2, 3 and 7 units and its twin at 1, in eight turns, at all 256 hash classes and 16 seamed residues | the same |
| `fixtures/machines/seeded/shows.json` | 180,396 | the sequencer, the show and the farm of three written by `Builder.machine` and worked in place, 48 reads over 3 boxes | `tests/test_group8_runs.py`, `test_bench_machine.py` |
| `fixtures/redstone.json` | 3,852,977 | 2,216 of the signal model's 78,609, the two note sweeps' 152 new | the redstone tests |
| `fixtures/contents.json` | 228,036 | 82 block-entity cases at each of three games, 28 of them rockets, 12 witnesses, 50 entity cases | the contents tests |

No committed family fixture moved: `--family notes`, `shows` and
`bamboos` each wrote its own family and `proven.py`, reading the thirty
before them as they stood. The generated `proven.py` the three runs
composed is 1,053,964 bytes: 1,493 verdicts over 366 layouts, the 1,421
before them each as it was, `notes`' 16 over 2, `shows`' 16 over 2 and
`bamboos`' 40 over 5; `PLAYED` twenty entries, a note block's `powered`
and a dispenser's `triggered` new, and `CLASSES` as phase 3 left it;
`TILINGS` sixteen, the bamboo farm's, its counts 1, 2, 3 and 7, new.
`contents_facts.py` is 16,403 bytes, its `COMPONENTS` gaining
`minecraft:fireworks`.

The later track's ninth group, up and across a row, added 221 tests,
counted by unittest's own loader over `git archive ff04dd2` and the
checkout on 2026-12-14: `tests/test_piston_harvester.py` 55,
`test_dropper_elevator.py` 52, `test_group9_runs.py` 29,
`test_group9_parts.py` 27, `test_group9_examples.py` 19 and
`test_dropper_routes.py` 13, new, and `test_bench_machine.py` 14,
`test_machine_catalog.py` 7, `test_survey.py` 4 and `test_probe_tables.py`
1 more. The twenty test modules it adds or changes took 11.1 s more than
the fourteen of them `ff04dd2` has, against the about 8 s its design
planned and the 6 s it aimed at: run alone that day, each module in a
process of its own, three times in each tree, alternating (`git archive
ff04dd2` beside the checkout, under Python 3.12 at a load of 1.8 to 3.4),
every tree reading one bytecode cache warmed first
(`PYTHONPYCACHEPREFIX`), the median of three against the median of three
-- `tests/test_group9_runs.py` 5.08 s, `test_group9_examples.py` 1.09,
`test_dropper_elevator.py` 1.09, `test_piston_harvester.py` 0.77,
`test_group9_parts.py` 0.16 and `test_dropper_routes.py` 0.08, new, 8.28
s; `test_bench_machine.py` 1.01 more, `test_probe_machines.py` 0.93, its
pins judging the two families' 80 records with the rest,
`test_machine_catalog.py` 0.31, compiling the 80 cases,
`test_item_runs.py` 0.25, and the other ten within 0.08 s, 2.82 s in all.
Most of the overrun is the runs' and the pins' -- `test_group9_runs.py`
and the pins of `test_probe_machines.py` and `test_item_runs.py`, about
6.3 s against the 2.1 planned -- then the seeded world's, 1.0 against
0.8. The whole suite was not run for this measure. Run green afterward
under Python 3.11 and 3.14 on 2026-12-14, it was 8,747 tests (4 and 2
skipped) in 704.3 s and 632.9 s, at loads of 8.5 to 85 and 29 to 94 from
other agents' work on the machine, so neither time is a measure. The new
corpora, and the modules that read them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/droppers.json` | 2,262,322 | 40: DropperElevator's `lift` at 1, 2 and 3 units, its `restart` at 2 and its twin's `lift` at 1, in eight turns, at all 256 hash classes and 16 seamed residues | `tests/test_group9_runs.py`, and the family scans of `test_probe_machines.py`, `test_item_runs.py` and `test_scenario.py` |
| `fixtures/machines/harvesters.json` | 241,362 | 40: PistonHarvester at 1, 2, 3 and 14 plants and its twin at 1, in eight turns, at every class and residue, no rule record keeping a trace | the same |
| `fixtures/machines/seeded/harvests.json` | 195,226 | the lift of 2 and 5 units and the row of 3 and 6 plants written by `Builder.machine` and worked in place, 14 reads over 8 boxes | `tests/test_group9_runs.py`, `test_bench_machine.py` |
| `fixtures/block_shapes.json` | 575,702 | the block tables, 36 tags, `supports_nether_wart` new | the block tables' tests, `test_survey.py`'s footing among them |

No committed family fixture moved: `--family droppers` and `harvesters`
each wrote its own family and `proven.py`, reading the thirty-three before
them as they stood. The generated `proven.py` the two runs composed is
1,159,486 bytes: 1,636 verdicts over 446 layouts, the 1,564 before them
each as it was, `droppers`' 32 over 4 -- the lift of 2 units carrying
`lift` and `restart` in one verdict a frame -- and `harvesters`' 40 over
5; `PLAYED` still twenty-one entries, the dropper's `triggered`, the
piston's `extended` and the wart's `age` already in it, and `CLASSES` as
phase 3 left it; `TILINGS` eighteen, the lift's, its counts 1, 2 and 3,
and the row's, its counts 1, 2, 3 and 14, new.

The later track's tenth group, a cart that comes home and villagers that
stay, added 321 tests, counted by unittest's own loader over `git archive
0a9147a` and the checkout on 2026-12-15: `tests/test_trading_hall.py` 45,
`test_group10_parts.py` 41, `test_contents_villager.py` 40,
`test_cart_station.py` 38, `test_group10_runs.py` 29,
`test_rail_signal.py` 28, `test_group10_examples.py` 21 and
`test_group10_writer.py` 20, new, and `test_bench_machine.py` 25,
`test_probe_redstone.py` 19, `test_machine_catalog.py` 8,
`test_block_ids.py`, `test_contents.py` and `test_machine_contents.py` 2
each and `test_machine_parts.py` 1 more. The thirty-three test modules it
adds or changes took 16.9 s more than the twenty-five of them `0a9147a`
has, against the about 13 s its design planned and the 8 s it aimed at:
run alone that day, each module in a process of its own, three times in
each tree, alternating (`git archive 0a9147a` beside the checkout, under
Python 3.12 at a load of 1.4 to 2.9), every tree reading one bytecode
cache warmed first (`PYTHONPYCACHEPREFIX`), the median of three against
the median of three -- `tests/test_group10_runs.py` 5.28 s,
`test_trading_hall.py` 0.64, `test_group10_examples.py` 0.52,
`test_cart_station.py` 0.46, `test_group10_writer.py` 0.38,
`test_group10_parts.py` 0.21, `test_rail_signal.py` 0.11 and
`test_contents_villager.py` 0.09, new, 7.67 s; `test_probe_redstone.py`
2.92 more, its sweeps three more, `test_probe_machines.py` 1.34, its pins
judging the two families' 120 records with the rest,
`test_machine_catalog.py` 0.91, compiling the 120 cases,
`test_bench_machine.py` 0.73, `test_item_runs.py` 0.64, the runs of
groups 1, 2, 3, 5, 8 and 9 0.33 to 0.49 each, and the other fourteen
within 0.09 s, 9.22 s in all. Most of the overrun is the runs' and the
pins' -- `test_group10_runs.py`, the pins of `test_probe_machines.py` and
`test_item_runs.py` and the earlier groups' runs, which now count the
families named before them, about 9.6 s against the 3.5 planned -- then
the redstone probe's three sweeps, 2.9 against 2.5. Both trees' modules
were timed as they stood, before the review's fixes to
`tests/test_redstone.py` (its committed-sample tests and the example's
docstring, to meet the rail sweeps and families) and
`tests/test_bench_machine.py` (its list of seeded files, to name
`stalls.json`), which added no test: unittest's own loader counts
9,068 over the checkout as committed. The whole suite was not run
for this measure. The new corpora, and the modules that read them by
name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/stations.json` | 1,262,394 | 56: CartStation asked `trips` at 1, 2, 3 and 12 units and `ridden` at 1 and 2, and its twin at 1, in eight turns, 10 copies each | `tests/test_group10_runs.py`, `test_cart_station.py`, and the family scans of `test_probe_machines.py`, `test_item_runs.py` and `test_scenario.py` |
| `fixtures/machines/halls.json` | 1,139,107 | 64: TradingHall's librarian rows of 1, 2, 3 and 8, the mixed three asked `stays` and `night`, the twelve, and the mixed three's twin, in eight turns, 10 copies each | `tests/test_group10_runs.py`, and the family scans |
| `fixtures/machines/seeded/stalls.json` | 226,183 | the stations of 3 and 6 units, the twelve and a librarian row of 5 written by `Builder.machine` and worked in place, 7 reads of each of 4 boxes | `tests/test_group10_runs.py`, `test_bench_machine.py` |
| `fixtures/redstone.json` | 4,038,877 | 2,480 of the signal model's 83,565, the three rail sweeps' 264 new | the redstone tests |
| `fixtures/contents.json` | 240,008 | 82 block-entity cases at each of three games, 14 witnesses, 60 entity cases, a villager of each type and a cart on a rail among them | the contents tests |
| `fixtures/level_stage.json` | 337,828 | as 26.4 left it, its `drivers` line's `probe` digest alone moved | the level stage's tests |

No committed family fixture moved: `--family stations` and `halls` each
wrote its own family and `proven.py`, reading the thirty-five before them
as they stood. The generated `proven.py` the two runs composed is
1,221,388 bytes: 1,732 verdicts over 458 layouts, the 1,636 before them
each as it was, `stations`' 40 over 5 and `halls`' 56 over 7; `PLAYED`
twenty-two entries, a powered rail's `powered` new, and `CLASSES` as
phase 3 left it; `TILINGS` twenty, the station's, its counts 1, 2, 3 and
12, and the librarian row's, its counts 1, 2, 3 and 8, new.
`contents_facts.py` is 16,965 bytes.

The later track's eleventh group, unload, store and the bomber, added
381 tests, counted by unittest's own loader over `git archive 3c378f1`
and the checkout on 2026-12-20: `tests/test_group11_writer.py` 78,
`test_storage_hall.py` 43, `test_group11_parts.py` 42,
`test_group11_runs.py` 33, `test_unload_station.py` 32,
`test_bomber.py` 26, `test_group11_examples.py` 26,
`test_group11_proof.py` 25 and `test_tnt_signal.py` 24, new, and
`test_bench_machine.py` 22, `test_motion.py` 18,
`test_machine_catalog.py` 11 and `test_redstone.py` 1 more.
The thirty-two test modules it adds or changes took 22.3 s more than
the twenty-three of them `3c378f1` has, against the about 15 s its design
planned and the 8 s it aimed at: run alone that day, each module in a
process of its own, three times in each tree, alternating (`git archive
3c378f1` beside the checkout, under Python 3.12 at a load of 1.3 to 3.1),
every tree reading one bytecode cache warmed first
(`PYTHONPYCACHEPREFIX`), the median of three against the median of three
-- `tests/test_group11_runs.py` 6.17 s, `test_tnt_signal.py` 2.35,
`test_group11_writer.py` 1.88, `test_group11_examples.py` 1.29,
`test_storage_hall.py` 0.97, `test_bomber.py` 0.60,
`test_unload_station.py` 0.41, `test_group11_parts.py` 0.38 and
`test_group11_proof.py` 0.37, new, 14.42 s; `test_probe_machines.py`
1.60 more, its pins judging the three families' 104 records with the
rest, `test_bench_machine.py` 1.28, `test_machine_catalog.py` 0.85,
compiling the 104 cases, `test_item_runs.py` 0.67, the runs of groups 1,
2, 5, 8, 9 and 10 0.42 to 0.52 each, `test_probe_redstone.py` 0.27, and
the other twelve within 0.13 s, 7.9 s in all. Most of the overrun is the
runs' and the pins' -- `test_group11_runs.py`, the pins of
`test_probe_machines.py` and `test_item_runs.py` and the earlier groups'
runs, which now count the families named before them, about 11.3 s --
then the TNT sweep's tests, 2.4. The whole suite was not run for this
measure. The new corpora, and the modules that read them by
name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/unloads.json` | 1,428,083 | 40: UnloadStation at 1, 2, 3 and 12 units and its twin at 1, in eight turns, 10 copies each | `tests/test_group11_runs.py`, `test_unload_station.py`, and the family scans of `test_probe_machines.py`, `test_item_runs.py` and `test_scenario.py` |
| `fixtures/machines/stores.json` | 1,254,958 | 32: StorageHall of 1, 2 and 3 kinds and its twin at 1, in eight turns, at all 256 hash classes and 16 seamed residues | the same |
| `fixtures/machines/bombers.json` | 1,754,945 | 32: Bomber at 2, 3 and 4 and its twin at 3, each in its obsidian shell, in eight turns, at every class and residue | the same |
| `fixtures/machines/seeded/cargo.json` | 262,318 | the stations of 3 and 6 units and the halls of three and five kinds written by `Builder.machine` and worked in place, 6 reads of each of 4 boxes | `tests/test_group11_runs.py`, `test_bench_machine.py` |
| `fixtures/redstone.json` | 4,067,918 | 2,544 of the signal model's 87,661, the TNT sweep's 64 new | the redstone tests |

No committed family fixture moved: `--family unloads`, `stores` and
`bombers` each wrote its own family and `proven.py`, reading the
thirty-seven before them as they stood, and `contents.json`,
`contents_facts.py` and `level_stage.json` stood as committed. The
generated `proven.py` the three runs composed is 1,297,560 bytes: 1,836
verdicts over 471 layouts, the 1,732 before them each as it was,
`unloads`' 40 over 5, `stores`' 32 over 4 and `bombers`' 32 over 4, the
bomber's pinned to its shelled layouts; `PLAYED` still twenty-two
entries, and `CLASSES` as phase 3 left it; `TILINGS` twenty-three, the
station's, its counts 1, 2, 3 and 12, the hall's, its counts 1, 2 and 3,
and the bomber's, its counts 1, 2 and 3 the distances 2, 3 and 4, new.


The later track's twelfth group, streams and bubble lifts, added 275
tests, counted by unittest's own loader over `git archive 29b49c5` and the
group's own modules on 2026-12-20: `tests/test_probe_captures.py` 40,
`test_group12_runs.py` 36, `test_item_stream.py` 32, `test_bubble_lift.py`
30, `test_settled.py` 29, `test_group12_parts.py` 28,
`test_group12_examples.py` 27, `test_group12_seeded.py` 22 and
`test_group12_writer.py` 20, new, and `test_machine_catalog.py` 7 and
`test_bench_machine.py` 4 more. Its modules were not timed against the
tree before it: the machine stood at loads of 12 to 53 from other agents'
work through the day, and no measure taken at such a load is one. The new
corpora, and the modules that read them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/captured/captures.json` | 865,040 | 64: ItemStream's sources at 1, 2 and 3 units and its twin's, and BubbleLift's at rises 3, 4 and 5 and its twin's, in eight turns, 10 copies each | `tests/test_group12_runs.py`, `test_probe_captures.py`, `test_scenario.py` |
| `fixtures/machines/streams.json` | 711,583 | 32: ItemStream at 1, 2 and 3 units and its twin at 1, in eight turns, 10 copies each | `tests/test_group12_runs.py`, `test_group12_seeded.py`, `test_bench_machine.py`, `test_scenario.py`, and the family scans of `test_probe_machines.py` and `test_item_runs.py` |
| `fixtures/machines/bubbles.json` | 490,767 | 32: BubbleLift at rises 3, 4 and 5 and its twin at 3, in eight turns, 10 copies each | `tests/test_group12_runs.py`, `test_scenario.py`, and the family scans |
| `fixtures/machines/seeded/streams.json` | 93,757 | the streams of 3 and 5 units and the lifts of rise 3 and 8 written by `Builder.machine` and fed in place, 6 reads of each of 4 boxes | `tests/test_group12_runs.py`, `test_group12_seeded.py`, `test_bench_machine.py` |

No committed family fixture moved: `--family captures` wrote the capture
fixture and `captured.py`, 2,567 bytes, four units, and neither a family
fixture nor `proven.py`, and `--family streams` and `bubbles` each wrote
its own family and `proven.py`, reading the forty before them as they
stood. The generated `proven.py` the two runs composed is 1,337,578
bytes: 1,900 verdicts over 479 layouts, the 1,836 before them each as it
was, `streams`' 32 over 4 and `bubbles`' 32 over 4; `PLAYED` still
twenty-two entries, and `CLASSES` as phase 3 left it; `TILINGS`
twenty-five, the stream's and the lift's, each at counts 1, 2 and 3, new.
The capture's own two tilings are `captured.UNITS`' and not in it.

The later track's thirteenth group, a water elevator and a field the water
harvests, added 220 tests, counted by unittest's own loader over `git
archive 774ecb4` and the checkout on 2026-12-23:
`tests/test_water_harvest_field.py` 43, `test_bubble_elevator.py` 34,
`test_group13_seeded.py` 34, `test_group13_runs.py` 30,
`test_group13_examples.py` 27, `test_group13_writer.py` 26 and
`test_bubble_walk.py` 18, new, and `test_machine_catalog.py` 7 and
`test_machine_parts.py` 1 more. The
seven new modules took 8.62 s by unittest's own clock, each run once in a
process of its own that night at a load of 3.1 to 3.2 --
`test_group13_runs.py` 5.35 s, `test_group13_examples.py` 1.22,
`test_water_harvest_field.py` 0.87, `test_group13_seeded.py` 0.74,
`test_bubble_elevator.py` 0.34, `test_group13_writer.py` 0.08 and
`test_bubble_walk.py` 0.01 -- against the 9.5 s the design planned for the
group, the pins' share among it, and the 8 s it aimed at; they were not
timed against the tree before them, and the whole suite was not run for
this measure. The new corpora, and the modules that read them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/elevators.json` | 518,391 | 32: BubbleElevator at rises 3, 4 and 5 and its twin at 3, in eight turns, 10 copies each | `tests/test_group13_runs.py`, `test_scenario.py`, and the family scans of `test_probe_machines.py` and `test_item_runs.py` |
| `fixtures/machines/fields.json` | 4,688,950 | 40: WaterHarvestField in wheat, asked `harvest` and `unconverted`, carrots and potatoes, and its wheat twin, in eight turns, at all 256 hash classes and 16 seamed residues | `tests/test_group13_runs.py`, `test_scenario.py`, and the family scans |
| `fixtures/machines/seeded/floods.json` | 84,092 | the wheat field and the elevators of rise 3 and 8 written by `Builder.machine`, harvested and ridden in place, 7 reads of each of 3 boxes | `tests/test_group13_runs.py`, `test_group13_seeded.py`, `test_bench_machine.py` |

No committed family fixture moved: `--family elevators` and `fields` each
wrote its own family and `proven.py`, reading the forty before them as they
stood. The generated `proven.py` the two runs composed is 1,385,896
bytes: 1,964 verdicts over 487 layouts, the 1,900 before them each as it
was, `elevators`' 32 over 4 and `fields`' 32 over 4, wheat's carrying both
its scenarios; `PLAYED` still twenty-two entries, the field's one play, a
lever's `powered`, in it already, and `CLASSES` as phase 3 left it;
`TILINGS` twenty-six, the elevator's, at counts 1, 2 and 3, new. Against
the group's design's estimates: `elevators.json` 518 KB against about 400,
`fields.json` 4.69 MB against about 350 KB -- its eight twin records keep
ten traces each (`CHANCE_GROUPS`), 2.25 MB of traces, since a failing
record whose trace is chance keeps them, where the design counted no
trace -- `seeded/floods.json` 84 KB against about 150, and `proven.py`
45,855 bytes larger against about 45 KB.

The later track's fourteenth group, chickens, cows and sheep, added 358
tests, counted by unittest's own loader over `git archive 5f398e3`, `git
archive 799ca7a` and the checkout on 2026-12-23:
`tests/test_group14_parts.py` 41, `test_group14_examples.py` 39,
`test_staged_proof.py` 38, `test_group14_writer.py` 34,
`test_contents_livestock.py` 32, `test_group14_seeded.py` 31,
`test_chicken_cooker.py` 30, `test_group14_runs.py` 27,
`test_ecology.py` 25, `test_cramming_pen.py` 21 and
`test_shear_station.py` 25, new, and `test_machine_catalog.py` 14 and
`test_contents.py` 1 more. The eleven new modules took 12.80 s by
unittest's own clock, each run once in a process of its own that
morning at a load of 2.5 -- `test_group14_runs.py` 5.95 s,
`test_group14_parts.py` 5.04, `test_group14_examples.py` 0.49,
`test_group14_seeded.py` 0.38, `test_staged_proof.py` 0.33,
`test_group14_writer.py` 0.20, `test_chicken_cooker.py` 0.17,
`test_cramming_pen.py` 0.11, `test_shear_station.py` 0.10,
`test_contents_livestock.py` 0.02 and `test_ecology.py` 0.01 -- against
the 11 s the design planned and the 8 s it aimed at, most of the overrun
`test_group14_parts.py`'s pin, which recomputes every shipped verdict;
they were not timed against the tree before them, and the whole suite
was not run for this measure. The new corpora, and the modules that read
them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/cookers.json` | 707,397 | 56: ChickenCooker asked `fires` and `loaded` at all 256 hash classes and 16 seamed residues and its four stages `lays`, `cooks`, `brood` and `boxed` at 10 copies, and its twin, in eight turns | `tests/test_group14_runs.py`, `test_scenario.py` |
| `fixtures/machines/pens.json` | 639,424 | 16: CrammingPen and its twin in eight turns, 10 copies each | `tests/test_group14_runs.py`, `test_cramming_pen.py`, `test_scenario.py` |
| `fixtures/machines/shears.json` | 249,698 | 32: ShearStation asked `fires` at every class and residue and its stages `shears` and `grazes` at 10 copies, and its twin, in eight turns | `tests/test_group14_runs.py`, `test_scenario.py` |
| `fixtures/machines/seeded/herds.json` | 73,948 | the cooker, the pen and the station written by `Builder.machine` and worked in place, 3 iron ingots put in the cooker's hen hopper and a chicken, 25 cows and a sheep spawned there, 8 reads of each of 3 boxes | `tests/test_group14_runs.py`, `test_group14_seeded.py`, `test_bench_machine.py` |
| `fixtures/machines/captured/captures.json` | 893,302 | 72: the four units before and the cooker's trough, 8 cases, in eight turns, 10 copies each | `tests/test_group12_runs.py`, `test_probe_captures.py`, `test_scenario.py` |
| `fixtures/contents.json` | 307,318 | 82 block-entity cases at each of four games, 15 witnesses, 87 entity cases, the livestock's 27 among them | the contents tests |

No committed family fixture moved: `--family pens`, `shears` and
`cookers` each wrote its own family and `proven.py`, reading the
forty-four before them as they stood, and `--family captures` wrote the
capture fixture and `captured.py`, 2,745 bytes, five units, its four
committed units byte for byte. The generated `proven.py` the three runs
composed is 1,426,446 bytes: 2,012 verdicts over 493 layouts, the 1,964
before them each as it was, `pens`' 16 over 2, `shears`' 16 over 2 and
`cookers`' 16 over 2; `PLAYED` still twenty-two entries, a dispenser's
`triggered` the groups' one play and in it already, `CLASSES` as phase 3
left it and `TILINGS` twenty-six, and `STAGED`, new, two pins of eight
frames each, the station's two stages and the cooker's four.
`contents_facts.py` is 21,402 bytes. Against the group's design's
estimates: about 240 tests planned, 352 written.

The later track's fifteenth group, honey and timber, added 186 tests,
counted by unittest's own loader over `git archive a1ff2fb` and the
checkout on 2026-12-23: `tests/test_tree_farm.py` 36,
`test_group15_parts.py` 30, `test_group15_examples.py` 26,
`test_group15_runs.py` 25, `test_honey_station.py` 26,
`test_group15_seeded.py` 19 and `test_contents_hive.py` 10, new, and
`test_machine_catalog.py` 13 and `test_group14_parts.py` 1 more. The seven
new modules took 9.50 s by unittest's own clock, each run once in a
process of its own that night at a load of 3.6 to 3.9 --
`test_group15_runs.py` 5.83 s, `test_group15_examples.py` 1.04,
`test_tree_farm.py` 1.04, `test_group15_parts.py` 0.71,
`test_honey_station.py` 0.55, `test_group15_seeded.py` 0.30 and
`test_contents_hive.py` 0.03 -- against the 6.5 s the design planned and
the 8 s it aimed at, the overrun the runs' and the pins', which it gave
3.2; they were not timed against the tree before them, and the whole suite
was not run for this measure. The new corpora, and the modules that read
them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/apiaries.json` | 314,218 | 16: HoneyStation and its twin in eight turns, at all 256 hash classes and 16 seamed residues | `tests/test_group15_runs.py`, `test_scenario.py`, and the family scans of `test_probe_machines.py` and `test_item_runs.py` |
| `fixtures/machines/timbers.json` | 2,526,837 | 32: TreeFarm asked `fells`, `full` and `grows`, and its twin, in eight turns, at every class and residue | the same |
| `fixtures/machines/seeded/grove.json` | 49,254 | the station and the farm written by `Builder.machine` and worked in place, the hive filled twice and two birches grown and felled, 6 reads of each of 2 boxes | `tests/test_group15_runs.py`, `test_group15_seeded.py`, `test_bench_machine.py` |

No committed family fixture moved: `--family apiaries` and `timbers` each
wrote its own family and `proven.py`, reading the forty-seven before them
as they stood, and `contents.json`, `contents_facts.py` and the capture
stood as committed. The generated `proven.py` the two runs composed is
1,452,546 bytes: 2,044 verdicts over 497 layouts, the 2,012 before them
each as it was, `apiaries`' 16 over 2 and `timbers`' 16 over 2, the farm's
three scenarios one verdict a frame; `PLAYED` twenty-three entries, a
beehive's `honey_level` new, `CLASSES` as phase 3 left it, `TILINGS`
twenty-six and `STAGED` two pins.

The later track's sixteenth group, the spawner and the tower, added 269
tests, counted by unittest's own loader over `git archive b69f4c9` and that
tree with the group's own files over it on 2026-12-27, another workstream's
uncommitted files left out: `tests/test_group16_examples.py` 54,
`test_mob_tower.py` 49, `test_spawner_grinder.py` 34, `test_group16_runs.py`
32, `test_group16_writer.py` 32, `test_group16_parts.py` 21 and
`test_group16_seeded.py` 20, new, and `test_ecology.py` 18,
`test_machine_catalog.py` 7 and `test_probe_captures.py` 2 more. The seven
new modules took 23.68 s by unittest's own clock, each run once in a process
of its own that day at a load of 2.2 to 2.6 -- `test_group16_runs.py` 9.14
s, `test_group16_examples.py` 6.05, `test_mob_tower.py` 4.00,
`test_group16_seeded.py` 2.79, `test_spawner_grinder.py` 1.21,
`test_group16_writer.py` 0.46 and `test_group16_parts.py` 0.04 -- against
the 7.8 s the design planned and the 8 s it aimed at, three times either,
the runs, the examples' sessions and the tower's own tests 19.2 of it; they
were not timed against the tree before them, and the whole suite was not run
for this measure. The new corpora, and the modules that read them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/grinders.json` | 2,420,249 | 40: SpawnerGrinder asked `falls`, `grinds_zombie`, `grinds_skeleton` and `kept`, and its twin, in eight turns, 10 copies each | `tests/test_group16_runs.py`, `test_scenario.py`, and the family scans of `test_probe_machines.py` and `test_item_runs.py` |
| `fixtures/machines/towers.json` | 6,001,136 | 40: MobTower asked `flushes` at all 256 hash classes and 16 seamed residues and its stages `sweeps`, `noon` and `midnight` at 10 copies, and its twin, in eight turns | the same |
| `fixtures/machines/seeded/dungeon.json` | 569,723 | the tower and the grinder written by `Builder.machine` and worked in place, eight zombies flushed and six dropped, 5 reads of each of 2 boxes | `tests/test_group16_runs.py`, `test_group16_seeded.py`, `test_bench_machine.py` |
| `fixtures/machines/captured/captures.json` | 1,132,254 | 80: the five units before and the grinder's sump, 8 cases, in eight turns, 10 copies each | `tests/test_group12_runs.py`, `test_group16_runs.py`, `test_probe_captures.py`, `test_scenario.py` |

No committed family fixture moved: `--family grinders` and `towers` each
wrote its own family and `proven.py`, reading the forty-nine before them as
they stood, and `--family captures` wrote the capture fixture and
`captured.py`, 6,509 bytes, six units, its five committed units byte for
byte. The generated `proven.py` the two runs composed is 1,479,553 bytes:
2,076 verdicts over 501 layouts, the 2,044 before them each as it was,
`grinders`' 16 over 2 and `towers`' 16 over 2; `PLAYED` twenty-three
entries, `CLASSES` as phase 3 left it, `TILINGS` twenty-six and `STAGED`
three pins, the tower's new. Nearly all of `towers.json` is `flushes`'
traces, one a frame for the tower and one for its twin.

The later track's seventeenth group, the iron farm and the portal, added 292
tests, counted by unittest's own loader over `git archive 1410944` and the
checkout on 2026-12-27: `tests/test_group17_circuit.py` 44,
`test_group17_examples.py` 40, `test_group17_writer.py` 40,
`test_portal_gold_farm.py` 34, `test_iron_farm.py` 31, `test_group17_runs.py`
30, `test_group17_seeded.py` 21, `test_group17_parts.py` 16 and
`test_group17_probe.py` 16, new, and `test_ecology.py` 12 and
`test_machine_catalog.py` 8 more. The nine new modules took 26.97 s by
unittest's own clock, each run once in a process of its own that day at a load
of 2.5 to 3.2 -- `test_group17_runs.py` 11.14 s, 11.0 to 11.6 over four runs,
`test_group17_examples.py` 5.56, `test_portal_gold_farm.py` 2.95,
`test_group17_probe.py` 2.71, `test_group17_seeded.py` 2.08,
`test_group17_writer.py` 1.34, `test_iron_farm.py` 0.84,
`test_group17_circuit.py` 0.31 and `test_group17_parts.py` 0.04 -- against
the 10 s the design budgeted, 5 of it the runs', nearly three times it; they
were not timed against the tree before them, and the whole suite was not run
for this measure. The new corpora, and the modules that read them by name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/ironworks.json` | 1,746,689 | 24: IronFarm asked `golems` and `nights`, and its twin, in eight turns, 10 copies each | `tests/test_group17_runs.py`, `test_scenario.py`, and the family scans of `test_probe_machines.py` and `test_item_runs.py` |
| `fixtures/machines/portals.json` | 542,406 | 64: PortalGoldFarm at 2 wide asked `falls`, `walks` and `spawns`, at 3 and 4 `spawns`, at 21 `walks` and `spawns`, and its twin, in eight turns, 10 copies each | the same |
| `fixtures/machines/seeded/foundry.json` | 299,733 | the iron farm and the portal farms 3 and 6 wide written by `Builder.machine` and worked in place, two nights and days kept and twelve piglins walked out of each portal, 4 reads of each of 3 boxes | `tests/test_group17_runs.py`, `test_group17_seeded.py`, `test_bench_machine.py` |
| `fixtures/machines/captured/captures.json` | 1,333,518 | 112: the six units before, the iron farm's sluice, 8 cases, and the portal farm's race at 1, 2 and 3 lanes, 24, in eight turns, 10 copies each | `tests/test_group12_runs.py`, `test_group16_runs.py`, `test_group17_runs.py`, `test_probe_captures.py`, `test_scenario.py` |

No committed family fixture moved: `--family ironworks` and `portals` each
wrote its own family and `proven.py`, reading the fifty-one before them as
they stood, and `--family captures` wrote the capture fixture and
`captured.py`, 8,583 bytes, eight units, its six committed units byte for
byte. The generated `proven.py` the two runs composed is 1,518,008 bytes:
2,132 verdicts over 508 layouts, the 2,076 before them each as it was,
`ironworks`' 16 over 2 and `portals`' 40 over 5; `PLAYED` twenty-four
entries, a red bed's `occupied` new, `CLASSES` as phase 3 left it, `TILINGS`
twenty-seven, the portal farm's new at counts 1, 2, 3 and 20, and `STAGED`
three pins. Against the design's guesses: `ironworks.json` 1.75 MB against
about 1 and `portals.json` 542 KB against about 4 MB.

The later track's eighteenth group, the arithmetic unit, added 198 tests,
counted by unittest's own loader over `git archive 6815b3e` and the checkout
on 2026-12-31: `tests/test_logic.py` 64, `test_alu.py` 55,
`test_group18_runs.py` 26, `test_group18_seeded.py` 22 and
`test_group18_examples.py` 23, new, and `test_machine_catalog.py` 6 and
`test_machine_pack.py` 2 more. The five new modules took 63.4 s by unittest's
own clock, each run once in a process of its own that night at a load of 5.0
to 6.6 -- `test_group18_runs.py` 19.60 s, `test_group18_seeded.py` 15.95,
`test_group18_examples.py` 15.62, `test_alu.py` 11.90 and `test_logic.py`
0.30 -- against the 16 s the design planned and the 8 it aimed at, four times
it; they were not timed against the tree before them, and the whole suite was
not run for this measure. The new corpora, and the modules that read them by
name:

| corpus | bytes | cases | read by |
| --- | --- | --- | --- |
| `fixtures/machines/alus.json` | 7,882,494 | 40: Alu at 1, 2 and 3 bits asked `table` and at 8 asked `vectors`, and its twin at 1, in eight turns, 10 copies each | `tests/test_group18_runs.py`, `test_scenario.py`, and the family scans of `test_probe_machines.py` and `test_item_runs.py` |
| `fixtures/machines/seeded/alu.json` | 210,356 | the unit 8 bits wide and 5, written by `Builder.machine` and worked in place, eleven settings, 13 reads, the lamps' boxes at every one and the whole units at the first and the last | `tests/test_group18_seeded.py`, `test_bench_machine.py` |

No committed family fixture moved: `--family alus` wrote its own family and
`proven.py`, reading the fifty-three before it as they stood. The generated
`proven.py` it composed is 1,542,204 bytes: 2,172 verdicts over 513 layouts,
the 2,132 before them each as it was, `alus`' 40 over 5; `TILINGS`
twenty-eight, the unit's new at counts 1, 2, 3 and 8, and `PLAYED`, `CLASSES`
and `STAGED` as they were, a lever's `powered` and a lamp's `lit` already in
the first. `tests/test_group18_runs.py`'s `EarlierTests` hold the records
themselves too, which no count does: each earlier family's cases, layouts and
verdicts, and the measures and traces that are not chance, by one digest a
family (`EARLIER_RECORDS`), so a run that means to change one takes the new
digest from the failure that names it. Against the design's estimate:
`alus.json` 7.88 MB against about 7.

Any change to encoding, packing or the region layout should be checked against
a real world, not just the fixture — the fixture is a 16-chunk sample and
cannot represent everything a decade-old save contains. There are four
fixtures now: `fixtures/r.-1.0.mca` (26.2, the legacy palette codec),
`fixtures/modern/r.-1.0.mca` (26.3, the bare-id codec),
`fixtures/v26_4/r.-1.0.mca` (26.4: the same four JeffWorld chunks as
`modern/`, as 26.4 re-saved them, biomes a block and `status`, beside that
save's own `level.dat`; vendored 2026-12-10 by the owner's choice, every
block cell the same as `modern/`'s) and `fixtures/v26_4_1/r.-1.0.mca`
(26.4.1, DataVersion 5141: the same four chunks again, as 26.4.1 re-saved
them, beside that save's `level.dat`, copied from JeffWorld while it was
closed on 2026-12-20; 26.4.1 changed no chunk field, so they are in 26.4's
form, their stored maps equal to maps rebuilt from their blocks, and chunk
(-13, 19) differs from `v26_4/`'s in 137 cells, the owner's building at
x -207..-193, z 304..318; the conformance corpus holds its region byte for
byte, as `v26_4.json`'s `region_26_4_1`, its maps in `heightmaps.json` and
the chunks built beside its own in `chunk_creation.json`, and the C#
conformance suite passes all 32,004 of its checks); a palette change must
keep all four round-tripping. After a game update, regenerate the
default-state table with `python tools/generate_block_defaults.py
--version <id>` (it runs the game's own data generator from the launcher's
JRE) and commit both generated files. Then rerun `python
tools/probe_block_shapes.py --version <id>`, which rewrites
`fixtures/block_shapes.json` (every state's collision height, rigid top,
sturdy faces, light, light-occluding faces, spawn floor and space, falling
and fluid, from the game; how water moves through it -- whether its fluid
is water, whether water can enter the cell at all (`canHoldAnyFluid`,
whose `washed_away_by_fluids` tag holds water and lava themselves),
whether it is a container and takes a water source, and the faces of its
collision shape that water's wall test sees; per block its heightmap
membership; the block tags the judged tier is held to, the four
`supports_*` footings among them, `climbable`, and the block that waters
sugar cane besides water (`supports_sugar_cane_adjacently`), and the farm's
-- the crops', the stems' and bamboo's footings, `maintains_farmland` and
`does_not_block_hoppers`, the last two appended by the run of 2026-12-01,
which wrote 35 tags and every other section and both tables byte for byte,
and nether wart's, `supports_nether_wart`, appended by the run of
2026-12-14, 69.7 s, which wrote 36 tags and every other section and both
tables byte for byte;
each dimension type's
spawn light rule; which villager type each biome gives) and
the run-time `heaton_voxel/craft/block_facts.py` and
`heaton_voxel/craft/block_registry.py`, and makes the craft tier's block
tables (`blockinfo`'s categories among them, held to the vendored tags)
fail by name wherever the update added a block they misread, and
`craft.biomes`' villager table wherever it retyped a biome. It refuses
rather than writes when its own models disagree with the game: the face
masks are checked against `Shapes.faceShapeOccludes` pair by pair, the
collision masks against the game's own `canPassThroughWall` for every
ordered pair of distinct collision shapes each way along every axis, no
container may take flowing water, and the tags read out of the jar are
checked against the ones the game binds; the stickiness model against
`canStickToEachOther` for every sticky state against every state; the wire's
`shouldSignal` guard before, during and after the state loop; every
`NullPointerException` an analog signal throws against the null `level` its
message must name (the JVM runs with `-XX:-OmitStackTraceInFastThrow`,
without which HotSpot throws some with no message at all); each footing
against the game neighbor by neighbor, a representative of each block and
set of sides over every state on each side, and a block's first state that
its pool of neighbors -- one of each support signature, its own states, and
the blocks its classes name or read in a tag -- cannot hold over every state
on every side, so a holder the pool missed refuses the run; each named
footing exception's premise against the jar's bytecode
(`BaseRailBlock.neighborChanged` still calls `shouldBeRemoved`, which still
tests the rigid top beside an ascending rail; `BellBlock.updateShape` still
moves a double-wall bell to `SINGLE_WALL`; `NetherPortalBlock.updateShape`
still asks `PortalShape.findAnyShape` for a complete frame) and, for the two
kept in `updateShape`, every state they name asked through the probe's cells
(a double-wall bell losing either wall must come back a bell on the other; a
portal with no frame round it must be taken away from every side in its
plane); every state with a modeled footing updated from each side with only
the neighbor found to hold it, an update that turns it into another block
refused unless a named reshape says so (a lone bed half, a door's or a tall
plant's lower half with no upper half over it, an attached stem whose fruit
is gone); the class each block entity type is declared to make against every
block entity it makes; and the propagation methods `SignalGetter` declares
against `SIGNAL_METHODS`, which the generated comment names. The same run
asks how every state takes part in a machine: signals through a getter that
throws on any read of the world; wire joins, asked in `WIRE_SIDES` order,
which the Java run names and is refused otherwise; push reaction;
`getAnalogOutputSignal` asked with no level, the null `Level`'s
`NullPointerException` being the world read, since `Level` is a class and no
proxy can stand in for it; footing by `canSurvive`; block entities;
instruments; classes; and the jar's signal-reading classes, found by a
bytecode scan that counts only calls of `SignalGetter`'s propagation methods
on a getter, a `Level` among them. All three files are composed in memory.
Which game they were written from is `block_facts.py`'s `GAME_VERSION` line,
and if that file or line is gone while the fixture's `"game"` or the
registry's `GAME_VERSION` names the game being run, nothing is written. When
`--version` is that game, nothing is written unless `block_registry.py`
comes out byte for byte; every top-level statement of `block_facts.py` but
its docstring comes out verbatim, comments and all, in its order, with every
name it binds bound exactly once (a walrus in a comprehension and a lambda's
default counted, a `global` or `nonlocal` anywhere refused, since no reader
can count what it binds) -- the names held derived from the file itself, so
whatever a run wrote the next run for that game keeps; every line of every
fixture section comes out as it was, but for tags appended to `tags` and new
sections before `blocks`, its states and old tags reading back unchanged;
and every fact reads back out of the composed texts, the old tables' answers
(`facts()` field by field, `in_heightmap()`, `holds_fluid()`,
`holds_water()`, `known()`) state by state as much as the new ones, so a
table is held by what it answers and not by its text alone. Only then is
each of the three written whole to a temporary file beside its target (a new
one given a new file's mode) and renamed over it, `block_facts.py` last, and
the directories flushed; an interruption between the renames leaves some
files new and the rest old, which a rerun heals. A new fact therefore goes
in a table of its own, and in the fixture in a new section before `blocks`,
with a new tag appended to `tags`: changing a footing rule, an unmodeled
reason or a generated function's docstring for the same game is refused.
After an update, a footing no candidate rule matches is listed as unmodeled,
with why, and `tests/test_survey.py` fails by name if an adopted block's
footing changes kind or goes unmodeled. Hold the game's names out of any
spelling sweep: `IMMOVEABLE`, `BlockBehaviour`,
`getBestOwnOrNeighbourSignal`, `updateFromNeighbourShapes`. Then rerun
`python tools/generate_item_registry.py --version <id> --also <each older
game the contents are read at>`, which refuses unless `block_registry.py`
names the same game: it runs each game's own data generator
(`reports/registries.json`, and every item's default components under
`reports/minecraft/components/item/`) and a few lines of Java against each
jar (the components and entity types the game never saves, the item each
block makes), holds the two to each other id for id, and writes
`fixtures/items.json` and `heaton_voxel/craft/item_registry.py` --
nothing, for the same game, unless every statement and section already
there comes out as it stood and every old answer reads back.
`tests/test_item_registry.py` then fails by name on an id the code checks
that the new game no longer has, and `tests/test_block_ids.py` on a literal
in a file allowed to name one. Then rerun `python tools/probe_redstone.py
--version <id>`, which reads the facts and the item registry just written
-- the registry sizes every stack its sweeps draw -- and puts every answer
the static signal model gives over its 87,661 cases to the game's own
redstone code, rewriting `fixtures/redstone.json`, or refuses on a
disagreement, naming the case. Then rerun `python tools/probe_level.py
--version <id> --older <each older game the contents are read at>`, which
puts the game's own `isPushable` to every block state, its
`PistonStructureResolver` to 20,480 configurations and a piston's update to
4,096, over the grid and again inside the test server, and asks there again
the committed `update`, `item_update` and `analog` cases of
`fixtures/redstone.json`; it writes `fixtures/level_stage.json` only where
the model, the grid and the server agree on every answer. Each `--older`
game is asked, with no server, the three values the older `isPushable`
reads of every state it has -- its push reaction, whether it is
unbreakable, whether it holds a block entity -- and gate L7 holds the
answer it takes from them to the generated facts, under `older` in the
fixture; the blocks an older `isPushable` refuses by name are a premise
read off that jar's bytecode against the tool's `OLDER_NAMED`, so a game
that becomes an older one is first given its entry there, read off its
jar (`PistonBaseBlock.isPushable`), or the run refuses naming it --
26.4's, given on 2026-12-20, is `()`, its `isPushable` naming no block but
the pistons. The game's own bytecode for each piston method is digested
and a change printed, never a gate: the sweeps are the gate. Then rerun `python
tools/probe_legacy_chunks.py --version <id>`, which asks the game's own
chunk upgrade for the name of every 1.17 biome number (both twins) and for
what the 1.17 fixture's chunks become (`fixtures/legacy/upgraded.nbt`);
`tests/test_legacy.py` then fails by name on any block, biome or surface the
reader no longer agrees with it on -- the surface against maps rebuilt from
the upgraded blocks, since from 26.4.1 the game's upgrade clears an old
chunk's four maps (`ClearLevelChunkHeightmapsFix`), which is why the run of
2026-12-20 rewrote `upgraded.nbt` and `older.nbt` -- and on any rename
craft's `RENAMED` does not list. Then rerun `python
tools/probe_old_layout.py --version <id>`, which hands worlds in the layout
before 26.1 to the game's own `FileFixerUpper` and records what it moves
where (`fixtures/old_layout.json`); `tests/test_old_layout.py` then fails
by name on any setting or player the old-layout readers no longer answer as the
game's move does. Then rerun `python tools/probe_snbt.py --version <id>`, which puts
its fixed corpus of SNBT strings and binary tags to the game's own
`TagParser` and `Tag.toString()` and rewrites `fixtures/snbt.json`;
`tests/test_snbt.py` then fails by name on every case the library no longer
reads or writes as the game does. Then
rerun `python tools/generate_wall_cover.py --version <id>`, which writes the
wall-cover table into both twins (`heaton_voxel/wall_cover.py`,
`csharp/HeatonVoxel/WallCover.generated.cs`) from the game's own collision
shapes and `wall_post_override` tag, then `python
tools/generate_heightmap_blocks.py` and `python
tools/generate_connect_faces.py`, which need no game: they copy what
the probe read into `heaton_voxel/heightmap_blocks.py`,
`heaton_voxel/connect_faces.py` and their twins under `csharp/HeatonVoxel/`.
Then regenerate the corpus. `tests/test_connect.py` fails by name on any state the shape
fixture lists and the table does not answer, and `tests/test_heightmaps.py`
fails until the heightmap table is what the generator writes, and holds it
to every map the game stored in all four game fixtures, every finished
chunk read by `status` from 5116 on: until 2026-12-20 it read only
`Status`, so no chunk of `fixtures/v26_4/` had ever been checked. Then
rerun `python tools/probe_contents.py --version <id> --version <each older game the
contents are read at>`, which asks each game what it keeps of every block
entity and stack the contents values write -- each kind's empty block
entity, every case of the corpus loaded and saved twice, the comparator
sweep, and the newest game's chunk fixer over every older game's case --
and, inside the newest game's test server through
`tools/gametest/Bench.java`, of every item frame and minecart, and writes
`fixtures/contents.json` and `heaton_voxel/craft/contents_facts.py` only
when every case comes back as given; rerun it too after any change to
`tools/gametest/Bench.java`, whose digest its entity answers name. A
machine holding a block entity builds only at a DataVersion it has read,
so it comes before the last run. Then, once `probe_level.py` has run,
rerun `python tools/probe_machines.py --version <id> --family captures`,
the one family that runs before the rest: it lays each water rule's
sources (`probe_machines.CAPTURE_RULES`) and lets the game settle them,
and writes `fixtures/machines/captured/captures.json` and
`heaton_voxel/craft/build/machines/captured.py`, the table every
`Part.stream` reads its state from, and never `proven.py` or a family
fixture, since a sources layout is no machine at rest and none of its
cases is a verdict. Until it has run at the new game, the table
`ItemStream`, `BubbleLift`, `ChickenCooker`, `SpawnerGrinder`, `IronFarm`
and `PortalGoldFarm` build from is the old game's, so every run that
compiles any of them -- `--all`, `--family streams`, `--family bubbles`,
`--family cookers`, `--family grinders`, `--family ironworks`, `--family
portals` -- is refused before its launch, saying to run `--family captures`
first (`capture_reader_faults`), and `--all` does not run it. On 2026-12-20,
at 26.4, it took 164.46 s, and on 2026-12-23, at 26.4.1, with the cooker's
trough among its cases, 122.11 s, and on 2026-12-24, with the grinder's
sump, 129 s, and on 2026-12-27, with the iron farm's sluice and the portal
farm's race, 173 s.
Last, rerun `python
tools/probe_machines.py --version <id> --all`: every verdict names its game,
so until it has run, every machine `Builder.machine` would write in a world
of the new game is `static`, which the default `proof=` refuses. It builds
every case at the running game's DataVersion, so nothing is edited by hand
before it, and its gates refuse a moved verdict only within one game; a
change to `tools/gametest/Bench.java` is a rerun of `probe_contents.py`,
whose entity answers name its digest, of `probe_level.py`, whose fixture
names it with `LevelStage.java` and `RedstoneProbe.java`, of the
capture by `probe_machines.py --family captures`, whose fixture names it,
and then of every family by `probe_machines.py --all`, since the fixtures
must all name one driver. Where a driver change comes with new families, the committed
families go first, together, by `--all`, and each new family after, by
its own `--family` run: `--family` cannot vendor until every other
fixture names the driver it runs (`prelaunch_faults`), and a new family
that fails then costs its own run and nothing else -- the core set's third
group ran `--all` over the fourteen committed families on 2026-12-01, then
`--family smelters`, `canes` and `gourds`. That run turns red every test that writes a machine at `run`, the
default `proof=`, into a world the old game saved -- a scene
`tests/machine_scene.py` builds, whose `level.dat` is 26.2's, 26.3's,
26.4's or 26.4.1's, or another copy of a fixture world, as the writer's own tests in
`tests/test_machine.py` and `test_machine_contents.py`, LampSwitch's and
HopperRun's in `test_lamp_switch.py` and `test_hopper_run.py`, and
`tests/test_bench_machine.py`'s `SeededTests` do -- since a machine in such
a world is `static` once the table names the new game; each stays red until
the worlds it writes into are made from one the new game saved, vendored as
a fixture. So does every test that holds a shipped verdict to 26.4.1 by
name, as `tests/test_probe_machines.py`'s `PinTests` and
`tests/test_lamp_switch.py`'s do, until it names the new game.
`SeededTests`, which then errors in its `setUpClass`, also judges a file
only the game can make again:
`fixtures/machines/seeded/hopper_run.json`, the game's own read-back of a
world `Builder.machine` wrote -- a copy of the newest game's fixture
world (`fixtures/v26_4_1/` since 26.4.1) holding a hopper run, written at `run`, and the frame-and-cart sample -- seeded into
its test server and run in place (`tools/bench_machine.py --seeded`). No
run here rewrites the file, and it names no game, so nothing else shows it
stale; nor will the bench make it again from the old world, whose block
entities and entities the new game would upgrade as it loaded them. The
class stays red until it makes its world from the new game's and the seeded
run is made again over a copy of that world holding the same two machines,
at the boxes, the put and the holds the class checks, its `--vendor
fixtures/machines/seeded/hopper_run.json` writing the file anew.

So redoing the test worlds is a standard step before a release made after
a game update, and these steps follow `probe_machines.py --all`:

1. Vendor a world the new game saved beside the newest fixture world
   (`fixtures/v26_4_1/` since 26.4.1, `fixtures/v26_4/` since 26.4,
   `fixtures/modern/` before it) -- its
   `level.dat` and one region -- and give `tests/machine_scene.py`'s
   `LEVEL_DATS` its DataVersion, `NEWEST` and `BEFORE`/`AFTER` their new
   entries. That needs the lower tier's empty chunk (`blocks.empty_chunk`)
   held to the new game first, and is the owner's call each time. For
   26.4 (2026-12-10) the owner chose JeffWorld's same four chunks as
   `fixtures/modern/` holds, as 26.4 re-saved them, with that save's
   `level.dat`: `fixtures/v26_4/`, a before-and-after pair whose blocks
   agree cell for cell, so every seeded site and its hash class carried
   over unchanged. For 26.4.1 (2026-12-20) it was the same four chunks
   again, as 26.4.1 re-saved them: `fixtures/v26_4_1/`, whose blocks are
   `fixtures/v26_4/`'s but for 137 cells of chunk (-13, 19), the owner's
   building at x -207..-193, z 304..318. `BEFORE` gives 26.4.1 26.3's
   5023, not 26.4's: the two read every block entity, entity and item
   alike, so a 26.4 chunk under a 26.4.1 `level.dat` tests nothing an
   older chunk's tests ask, while a world played across both updates
   holds 26.3's too. Cut the chunks with their own compressed bytes and
   timestamps, sectors packed from sector 2 in slot order, from a copy
   taken while the world is closed.
2. Make the seeded files again from a world made of it. Neither mode
   takes a world: `seeded_world` and `slices_world` copy `level.dat` and
   `r.-1.0.mca` from the world `tools/bench_machine.py`'s `_MODERN` names,
   `fixtures/v26_4_1/` since 26.4.1, and so do `SeededTests`,
   `SeededAwayTests` and `SlicesWorldTests` through them; so first point
   `_MODERN` (and the region file name it copies) at the world step 1
   vendored -- never by overwriting `fixtures/modern/`, the 26.3 codec
   fixture the lower tier round-trips -- or both modes refuse, a world the
   old game saved being `static` under the new table. At 26.4.1, on
   2026-12-22, all sixteen seeded files below were made again from
   `fixtures/v26_4_1/` in one pass, 09:46 to 09:48, each make and its
   printed `--seeded` command run in turn, every count, block, sameness
   and entity asked holding: `clocks`, `farms`, `flyers`, `harvests`,
   `lifts`, `machines`, `memories` and `slices` came out byte for byte as
   at 26.4; `away`, `cargo`, `doors`, `hopper_run`, `passages` and
   `streams` differ in the UUIDs a paste or a drop mints and nothing else;
   and `shows` and `stalls` differ only in entity reads that are play --
   where the bamboo pieces lay and how they moved, a villager's
   `LastGossipDecay` and motion. Then
   `python tools/bench_machine.py --make-seeded DIR`, then the `--seeded
   ... --vendor fixtures/machines/seeded/hopper_run.json` command it
   prints; the same with `--make-seeded DIR --away` for
   `fixtures/machines/seeded/away.json`; and `python
   tools/bench_machine.py --make-slices DIR`, then the `--seeded ...
   --vendor fixtures/machines/seeded/slices.json` command it prints, its
   ticks taken from the new verdicts' measures; and `python
   tools/bench_machine.py --make-machines DIR` (`machines_world`, which
   `MachinesWorldTests` and `SeededMachinesTests` make their world
   through too), then the `--seeded ... --vendor
   fixtures/machines/seeded/machines.json` command it prints, its ticks
   the new `sorters.json`'s and `doors.json`'s measures; and `python
   tools/bench_machine.py --make-clocks DIR` (`clocks_world`, which
   `ClocksWorldTests` and `SeededClocksTests` make their world through
   too), then the `--seeded ... --vendor
   fixtures/machines/seeded/clocks.json` command it prints
   (`clocks_command`): each levered machine worked at its own catalog
   scenario's ticks (`clock_steps`), and the sky's two read 40 ticks -- two
   of the detector's 20-tick beats -- after each `--then time N` sets the
   clock, to 18000 for the read `night` and back to 6000 for `day`, since
   where a beat falls is the launch's game time and never a tick of the
   machine's. Two development runs of it on 2026-11-30 each took one
   launch, the server 4.9 s and 4.8 s, and wrote 235,380 bytes alike, 33
   reads of 5 boxes. And `python tools/bench_machine.py --make-doors DIR`
   (`doors_world`, which `DoorsWorldTests` and `SeededDoorsTests` make
   their world through too), then the `--seeded ... --vendor
   fixtures/machines/seeded/doors.json` command it prints
   (`doors_command`): each machine worked through its own catalog
   scenario (`doors_steps`), each piston door read at the new
   `entrances.json`'s and `doors3.json`'s `closed` and `opened`, and the
   lock read as it is stored, since no seeded step makes a comparator
   read a frame again -- that the lock reads its key is the new
   `locks.json`'s. Its vendoring run on 2026-11-30 took one launch, the
   server 4.7 s, and wrote 158,341 bytes, 12 reads of 4 boxes. And
   `python tools/bench_machine.py --make-farms DIR` (`farms_world`, which
   `FarmsWorldTests` and `SeededFarmsTests` make their world through
   too), then the `--seeded ... --vendor
   fixtures/machines/seeded/farms.json` command it prints
   (`farms_command`): the smelter array fed at its hoppers as its
   scenario feeds it, its chest read at the new `smelters.json`'s `first`
   and `all`; the cane farm grown by `--then grow X0 Y0 Z0 X1 Y1 Z1
   TICKS`, which gives its box `TICKS - 1` random ticks, ending where a
   wait of `TICKS` ends, read three high at the new `canes.json`'s
   `grown`, then cut, twice; and the pumpkin farm grown until its stem
   holds its attached stem, then read cut -- each harvest read at the end
   of its scenario's window, since when a stem fruits and where each
   cane's item goes are the level's random. In a development run of that
   command on 2026-12-01 the smelter's chest gained its first ingot 209
   ticks after the puts and its ninth at 625, which the run reads at the
   vendored 210 and 626, and the development record came out byte for
   byte the same across three runs of two separately made worlds, 55,877
   bytes. And `python tools/bench_machine.py --make-flyers DIR`
   (`flyers_world`, which `FlyersWorldTests` and `SeededFlyersTests` make
   their world through too, writing through a worksite's builder, since
   the writer refuses a flyer from any other), then the `--seeded ...
   --vendor fixtures/machines/seeded/flyers.json` command it prints
   (`flyers_command`): the level and the upright flyer each sent out and
   back twice by its own levers, read whole at its far dock at the new
   `flyers.json`'s `out_1` and `out_2` measures and at rest at its
   `back_1` and `back_2`, and the seven-segment display set to each code
   of `DISPLAY_CODES` in turn -- 1, 3, 2, 6, 7, 5, 4 and 12 of its Gray
   path, every lever thrown on once, then 8 and back at 0 -- its lamps
   read its rule's `SETTLE` ticks after each lever. A development run of
   that command on 2026-12-02 took one launch, the server 4.7 s, and wrote
   972,141 bytes. Its vendoring run, the command `--make-flyers DIR`
   printed, run as printed through the game lock that night, took one
   launch, the server 4.4 s by the harness's clock and 4.86 s for the
   whole command, three boxes over the one region file it seeded and 54
   steps after no puts -- 18 uses -- every block and sameness asked
   holding, and wrote `fixtures/machines/seeded/flyers.json`, 972,141
   bytes: 85 events and 20 reads of each of the 3 boxes, `first`, the 18
   its `--then` steps name and `last`, nearly all of it the display's
   box of 5,104 cells stored whole at each read -- against the 150 KB the
   group's design estimated. The making took 1.02 s. And `python
   tools/bench_machine.py --make-passages DIR` (`passages_world`, which
   `PassagesWorldTests` and `SeededPassagesTests` make their world
   through too), then the `--seeded ... --vendor
   fixtures/machines/seeded/passages.json` command it prints
   (`passages_command`, `passages_steps`): the Jeb door's near button
   pressed by `--then press` and the door read shut, its far one pressed
   and the door read open, the vault door's lever used and the door read
   at the new `vaults.json`'s `inner_shut`, `outer_shut` and `closed`,
   used again and read at its `outer_open` and `inner_open`, the painting
   door left 300 ticks and read with its four paintings as at `first`, and
   the book key's door read open and a lamp whose dial stands at a wrong
   page read dark, each box as at `first`. `--then press X Y Z` stands a
   lever in the button's place, pulls it on and off across the button's
   hold -- 20 ticks for a stone button, 30 for a wooden one -- and puts
   the button back, since protocol 1 presses no button at an absolute
   cell, and refuses a press whose cell an observer watches. Its
   vendoring run on 2026-12-09, the command `--make-passages DIR` printed,
   took one launch, the server 4.7 s and 5.16 s for the whole command,
   5 boxes over 2 region files and 22 steps after no puts, every count,
   block and sameness asked holding, and wrote
   `fixtures/machines/seeded/passages.json`, 243,634 bytes, against the
   250 KB the group's design estimated; the making took 0.61 s. And
   `python tools/bench_machine.py --make-memories DIR` (`memories_world`,
   which `MemoriesWorldTests` makes its world through too), then the
   `--seeded ... --vendor fixtures/machines/seeded/memories.json` command
   it prints (`memories_command`, `memories_steps`): the flip-flop pressed
   by `--then press` and read on, pressed again and read off; each latch
   of a row of three set in turn and every lamp read, then each reset; the
   RAM written at addresses 0 and 3 and read back at both, cleared and
   returned; and the calculator set to 7 + 9 and to 15 + 15 and back, a
   lever at a time, its lamps read its rule's `SETTLE`, 66 ticks, after
   each; the RAM's and the calculator's whole boxes read only at `first`
   and `last` (`--box-ends`), every read between asking the row round
   their lamps alone. The RAM and the calculator stand at interior
   classes, 8 and 0, checked by `scenario.site_class` before anything is
   written. A development run of that command on 2026-12-09 and its
   vendoring run, the command `--make-memories DIR` printed, run as
   printed through the game lock that night, each took one launch, the
   server 5.0 s and 5.44 s for the whole command, 6 boxes over the one
   region file it seeded and 119 steps after no puts, every count, block
   and sameness asked holding; the second wrote
   `fixtures/machines/seeded/memories.json`, 314,507 bytes, 37 reads,
   against the about 1 MB the group's design estimated. The making took
   1.14 s and 1.17 s. And `python tools/bench_machine.py --make-lifts DIR`
   (`lifts_world`, which `LiftsWorldTests` makes its world through too),
   then the `--seeded ... --vendor fixtures/machines/seeded/lifts.json`
   command it prints (`lifts_command`, `lifts_steps`): the world holds the
   piston elevator of rise 3, written at `run`, the same rule at rise 8,
   written at `tiled` on its tiling's verdicts, and the 4x4 piston door at
   `run`, each at an interior class -- 7, 3 and 6 -- and written through
   the worksite `seeded-lifts`, since a lift declares flights and the
   writer refuses one from a Builder no worksite made; each lift's four
   buttons pressed in turn by `--then press`, its engine and deck read at
   the floor each leg leaves them at, the lift of rise 3 at the new
   `lifts.json`'s measures and the lift of rise 8, which no record holds,
   at its rule's `arithmetic()`, so the seeded run is what holds that
   arithmetic in the game at rise 8; and the door's lever used and the
   door read at the new `doors4.json`'s `closed` and `opened`. The piston
   bolt is not seeded: its cart leaves the cell it stands in and gives up
   its item, and a seeded run holds every entity a box stores to its cell
   and its contents at `first` and at `last` (`LIFTS_NO_BOLT`), so its run
   is `bolts.json`'s alone. Its vendoring run on 2026-12-10, the command
   `--make-lifts DIR` printed, run as printed through the game lock, took
   one launch, the server 5.0 s and 6 s for the whole command, 3 boxes
   over the one region file it seeded and 54 steps after no puts, every
   block and sameness asked holding, and wrote
   `fixtures/machines/seeded/lifts.json`, 317,722 bytes, 20 reads of each
   of the 3 boxes; a second run over a second world made the same way, its
   `--vendor` sent to scratch, wrote the same bytes. Each making took
   0.58 s. And `python tools/bench_machine.py --make-shows DIR`
   (`shows_world`, which `ShowsWorldTests` makes its world through too),
   then the `--seeded ... --vendor fixtures/machines/seeded/shows.json`
   command it prints (`shows_command`, `shows_steps`): the world holds the
   later track's eighth group's note sequencer, firework show and bamboo
   farm of three units, each written at `run`, the farm at interior class
   7; the sequencer's and the show's levers pulled and pushed back, every
   note block and every dispenser read at the new `notes.json`'s and
   `fixtures/machines/shows.json`'s measures, and the farm grown by
   `--then grow`, cut by its lever and read at the new `bamboos.json`'s
   `cut_<r>` and `back_<r>`, twice. Its reads at `cut_<r>` and `back_<r>`
   store the harvest's pieces falling to the hoppers, which no step
   judges, so `seeded/shows.json` differs from run to run in the farm's
   four entity reads there alone, their positions, motion and UUIDs the
   level's random. Two development runs of the command on 2026-12-11,
   each over a world made afresh, their `--vendor` sent to scratch, each
   took one launch, the server 5.5 s and 6.1 s, 3 boxes over the one
   region file it seeded and 41 steps after no puts, every count, block
   and sameness asked holding, their records differing in those four
   reads and nothing else. Its vendoring run that day, the command
   `--make-shows DIR` printed, run as printed through the game lock, took
   one launch, the server 5.4 s and 6.10 s for the whole command, the same
   3 boxes and 41 steps, its 80 `--expect`s and every count and sameness
   asked holding -- each dispenser holding 15 rockets after the first
   pull and 14 after the second, and the chest 3 pieces of bamboo after
   the first harvest and 6 after the second -- and wrote
   `fixtures/machines/seeded/shows.json`, 180,396 bytes; the making took
   0.64 s. And `python tools/bench_machine.py --make-harvests DIR`
   (`harvests_world`, which `HarvestsWorldTests` makes its world through
   too), then the `--seeded ... --vendor
   fixtures/machines/seeded/harvests.json` command it prints
   (`harvests_command`, `harvests_steps`): the world holds the later
   track's ninth group's dropper elevator of 2 units, written at `run`,
   the same rule at 5 units, written at `tiled`, its piston harvester of 3
   plants at `run` and of 6 at `tiled`, each at an interior class -- 1, 5,
   4 and 3; each lift fed 16 iron ingots, its lever pulled and its chest
   read holding 15 a tick before its rule's `arithmetic()` says the
   sixteenth arrives and 16 at that tick (moved by `HARVESTS_OFFSET`, 0),
   so the seeded run is what holds that arithmetic in the game at 5 units,
   which no record holds, then stopped and every dropper read untriggered
   and empty; and each row, written ripe, cut by its lever, read out at
   its `cut_2` and cut at its `back_2` -- the new `harvesters.json`'s
   measures at 3 plants, the rule's own at 6 -- and its chest read after the scenario's wait for a ripe harvest holding `2 n`
   to `4 n` wart by `--holds-between NAME X Y Z ITEM LOW HIGH`, new with
   it, a count that is chance held to a range off the same stored block
   entity as `--holds-at`'s one count; no row is replanted. How many
   wart a ripe row drops is chance by the game's loot table; yet three
   runs on 2026-12-14 -- two
   development runs, their `--vendor` sent to scratch, and the vendoring
   run -- wrote the same bytes, no read of a row's cut storing an entity
   and the rows' chests holding 11 of 3 plants and 14 of 6 in all three,
   which nothing here has traced. The first development run took one
   launch, the server 6.0 s, 8 boxes, 2 of them read only first and
   last, over the one region file it seeded, 2 puts and 32 steps after
   them, every count, block and sameness asked holding, and wrote
   195,226 bytes, 14 reads; the second, its server 5.3 s, was made in
   0.66 s. Its vendoring run that day, the command `--make-harvests DIR`
   printed, run as printed through the game lock, took one launch, the
   server 5.2 s and 5.72 s for the whole command, the same 8 boxes and
   32 steps, every count, block and sameness asked holding, and wrote
   `fixtures/machines/seeded/harvests.json`, 195,226 bytes, byte for byte
   what the two development runs wrote; the making took 0.67 s. And
   `python tools/bench_machine.py --make-stalls DIR` (`stalls_world`),
   then the `--seeded ... --vendor fixtures/machines/seeded/stalls.json`
   command it prints (`stalls_command`, `stalls_steps`): the world holds
   the later track's tenth group's cart station of 3 units at `run` and
   of 6 at `tiled`, the trading hall of the twelve at `run` and a
   librarian row of 5 at `tiled`; every stall read holding one villager
   of its profession 400 ticks in and 600 after, the station of 3's cart
   sent out and home by its buttons (`--then press`) and read resting in
   each stop's cell its bound, 142 ticks, after each press, and the
   station of 6's sent out, read resting at away after 232 and left
   there. It asks through three options judged in Python off the entity
   reads every seeded run takes, the driver asked nothing new:
   `--entity-at NAME X Y Z TYPE [resting] [PATH=VALUE ...]`, one entity
   of the type anywhere in the cell, never at an offset, its paths as
   given, and with `resting` the driver's own rule, horizontal motion
   squared under 1e-8, never a `Motion` of zero; `--mover TYPE X Y Z X Y
   Z`, the entity stored in the first cell found in the second at the
   last read; and `--same-blocks`, `--same` over states and block
   entities alone. Its boxes are held by `--same-blocks` and not `--same`
   because a cart home again rests at x -498.51 where it was stored at
   -498.5, which `--same` would fault in a station that worked. A
   development run of it on 2026-12-15, its `--vendor` sent to scratch,
   took one launch, the server 5.4 s, 4 boxes over 2 region files and 13
   steps after no puts, every count, block and sameness asked holding and
   every entity asked where it stands, and wrote 223,013 bytes, 7 reads
   of each box. Its vendoring run that day, the command `--make-stalls
   DIR` printed over a world made afresh in 0.46 s -- the four machines
   at interior classes 9, 15, 6 and 4, `finish()` leaving 25 findings not
   judged (9 and 12 of the stations', 3 of the twelve's, 1 of the row's)
   -- run as printed through the game lock, took one launch, the server
   5.3 s and 6.16 s for the whole command, the same 4 boxes, 2 region
   files seeded and 13 steps after no puts, every count, block and
   sameness asked holding and every entity asked where it stands, and
   wrote `fixtures/machines/seeded/stalls.json`, 226,183 bytes, 49 events
   and 7 reads of each box, the station of 3's cart home again at x
   -498.50999999046326; a run over another world made the same way
   writes other bytes in its entity reads alone. And `python
   tools/bench_machine.py --make-cargo DIR` (`cargo_world`), then the
   `--seeded ... --vendor fixtures/machines/seeded/cargo.json` command it
   prints (`cargo_command`, `cargo_steps`): the world holds the later
   track's eleventh group's unload station of 3 units at `run` and of 6
   at `tiled`, and its storage hall of the sorter's three sample kinds at
   `run` and of five -- those and `stock.STRAY_ELSE` and `stock.COUNTER`,
   whose bays the fixed load leaves empty -- at `tiled`, each hall at an
   interior class (15 and 3), each cart written loaded at home; and no
   bomber (`CARGO_NO_BOMBER`): protocol 1 has no fuse guard, so a seeded
   charge would have to stand in its shell, and no Builder writes a
   shelled circuit. Each machine's home button is pressed (`--then
   press`) and its boxes read its rule's `bound()` after the press less
   the button's hold, 317, 541, 360 and 374 ticks: each station's chest
   and each hall's bay chests holding 16, 8 and 3, each hall's overflow
   chest the 3 coal and the hall of 5's two extra bays nothing, every
   filter 41 of its kind and every gate 1, every stop's hopper empty
   (`--holds-at`); each wall torch dark, each far stop's rail unpowered
   and each stop's hopper enabled (`--expect`); each cart resting at home
   (`--entity-at ... resting`), and, at `last`, empty, by an option new
   with it, `--emptied TYPE X Y Z`, judged in Python off the same entity
   reads: the container entity of `TYPE` -- a chest or a hopper
   minecart -- the world stores in that cell held at `first` as every
   stored entity is, and at `last` by its kind and its place, its own
   cell or `--mover`'s, holding nothing, where the standing rule would
   fault any cart that has unloaded however well its machine works (the
   reason the piston bolt was never seeded). No sameness is asked of a
   box whose chests fill. Its vendoring run on 2026-12-20, the command
   `--make-cargo DIR` printed over a world made in 0.68 s -- `finish()`
   leaving 55 findings not judged, each machine's nets, which a button
   starts or a hopper a comparator reads -- run as printed through the
   game lock, took one launch, the server 5.2 s and 5.79 s for the whole
   command, 4 boxes over 2 region files and 12 steps after no puts, its
   36 `--holds-at`, 12 `--expect`, 4 `--entity-at` and 4 `--emptied`
   holding, and wrote `fixtures/machines/seeded/cargo.json`, 262,318
   bytes, 49 events and 6 reads of each box. And `python
   tools/bench_machine.py --make-streams DIR` (`streams_world`), then
   the `--seeded ... --vendor fixtures/machines/seeded/streams.json`
   command it prints (`streams_command`, `streams_steps`): the world
   holds the later track's twelfth group's item stream of 3 units at
   `run` and of 5 at `tiled` and its bubble lift of rise 3 at `run` and
   of rise 8 at `tiled`, every flow the captured table's; each machine
   is fed 16 iron ingots by an option new with it, `--then drop X Y Z
   ITEM COUNT` -- one item entity of `COUNT` of `ITEM`, 1 to a stack of
   it, set at rest at the floor center of a cell of a box through
   protocol 1's `spawn_abs`, as a scenario's `Drop` sets one, nothing
   thrown and the driver asked nothing new, a drop at a cell in no box
   refused before anything is run -- a stream at its inlet's first
   flow and a lift in its foot cell, and read its wait after the drop,
   a stream's `bound()` or a lift's 60 ticks and a hopper's beat of 8
   for each item: the chest holding all 16 and the hopper empty
   (`--holds-at`), and every cell of water and bubble column as the
   world stores it (`--expect`). A drop that made other than its one
   item entity is a fault, and so is a drop of `--then` that left no
   `spawn_abs` event at its cell, unless the driver stopped on an error
   first, which says why. Its vendoring run on 2026-12-20, the command
   `--make-streams DIR` printed over a world made in 0.60 s -- `finish()`
   finding nothing and leaving nothing not judged, the streams at
   interior classes 7 and 15 and the lifts at 8 and 7 -- run as printed
   through the game lock, took one launch, the server 7.1 s and 7.88 s
   for the whole command, 4 boxes over the one region file it seeded and
   12 steps after no puts, the waits 208, 248, 188 and 188 ticks, every
   count, block and sameness asked holding, and wrote
   `fixtures/machines/seeded/streams.json`, 93,757 bytes, 37 events and 6
   reads of each box; two development runs before it, over worlds made
   afresh, held the same, their servers 8.0 s and 6.3 s, and no two runs
   write the same bytes, since each drop mints a new UUID. And `python
   tools/bench_machine.py --make-floods DIR` (`floods_world`), then the
   `--seeded ... --vendor fixtures/machines/seeded/floods.json` command it
   prints (`floods_command`, `floods_steps`): the world holds the later
   track's thirteenth group's water harvest field in wheat at `run`, at
   hash class 12, and its bubble elevator of rise 3 at `run` and of rise
   8 at `tiled`; the field's lever is used four times, as its scenario
   `harvest` uses it, waiting 800, 10, 600 and 3,200 ticks after each
   (`field_plan`), and its chest read holding 64 wheat and 64 to 256
   seeds, each dispenser one water bucket, each hopper empty and the bed
   every crop cell air and every farmland cell moist; each elevator is
   ridden by three options new with it, judged in Python off the events
   and entity reads every seeded run takes, the driver asked nothing new
   -- `--then spawn X Y Z TYPE [NBT] [no-free-will]` (protocol 1's
   `spawn_abs`, which takes `free_will`), `--then discard TYPE X0 Y0 Z0
   X1 Y1 Z1` (`discard_abs`) and `--entity-in NAME TYPE X0 Y0 Z0 X1 Y1
   Z1`, exactly one entity of the type in the box at that read -- a rider
   of `stock.RIDER` spawned with no free will at the foot of the up shaft,
   read its rule's `bound()` on resting under the ceiling and taken away,
   and another spawned at the top of the down shaft, read on the magma and
   taken away, so the lift of rise 8, which no record holds, has its bound
   held in the game; `--same-blocks` holds each elevator's box. A rider
   spawned and taken away between the first read and the last stands in
   neither, which is what lets the standing rule hold over a run that
   rides one. Its vendoring run on 2026-12-22, the command `--make-floods
   DIR` printed over a world made in 0.54 s, `finish()` finding nothing
   and leaving nothing not judged, run as printed through the game lock,
   took one launch, the server 5.4 s and 5.99 s for the whole command, 3
   boxes over the one region file it seeded and 25 steps after no puts
   and a wait of 20 ticks, its 17 `--holds-at`, 1 `--holds-between`, 128
   `--expect`, 4 `--entity-in` and 2 `--same-blocks` holding -- the
   chest 64 wheat and 172 seeds -- and wrote
   `fixtures/machines/seeded/floods.json`, 84,092 bytes, 40 events and 7
   reads of each box. And `python tools/bench_machine.py --make-herds DIR`
   (`herds_world`), then the `--seeded ... --vendor
   fixtures/machines/seeded/herds.json` command it prints
   (`herds_command`, `herds_steps`): the world holds the later track's
   fourteenth group's chicken cooker and shear station at `run, staged`
   and its cramming pen at `run`, and no animal; it feeds the cooker 3
   iron ingots and cooks a chick of age -400 spawned in its flow, spawns
   25 cows in the pen and counts 24 by an option new with it,
   `--entities-in NAME TYPE LOW HIGH X0 Y0 Z0 X1 Y1 Z1` (`LOW` to `HIGH`
   entities of the type in the box at that read, judged in Python off the
   entity reads), and stands in for a sheep's bite by a second,
   `--then place X Y Z STATE` (protocol 1's `place_abs`, a full update, as
   a scenario's `Place`), placing its turf dirt and grass again -- a TNT
   and a block that keeps a block entity refused there, but for a
   `minecraft:beehive` where the world already stores one (below), and a
   state that does not parse a parser error. Every wait it makes of a vendored
   measure is held to the slowest copy of it, read from the `spread` of
   the case in its family's fixture (`herds_measures`, `_vendored_spans`),
   since a record keeps in `measures` only what every copy gave alike, and
   every wait leaving the cooker's box at rest is 40 ticks or more, past
   the lava's fluid tick 30 after a neighbor update. That 24 is
   the test server's cramming count, never the copied world's: a seeded
   run seeds only region, entity and POI files and runs under the bench's
   game rules, which leave `minecraft:max_entity_cramming` at the game's
   default, 24, so the fixture world's own game rules play no part. And
   the pen's cull falls on a chance tick, its `culled` 11 to 13 over the
   passing records of `fixtures/machines/pens.json`, so the run counts the
   herd at a constant, `HERDS_CULL_WAIT`, 800 ticks after the last cow's
   spawn, the pen scenario's 600 and its 200 after, never at a measured
   cull. And `python tools/bench_machine.py --make-grove DIR`
   (`grove_world`), then the `--seeded ... --vendor
   fixtures/machines/seeded/grove.json` command it prints
   (`grove_command`, `grove_steps`): the world holds the later track's
   fifteenth group's honey station and tree farm, each at `run`, at hash
   classes 14 and 0, and no bee; it places the hive at level 5 twice by
   `--then place`, as bees fill it, and counts 3 and then 6 honeycomb in
   the chest, then grows two birches from the sapling's cell by `--then
   grow`, a sapling placed between them, and reads rows 0 to 4 of each
   trunk in the rack and the bank home. A place takes a
   `minecraft:beehive` only where the world already stores one, the one
   block keeping a block entity it takes: the game keeps a block entity
   through a change of its block's state alone, so the hive keeps what it
   holds and only its level moves. Where the world stores another block
   there, a bee nest among them, or a place before it wrote another over
   the hive, the run is refused before anything is seeded
   (`placed_hives`), since a hive written new would be the driver's,
   empty. Its last wait, 6,040 ticks, outlasts an item's life, since a
   leaf the bank breaks drops a sapling or a stick now and then. Two
   development runs of it on 2026-12-23 took one launch each, the server
   6.6 s, 13 steps, every count and block asked holding. Its vendoring run
   that day, the command `--make-grove DIR` printed over a world made in
   0.49 s, `finish()` finding nothing and leaving 11 findings not judged,
   run as printed through the game lock, took one launch, the server 5.6 s
   and 6.16 s for the whole command, 2 boxes over the one region file it
   seeded, its 6 `--holds-at` and 67 `--expect` holding, and wrote
   `fixtures/machines/seeded/grove.json`, 49,254 bytes, 22 events and 6
   reads of each box; another run writes other bytes, since how tall each
   birch grows is the level's random.
   And `python tools/bench_machine.py --make-dungeon DIR` (`dungeon_world`),
   then the `--seeded ... --vendor fixtures/machines/seeded/dungeon.json`
   command it prints (`dungeon_command`, `dungeon_steps`): the world holds
   the later track's sixteenth group's mob tower, at `run, staged` and hash
   class 0, and its spawner grinder, at `run`, in stone round a zombie's
   spawner the maker sets, and no monster; it spawns eight zombies with no
   free will on the tower's platforms, uses its lever and reads it flooded,
   then dry, empty of zombies and with 1 to 16 flesh in its chest, and drops
   six zombies down the grinder and counts 6 to 24 in its window
   (`--entities-in`), takes them away and holds its box, the spawner's block
   entity among it, by `--same-blocks`. The run's player stands past 16
   blocks of that spawner, or the command is refused, since awake it may
   bring a mob between two reads. Its vendoring run on 2026-12-24, the
   command `--make-dungeon DIR` printed over a world made in 1.5 s,
   `finish()` finding nothing and leaving 1 finding not judged, that the
   tower declares no net, run as printed through the game lock, took one
   launch, the server 6.4 s and 7 s for the whole command, 2 boxes over the
   one region file it seeded, 24 steps after no puts and a last wait of 6,040 ticks, its 98
   `--expect`, 47 `--holds-at`, 3 `--holds-between`, 2 `--entities-in` and 1
   `--same-blocks` holding, 7 flesh in the chest and the six zombies at 1 or
   2 health, and wrote `fixtures/machines/seeded/dungeon.json`, 569,723
   bytes, 32 events and 5 reads of each box; another run writes other bytes,
   since each mob it spawns has a UUID of its own and how much flesh drops
   is chance. And `python tools/bench_machine.py --make-foundry DIR`
   (`foundry_world`), then the `--seeded ... --vendor
   fixtures/machines/seeded/foundry.json` command it prints
   (`foundry_command`, `foundry_steps`): the world holds the later track's
   seventeenth group's iron farm at `run` and its portal gold farms 3 wide
   at `run` and 6 wide at `tiled`, and no mob. It spawns the iron farm's
   zombie and three plain villagers, then twice over sets the clock to 12000
   and waits 6,000 ticks, and sets it to 6000 and waits 16,000. At the read
   `iron_kept`, and not at `last`, it asks three villagers in the room and
   one zombie in its cell (`--entities-in`) and 3 to 400 iron in the chest
   (`--holds-between`), and then takes the four away (two `--then discard`):
   `seeded_faults` finds any entity standing at the last read that the world
   does not store, so a mob a run brings is asked for at a read before it
   and discarded. Then it spawns twelve zombified piglins with their goals
   in each portal's bottom cells furthest from the egg, waits 3,000 ticks,
   and at the read `gold_fallen` asks no piglin in either box, 1 to 12 gold
   nuggets in each chest, and every portal cell and each egg as the world
   stores it (`--expect`). Its last wait, 6,040 ticks, outlasts an item's
   life. The nuggets are no fresh sample from run to run: the loot table
   draws from a `random_sequence` of its own, and the test server's world
   seed is 0, so each of six development runs on 2026-12-27, their
   `--vendor` sent to scratch, gave 8 nuggets at width 3 and 7 at width 6,
   one draw and not six, and the 1 in 4,096 that twelve piglins leave none
   is a chance across worlds, never from run to run of this one, while the
   iron came to 35 to 51 ingots. Each of the six took one launch,
   the server 22.2 to 25.6 s, 3 boxes over the one region file it seeded and
   41 steps after no puts, its 4 `--entities-in`, 3 `--holds-between` and
   191 `--expect` holding, 53 events and 4 reads of each box. Its vendoring
   run that evening, the command `--make-foundry DIR` printed over a world
   made afresh, `finish()` finding nothing and leaving nothing not judged,
   run as printed through the game lock, took one launch, the server 27.9 s
   and 28.59 s for the whole command, as asked and holding alike, 38 iron
   ingots at `iron_kept` and the same 8 and 7 nuggets, and wrote
   `fixtures/machines/seeded/foundry.json`, 299,733 bytes; another run
   writes other bytes, since when a golem comes is chance.
   And `python tools/bench_machine.py --make-alu DIR` (`alu_world`), then the
   `--seeded ... --vendor fixtures/machines/seeded/alu.json` command it
   prints (`alu_command`, `alu_steps`): the world holds the later track's
   eighteenth group's arithmetic unit 8 bits wide at `run` and 5 bits wide at
   `tiled`, one over the other in air, each laid adding. It sets each to the
   sums, differences and bitwise answers of `ALU_SETTINGS` in turn and back
   to its rest, eleven settings in all, every lever of a setting a `--then
   use` with no wait between, reads every lamp the rule's own `settle` after,
   132 ticks at 8 bits and 108 at 5, and holds both whole at `last` as at
   `first`, so the seeded run is what asks the tiling's arithmetic of the
   game at a width no record holds. That those levers go in one tick is the
   driver's step loop (`Run.pump`), and the raw events of a development run
   on 2026-12-31 showed it; the vendored record does not, since a seeded
   record keeps no ticks (`seeded_record`), and no suite test holds it, only
   that the command puts no wait between two of them. That run took one
   launch, the server 5.5 s, and two before it took the server 5.9 and 6.9 s.
   The vendoring run that night, the command `--make-alu DIR` printed over a
   world made afresh in 11.9 s, `finish()` finding nothing and leaving nothing
   not judged, run as printed through the game lock, took one launch, the
   server 5.4 s and 6.00 s for the whole command, 4 boxes, 2 of them read only
   first and last, over the one region file it seeded and 96 steps after no
   puts, its 98 `--expect` and 4 `--same` holding, and wrote
   `fixtures/machines/seeded/alu.json`, 210,356 bytes, 113 events and 30
   snapshots, byte for byte what the development runs wrote, since nothing in
   it is chance. `tests/test_group18_seeded.py`, which makes the world once and
   judges the file, is 22 tests that took 16 to 24 s run alone over that
   evening's runs, where the group's design planned 4.
   Each `DIR` is a
   new directory, never a save.
3. Every test that names the old game beside a shipped verdict or a
   vendored record is made to name the new one; among them
   `tests/test_probe_machines.py`'s `PinTests`, the rules' `ShippedTests`
   (in `tests/test_lamp_switch.py`, `test_hopper_run.py`,
   `test_retractable_bridge.py` and `test_machine.py`),
   `tests/test_machine_proof.py`'s `ShippedEquivalentTests`,
   `tests/test_motion_runs.py`'s `MotionRigTests`, `BridgeRunTests` and
   `DoorRunTests`, `tests/test_item_runs.py`'s `ItemRunTests` and
   `SorterRunTests`, `tests/test_first_machines.py`, whose
   `ProofTests` and `WriteTests` hold both rules' samples at `run, 26.4.1`,
   `tests/test_group1_runs.py`'s `RecordTests`, which hold every record of
   the `sensors`, `lights` and `clocks` families to 26.4.1,
   `tests/test_group1_examples.py`, whose examples print `proof: run,
   26.4.1`, `tests/test_group2_runs.py`'s `RecordTests` and
   `Door3RuleRecordTests`, which hold every record of the `entrances`,
   `doors3` and `locks` families, and the 3x3 door's shipped verdicts, to
   26.4.1, `tests/test_group2_examples.py`, whose examples print
   `proof: run, 26.4.1` too, `tests/test_group3_runs.py`'s `RecordTests`,
   `TilingTests` and `TiledWriteTests`, which hold every record of the
   `smelters`, `canes` and `gourds` families, the five tilings and the
   four-unit samples to 26.4.1, `tests/test_group3_examples.py`, whose
   examples print `proof: run, 26.4.1` and, at four units, `proof: tiled,
   26.4.1`, `tests/test_group4_runs.py`'s `RecordTests`, `TilingTests` and
   `TiledTests`, which hold every record of the `flyers` and `displays`
   families, the six flyer tilings and the distance-8 samples to 26.4.1,
   `tests/test_bench_machine.py`'s `SeededFlyersTests`, and
   `tests/test_group4_examples.py`, whose flyer prints `proof: run, 26.4.1`
   at distance 3 and `proof: tiled, 26.4.1` at 8, and
   `tests/test_group5_runs.py`, which holds every record of the `jebs`,
   `vaults`, `paintings` and `bookkeys` families to 26.4.1, its
   `tests/test_group5_examples.py` and `test_group5_parts.py` beside it,
   and `tests/test_bench_machine.py`'s `SeededPassagesTests`, and
   `tests/test_group6_runs.py`, whose `RecordTests`, `TilingTests` and
   `SeededTests` hold every record of the `flipflops`, `memories`, `rams`
   and `adders` families, the toggle and latch tilings and the seeded
   memories to 26.4.1, and `tests/test_group6_examples.py`, whose examples
   print `proof: run, 26.4.1` and, for a row of four, `proof: tiled, 26.4.1`,
   and `tests/test_group7_runs.py`, whose `RecordTests`, `TilingTests`,
   `TiledTests` and `SeededTests` hold every record of the `lifts`,
   `doors4` and `bolts` families, the shaft's and the track's tilings, the
   lift of rise 8 and the bolt of length 20 and the seeded lifts to 26.4.1,
   and `tests/test_group7_examples.py`, whose examples print `proof: run,
   26.4.1` and, for the lift of rise 8 and the bolt of length 20, `proof:
   tiled, 26.4.1`, and `tests/test_group8_runs.py`, whose `RecordTests`,
   `TilingTests`, `TiledTests` and `SeededTests` hold every record of the
   `notes`, `shows` and `bamboos` families, the farm's tiling, the farms
   of 4, 5 and 6 units and the seeded shows to 26.4.1, and
   `tests/test_group8_examples.py`, whose examples print `proof: run,
   26.4.1`, `proof: static, 26.4.1` for a tune or a show not the sample's,
   and, for a farm of four, `proof: tiled, 26.4.1`, and
   `tests/test_group9_runs.py`, whose `RecordTests`, `TilingTests`,
   `TiledTests` and `SeededHarvestsTests` hold every record of the
   `droppers` and `harvesters` families, the lift's and the row's
   tilings, the lift of 5 units and the row of 6 and the seeded harvests
   to 26.4.1, and `tests/test_group9_examples.py`, whose examples print
   `proof: run, 26.4.1` and, for the lift of 5 units and the row of 6,
   `proof: tiled, 26.4.1`, and `tests/test_group10_runs.py`, whose
   `RecordTests`, `TilingTests`, `TiledTests` and `SeededStallsTests` hold
   every record of the `stations` and `halls` families, the station's and
   the librarian row's tilings, the station of 6 and the row of 5 and the
   seeded stalls to 26.4.1, and `tests/test_group10_examples.py`, whose
   examples print `proof: run, 26.4.1`, `proof: tiled, 26.4.1` for the
   station of 6 and the row of 5, and `proof: static, 26.4.1` for a hall of
   fletchers, and `tests/test_group11_runs.py`, which holds every record
   of the `unloads`, `stores` and `bombers` families, their three tilings
   -- the hall's one -- the station of 6, the hall of 5 kinds, the bomber
   at distance 7 and the seeded cargo to 26.4.1, and
   `tests/test_group11_examples.py`, whose examples print `proof: run,
   26.4.1` and, for the station of 4, a hall of four kinds and the bomber at
   distance 6, `proof: tiled, 26.4.1`, and `tests/test_group12_runs.py`,
   which holds every record of the `streams` and `bubbles` families, the
   capture of `captures`, the stream's and the lift's tilings, the stream
   of 4 and the lift of rise 6 and the seeded streams to 26.4.1, and
   `tests/test_group12_examples.py`, whose examples print `proof: run,
   26.4.1`, `proof: tiled, 26.4.1` for the stream of 4 and the lift of rise 6,
   and `proof: static, 26.4.1` for a stream on andesite, and
   `tests/test_group13_runs.py`, which holds every record of the
   `elevators` and `fields` families, the elevator's tiling, the elevator
   of rise 6, 8 and 32 and the seeded floods to 26.4.1, and
   `tests/test_group13_examples.py`, whose examples print `proof: run,
   26.4.1`, `proof: tiled, 26.4.1` for the elevator of rise 8, and `proof:
   static, 26.4.1` for a field on andesite, and
   `tests/test_group14_runs.py`, which holds every record of the
   `cookers`, `pens` and `shears` families, the staged table and the
   seeded herds to 26.4.1, and `tests/test_group14_examples.py`, whose
   examples print `proof: run, staged, 26.4.1` and `proof: run,
   26.4.1`, and `tests/test_group15_runs.py`, which holds every record of
   the `apiaries` and `timbers` families and the seeded grove to 26.4.1,
   and `tests/test_group15_examples.py`, whose examples print `proof: run,
   26.4.1`, and `tests/test_group16_runs.py`, which holds every record of
   the `grinders` and `towers` families, the grinder's sump, the staged
   table and the seeded dungeon to 26.4.1, and
   `tests/test_group16_examples.py`, whose examples print `proof: run,
   26.4.1`, `proof: run, staged, 26.4.1` and, for a grinder in another
   casing, `proof: static, 26.4.1`, and `tests/test_group17_runs.py`, which
   holds every record of the `ironworks` and `portals` families, the sluice
   and the race, the portal farm's tiling and the seeded foundry to 26.4.1,
   and `tests/test_group17_examples.py`, whose examples print `proof: run,
   26.4.1`, `proof: tiled, 26.4.1` for a portal 6 wide and, in another
   casing, `proof: static, 26.4.1`, and `tests/test_group18_runs.py`, which
   holds every record of the `alus` family, the unit's tiling and its proof
   at every width to 26.4.1, and `tests/test_group18_examples.py`, whose
   example prints `proof: run, 26.4.1`, `proof: tiled, 26.4.1` at 5 bits and,
   on andesite, `proof: static, 26.4.1`. The capture's own
   `captured.GAME` is made the new game's by `--family captures`, before
   any of these.
4. Until a release carries these, a machine in a world the new game saved
   is refused by the default `proof=`, in words that say so
   (`proof.refuse_proof`, reason `newer_world`): they name
   `proof='static'`, which builds it on the static checks alone, and these
   steps, and never suggest opening the world in the new game.

A change to `tools/gametest/Bench.java` with no game update -- H1 was the
first -- runs the same chain from the driver down, in this order: a
snapshot of every file's digest and `probe_machines.py --version <id>
--all --heap 24G --dry-run`; `probe_contents.py --version <id> --version
<each older game>`, whose entity answers name the driver's digest;
`probe_level.py --version <id> --older <each older game>`, whose fixture
names it; `probe_machines.py --version <id> --family captures`, whose
fixture names it, and which every run compiling a water rule asks first;
`probe_machines.py --version <id> --all --heap 24G`, in the
background; the seeded files the driver's change reaches made again by
the steps above (H1: `hopper_run`, `lifts` and `farms`); and the
snapshot compared with what moved. Between the second and the fourth, the
tests that hold every fixture to one driver are red by design. Before
that chain the change is proven by development runs that write nothing
here: H1's kit, `heaton-voxel-machines-notes/later/harness/pilot/`, lives
in the notes and not in this repository, and `tools/README.md` says what
each of its scripts asks. H1's own chain, run after the freeze by the
steward alone on 2026-12-14, took 01:18 to 10:36 (the dry run 28 s,
`probe_contents.py` 13 s, `probe_level.py` 35 s, `--all` 32,780 s in two
launches of 14,879.5 and 16,140.2 s) and wrote 37 files, then the three
seeded files were made again (5.8, 6.4 and 6.0 s of server), each as
committed; its acceptance is `accept.py` in the kit (`tools/README.md`,
"The cascade").

Behavior -- does a machine work -- is asked of the game itself:
`tools/game_harness.py` and `tools/gametest/Bench.java` run structures this
library writes in the game's own headless test server, which ships in the
client jar (`python tools/game_harness.py --version 26.4.1 --smoke` starts it in
about 4 seconds). Like the probes it is development tooling: the suite never
runs it, and what it finds is vendored as fixtures. "The game's test server
answers three ways wrong" below is what driving it cost.

The commands below name 26.4.1, the game every probe and every machine
family was last run at: every probe and `--family captures` on 2026-12-20,
every other family of the forty by the `--all` that ended on 2026-12-22,
and the thirteenth group's `--family elevators` and `fields`, first run
then, that night, and on 2026-12-23 `probe_contents.py` and `--family
captures` again and the fourteenth group's `--family pens`, `shears` and
`cookers`, first run then, and that night the fifteenth's `--family
apiaries` and `timbers`, and on 2026-12-24 `--family captures` again and the
sixteenth's `--family grinders` and `towers`, first run then, and on
2026-12-27 `--family captures` again and the seventeenth's `--family
ironworks` and `portals`, first run then, and on 2026-12-31 the eighteenth's
`--family alus`, first run then. At 26.4
every probe had run on 2026-12-10, and on 2026-12-14
`probe_block_shapes.py` and `probe_redstone.py --check` again,
`probe_contents.py`, `probe_level.py` and every family under H1's driver,
and `--family droppers` and `harvesters`; then for the tenth group
`probe_contents.py` on 2026-12-14, and `probe_redstone.py`,
`probe_level.py` and `--family stations` and `halls` on 2026-12-15; and
for the eleventh `probe_redstone.py`, `probe_level.py --check` and
`--family unloads`, `stores` and `bombers` on 2026-12-20, and for the
twelfth `--family captures`, `streams` and `bubbles` the same day. The
times beside them were measured at the game their dates ran: 26.3 up
to 2026-12-09, 26.4 from 2026-12-10 to the twelfth group's runs of
2026-12-20 -- the `--all` line's second and third, and the families the
seventh group and those after it first ran -- and 26.4.1 after them, the
`--all` line's last and the thirteenth to the eighteenth groups'.

```bash
python tools/probe_redstone.py --version 26.4.1                 # the signal model against the game, 35 s with --check and 35 s writing at seventeen sweeps (2026-12-09), 37 s with --check and 37 s writing at nineteen, at 26.4 (2026-12-11), 41 s with --check (2026-12-14), 37 s with --check at twenty-two (2026-12-14), 38 s writing and 40 s with --check after it (2026-12-15), 61 s with --check, 68 s writing and 79 s with --check after it at twenty-three (2026-12-20)
python tools/probe_level.py --version 26.4.1 --older 26.4 --older 26.3 --older 26.2 --check  # the level stage: motion and the re-ask, in the test server, 33 to 49 s, 35 s writing and 35 s with --check (2026-12-15), 81 s with --check (2026-12-20)
python tools/generate_item_registry.py --version 26.4.1 --also 26.4 --also 26.3 --also 26.2 --check  # the item registry against the game, ~12 s
python tools/probe_contents.py --version 26.4.1 --version 26.4 --version 26.3 --version 26.2 --check # what the game keeps of contents, ~10 s, 13 s at 82 cases (2026-12-11), 12 s writing and 13 s with --check at 60 entity cases (2026-12-14)
python tools/probe_machines.py --version 26.4.1 --family bench  # the bench's self-tests in the game, 303 and 344 s at 12 cases (2026-11-23), not timed whole since; 28 to 32 s with --quick at 31 cases (2026-11-29); 101 s with --quick and 432 s with --launches 1 at 104 cases, H1's pilot P-bench (2026-12-13, development runs), and 225 s with --launches 1, P-refreeze (2026-12-14)
python tools/probe_machines.py --version 26.4.1 --family motion # the piston rigs in the game, ~80 s with --quick; not yet timed whole
python tools/probe_machines.py --version 26.4.1 --family doors  # PistonDoor in the game, 844 s whole (2026-11-29), 79 s with --quick
python tools/probe_machines.py --version 26.4.1 --family sorters # ItemSorter in the game, 2,263 s whole (2026-11-29), 141 s with --quick
python tools/probe_machines.py --version 26.4.1 --family sensors # ObserverTap in the game, 71 s whole (2026-11-30), 14 s with --quick
python tools/probe_machines.py --version 26.4.1 --family lights  # NightLights and SwitchedLights in the game, 381 s whole (2026-11-30), 43 s with --quick
python tools/probe_machines.py --version 26.4.1 --family clocks  # RepeaterClock, HopperClock and DaylightClock in the game, 1,636 s whole (2026-11-30), 117 s with --quick
python tools/probe_machines.py --version 26.4.1 --family entrances # HatchEntrance and HiddenDoor in the game, 571 s whole (2026-11-30), 57 s with --quick
python tools/probe_machines.py --version 26.4.1 --family doors3  # PistonDoor3 in the game, 509 s whole (2026-11-30), 36 s with --quick
python tools/probe_machines.py --version 26.4.1 --family locks   # CombinationLock in the game, 238 s whole (2026-11-30), 33 s with --quick
python tools/probe_machines.py --version 26.4.1 --family smelters # SmelterArray in the game, 55 s whole (2026-12-01), 14 s with --quick
python tools/probe_machines.py --version 26.4.1 --family canes   # CaneFarm in the game, 1,136 and 1,089 s whole (2026-12-01), 75 s with --quick
python tools/probe_machines.py --version 26.4.1 --family gourds  # GourdFarm in the game, 1,915 s whole (2026-12-01), 97 s with --quick
python tools/probe_machines.py --version 26.4.1 --family flyers  # FlyingMachine in the game, 2,987 s whole (2026-12-01), 202 s with --quick
python tools/probe_machines.py --version 26.4.1 --family displays # SevenSegment in the game, 3,089 s whole (2026-12-02), 70 s with --quick
python tools/probe_machines.py --version 26.4.1 --family jebs    # JebDoor in the game, 395 s whole (2026-12-09), 32 s with --quick
python tools/probe_machines.py --version 26.4.1 --family vaults  # VaultDoor in the game, 429 s whole (2026-12-09), 32 s with --quick
python tools/probe_machines.py --version 26.4.1 --family paintings # PaintingDoor in the game, 35 s whole (2026-12-09), 9 s with --quick
python tools/probe_machines.py --version 26.4.1 --family bookkeys # BookKey's lamp and door in the game, 408 s whole (2026-12-09), 45 s with --quick
python tools/probe_machines.py --version 26.4.1 --family flipflops # TFlipFlop in the game, 40 s whole (2026-12-09), 9 s with --quick
python tools/probe_machines.py --version 26.4.1 --family memories # MemoryArray's toggle and latch rows in the game, 76 s whole (2026-12-09), 14 s with --quick
python tools/probe_machines.py --version 26.4.1 --family rams --heap 24G # Ram in the game, 5,595 s whole (2026-12-09), 91 and 94 s with --quick
python tools/probe_machines.py --version 26.4.1 --family adders --heap 24G # Calculator in the game, 5,439 s whole (2026-12-09), 90 and 93 s with --quick
python tools/probe_machines.py --version 26.4.1 --family lifts   # PistonElevator in the game, 1,168 s whole (2026-12-10), 54 s with --quick
python tools/probe_machines.py --version 26.4.1 --family doors4  # PistonDoor4 in the game, 598 s whole (2026-12-10), 32 s with --quick
python tools/probe_machines.py --version 26.4.1 --family bolts   # PistonBolt in the game, 1,088 s whole (2026-12-10), 63 s with --quick
python tools/probe_machines.py --version 26.4.1 --family notes   # NoteSequencer in the game, 41 s whole (2026-12-11), 10 s with --quick
python tools/probe_machines.py --version 26.4.1 --family shows   # FireworkShow in the game, 42 s whole (2026-12-11), 10 s with --quick
python tools/probe_machines.py --version 26.4.1 --family bamboos # BambooFarm in the game, 1,645 s whole (2026-12-11), 170 s with --launches 1 --repeats 1
python tools/probe_machines.py --version 26.4.1 --family droppers # DropperElevator in the game, 3,826 s whole (2026-12-14), 394 s with --launches 1 --repeats 1
python tools/probe_machines.py --version 26.4.1 --family harvesters # PistonHarvester in the game, 2,608 s whole (2026-12-14), 228 s with --launches 1 --repeats 1
python tools/probe_machines.py --version 26.4.1 --family stations # CartStation in the game, 101 s whole (2026-12-15), 52 s with --launches 1
python tools/probe_machines.py --version 26.4.1 --family halls   # TradingHall in the game, 189 s whole (2026-12-15), 97 s with --launches 1
python tools/probe_machines.py --version 26.4.1 --family unloads # UnloadStation in the game, 94 s whole (2026-12-20)
python tools/probe_machines.py --version 26.4.1 --family stores --heap 24G # StorageHall in the game, 1,684 s whole (2026-12-20)
python tools/probe_machines.py --version 26.4.1 --family bombers --heap 24G # Bomber in its obsidian shell in the game, each case alone in its batch, 900 s whole (2026-12-20)
python tools/probe_machines.py --version 26.4.1 --family captures # the water rules' sources settled by the game, writing the capture and captured.py, never proven.py; run alone, before --all and before streams, bubbles, cookers, grinders, ironworks or portals; 164.46 s whole, 24.30 s with --quick (2026-12-20), 122.11 s (2026-12-23), 129 s at 80 cases, 24 s with --quick (2026-12-24), 173 s at 112 cases (2026-12-27)
python tools/probe_machines.py --version 26.4.1 --family streams # ItemStream in the game, 58.11 s whole (2026-12-20), 20.99 s with --quick
python tools/probe_machines.py --version 26.4.1 --family bubbles # BubbleLift in the game, 54.09 s whole (2026-12-20), 31.48 s with --quick
python tools/probe_machines.py --version 26.4.1 --family elevators # BubbleElevator in the game, 58 s whole (2026-12-22), 12 s with --quick
python tools/probe_machines.py --version 26.4.1 --family fields --heap 24G # WaterHarvestField in the game, each case alone in its batch and its executions taking turns, 4,408 s whole (2026-12-22), 504 s with --launches 1 --repeats 1
python tools/probe_machines.py --version 26.4.1 --family pens   # CrammingPen in the game, 49.51 s whole (2026-12-23), 16.28 s with --quick
python tools/probe_machines.py --version 26.4.1 --family shears --heap 24G # ShearStation in the game, its stages at ten copies and gate 11, 385.13 s whole (2026-12-23), 31.74 s with --quick
python tools/probe_machines.py --version 26.4.1 --family cookers --heap 24G # ChickenCooker in the game, after --family captures holds its trough, its stages at ten copies and gate 11, 1,002.73 s whole (2026-12-23), 103.23 s with --launches 1 --repeats 1
python tools/probe_machines.py --version 26.4.1 --family apiaries # HoneyStation in the game, 298 s whole (2026-12-23), the server 24 s with --quick
python tools/probe_machines.py --version 26.4.1 --family timbers --heap 24G # TreeFarm in the game, trees grown at every class among its cases, 1,179 s whole (2026-12-23), 62 s with --quick
python tools/probe_machines.py --version 26.4.1 --family grinders # SpawnerGrinder in the game, after --family captures holds its sump, 179 s whole (2026-12-24), 25 s with --quick
python tools/probe_machines.py --version 26.4.1 --family towers --heap 24G # MobTower in the game, each case alone in its batch, its stages at ten copies and gate 11, 4,569 s whole at a load of 20 to 42 (2026-12-24), after 2,781 s refused by gate 11; 116 s with --quick
python tools/probe_machines.py --version 26.4.1 --family ironworks # IronFarm in the game, after --family captures holds its sluice, its nights each alone in its batch and its executions taking turns, 191 s whole (2026-12-27), 104 s with --launches 1
python tools/probe_machines.py --version 26.4.1 --family portals # PortalGoldFarm in the game, after --family captures holds its race, 186 s whole (2026-12-27), 91 s with --launches 1
python tools/probe_machines.py --version 26.4.1 --family alus    # Alu, the arithmetic unit, in the game, 109 s whole (2026-12-31), 53 and 62 s with --launches 1, 22 s with --quick
python tools/probe_machines.py --version 26.4.1 --all --heap 24G # every family once, 7,559 s at 813 cases (2026-12-01); 28,360 s at 1,421 cases, two launches of 13,601 and 14,759 s (2026-12-10); 32,780 s at 1,644 cases, two launches of 14,879.5 and 16,140.2 s, H1's (2026-12-14); 47,566 s at 2,012 cases, two launches of 23,230.6 and 20,305.0 s, at 26.4.1 (2026-12-21 to 22), after a first attempt of 64,244 s refused on its calibration (2026-12-20 to 21)
python tools/bench_machine.py <world> --box X0 Y0 Z0 X1 Y1 Z1 # a machine in a world, run in the game and compared
python tools/bench_machine.py --make-clocks DIR             # the lights and clocks written in a world; the --seeded command it prints works them in place, the server ~5 s (2026-11-30)
python tools/bench_machine.py --make-doors DIR              # the hatch, both piston doors and the lock written in a world; the --seeded command it prints works them in place, the server ~5 s (2026-11-30)
python tools/bench_machine.py --make-farms DIR              # the smelter array, the cane farm and the pumpkin farm written in a world; the --seeded command it prints feeds and grows them in place
python tools/bench_machine.py --make-flyers DIR             # two flying machines and the display written through a worksite's builder; the --seeded command it prints flies and counts them in place, the server ~4 s (2026-12-02)
python tools/bench_machine.py --make-passages DIR           # the fifth group's four doors and a wrong-page book key lamp written in a world; the --seeded command it prints presses, pulls and reads them in place, the server ~5 s (2026-12-09)
python tools/bench_machine.py --make-memories DIR           # the flip-flop, a latch row, the RAM and the calculator written in a world; the --seeded command it prints presses, sets and reads them in place, the server ~5 s (2026-12-09)
python tools/bench_machine.py --make-lifts DIR              # two piston elevators (rise 3 at run, rise 8 at tiled) and the 4x4 door written through the worksite seeded-lifts, no bolt; the --seeded command it prints presses, pulls and reads them in place, the server ~5 s (2026-12-10)
python tools/bench_machine.py --make-shows DIR              # the note sequencer, the firework show and a bamboo farm of three written in a world; the --seeded command it prints pulls, grows, cuts and reads them in place, 41 steps, the server 5.5 and 6.1 s in two development runs (2026-12-11)
python tools/bench_machine.py --make-harvests DIR           # two dropper elevators (2 units at run, 5 at tiled) and two piston harvesters (3 plants at run, 6 at tiled) written in a world; the --seeded command it prints feeds, lifts, cuts and counts them in place, 32 steps, the server 6.0 s in a development run and 5.2 s vendoring (2026-12-14)
python tools/bench_machine.py --make-stalls DIR             # two cart stations (3 units at run, 6 at tiled), the trading hall of the twelve and a librarian row of 5 (tiled) written in a world; the --seeded command it prints presses, waits and asks where each cart and villager stands (--entity-at, --mover, --same-blocks), 13 steps, the server 5.4 s in a development run and 5.3 s vendoring (2026-12-15)
python tools/bench_machine.py --make-cargo DIR              # two unload stations (3 units at run, 6 at tiled) and two storage halls (3 kinds at run, 5 at tiled) written in a world, no bomber; the --seeded command it prints presses, waits and counts each chest, filter and gate, and asks each cart home resting and empty (--emptied), 12 steps, the server 5.2 s vendoring (2026-12-20)
python tools/bench_machine.py --make-streams DIR            # two item streams (3 units at run, 5 at tiled) and two bubble lifts (rise 3 at run, rise 8 at tiled) written in a world; the --seeded command it prints feeds each 16 iron ingots by --then drop and counts each chest and hopper its wait after, 12 steps
python tools/bench_machine.py --make-floods DIR             # a water harvest field in wheat (run) and two bubble elevators (rise 3 at run, rise 8 at tiled) written in a world; the --seeded command it prints pulls the field's lever four times and reads its chest 3,200 ticks on, and rides each elevator by --then spawn, --entity-in and --then discard, 25 steps, the server 5.4 s vendoring (2026-12-22)
python tools/bench_machine.py --make-herds DIR              # the chicken cooker and the shear station (run, staged) and the cramming pen (run) written in a world, no animal; the --seeded command it prints feeds and cooks, stocks the pen with 25 cows and counts 24 (--entities-in), and shears a sheep by placing its turf (--then place), every wait held to the slowest copy of its vendored measure
python tools/bench_machine.py --make-grove DIR              # the honey station and the tree farm written in a world, both at run, no bee; the --seeded command it prints fills the hive twice by placing it at level 5 (--then place, a beehive only where one stands) and counts 3 and then 6 honeycomb, and grows two birches and reads each trunk in the rack, 13 steps, the server 6.6 s in two development runs and 5.6 s vendoring (2026-12-23)
python tools/bench_machine.py --make-dungeon DIR            # the mob tower (run, staged) and, in stone round a zombie's spawner the maker sets, the spawner grinder (run) written in a world, no monster; the --seeded command it prints spawns eight zombies on the tower's platforms, uses its lever and reads it flooded, then dry, empty of zombies and with their flesh in its chest, and drops six down the grinder and counts 6 to 24 in its window (--entities-in), 24 steps, the server 12.1 to 14.1 s in three development runs and 6.4 s vendoring (2026-12-24)
python tools/bench_machine.py --make-foundry DIR            # the iron farm (run) and two portal gold farms (3 wide at run, 6 at tiled) written in a world, no mob; the --seeded command it prints spawns the iron farm's zombie and three villagers, keeps two nights and days by --then time, asks for the four and their iron at the read iron_kept and discards them, then walks twelve piglins out of each portal to their deaths and counts the nuggets at the read gold_fallen, 41 steps and a last wait of 6,040 ticks, the server 22.2 to 25.6 s in six development runs and 27.9 s vendoring (2026-12-27)
python tools/bench_machine.py --make-alu DIR                # the arithmetic unit 8 bits wide (run) and 5 (tiled) written in a world, each laid adding, ~12 s; the --seeded command it prints sets each to sums, differences and bitwise answers and back, every lever of a setting with no wait between, and reads every lamp the rule's settle after, 11 settings, 96 steps, the server 5.5, 5.9 and 6.9 s in three development runs and 5.4 s vendoring (2026-12-31)
```

Every tool that starts the game refuses, before its JVM starts, where the
launcher lacks a library the version's manifest names -- `library missing
from the launcher: <path>`. The launcher can rewrite a manifest without
fetching what it newly names until that version is next started from it:
on 2026-11-27 it rewrote 26.2's to name a font library it had not fetched,
the jar unchanged, and from then every run naming 26.2 refused, the two
`--check` runs above among them. Start that version once from the
launcher; nothing here downloads (`tools/README.md`).

`tools/probe_machines.py` vendors what the game does with a machine. It
compiles each case -- the harness's own self-tests (`--family bench`), the
part rigs of `craft.build.machines.rigs` (`--family parts`), a catalog
rule's samples in all eight turns and hands (`--rule LampSwitch`, `--rule
HopperRun`, `--rule RetractableBridge`, `--rule ItemSorter`, `--rule
PistonDoor`, `--rule ObserverTap`, `--rule NightLights`, `--rule
SwitchedLights`, `--rule RepeaterClock`, `--rule HopperClock`, `--rule
DaylightClock`, `--rule HatchEntrance`, `--rule HiddenDoor`, `--rule
PistonDoor3`, `--rule CombinationLock`, `--rule SmelterArray`, `--rule
CaneFarm`, `--rule GourdFarm`, `--rule FlyingMachine`, `--rule
SevenSegment`, `--rule JebDoor`, `--rule VaultDoor`, `--rule
PaintingDoor`, `--rule BookKey`, `--rule TFlipFlop`, `--rule
MemoryArray`, `--rule Ram`, `--rule Calculator`, `--rule
PistonElevator`, `--rule PistonDoor4`, `--rule PistonBolt`, `--rule
NoteSequencer`, `--rule FireworkShow`, `--rule BambooFarm`, `--rule
DropperElevator`, `--rule PistonHarvester`, `--rule CartStation`,
`--rule TradingHall`, `--rule UnloadStation`, `--rule StorageHall`,
`--rule Bomber`, `--rule ItemStream`, `--rule BubbleLift`, `--rule
BubbleElevator`, `--rule WaterHarvestField`, `--rule ChickenCooker`,
`--rule CrammingPen`, `--rule ShearStation`, `--rule HoneyStation`,
`--rule TreeFarm`, `--rule SpawnerGrinder`, `--rule MobTower`, `--rule
IronFarm`, `--rule PortalGoldFarm`, `--rule Alu`, or a catalog
family by `--family`), the piston rigs of
`rigs.motion_cases()` (`--family motion`), and with `--all` every family
-- and runs them in the driver's copies
mode, protocol 2: each
case a token test whose copies the driver places itself at positions
planned before the launch, a layout holding dust or a piston at all 256
hash classes and 16 seamed residues an execution and any other once, five
repeats in each of two launches, every copy's trace judged against its
scenario. Eleven gates hold the run -- the harness's report, each copy's
placement and hash, each case's expected verdict (a twin that held in any
copy stops it, and a motion twin whose first failure is not the one
`rigs.MOTION_TWIN_FAILS` names), the readiness calibration, a committed
case of the same game moving, one game, driver and protocol across the
fixtures, the composed table read back and held to the word scan, and the
motion model replayed between each two poses the game left and held to
what it moved, to `rigs.MOTION_TRAVELS` and `MOTION_HELD` and to a rule's
declared strokes, and at a flight pose -- a pose named for a flight the
circuit declares -- the declared flight replayed by `motion.flight` over
the pose before (8.11), the run ending `gate 8: <n> travels of <m> cases
replayed, <k> still poses with none`, with `<f> flights, ` before the last
count where it replayed one -- containment, gate 9 (below), and, over the
family `captures` alone, gate 10, each capture one trace whose water the
layout's sources made, tiled and turned as the table says, the run ending
`gate 10: <n> captures, <u> units`, and, since the later track's
fourteenth group, gate 11, each staged frame's stages all passing and its
signal cases each passing with one trace, the run ending `gate 11: <n>
staged frames, <s> stages` -- and only when all
hold does it write the family fixtures under `fixtures/machines/` and, last,
`proven.py` -- or, for `--family captures`, the capture fixture under
`fixtures/machines/captured/` and, last, `captured.py`, and neither a family
fixture nor `proven.py`. `--quick`, `--dry-run` and fewer launches, repeats or seams
(`--seams` below 16, which would narrow every positional verdict it wrote)
are development runs and write nothing, and a layout whose hoppers act on
one container in the order the game ticks block entities, which no hash
class covers, is refused outside the bench, a tap excepted (the sorter's
stream hoppers, `scenario.ticker_ordered`). `tools/probe_redstone.py` asks
the game's own redstone code what `craft.redstone` answers, with no server,
over a `Level` that answers a case's blocks from a grid, the block entities
the game's own `loadStatic` makes from the case's tiles and every entity
query with none, recorded as `+saw:` where it was asked, and refuses the
run on any other read, and writes `fixtures/redstone.json` only when every
answer agrees (`--check` writes nothing). `tools/bench_machine.py` runs a
machine that stands in a world -- a session's own layout, a rule in another
casing -- in the test server, compares what the game did with what the
signal model says -- holding gates 8 and 9 as the probe does, so a fault
of either refuses `--record`, gate 9 since the later track's eleventh
group -- and with `--record` writes a verdict file
`Builder(verdicts=)` reads; its `--make-seeded DIR [--away]` and
`--make-slices DIR` make the worlds the seeded files are vendored from
(`--then`, `--expect` and `--same` asking the slices of the game, and
`--holds-between` a count that is chance, held to a range, and
`--entity-at`, `--mover` and `--same-blocks` where an entity stands,
and `--emptied` a container cart come home emptied, and `--then drop`
an item entity set down at a cell, with `--make-streams`);
`tools/probe_level.py` asks the game's own piston code what `craft.motion`
answers, over the grid and inside the test server, and writes
`fixtures/level_stage.json`; `tools/probe_contents.py` and
`tools/generate_item_registry.py` read the game's block entities, entities
and item registries. `tools/README.md` has each, and the times each run
measured.

**What the driver can do since H1.** The harness change H1 (designed
2026-12-13 in the notes' `later/harness/DESIGN.md` and piloted that day;
its driver frozen on 2026-12-14 at sha256 `65a6f7373fb8...`, which
the notes' `later/harness/FREEZE.txt` names in full and every fixture
names)
gave `tools/gametest/Bench.java` what tranches B to E of the catalog
need, and its first rule, **rule 2**, is that none of it runs for a case
that does not ask: every committed case's input, test instance,
environment and structure is what it was, and the pristine statements run
for it. An input asks through four plan fields (`game_harness.PLAN_FIELDS`):
`entities` (keys, the entity ops, the escape guard and the end sweep),
`reach` (0 to 192: how far past its box a step may name cells, `min(reach,
4)` down, the copy's *claim*, whose chunks are forced with it), `explosive`
(which needs `entities`) and `clock`. Twelve ops are new -- `spawn`,
`count`, `discard`, `hurt`, `use_item`, `ride`, `effect`, `player`,
`raid`, `place`, `biome` and `structure`; `RESERVED_OPS` is empty -- with
fields on the old ones: entity and clock conditions, ranges, a keyed
entity's items, entity snapshots and samples with a villager's live brain,
`still {entities}`, five reads (`player`, `raid`, `mobs`, `biome`,
`fluid`) and a `window` counted from the step or the stimulus; every tick
bound is `MAX_TICKS`, 240,000, where it was 72,000, and protocol 1 gained
`spawn_abs`, `discard_abs` and `hurt_abs`. An op or field named without
its plan field is refused before placement. **Escapes are discarded**: a
keyed entity found outside its claim is discarded where it stands, with
its riders, and listed under `escaped`; at the end the sweep discards
every entity but a player in the claim (`swept.keyed`, `swept.fresh`),
under a reach every entity in the copy's forced chunks outside it
(`swept.strays`), and every keyed entity still alive anywhere, and
`swept.alive`, each key looked up again, must be 0; a container entity is
emptied before it is discarded, and what a discard makes is counted under
`swept.made`. Under `explosive` a fuse guard takes any primed TNT in a
claim at fuse 10. **Executions take turns** under `clock`: a case's five
repeats start in one batch, and a later one's step-0 `time` would rewind
the day under the earlier ones, so each waits before placement until the
one before has ended (`Copies.TURNS`, the wait recorded as
`await.turn_waited` and never charged to the 300 s await, the turn handed
on in a `finally`).

Scenario format 5 is the steps of it: `Spawn`, `Present`, `Entities`,
`Follow`, `Discard`, `Stand`, `Hurt`, `UseItem`, `Ride`, `Effect`,
`Raid`, `Place`, `Biome`, `Structure`, `AwaitClock` and `Read`, and a
scenario's `Plan` -- `environment`, `dimension`, `reach`, `explosive`,
`leaves` (entity types the sweep may find arrived) and `trips` (the
containment findings a case is built to meet) -- digested only where it
is not the default, so no committed scenario's digest moved (API.md,
"Format 5"). **The environments by name** (`game_harness.ENVIRONMENTS`):
`bench`, as every case before ran; `night_spawn` and `noon_spawn`, mobs
and monsters spawning at 18000 and 6000; `turning`, time advancing from
12000; `ticking`, `random_tick_speed` 3; and `no_conversion`, two water
sources making no third; each, and each dimension, in batches of its own.

**The batch rules, and why.** A batch's cases all stand a player or none
does, and at most 16 players stand in one: `Mob.checkDespawn` (javap 26.4)
runs every tick for every mob, `NoAI` or not, does nothing with no player
in the level, and with one anywhere discards at once a monster that is not
persistent where the nearest player is more than 128 off -- and the
copies of different cases stand 128 apart and more, so a plain zombie
would live or die by which cases shared its batch. A turning case, an
explosive case and a case that fills a biome past its box each stand
alone in a batch, as a clock-setting case always did. Reaches space the
copies, and claims or forced chunks shared across copies are refused
before any launch. The probe also refuses an unplanned explosive, a charge
not walled in obsidian on all six faces of its box, a monster stored
without `PersistenceRequired` in a playerless case, and a clock case whose
serial ticks pass 500,000; and a case with a `Spawn`, `Stand`, `Raid`,
`Structure` or range, or in an environment that spawns, turns or ticks,
is judged on its assertions, its trace free on a rerun.

**Gate 9, containment.** Each copy's trips -- `escaped` (an escape, or
any stray), `fuse_guard`, `biome: <error>`, `raid: <error>` (reserved; no
event of this driver writes one) and `left: <type>` for a type the sweep
found arrive that `plan.leaves` does not name -- must be exactly the
case's `plan.trips` for a case that plans entities, while a case with
none that trips fails by the trip itself, its verdict's to say; a planned
copy must have recorded its sweep with
`swept.alive` 0 and nothing under `swept.made`; and, **the standing
rule-2 clause, held in every run of every family**, a case that names no
plan field must carry no `keys`, `swept` or `escaped` and no event of a
new op, so any H1 statement reaching a committed case fails the run that
met it. A run that judged a planned case ends `gate 9: <n> cases
contained, <t> tripped as built`.

**The bench family's new cases.** `tools/bench_cases.py` builds 71 more
self-tests, 38 rules and 33 twins, beside the committed 33: 104 in all,
each holding one thing H1 added -- keys and snapshots, ranges, a growth's
`until` props, spawns and a villager's brain, a TNT discarded and the
fuse guard, the duplicator stroked at every class, a player near a
spawner and hurting, using, riding and given an effect, a raid, a placed
block and fluid, `no_conversion`, biomes, the nether, night spawning, a
turning clock and a clock wait, a 100,000-tick wait, a fortress start, and
`bench.mob_alone`, whose twin stands a player 140 off and loses its
zombie, which holds the batch rule -- and `bench.format4_entities`, a
format-4 case whose rocket the sweep must never see, gate 9's rule-2
clause in every run. `tools/README.md` lists them.

**The pilot.** Before the freeze the change was proven by development
runs that wrote nothing here, from a kit kept in the notes,
`heaton-voxel-machines-notes/later/harness/pilot/` (`run_pilot.py`,
`inputs.py`, `census.py`, `ab.py`, `seeded.py`, `hashes.py`, `accept.py`,
and the cases it builds), never in this repository; `tools/README.md` has
each script and each run, P-x8, P-bench, P-rule2, P-turns, P-abs, P-spike
and P-yield, all on 2026-12-13, and P-refreeze and P-final on 2026-12-14. They did not all run one driver: by the
first twelve hex digits of `Bench.java`'s sha256, P-x8 ran `b685f18fadc9`;
P-bench, P-rule2, P-turns and P-abs `4f303fd5fb45`, before the end sweep
gained `swept.strays` and `swept.made` and before `bench.raid`'s reach
became 110 (`bench_cases.RAID_REACH`); and P-spike's last attempt and
P-yield `623082b50a40`. So on 2026-12-14 the refreeze ran the bench
launch, `inputs.py` and the rule-2 A/B again on `623082b50a40`
(P-refreeze, development runs): all 104 bench cases gave their expected
verdict in one launch, its server 211.1 s, 32 batches and 30,999 chunks, with
`gate 9: 47 cases contained, 2 tripped as built`; `inputs.py` found
`1573 committed cases: 0 differ`, literally and beyond position and batch
ordinal, 71 new; `ab.py`, the pristine driver run twice beside the new one
over the eight families P-rule2 named, found `0 paths differ beyond
chance` and `0 record fields moved` in each; and `hashes.py --against`
found 0 guarded files moved. The checkout's driver was edited once more
after those runs, at 00:53 that day: it is `65a6f7373fb8` now, and it
differs from `623082b50a40` in 16 lines, every one a `//` comment, the
stimulus comment near line 1392 (replaying over the driver before it the
edit that made `623082b50a40` gives that digest byte for byte, and its
diff against the checkout is those 16 lines), so the code
is the code P-refreeze ran, and `65a6f7373fb8` is the digest to be frozen.
The final review's development runs that day ran on it (P-final): the
bench launch, its server 213.1 s, every case its expected verdict and gate 9 as
P-refreeze's; X8 (c)'s four bomber cases 272 of 272 each; P-turns at
`--repeats 5` as before; and the three seeded files `lifts` and `farms`
byte for byte, `hopper_run` with 4 UUIDs masked, as P-abs found them.
From the freeze on nobody edits `Bench.java`, its comments included: any
byte moves the digest every fixture names. What the cascade wrote, on
2026-12-14: `fixtures/machines/bench.json` 518,917 bytes, 104 records;
`proven.py` 1,102,833 bytes, 1,564 verdicts over 437 layouts, as the
design expected from 1,644 cases, `PLAYED` 21 entries and `CLASSES` and
`TILINGS` as they were; `--all` 32,780 s; and the suite 8,526 tests,
411 more than 8,115. Every one of the 1,573 committed records kept
its verdict, measures and digests; its acceptance found five fields it had
not been told to expect, which the owner then accepted: four NightLights
twins' `wake_changes` at midnight, chance as on 2026-12-01, and `PLAYED`
gaining nether wart's `age` from `bench.grow_until_state`.

`fixtures/conformance/` is the language-neutral corpus ports verify against
(see [PORTING.md](PORTING.md)). `tests/test_conformance.py` regenerates it
every run and fails on drift; after a deliberate behavior change, rerun
`python fixtures/make_conformance.py` and commit the diff — never edit the
corpus by hand.

The C# port lives in `csharp/` and is **complete**: it is the deterministic
tier, whole — nbt, blocks, world, connect, place, schem. `heaton_voxel.craft`
and the CLIs are outside it by definition, not omission (PORTING.md states
the policy). Verify it with `dotnet run --project
csharp/HeatonVoxel.Conformance`, which checks every corpus artifact and
exits nonzero on failure. The twins workflow: Python changes first, corpus
regenerated, then the C# diff — never the reverse.

**The Unity app lives in a repo of its own** (split out 2026-11-08) and takes
the C# as a Release build of `HeatonVoxel.dll` (netstandard2.1), built from
a checkout of this repo once the conformance suite passes -- never as copied
source. So nothing here reads or writes the app: no tool writes into it and
no test reads it. What it depends on is the DLL's public surface and, for
its generated palettes and block list, the craft names `DownstreamApiTests`
lists; change either on purpose, and say so in the commit.

**Analyze with the library, not scratch scripts.** The utilities exist
because ad-hoc versions kept being rewritten: `save.surface_y(x, z)` for
ground level, `save.histogram(c1, c2)` for what-is-here,
`save.find_blocks(c1, c2, "_door", match="suffix")` for where-is-it (it
prunes on the section palette, so it is a fraction of the cost of a loop),
`save.entities_in(c1, c2, ids="villager")` for who-is-here,
`dim.chunk_status()` for generation stage, `craft.survey` /
`craft.walk_surface` for the whole "what is actually on this ground"
question, and `craft.water_body` for "where is this lake, all of it" --
the five hand floods in `tools/` each answered a piece of it. One-command
pictures via
`python -m heaton_voxel render <world> --area X0 Z0 X1 Z1` (top-down),
`--plan Y X0 Z0 X1 Z1` (floor plan — where the doors and the gaps in a wall
are) or `--slice x AT Z0 Z1 Y0 Y1` (cutaway — shows dungeons/interiors).
After editing blocks: `save.reset_lighting(c1, c2)` before `save()`, or
torches light only themselves.

**Surveying by hand gets the same three things wrong.** A top-down render
draws the roof, so a floor plan is the picture that finds a door — the
stadium's only entrance took six probing rounds to find with area maps and
one `--plan 69` to see. `surface_y` lands *under* snow and *on* water: no
motion-blocking map counts a snow layer, so the default map never sees
snow at all, while `WORLD_SURFACE` lands on the snow, the leaves and the
torch. A hand-rolled "what
am I standing on" misses the snow on one map and reports it as terrain on
the other; `craft.walk_surface` reads the snow from the cell above the
ground, steps through water (kelp and seagrass included) to the bed,
reports both separately, and answers the same from the game's maps as
from the blocks. And an opening-finder that filters out all-solid and
all-air columns hides the very thing it is looking for.

## Things that have already cost time

The lessons below came out of real builds in Jeff's own saves, and they cite
the scripts that made them. Only the ones the tests pin craft to are in
`tools/` here (`tools/README.md` lists them); a script named below that is
not there was a one-off world build, kept in a private archive.

The machine lessons cite their game runs as they were made, at 26.3. Every
machine family was run again at 26.4 on 2026-12-10, each verdict, measure
and digest coming out as it was but for its game, its seamed residues and
its chance fields, and the seeded files were made again from
`fixtures/v26_4/`, six byte for byte and four differing only in the entity
UUIDs a paste mints. Every family was run again at 26.4.1 by the `--all`
that ended on 2026-12-22, each verdict, measure and digest as it was at
26.4 but for its game, its seamed residues and its chance fields.

**The worlds are live.** Jeff plays these saves while work is in progress.
Region files change under you mid-read, and a torn read looks like corruption.
Call `nbt.world_is_open()` before writing; `save()` already refuses by default.
Tests snapshot the fixture rather than reading a live save for this reason.

**Visiting old chunks in-game converts them, permanently and one-way.** Loading
a pre-1.18 chunk makes Minecraft run its DataFixerUpper and re-save at the
current version. Do not suggest this casually as a "fix" — it rewrites the
player's archive. It also grafts a new deepslate underworld below y=0 on
chunks that predate 1.18.

**So a world is mostly the version it was made in, and a blank view is a
read error nobody shows.** The game upgrades a chunk only when it loads it,
never a whole world, so a map downloaded from an older version stays that
version wherever nobody has stood: Greenfield v0.5.4, opened in 26.3, held
281,996 of its 296,000 overworld chunks as 1.17.1 saved them (DataVersion
2730, read 2026-10-23), and only the 14,000 round its spawn as 26.3. The
library refused every 1.17 chunk then, and the app draws a chunk it cannot
read as nothing -- by design, since a popup per chunk while flying would be
unusable -- so the city simply was not there. That is why 1.17 is read now
(hard rule 2). The same day the app showed nothing even near spawn, because
the build being run predated the 26.3 codec and every read of a 26.3
chunk failed in `BlockStateCodec.Decode`: 3,555 `InvalidCastException`s in
the app's log, and nothing on screen. When a viewer built on the library
draws nothing, read its log before reading the world, and check the
library build it carries against the library's.
Greenfield's surface maps are also stale in places -- `WORLD_SURFACE` one
above grass whose cover its makers cleared -- and the game's own upgrade
keeps them as they are, so a map that disagrees with the blocks is not by
itself a misread.

**`assertEqual` on large sequences.** Comparing two differing 4096-element
lists spends *minutes* building a diff nobody reads — it once looked exactly
like a hang. `test_examples.py` and `test_blocks.py` have an
`assertSequencesEqual` helper that reports the first mismatch instead. Use it.

**`pgrep -f "foo.py"` matches its own wait-loop.** `until ! pgrep -f "x.py"; do
sleep; done` never exits, because the loop's own command line contains the
pattern. Use `pgrep -f "[x]"` or check differently.

**NBT longs are signed.** `>>` sign-extends, so a field read across a long
boundary picks up phantom 1 bits that survive an `|=`. Mask to the bits the
word actually holds. This was a real bug, found only because the test data
happened to contain negative longs.

**Flooring, not truncating.** Chunk and region indices come from `>>` and `&`
(or `//` and `%` — both floor in Python). Never `int(x / 16)`, which truncates
toward zero and lands a block at x=-1 in chunk 0 instead of chunk -1.

**Set iteration order reaching the bytes.** A state enters a section's
palette the first time it is written, so *the order a sweep writes cells is
the order of the palette*, which is the chunk's bytes. `place_block` once
ordered its re-derivation sweep by height alone (`sorted(touched, key=-y)`
over a **set**), leaving same-height cells in set order: identical builds
encoded differently. Any sweep that writes must have a total order. Found
only because the C# port's byte digests disagreed while every block state
matched.

**Caches that short-circuit side effects.** A color cache once skipped the
"unmapped block" counter, making every unknown block report a count of 1.
If a cached function also records something, record before the cache check.

**A path that never matches looks exactly like a default.** `world_border()`
read `<save>/data/minecraft/world_border.dat` for months. No Minecraft version
has ever written that file: the border belongs to a *dimension*, and the game
keeps one per dimension at
`dimensions/minecraft/<dim>/data/minecraft/world_border.dat`. The read missed
every time, fell through to "no file means the default border", and reported
`stored=False` and walls at +/-29,999,984 for every real save ever passed to
it. Nothing raised. The Unity app drew `BorderWall` 16 blocks inside
JeffWorld's actual wall and nobody could have noticed from the code.

Three things kept it alive, and each is the general lesson. The docstring
asserted a premise nobody checked -- "the game only writes the file once the
border differs from its defaults" -- which is false; it writes them
unconditionally from a world's first save. The commit said the rule was
"proven against three 26.2 saves", but what those saves proved was that the
file is *not at the path the code looks in*. And the conformance corpus wrote
its test file to the path the library expected, so both twins agreed -- on the
wrong path. **A vector that passes before and after a fix proves nothing**;
make it write where the game writes, and check it fails against the old code.

The border is also the one entry in the game's own
`LevelDatToSavedDataFileFix` that goes to a dimension while weather, clocks and
game rules go world-wide -- which is how it got filed under the same top-level
table by analogy. When a settings file's home is in question, `26.2.jar` ships
unobfuscated and the `net/minecraft/util/filefix/` classes answer it outright.

**A section of light is not a section of world.** The game stores light one
section past each end of the world, so a chunk can hold a section at Y=-5
or Y=20 with light and no `block_states`. `Blocks.min_y` was
`min(sections) * 16`, so such a chunk said -80: every heightmap read in it
came out 16 low, and `rebuild_heightmaps` wrote maps the game, counting
from `yPos * 16`, reads 16 high. Both twins agreed, and `modern.json` pinned
the wrong bytes, since it rebuilds exactly such a chunk. It surfaced when a
block walk using the game's own heightmap predicate matched every stored
map in the fixtures except one chunk, off by exactly 16 in every column.
The top was the same: a Y=20 light section made `max_y` 335, so
`place_block`'s atomic pre-check let a door on y=319 write its lower half.
Now `min_y` is `yPos * 16` and `max_y` the top of the highest section
carrying blocks, and the corpus reads that chunk's maps before any edit.
The range is also what `get` and `set` answer to: a cell in a light
section is outside the chunk, as it is in every chunk that stores none,
rather than air in the few that do -- which had `unfreeze` reporting ice
on the world's floor as water left floating over air.

In JeffWorld's four central regions 75 of 4,096 chunks store the lower
section (35 the upper), and 11 carried a rebuilt `WORLD_SURFACE` the
game read about 16 above the real top in every column (13 to 24 on the
2026-10-20 copies, nearly all 15 to 17, building since having moved tops
under the stale maps): (-12, -8), (-1, 4), (-1, 5), (-1, 6), (-3, 16),
(-3, 17), (-11, 19), (-10, 19), (-12, 20), (-11, 20) and (-10, 20). The
three at x=-1 are the granite plaza's "stale strips at y47/48": the
library was reading the game's correct map 16 low, and the rebuild that
"healed" them wrote the error into the world. (-1, 6) had been re-saved
without its light section, so a scan of only the chunks that store one
misses it -- the chunk list, not a scan, is what the repair worked from.
They were **repaired 2026-10-22** under the worksite `heightmap-repair`,
with Jeff's go-ahead, the world backed up and closed: a
`rebuild_heightmaps` over the eleven with the fixed library, after which
every column of them reads 0 off, in memory and again from disk
(`tools/jeffworld_repairs_2026_10_22.py`, historical, beside the two
other repairs it made that day).

**A spelling sweep is four words away from breaking the build.** Making the
repo American took 1,298 substitutions across 174 files and three passes,
because each of the first two lists was too narrow. One of them ran a
case-insensitive `behaviour -> behavior` across the Unity project, which
renames `MonoBehaviour` in 25 files and stops everything compiling. Hold
engine and framework type names out by name -- `MonoBehaviour`,
`StateMachineBehaviour`, `PlayableBehaviour`.

Four ordinary words merely *contain* a British-looking run: chec**kerb**oard,
**optimis**tic, **realis**tic (and realism), and Enti**tyRe**gions. A
substitution that has not been told about them writes `checcurboard`. And a
sweep over `.py/.cs/.md` silently misses `.shader`, `.csproj` and
`package.json`; the two shaders each had a `colour` field, and **only a
player build compiles a shader** -- every batchmode harness passes without
looking at one.

The conformance corpus is the twinned part. `derived_states.json` keyed its
expectations `"neighbours"`, `fixtures/make_conformance.py` wrote it and
`HeatonVoxel.Conformance/Program.cs` read it back, so Python, the regenerated
corpus and the C# reader move in one commit or the twins disagree.

**Partly-generated chunks have no heightmap.** Chunks stopped at
`structure_starts` or `biomes` have no surface. Scanning for one is ~90x slower
than a heightmap lookup and produces terrain that does not exist. Skip them.
Nor build in one: the game generates over whatever is written into a chunk
it has not finished, and a `level_pad` over a `features` chunk once wrote
225 blocks there without complaint, while one running into a missing chunk
wrote 36 before it found out. Every `Builder` writer now plans its whole
call and hands it to `_commit`, which checks every chunk and height the plan
reaches before the first write and refuses it whole, as `set`, `place` and
`fill` check their own cells -- for a placement, the neighbors it settles
as well, since a fence placed at a chunk border rewrites the fence across
it.

**A stair is a rule, not a pile of blocks.** Continuing a spiral stair
somebody built by hand means writing hundreds of blocks from a pattern
inferred out of a handful, and a misread pattern prints itself all the way
up the tower before anyone sees it. `SpiralStair.read` derives the rule and
then **replays it over every level already standing**, refusing unless it
reproduces them exactly — that check is the tool, the writing is the easy
part. Two more things it knows that surveying by hand does not: a run that
stops mid-level (stair placed, treads not) is *unfinished*, not a different
pattern, so continuing must pick up **inside** that level rather than above
it; and a shaft carved level with its top step leaves that step a ceiling,
which no top-down render will ever show you.

**A build you saved is drift, so `Worksite.open` is never the way back.**
The resume guard compares file digests, and from those alone a build you
meant is indistinguishable from a week of Jeff's play on the same regions
— so once `save()` has run, reopening the worksite refuses, and
`resnapshot=True` would rebase the baseline onto the build you wanted
undone. Undoing from a later session is `Worksite.rollback(world, name)`,
which reads the manifest and reinstates the snapshot without `open()` in
the path. It returns a receipt and never a worksite, on purpose: nothing
should go on to build against a baseline it has just reverted. `restore()`
is still the in-session call, and both now refuse a snapshot whose own
bytes have rotted — writing corruption over a world is worse than the
build it was undoing. The same refusal is why the session that builds is
the one that checks: `site.diff(c1, c2, save=MinecraftSave.load(world))`
right after `save()` is what reached the disk, block by block against the
snapshot, and a later session cannot open the worksite to ask. Look
first with `python -m heaton_voxel worksite rollback <world> <name>`: it
names every file the undo would move, the other worksites whose builds
go back with it, and the files written since acceptance. Those others
are every *later* worksite over the same files and every earlier one not
accepted before the snapshot was taken, because a snapshot copies whole
region files and two sessions open over one region undo each other;
taken first is not saved first. In JeffWorld
`dimensions/minecraft/overworld/region/r.-1.0.mca` is covered by four
worksites, three of them accepted, and it was last written about a month
after the latest acceptance and two after the first — which is why that
command has no `--write`.

`worksite retire` has a `--delete` because it moves no file of the world:
what it costs is an undo, never a build. It refuses a worksite never
accepted, since nothing then says its build is settled, and it cannot be
talked past that from a later session: `open` refuses a saved build as
drift, so `accept` is out of reach, and a rollback stamps nothing. Five of
JeffWorld's thirteen worksite directories stand that way (`lab-gantry-chain`,
`lab-repairs`, `lake-smoothing`, `roman-town-repairs` and `suburban-house`,
read 2026-11-01), and `building-swap-backup` has no manifest at all, so
neither kind can be retired: each is a person's to judge and remove by hand.
A session that means its build to stand ends with `accept()`, or leaves a
snapshot nothing can clear.

**A stair you can climb and cannot descend passes every picture.** A
tread needs *three* clear cells above it, not the two a standing body
occupies. The game resolves horizontal movement before gravity, so for one
tick as you step off a tread your feet are still at its height while your
box already overlaps the next cell down the run — and your head is in the
third cell above that neighbor. Clearance for two builds a one-way tower:
the yellow tower's sixteen stories all had to have two blocks chopped out
of them, found by Jeff walking down it, after the top-down renders, the
floor plans and the cutaways had all drawn it finished.
`craft.build.HEAD_ROOM` is that three, and `SwitchbackStair.claimed` is
what states it — a floor slab or a stick of furniture must clear the
treads at `y-1`, `y-2` **and** `y-3`.

The spiral kept checking two for a whole phase after the switchback and
the flight checked three, and the `shaft` docs said to carve two levels
past the top step — which is a stair you climb to a door above it and
cannot come back down from. A stone three over one diagonal tread of a
33-step spiral leaves 34 cells above it one-way, and the old check built
it without a word. The winding stair's one real exception is its *step*:
the third cell over it is the tread the stair turns onto three levels up,
and a step is entered level from the tread beside it, never from above. So
`spiral_stair` checks `HEAD_ROOM` over its whole walkway and passes the
rule's own block there and nothing else; the glass tower, read back,
holds to it over all 378 levels without a fault, and walks both ways.

**Getting there and getting home are two questions.** The move relation is
not symmetric — a slab overhanging a tread is half a block going up and a
wall coming down — so a forward-only reachability search happily certifies
a one-way building: 2,332 cells walked, nothing stranded, on the tower
above. `craft.survey.reachable` therefore records its forward moves and
walks them backwards from the doorstep, and reports `.stranded` whether
you ask or not; the round trip is not an option on the call. It is also
the only check that finds a stack of shelves sealing twelve floor cells
behind it, or a stairwell opening one cell too narrow — both of which a
floor plan draws as a finished room. `Builder.furnish` walks a room before
and after its furniture, and refuses floor the furniture cuts off.

**Classify block names exactly, or by whole suffix or prefix — never by
bare substring — and default the unknown to solid.** A walk checker that
matched substrings made `grass_block` non-solid (it starts with "grass")
and every `light_blue_*` block with it (it starts with "light"), so it
deleted the floor — and a walk check that deletes the floor reports every
room as reachable no matter what is standing in it. A wrong "solid" raises
a false alarm somebody reads; a wrong "air" hides a wall nobody sees. The
walk checks keep that rule. The light flood and `spawnable` are the named
exception: they read an id the game does not have as the air the game
loads it as (`block_facts.known`), since a lamp's light and a monster
both go where the game's air is, not where a guess put a wall.

**Then check the tables against the game, because a name is a guess about
a shape.** Run against every state the game has, `step_kind` disagreed
with 12,908 of them. It walked through chains, end rods, bamboo, mangrove
roots, flower pots and candles, all of which collide. It called a floor
`torch` a wall (the `_torch` suffix misses the bare name). And it took a
fence or a wall for a whole block — a jump — when they are a block and a
half, so every pen and walled garden had a door; they are `tall` now, and
`StepSpace` neither stands on nor climbs them.
`tests/test_survey.py` now holds the classifier to `fixtures/block_shapes.json`
state by state, and every place it departs from the game is a named choice
with its reason: a door or gate is air because you open it, a stair is half
because you climb it from the low side, lava and fire are solid because
nobody should walk into them. A choice that stops excusing anything fails
as stale.

**A stair read out of a finished building competes with the furniture.**
A seat is a stair, and a pair of them facing each other across a lounge is
not a flight, so a greedy `read` counts the sitting room as more staircase
— the same shape of error as a `Vault.read` counting a wall head as more
roof. `SwitchbackStair.read` derives the rule only from levels offering
exactly one flight, votes on the axis and the width across the run, and
lets the replay judge the rest; a block standing where the rule wants
nothing is an *extra*, not a fault, and conflating the two either refuses
a furnished tower or accepts a broken one. It compares whole states but
only the properties the rule **names**: a tread's `facing` is the rule's,
while the `axis` of the log under it is the aim of whoever placed it, and
a hand-built flight has logs lying every which way — the yellow tower's
stringer is 265 `axis=x`, 64 `axis=y` and 19 `axis=z`.

**A roof made of stairs cannot make the step a vault needs.** A stepped
gable falls a whole block per block outward; a vault falls *half* of one,
because a bottom slab and a top slab are two heights inside the same block.
That doubled resolution is the entire difference between a curve and a
staircase, and `craft.build.Vault` exists to keep it as a rule (two tuples
of half-blocks) rather than a pile of slabs — `Vault.read` lifts it off a
building and replays it over every course standing before handing it back,
the way `SpiralStair.read` does. Two things it knows that a hand survey
does not: the width of a vault has to be decided by **vote across the run**,
because the wall head it lands on is often its own stone and a greedy read
counts the building as more roof; and a ridge course may be thickened to a
whole block wherever something hangs from it — `hang_lamps(anchor=)` sets
one over every lamp — so a run that stopped at the first of those would
report a fifty-block nave as one.

**A vault's end wall stops half a block short of every top-slab course.**
A wall filled up to the underside of a vault -- to the block under each
column's lowest piece -- leaves the lower half of every top slab open:
with the nave's depth (1,1,1,2,1,1,1,4) that is four slots at each end,
offsets ±1 and ±5, and `tools/nave/build_hall.py` builds exactly that into
CastleWorld's `vaulted-hall` (top slabs over brick at x=415, 419, 421 and
425 at both z=-584 and z=-556). Jeff's own walls under the nave follow
another rule, the same sixteen cells at z=89, 95 and 111 (read
2026-10-21): quartz from the springing at y=89 up to the shell, and every
top slab over the wall made a double slab. `Vault(close_ends=)` is that
rule -- `springing` where it starts, which is where `clear_under` starts
too, `section(closed=True)` the end course, and `verify` holding a closed
run's two ends to it -- for fresh runs only. `Vault.read` reads no closed
ends (the nave's own run ends, z=72 and z=121, are open), so a loose read
of a closed run hands back an open rule, and extending it would leave the
old end wall standing across the hall. Two things stop that: the strict
read trips on the whole slabs, and `Builder.vault` refuses a continuation
whose old end course is closed that way, however the rule was read. With
`clear_under` the walls stand in the span it empties, and are cut through
it like the rest. `build_hall.py` stays as it is, historical, slots and
all.

**A roof stair faces up its slope, and nothing drawn from above can tell.**
A stair's full side is the way it faces, so on a roof it faces uphill and
shows its low half to the course below; turned down the slope, every
course puts its full side at its low edge, and the roof comes out a
sawtooth. The Roman `shed_roof` (`tools/roman_city/common.py`) faced its
stairs `toward`, the word the roof was named for, and TestWorld (2)'s
stables (x -213..-191, z 218..226) climb south from y=-55 to -47 with all
207 of their stairs facing north (read 2026-10-21); an area map draws the
same granite either way. `craft.build.Roof` lays a gable, a shed, a
hip, a cone, a dome or a vault's course as one rise over distance from
the outline, and faces every stair away from a neighbor it falls to; a
hip corner picks between its two falls, so its choice is made by the
falls and not by the rise, which once turned the corners of a ring that
peaks down their own slope because the ring inside was lower too -- a
neighbor a square ring's corner touches only across its diagonal.
`tests/test_roof.py` holds every stair of every rise it tries to that,
runs each hand-written roof the rule reproduces beside it, and the shed's
facings are the one place it departs on purpose.

**A hip over a plan is a king's walk out of it, and a cross gable is
roofs joined.** A roof over a plan that is no rectangle is two questions.
A hip over an L rises with the chessboard distance to the outside -- how
many steps a king takes to walk out -- which runs a straight 45-degree
valley up from the reentrant corner. The lake's Euclidean distance,
floored, stands a ring high where the valleys climb to the ridge (1 cell
on a seven-wide L, 3 on a T, 9 on a cross), a bump in every valley; and a
max of the rectangles' hips is the same roof only where they overlap to
each other's far edges -- a bar against a square's side leaves a trough
down the seam, three columns lower than the roof on either side. Gables
are the other way about: no one distance serves them. The suburban
house's main roof and rear gable share one rectangle (x -314..-277, z
-14..12) whose distance from its outline is one gable 27 deep, while what
stands is two gables meeting in a valley at z=2, and a front bay whose
ridge runs across them. So `Roof(rings="square")` takes a footprint, a
set of columns, and `Wings` joins rules: every column the highest top any
wing gives it, the valleys falling where the planes cross, and a wing's
end closed only where it faces out of the plan, since an end that runs
into another wing is inside the roof. Held to a grid read off JeffWorld
(2026-10-21, and unchanged on 2026-10-22), the house's three wings stand
at Jeff's height in 1,067 of 1,073 columns and lay his top block in all
but 96: two rows of the south slope he laid in stone, the rear gable's
verges, and the eight valley cells where he laid stairs for `finish()` to
turn into inner corners and the rule lays plain blocks -- inner-corner
valleys would turn the notches of every stair cone too, which no script
or save has, so that is left to the owner. A hole in a footprint is a
courtyard, left open with the roof sloping into it -- the Roman domus was
written as a hip with a box of air cut through it afterwards -- and an
overhang that would close one over is refused: roofing over an opening
somebody drew is no roof's to decide.

A join of tops alone undoes the wings it joins, and nothing drawn from
above shows it. The first `Wings` filled every wing's attic, and closed
its ends, from the lowest springing of them all, so a tall wing over a
lean-to was filled down through its top stories, and the suburban rear
attic from y=76 through the ceiling `tools/suburban_house/roof.py` filled
above; an eave on a wall line reached down the house's wall to the roof
beside it, built into its windows or refused by its bricks; and where a
higher wing roofed over a lower one's eave, the eave course that closed
the lower attic was gone. Of 3,400 random joins of two or three gables
and hips at bases up to eight blocks apart, 2,547 wrote into a building
below its springing and 699 left an attic open to the sky. Each wing now
keeps what it is alone: its building under its walls from its own
springing, an overhang over open ground an eave with air under it, and
its eave, roofed over, the floor it has alone wherever it closes its
attic. None of the 3,400 does either.

**A crenellation counted around a perimeter leaves its corners bare.** The
crowns written by hand walked a tower top's rim as one list, its sides
concatenated, and put a merlon on every other cell (`i % 2`). That
alternates cleanly only while every side is odd: a side of even length
shifts the count for every side after it. All seven of JeffWorld's Roman
field towers built that way (`tools/roman_city/jw_groundwork.py`; x=318,
356, 432 and 470 on the south wall, z=338 and 376 on the east, x=454 on
the north, read 2026-10-21) wear the same crown -- two bare corners, a
doubled merlon and a doubled gap each -- and so do both gatehouse turrets
of the castle example in CastleWorld (x 33..39 and 45..51, z 292..300),
whose rim is two rows and two columns joined. Every top-down render draws
them crenellated. `Builder.battlement` counts each straight run from its
own corners with `merlon_offsets`, the castle's tested rule for its
curtain walls -- both ends always merlons, an even run doubled beside its
far corner -- so a corner is a merlon by construction. A round tower has
no corners, and its crown alternates round `geometry.ring`'s order, which
is why the castle's round towers come out right: every ring above radius
0 is even, and `battlement(ring=)` refuses an odd one.
`examples/castle.py` keeps its own `merlon_offsets`, held equal to
craft's by `tests/test_walls.py`, and its turret crowns as they are -- a
change to the example's output is the owner's call -- and the historical
scripts keep theirs.

**A facade's bays count along the wall's own run, and a test of the
wrong coordinate builds every column alike.** The secret lab's stables
(`tools/secret_lab/m2_buildings.py`, `stables`) put a post wherever
`x % 4 == 0` on the walls at x=741 and x=757, and wherever `z % 4 == 0`
on the walls at z=924 and z=936 -- in each case the coordinate the wall
holds constant. 924 and 936 are multiples of four and 741 and 757 are
not, so in JeffWorld the north and south walls are posts in all 17
columns of rows 67..72 and the east and west walls have none (read
2026-10-21). The lab's HQ, which tested `z % 3` along its walls of constant x the right way
round, is one rule: its south, west and east faces match
`Facade(pitch=3, phase=0, ...)` in all 825 cells, and its north face in
all but the 9 of its entrance. `craft.build.Facade` takes the congruence
on `Wall.along`, which *is* the world's x or z along the run, so the
stables' mistake cannot be spelled; and because it is the world's, an
integer `phase` locks bays to the world -- walls that share one agree on
every pier wherever they stand, as the lab's HQ and main hall do on 0 --
while `phase=None` counts each wall from its own low end, the same corner
for all four walls of a `Wall.ring`, so two shells side by side agree only
if they are given one phase. `tests/test_walls.py` runs the stables, the
HQ and the hall beside the rule.

**A tower is composed, and one rule for a whole wall cannot say it.** Read
off the five-story block pasted into FlatWorld (2026-11-01): piers 5, 5, 4,
5, 5 apart between glass corner pavilions, a ground story on a rhythm of its
own two columns out of line with the piers above, and a crown that is the
shaft with its piers in another material. Every `Facade` of 2,560 tried
matched 45.8% of its south wall at best, 413 of 902 cells, and the reason is
not a missing setting: `(along - phase) % pitch` is one rhythm, and this wall
has two, neither of them a congruence. It is still a small rule. Each face
is 5 to 7 distinct columns, stories repeat cell for cell and the outer walls
mirror to 99.7%, so an `Elevation` of a few bands says all of it, and
`Elevation.verify` holds all four walls to it, 3,348 planned cells with none
wrong, the ground glass a block behind its piers and the three doors among
them. Its chunks are somebody else's, a sign says "Made by _Balance", so
`tests/test_elevation.py` holds the sample to the numbers read off it, its
piers, its rows, its hinges and the census of each face, and not to a copy of
them. The same building is what found that every stained pane drew as clear
glass: the dye family stopped at the block, so the one thing that makes this
facade a pattern was invisible in any picture.

Depth took two things the writers had never met, because a Facade's cells
stay in the wall's own layers. A wall can reach into the footprint now, so a
cell the hollow is about to clear is no longer a cell somebody took, and two
walls can reach one cell, which `shell` refuses unless they agree, rather
than letting whichever came last win without a word. And a rule can hold a
door, which somebody will open: `_same_crown` compared `open`, so walking
through the entrance turned the wall wrong. A door's `open` and `powered` are
how it stands in play, not what was hung, and the one comparison every writer
and reader asks says so.

**A skyscraper is tiers, and a wall rule cannot see them.** The Palace Hotel in
Greenfield (x 106..128, z -523..-485, ground y=68, read 2026-11-01, exported to
`tall_multi_green.schem` and pasted into FlatWorld at (-417, -60, 228)) is 138
rows on a 23 by 39 plan: a lobby behind an arcade, then 21 by 37 to row 79, 17
by 33 to row 109, 13 square to row 123, and a crown of glass rings and corner
fins, full of furnished hotel floors and a garden with a pool at rows 68 to 78.
`Elevation.read` reproduced every wall the first time it was asked, so nothing
about its facades was missing. Everything missing was above the wall: nothing
found the tiers, nothing said they were one building, and nothing built the
top. `Massing.read` finds twelve from a box alone, and `Crown` matches 470 of
its 474 cells, the other four a hatch somebody cut to reach the terrace.

The walk was the surprise. Its only way up is ladders, and `reachable` could not
climb, so `audit` reported 869 cells and "round trip everywhere" for a 138-row
tower: a walk bounded by what it can do reads as a building that ends there.
It climbs now, by the game's `climbable` tag (`LivingEntity` lifts a body for a
collision or a held jump, javap, 26.3, so a bare vine climbs as a ladder does),
and it found what no picture would: the ladder at (10, 17) runs from the lobby
to row 111, and every opening off the shaft stands two cells across open air
from it, so the hotel's floors are reached only by a leap off a ladder, which
the walk does not credit. Its elevators are for show as well: 143 sealed iron
doors, nothing wired to open them, which is most of what `audit` says of it.
`tower(doorstep=)` walks a plan before writing it for this reason.

What the lower tier was asked and answered: `connect_blocks` rewrote none of the
tower's 610 connecting blocks, rotation and mirroring left nothing behind and
four quarter turns came back identical, and `import_schem` left no stale map in
the tower's chunks. So it changed nothing. FlatWorld's own copy has stale maps
in those 9 chunks because the app that pasted it was built on 2026-10-23,
before `import_schem` rebuilt them. That copy also differs from the schematic
in 431 cells: the sign reading PALACE HOTEL in wool pixels over redstone lamps
on the south face and the fountain along the north are in the file and not in
the world.

**A keep-out dies with its session, and a tower reads as a hill.** Trying a
city grid on a scratch copy of CastleWorld (2026-11-01), a plaza drawn over the
setback tower at (726, -349) took 11,043 blocks out of it, the whole of
every overlapping column from the tower's roof down, and `grade` said nothing.
Its pad was registered in the session that built it, which was over; `probe`
stands on a roof as it stands on a hill, so the tower was ground 126 blocks
high; and `_takes`' docstring said in as many words that `grade` cuts whatever
stands in its outline. `basin`, `approach` and `extrude` had asked since they
were written. `grade`, `level_pad` and `road` ask now, cell by cell, through
`Builder._refuse_built`, `overwrite=True` being the way past it; a road may
still cross a path this session laid.

**A city is what the land allows, so the first plan is drawn from the land.**
Fifty towers round CastleWorld's lake (scratch copy, 2026-11-01) took four rewrites
of what a block is, each forced by the ground. Wanting four dry sides kept 15 of
72 blocks, since water there runs in long streaks, and a lakefront block has three
sides of street and one of water, so each stretch of street is judged alone and a
block wants two. Dry was not enough either: one street crossed a ravine 22 blocks
deep, so a stretch has to be able to follow the ground, by the same midpoint a
network settles its crossings with. And a site sampled every four columns does not
see what is one block wide. A mineshaft that breaks the surface in badlands put
rails in one plaza's cut and timber in a yard, and a stray magma block stood on a
street line. Each of those was right to refuse and wrong to stop a city for, so a
lot gives way to a spare, a street draws the plan again, and `blend` holds the
column, since it is only tidying land and nobody asked for that cell. Hidden water
and sand over a cave are the same fault and come back through the same loop: what
is under the ground is found by trying. The walk was the check that could not be
argued with: 50 towers, 25,960 street columns, every door reached with no jump.
Blending took the worst face from 32 blocks to 15, and 26 of 53 plazas still have
one over three: a yard two or three columns wide can only take up so much of a
street climbing a block in four.

**A grid of roads is not a street network.** Laid road by road over CastleWorld's
terraces (2026-11-01), a five by five grid disagreed with itself at 6 of its 25
crossings, each road laid over the last cut a step of up to five blocks at the
edge of a crossing, and every rise of `geometry.smoothed_profile`'s clamp was a
whole block, a jump, so 71% of it could be walked without one. Nothing was wrong
with any one road. `Builder.streets` settles the crossings first, as a set of
heights no further apart than the streets joining them can climb, and only then
each street between two flat ends, in half blocks, so the same grid is 25,025
columns every one of which walks both ways. Two things it found on the way. A
post's flood runs to the end of a strip, so a street could not light the far side
of its crossings until their corners were opened to it, and a keep-out is a
rectangle, too coarse to open a corner and not the road through it, which is
`line_lamps(avoid=)`. And cactus was somebody's: `_takes` read it as built until
`is_vegetation` named it, so a street across the desert stopped on one.

**A street of towers wants a rule that fits, and "never cut to fit" still
stands.** Every rule in `examples/elevations.py` refuses a wall of any width but
its own: a rhythm that is the wrong width is a decision nobody made. A generated
building makes the decision on purpose, so `Rhythm.spaced` works the bays out
for a width and `Fitted` composes a rule per wall, and the Elevation stays exact.
Swept over 11,410 rhythms none came out uneven or lopsided. The walk found what
the pictures did not, twice: glass set a block back pinches a floor one wide
into pockets behind its piers, and a core in a narrow floor cuts a wing off. So
`piers` recess only on a rectangle with a floor two wide round its core, and a
tier that a core would split does not step back. A crown over a one-tier plan
once went on a tier flush with the wall under it, its wall standing in that
wall's parapet, which `verify` found and every render drew finished: a tier
steps back or there is no crown.

**Reading a wall reads the building behind it unless it is told not to, and
"solid" is not "floor".** `Elevation.read` on that block, given nothing but its
four corners, finds its four floors, proposes a rule for each wall and replays
it: 3,348 cells, none wrong, and at no cell different from the rule written by
hand. Three things it took. `Facts.solid` is what a sign stands on, so glass
panes count, and read that way the ground story was all floors and a row of
desks 67% of one; `floors_behind` counts full cubes, where floors stand at 92 to
100% of a row and nothing else passes 33%. Layer 1 behind a window is
somebody's desk, so a read past the wall's own thickness goes only in rows
where a column stands open through it, and only as far as those columns meet
something. And cutting bands greedily from the bottom glued the belt course to
the story over it, which replayed perfectly and read wrongly: the replay proves
a rule true, not that it is the rule, so the cut is the shortest description
that the rows allow. A rotated cycle was the same kind of fault: `Glazing`
counted from the floor row, so a ground story's piers came out "bricks,
sandstone, sandstone, bricks, bricks" with the sandstone at the bottom. All
true, and no use to a reader, which is who the output is for.

**A hanging lamp is not a floor lamp.** `light_cells` spends one level
getting out of the paving; a lamp on a chain spends the whole climb down to
head height before it travels a block sideways, so the ceiling height is
part of the spacing and a chandelier that works at 4 blocks is dark at 12.
`Builder.hang_lamps` derives that, refuses a lamp that arrives under the
level asked for, and takes `columns=` because under a vault there is nowhere
to hang a chain but the few columns the shell leaves clear — a hall wider
than one row can reach is a refusal, not a dark aisle nobody notices until
nightfall. The derived spacing is only a proposal: light goes round a pier,
not through it, and `plan_lights` checks every floor cell by the game's
flood, so a hall split by a partition gets lamps on both sides where the
arithmetic credited one lamp with both.

A chain hangs from what a lantern hangs from, and that is a choice: the
game keeps a chain under anything, air included (`ChainBlock` has no
`canSurvive`), while `LanternBlock.canSurvive` asks `Block.canSupportCenter`
of the block above: never a fence gate (the `unstable_bottom_center` tag),
and otherwise sturdy at the middle of its underside — the `center` mask in
`block_facts`, which `_hangs_from` reads and `tests/test_vault.py` holds to
the jar state by state. The name list it replaced hung chains from 5,138 states (243 blocks)
the game would drop a lantern under — leaves, saplings, flowers, beds,
banners, shelves, rails — and refused 17,417 (382 blocks) it keeps one
under: bottom slabs, bottom stairs, fences, walls, panes, carpets. It had
the half slab backwards, since the gap is under a *top* slab. Its comment
said the nave it came from thickened its ridge to a double slab at every
lamp. Read again on 2026-10-21, the hall thickens a course where a lantern
could not hang without it, and not along its ridge: all fifty ridge courses
are bottom slabs, the eight lamps down the nave hang straight from them on
nether brick fences, and each of the nine upper aisle lamps hangs from a
double slab set into a course of top slabs (six lamps lower down do hang
under top slabs). So a bottom-slab crown needs no boss, and `anchor=` is a
block set above *every* lamp of a call — `tools/nave/build_hall.py`'s
habit, whose output is byte for byte what it was; a hall like JeffWorld's
hangs its ridge without one and its aisles with one. The anchor is held to
the same rule, and an id the game does not have is no ceiling, since the
game loads it as air.

**A light level is a rule of the game, so a light names the one it is
for.** `pave` and `light_cells` lit to 12 unless told otherwise, and
`hang_lamps` and `shaft` to 8, and neither number said why. 12 is where a
snow layer melts (`SnowLayerBlock`: block light over 11). 8 is the
*nether's* no-spawn level, whose dimension type sets no block light limit
and refuses a spawn at a light level over 7, and it is no rule of the
overworld's or the end's, where any block light at all refuses one. So the
four writers now take `light_level` with no default, and `craft.light`
names the rules, each read off the 26.3 jar with javap: `NO_SPAWNS` (1 in
the overworld and the end, 8 in the nether, one past `MONSTER_SPAWN_LIGHT`
and so from the dimension types the probe vendors), `NO_NEW_SNOW_OR_ICE`
(10: `Biome.shouldSnow`/`shouldFreeze` test block light under 10),
`MELT_ICE` (11: `IceBlock` melts over 11 less its own dampening of 1) and
`MELT_SNOW` (12). The choice is worth making on purpose because it is most
of the lamps: a glowstone floor's lattice is `2 * (15 - level - 1)` apart,
4 at `MELT_SNOW`, 8 at `NO_NEW_SNOW_OR_ICE` and 26 at `NO_SPAWNS`, so level
10 with `clear_above=True` keeps a cleared floor bare on about a quarter of
`MELT_SNOW`'s lamps, and `NO_SPAWNS` spawn-proofs it on a lattice a
forty-second as dense (edges add their own, and how many depends on where
the floor sits against the world-locked lattice: over every placement, a
208-block square took 5,460 to 5,461, 1,403 to 1,430 and 144 to 172).
`NO_SPAWNS` is deliberately not an int: a literal 1 is 1 in every
dimension, and a type equal to 1 that meant 8 in the nether would let the
two be confused exactly where they differ.

**A rail stands on less than a player does, and a tunnel open to water
fills again.** The game keeps a rail only on a *rigid* top face
(`BaseRailBlock.canSurvive`): leaves, fences, walls, panes, path blocks,
farmland, chests and bottom slabs all hold a player and drop a rail at the
next block update, and so does sand or gravel with a hole under it; a
climbing rail also needs a rigid block level with it where it climbs to.
`craft.build._holds_rail_top` agrees with the game's own
`isFaceSturdy(UP, RIGID)` on all 37,840 block states of 26.4, and
`tests/test_railway.py` keeps it that way; it is how 26.4's honey block,
given a full support shape (`HoneyBlock.getBlockSupportShape`, javap),
came off the list of blocks that hold no rail. The game's answer comes from
`tools/probe_block_shapes.py`: a few lines of Java run against the jar and
the launcher's libraries (the launcher's runtime is a full JDK), which
settles any "can X stand on Y" question outright. The Stronghold link in JeffWorld
taught the rest, and `Railway` enforces it: the low cell of every change of
level needs `HEAD_ROOM` (its walk check stranded 56 cells until one block
came out at the foot of the ramp), and a bore whose mouth opens onto a lake
refills however well it is drained, so `Builder.railway` refuses water
touching the running space unless told what to `seal=` it with.

**A retired block name is air, and nothing says so.** The game loads an
id it does not know as air, logs a line nobody reads and writes the air
back. `minecraft:chain` became `minecraft:iron_chain` at DataVersion 4541,
and `Builder.hang_lamps` kept the old name as its default, as did four
scripts. In JeffWorld the secret lab's TNT "hanging charge" lost its chain
that way and floated until three `iron_chain` were hung back over it on
2026-10-20, under the worksite `lab-gantry-chain`. The Roman town's 286
chains survived only because their chunks predated the rename, so the
game's own fixer renamed them.
A name the game never had is the same air: the two Roman domus
peristyles (`tools/roman_city/jw_districts.py`, `domus`) stood their
colonnades on `minecraft:quartz_wall` -- smooth quartz has no wall form --
so all 62 posts, 186 cells, loaded as air and the smooth quartz beams hung
over nothing, which a picture from above draws the same. They
were rebuilt as `minecraft:diorite_wall` on 2026-10-22, under the
worksite `domus-posts-2026-10-22`.
`tests/test_block_ids.py` now holds every literal `minecraft:` id in
`heaton_voxel/` and `examples/` to the game's block list, allowing an old
name only in the files that *read* old chunks. An id of the game's other
registries -- an item, an entity type, a block entity type, a data
component -- passes only in a file its `NAMES_ITEMS` lists for that kind,
and an id a fixer has since replaced only where `OLD_IDS` allows it:
`minecraft:chest_boat`, the entity id before the game's `BoatSplitFix`, in
`world/nested.py` alone. The entity, inventory and block detail editing of
6cd5338 left it red until its five modules were listed (2026-12-20). The
renames are one table, `craft.blockinfo.RENAMED` -- chain at 4541 and `grass` to `short_grass` at
3692, every block rename the game's own fixers have made since 1.18 (the
jar's `DataFixers` registers no other `LegacyBlockRenameFix` past 2825).
The categories read an old name as the block it became, and
`blockinfo.check_state` refuses one, naming its replacement.
`place.py` takes waterlogging from the generated defaults table rather than a
family list; the list had missed 98 blocks and given the bell a property it
does not have.
A write of an old name is air wherever the game does not rename it on
load -- one a stair or vault rule copied off an old building included
-- and every write a Builder makes is held to the game's own registry,
an id it never had and a value its block does not take alike
(`Builder(allow=)` passes a modded block): Builder refuses it.

**Cave air is air, on both sides of a rule at once.** The carvers wrote
`cave_air` into every cave until 1.18, and a chunk keeps it through every
upgrade since; dungeons, mineshafts, strongholds and lakes still write it
(today's carvers write plain `air`, through the aquifer). `void_air` is
what the game answers past the world's edge. All three are its own `air`
tag, `blocks.AIR_BLOCKS`, and `isAir` is true of each, which is what the
game's block rules ask -- though a handful of places in the 26.3 jar test
for plain `air` by identity, among them `execute if blocks ... masked`,
which skips plain air only. The older builders asked for plain
`minecraft:air`, the newer ones kept a set of their own, and craft had
three such sets. So `spiral_stair` refused a shaft through an old cave,
`hang_lamps` refused a cave as a room and then hung lamps from a ceiling
of cave air, an ornamental tree grew no canopy into one, and a stair read
out of a cave counted the cave air between its steps as furniture and the
cave air in its unfinished level as a second tread material. Emptiness is
one predicate now, `build._common._empty`, and the writers and the readers
moved to it together: a writer that builds into cave air beside a reader
that refuses it lays a stair nobody can continue.
`tests/test_blockinfo.py` reads craft's source and fails on a name
compared with plain air (`AIR` or `"minecraft:air"`, by `==`, `!=`, `in`
or `not in`) and on any string naming `cave_air` or `void_air`, bare or
whole. The generated tables are exempt, and survey's two tables of bare
names that list the airs among what is not air (what a body walks through,
and what a falling block drops through) are named exceptions that fail as
stale once they excuse nothing. A *write* of air is still plain
`minecraft:air`: clearing is not carving.

**A felled tree goes to its roots, and only the open column over the
ground is cleared.** `clear_vegetation` swept 26 blocks up from the ground
and felled the ground itself only if it was a log, one block of it. A
rebuilt map was `WORLD_SURFACE` alone then, which tops out on the canopy,
so over ground built in an earlier session the "ground" was the top leaf:
the tree lost that leaf and kept four logs standing, a leaf over open
ground left the column's ground in mid-air, and a jungle giant kept
everything above 26. Its two hand lists missed every sapling, every
`_wood`, the nether stems and two dozen flowers. It sweeps up to the
column's own top now, and walks down from a ground read off a trunk, a
canopy or a torch to the block the game's map will land on once they are
gone, so the cells cleared *and* the ground left are the same with the
game's maps or a rebuilt one, on every finished chunk of both fixtures.
The first pass at that got three things wrong. A bound of
`WORLD_SURFACE` alone stranded a canopy the same session had planted,
because no Builder write moves a map; a chunk the session has built in
is read from its blocks. A pale oak grows a creaking heart into its trunk
in place of a log, so the felling stopped on it halfway down until it was
a tree too. And air written over a waterlogged leaf or lichen is a hole in
the pond: the game puts the water back when it removes one, and so does
the clear. Hanging roots and glow lichen are cover by the game's
`replaceable_by_trees` tag, and they cover cave ceilings as much as
cliffs, but nothing below a column's ground is touched -- roots under an
overhang whose top is the ground stay, while roots hanging into the open
column over a pad set beneath one go -- and the sweep up stops at the
first ledge or roof, so what grows on top of one stays too. A huge
fungus's shroomlights are left, since a shroomlight is a lamp as well,
and a village's log walls are logs and come down with the trees. Beside
it, `smooth_terrain` raised a column with whatever lay under its
surface, so a hollow under the grass put cave air into the hill and a
vein put diamond ore into it; it copies only what `subsoil_of` calls
ground now, and dirt otherwise -- which needed snow block, calcite,
dripstone, soul sand and soil and end stone in that table too, or every
snowfield, soul sand valley and End island it raised would have had a
seam of dirt. And `Vault`'s family was a two-way prefix test, so stone
bricks under a stone vault were more roof and stone was a stonecutter; it
is `material_of`, by whole name.

**A stair is only climbable if the floor above lets your head through,
and the scripts that cut the hole by hand got it wrong every time.** None
of the Roman town's insula stairs could be climbed past the first tread:
each story's run reversed in the same column and only two cells of the
slab above it were cut. A wall torch in the stairwell is no obstruction,
though: head room is what a body can pass, as the walk judges it. The castle example stacked its runs in one pair of
columns, so every flight stood in the head room of the one below. Cut rows
must cover `HEAD_ROOM` treads, not two. `Builder.flight` sizes the opening
from `claimed()`, refuses a flight stacked into an earlier one, and walks
the plan both ways before writing.

**A gate approach of whole-block steps is a jump at every step.** The
park's gates (`tools/park/build_park.py`, `approach`) were made walkable
by raising or cutting each column on its own until no step was more than
a block, and JeffWorld's north gate reads 61, 62, 63 (read 2026-10-22).
A block's top is a whole block up and a walker rises only 0.6 unbidden,
so each of those steps is a jump: from the park's edge at (-9, 61, 172) a
walk that may not jump reaches 8 cells, the edge row and one beside the
gate, while one that may reaches the road at z=168. The south gate, cut
column by column, reads 62, 61, 60, 59 down one column and 62, 63, 63,
63 down the next, so no two neighbors agree where the step is. An area
map and a floor plan draw both gates open. `Builder.approach` lays one
level a row across its whole width, a stair or half a block a row
higher, its last row flush with the high end -- a tread one under a
full-block end is a jump onto it, the rule `StraightStair` keeps -- and
its first held level under a lintel, and walks the plan both ways with
`allow_jump=False` before it writes; over the park's own bank it lays the
park's profile, cut and fill, with a stair where the park left a block
to jump.

**Attached blocks hang by their state, and a wrong facing is invisible.**
A ladder attaches to the block *opposite* its `facing`. The Roman scripts'
`ladder_shaft` wrote `facing=north` against walls that stand to the north,
so all 337 of the town's ladders faced into their walls, ready to drop at
the next block update nearby. Seventeen lanterns there were `hanging=true`
while standing on columns. Every render drew both correctly. `craft.unsupported`
checks every attached block against the game's sturdy faces from
`block_facts`, and `finish()` runs it. An iron door needs an opener on the
side you come from, on a block that conducts: a button on glass sticks and
opens nothing. Of the secret lab's five iron doors, two opened from neither
side and three from one side only. Both builds were repaired 2026-10-20 by
`tools/roman_city/repair_audit.py` and `tools/secret_lab/repair_audit.py`,
under the worksites `roman-town-repairs` and `lab-repairs`.

**A plant stands on its class's tag, and a name guesses the class and
the water both.** A plant the game keeps asks one block tag of the block
under it (`VegetationBlock.mayPlaceOn`), and which tag is its block
class's, not its id's. Survey's tables had guessed: an azalea went
unjudged (`AzaleaBlock` reads `supports_azalea`); a bamboo shoot was held
to the saplings' soil because its id ends in `_sapling`, when
`BambooSaplingBlock` is no sapling and reads `supports_bamboo`, which
takes sand and gravel and never farmland; and sugar cane was watered only
by blocks named water, while seagrass, kelp and a bubble column are water
to the game's `#water`, so cane beside them stood the whole time -- of
the canes JeffWorld still has dry, all but two stand beside plain ice,
which waters nothing (javap and a read-only scan, 2026-10-22). Each
footing is a copy of its tag now, held to the vendored one by
`tests/test_survey.py`, with every block it judges on that soil named so
a new one fails by name, and the wetness test is `holds_water`. The
azalea rule found ten in the secret lab the game drops at their next
neighbor update -- eight on polished deepslate planters at y=68, two on
the HQ's black concrete at y=82 -- and they were given
`minecraft:rooted_dirt` under them on 2026-10-22, under the worksite
`lab-azalea-soil`. The gravel paths are the same fault in another town:
TestWorld (2)'s Roman `garden_block` (`tools/roman_city/m4_districts.py`)
put a flower on any air cell, and ten stand on its gravel paths at y=-60
(read 2026-10-22) -- gravel is natural ground and no flower's soil, so
the game drops them too. The other half is what the game keeps and a
builder does not want: a lane of `LANE_MIX` is three parts in eighteen
coarse dirt, which *is* soil, so a planting judged by the block alone
would flower a sixth of the lane. A path is something a session laid, not
something a block is: `scatter` keeps off what `road`, `pave` and
`approach` recorded as paved, an earlier session's paths go in its
`avoid=`, and the park kept its own record of what it paved for the same
reason.

The shoot was left unjudged for a time, a named choice rather than a
wrong judgment, while survey copied no bamboo tag. The core set's third
group (2026-12-01) copied `supports_bamboo`, which the probe already
vendored, and judges the shoot and bamboo on it, and the named choice
went as stale. The same group copied the farm's footings beside it --
`supports_crops`, `supports_melon_stem` and `supports_pumpkin_stem` -- in
a table of their own, `_FARM_FOOTING`, which `unsupported` reads and
`scatter` does not: `scatter` plants by `_footing` and `_fragile`, and a
crop, a stem or bamboo it planted would be a farm nobody asked for, so it
refuses each as before. A crop's `canSurvive` reads the light engine
before its tag, which no table holds, so a crop in the dark is kept by
the audit and dropped by the game, as `unsupported` says by name.
Farmland gave the audit a kind of its own, `"covered farmland"`: under a
solid block the game's `maintains_farmland` does not name it turns to
dirt at its next update from above, and what grows on it goes -- a
piston's arm or a solid block it leaves over the field, a slab laid over
a crop row. A writer's pre-write audit reads it through the plan's
overlay, where it is reported only at farmland the plan itself lays: the
first draft refused every plan over the world's farmland -- a grade's
fill, a battlement, a scattered tree -- with no way past, and a plan that
covers farmland has already taken what grew there. `finish()` and a read
with no overlay still name it, so `tests/test_scatter.py` expects it
under a Tree's trunk and a boulder, as the game's own tree turns its soil
to dirt. Dry farmland is the game's random tick, never a finding:
`survey.near_water` asks the game's `FarmlandBlock.isNearWater` of it,
the 9 by 2 by 9 box by `holds_water`, and answers `None` where it could
not read a cell, since could not read is never dry.

**A seat is named by its back, because a stair faces the way its back
points.** A stair's full side is its `facing` side -- in `block_facts`,
`oak_stairs[facing=west,half=bottom]` is sturdy west and down and nowhere
else -- so a stair set as a chair has its backrest on the side it faces
and its seat open the other way. The suburban house's furniture recorded
the rule (`tools/suburban_house/furniture.py`) and kept it; the Roman
scripts named their benches by the way the sitter looks, "facing in"
(`m2_forum.py`), and every one came out backwards: in JeffWorld the
curia's benches at (415, 65, 380..388) and (423, 65, 380..388) are
`spruce_stairs` facing east and west, their backs to the floor and their
seats against the walls at x=414 and x=424, and the basilica's bench at
z=346 faces south, its back to the nave and its seat to the north wall a
block away (read 2026-10-22;
`tools/roman_city/jw_monuments.py:93,112-113`). The castle example's
throne, `facing=south` on the dais against its hall's north wall, sits its
king facing the wall -- read from the code, and the example keeps it. A
top-down render draws a stair the same whichever way it faces, and a
cutaway shows a step, not the side you sit on. `craft.build.Piece.seat`
takes `back=`, never a facing, and refuses a stair that names its own;
`tests/test_furniture.py` holds it to the game's sturdy faces and to the
suburban chairs and sofas, and builds the curia bench as the backwards
seat it is.

**Blocks are not items.** Writing states is not placing things: fences,
walls, panes, bars and stair `shape`s carry neighbor-derived state the game
only recomputes on a *block update* (bare ones render disconnected); beds and
doors are **two blocks**, and a lone half breaks on the game's next update;
water displaced by a write does not waterlog anything. All found by walking a
freshly built town. Build with `save.place_block` (halves, connections and
waterlogging in one call), or run `save.connect_blocks(c1, c2)` over
bulk-built areas the way `reset_lighting` is run over edited ones.

**A wall reads the block above it by shape, and a name cannot say which.**
"Validated against 22,616 vanilla blocks" was true of the walls in the save
it was checked against -- ruins under air, stone and other walls -- and the
wall rule still disagreed with the game on 162,906 of the 571,568 pairings
of a block state above and a joining of the four sides. It took "tall" from
the attachment table, which rejects leaves (a full cube nothing attaches to)
and every slab, and it raised a post under anything that was not air, solid
or a wall -- a top slab, an open trapdoor, a carpet. It also never read a
posted wall above, which raises the post outright, so `connect_blocks` and
`finish()` would have rewritten JeffWorld walls under a spruce and under a
posted wall into states the game would not have set. The game's answer is
the above block's collision underside against four strips and a post, plus a
tag, so it is a generated table now (`heaton_voxel/wall_cover.py` and its
twin, from `tools/generate_wall_cover.py`), and the rule is the game's
`shouldRaisePost`, in its order: 0 disagreements on the same sweep, which
the generator reruns against the game's own `updateSides` and
`shouldRaisePost` by reflection every time, putting the old table back on
the first disagreement. The attachment rule (`_face_full`, what fences, walls and panes join as a
solid neighbor) stayed a list of name endings for longer than it should
have. A phase-4 review caught it rewriting two of the fixture village's own
walls, and the game's `Block.isExceptionForConnection` went in by name, but
it was still wrong on 10,308 state-sides: it joined 3,188 the game does not
and missed 7,120, on stems, copper, concrete powder and every full cube no
ending named. The note here said the cure was a table generated from the
game, and it took the first city to make it happen: a copper tower in
CastleWorld (2026-11-01) stood with every pane stopping short of its piers,
680 sides within a few blocks of Jeff, since `waxed_oxidized_copper` ended in
nothing on the list, and a pane does not re-read its neighbors until a block
update. Every top-down render and every check drew it finished, because a
render cannot see a pane's arms and no check asks: Jeff saw it from inside the
building. `heaton_voxel/connect_faces.py` and its twin are written from the
probe's `SupportType.FULL` faces by `tools/generate_connect_faces.py`, held
state by state by `tests/test_connect.py`.

**The two names left on that list were both wrong, and the jar answers in
seconds.** The table above covered everything the generator wrote, and two
hand-written pieces sat beside it, each the last name list in the rule.
Both were checked against the game on 2026-11-20 by running
`Block.isExceptionForConnection` and `isFaceSturdy(SupportType.FULL)` over
every one of 26.3's 35,723 states -- twenty lines of Java on the installed
jar, the pattern `tools/probe_block_shapes.py` already uses -- and both
disagreed with it.

`_NO_CONNECTION_SUFFIXES` named `shulker_box`. The game excepts exactly
nineteen blocks from every connection -- the fourteen leaves, the two
pumpkins, the jack o'lantern, the melon and the barrier -- in 26.1.2, 26.2
and 26.3 alike, and a shulker box is not one of them; its four sides are
full and the game joins to it. So every fence, wall, pane and bar the game
had already joined to a shulker box was *rewritten* into a free-standing
post by `connect_blocks`, `place_block` and `finish()`: a stub taken away
rather than one invented, which is the direction the module says it errs in
and the harder one to notice, since what is gone looks like what was never
built. The nineteen are held to the game block by block now, so a version
that moves one fails by name.

Stairs were left out of the generated table on the grounds that a stair's
`shape` is derived in the same sweep as what joins it, and read by `facing`
alone. The game's answer is `facing` *and* `shape`: a straight stair's own
facing side is full, an inner corner's flank beside it is too, and an outer
corner -- a quarter step -- has no full side at all. Read by facing alone it
disagreed with the game on 6,322 states, both ways: an arm on every
connector beside an outer corner, reaching at nothing, and none on the
flank of every inner corner, where the game joins. Stairs are in the table
now (keyed on facing and shape, 20 masks each), `_face_full` has no special
case, and `connect.py` agrees with the game on all 35,723 states. The
reason for the special case was real and is now a documented one-liner
instead: every neighbor is read as it stands, so a connector the sweep
reaches before the stair beside it reads the shape that stair was *written*
with, and a bulk build that left its stair shapes unsettled wants a second
`connect_blocks` -- whose own result is then empty.

"Agrees with the game on all 35,723 states" was true of what is solid to
join, and the families were never asked. `_is_pane` was `_pane` or
`minecraft:iron_bars` by name, and the game's rule is the class
`IronBarsBlock` -- `attachsTo` (final) and `WallBlock.connectsTo` ask
`instanceof` -- which 26.3 gave eight copper bars: `WeatheringCopperBarsBlock`
for the four that weather, and plain `IronBarsBlock` for the waxed four.
So `connect_blocks`, `place_block` and `finish()` in both twins never joined
copper bars, and rewrote every pane, bar and wall beside one to stop short
of it, while craft's `_derived` named none of their sides, so a joined run
did not read as the one laid. Found 2026-11-28, by an adversarial check
during the machines build. The family is `_pane` or `_bars` now, which a
run of the jar over its whole registry found to be the class exactly, and
it is held to the game by test without a list: the class fixes its own
collision shape in its constructor, so every block of it, whatever its
name, has a glass pane's states and shapes, and the blocks the probe found
so shaped must be the ones the endings name. The same run checked the other
families, and each agrees with the game exactly: `_fence` with `FenceBlock`
and `#fences`, the wooden fences with `#wooden_fences`, `_wall` with
`WallBlock` and `#walls`, `_fence_gate` with `FenceGateBlock`, and
`_stairs` with `StairBlock` and `#stairs`. Nothing holds those by test yet.

**A flip along y has no game to copy, and three of its rules were
guesses.** `Mirror` has `NONE`, `LEFT_RIGHT` and `FRONT_BACK` and nothing
vertical, so `Schematic.flipped("y")` is this library's own semantics --
which is exactly why nothing had checked it. Rotation and the two
horizontal flips *do* have an oracle, `BlockState.rotate`/`mirror`, and run
against it over every state they agree everywhere it matters: the only
differences are derived state the game defers to a block update (a stair's
`shape`, a chest's `type`, a fire's and a chorus plant's faces) and an
anvil's symmetric facing, and in each of those the library computes what
the settled world holds, which is what a paste wants. The vertical flip had
no such check and three faults, found by asking a cheaper question -- does
every turn of a state the game has land on another state the game has?
-- of `craft.block_registry`:

* it renamed the `up` key to `down`, which is right for the seven blocks
  that have both faces (mushroom blocks, chorus plant, glow lichen, sculk
  vein, resin clump) and wrong for the 34 that have only `up`: all 32
  walls, the vine and fire. 10,912 states. A flipped wall came back
  `down=true`, which the game reads as a name its block does not have and
  so takes the default -- the post simply gone.
* it turned a crafter's and a jigsaw's `orientation` in both halves, so
  `east_up` became `east_down`. The game's `FrontAndTop` has twelve
  orientations and not one tops downward, so a crafter fronting a
  horizontal direction has no upside-down state and keeps the one it has;
  one fronting up or down still turns over (`down_east` ↔ `up_east`).
* it turned `facing=down` into `up`, right for the 41 blocks with a
  six-way facing and wrong for the hopper, the one block whose facing takes
  `down` and not `up`.

The corpus pinned all three: `cobblestone_wall` and `vine` with `down=true`
and `crafter[orientation=north_down]` were the committed expectations, both
twins agreed, and 25,621 checks passed -- a vector written from the code it
tests proves the twins match, never that either is right. `properties_mirrored`
now takes an optional `block=` for the cases that need the name, which
`Schematic.flipped` passes, and the whole registry turns and turns back
cleanly in every axis.

**A structure saves its entities where they stood in the world.** The game
writes an entity into a structure file as a chunk holds it
(`StructureTemplate.fillEntityList`, 26.3, javap): every position in its
`nbt` is the world's at the moment of saving, beside a `pos` and a `blockPos`
counted from the structure's corner. Its own files are that way: each of the
224 cushions in the abandoned camps keeps a `block_pos` 74 to 667 blocks
from its `pos`, and that `block_pos` less the corner is its `blockPos` in
every one (read 2026-11-28). Placing one (`placeEntities`), the game
writes `Pos` from `pos` and, new in 26.3, `block_pos` from `blockPos`, and
nothing else.
`read_structure` set `Pos` and kept the stale `block_pos` (`TileX/Y/Z`
before 4314), which a paste then moved by its offset. A chunk load refuses a
`block_pos` 16 or more blocks from the entity's `Pos`, logs it and falls back
to the block `Pos` is in, but takes a nearer one as it stands. So a structure
saved within 16 blocks of the world's origin hung its frames on the wrong
blocks, and one saved anywhere else filled the log. The reader writes what
the game writes now, and takes every other position a paste moves (a bed, an
old `Leash`, a rider's) back by the corner, the stored `Pos` less `pos`. A
painting is the exception both ways. `fillEntityList` records its own block
as `blockPos`, since the floor of its center is a block off along any even
side. Then `placeEntities`' `snapTo` resets the block from `Pos` through
`setPos` anyway, which by the bytecode moves an even-sized painting a block
(up, or east or south). The reader keeps the block the game recorded and
wrote, which is where a chunk load hangs it, and the writer records a
painting's block the game's way.

A rider is the other half of the same capture. `Entity.save` writes nothing
for a passenger, so the game saves a rider inside its vehicle's `Passengers`,
as a chunk holds it, and gives it an entry of its own whose `nbt` is empty.
`read_structure` refused any entry without an id, so it refused every
structure the game had saved with a mob riding anything. The empty entry is
skipped now, as `placeEntities` skips it ("Skipping Entity with id
[invalid]"). The vehicle keeps its riders, and that is a choice: the game's
placement drops them, because `EntityType.create` never reads `Passengers`,
while a chunk load (`loadEntityRecursive`) mounts them. A paste writes chunk
storage, every format keeps riders, and dropping them would lose the riders
of every file this library writes. An entry with no `nbt`, or with `nbt`
holding something but no id, is still refused: the game writes neither.

**Roads carved through buildings, and top-down renders hid it.** A lane
routed through a lot cuts a channel under the roof; `render_area` shows the
intact roof, so the damage is invisible from above. `build.Builder.road`
now refuses swaths that enter a registered pad (`through=` for deliberate
crossings) — use it, and verify interiors with `render_slice`, not just
area maps.

**A paste moved the building and none of the maps, and every picture
agreed with the maps.** The app pasted a five-story building into
FlatWorld on 2026-11-01: 41,860 blocks, relit, saved. `import_schem`
relit and stopped, so `WORLD_SURFACE` stayed wrong in 1,487 of the box's
1,610 columns and `MOTION_BLOCKING` in 1,515. The app's map and
`render_area` drew bare dirt under the roof, and a height scan by
`surface_y` found a few stripes: the columns the game had rewritten since
were the rooftop daylight detectors, whose states it changes. Nothing
raised, because the blocks were all there. A rebuild that kept only
`WORLD_SURFACE` was half a cure too: plain `surface_y` then answered
`None` until the game next loaded the chunk, which the app read as "never
generated: nowhere to stand". So `rebuild_heightmaps` writes all four now,
by the game's tags, and over both fixtures it is byte for byte what the
game stored; `import_schem` rebuilds the chunks it moved; and `render_area`
says when a map disagrees with the blocks. A read of real regions the same
day shows what those maps look like after years of this: 44 columns wrong
in one JeffWorld region, about 77,000 in one of CastleWorld, each read
against the blocks. `craft.audit` asks the rest of what a paste never
asked, and its first run found water on the fourth story of that building,
52 of 53 cells moving from a source at (6, -44, 15), left as it is: the
log does not say where the paste came from, so nothing tells whether the
flood came with it.

A paste also stays out of a chunk the game has not finished, reported in
`unfinished_chunks` beside `missing_chunks`, since the game generates over
what is written there; FlatWorld held 3,652 of those in 8,835 chunks a few
minutes after it was made. Note what `rebuild_heightmaps` no longer does to
such a chunk. A chunk set aside from its terrain stage on stores all four
maps, and the column reader trusts them at any status, on purpose:
`test_a_partly_generated_chunk_is_still_probed_while_it_has_maps` pins it.
So `walk_surface` answers over a `terrain` or `initialize_light` chunk, and
only a writer's `_commit` refuses to build there.

**The smoothing passes never did anything.** Road smoothed the ground
under its centerline in three rounds, the Roman wall
(`tools/roman_city/jw_groundwork.py`, `smoothed_line`) in four and the
lab's curtain wall (`tools/secret_lab/m1_groundwork.py`, `_wall_tops`) in
three: a sweep forward letting each height rise at most a block past the
last, then one back, repeated as if each round smoothed a little more.
None did. One sweep each way already is the lower envelope,
`min_j(p[j] + |i - j|)` -- each height lowered exactly as far as some
neighbor needs it -- so a second round reproduces the first; pinning the
anchors again after it changes nothing, since the triangle inequality
keeps a re-pinned anchor from lowering anything further. All three loops
were checked against it over 20,000 random profiles, and the closed form
over 60,000 more, before `geometry.smoothed_profile` took road's place:
it has no `passes=`, and `tests/test_geometry.py` runs road's loop as it
stood and the two walls' compiled out of their own source beside it. The
envelope only lowers, so a high anchor stands a step above its neighbors,
as it always did on a road, and `RoadResult.heights` shows the step. It is
the profile, not the surface laid along the centerline: a column is cut by
the first stretch that reaches it, so a road three wide lays its profile a
cell further along, and a hedge that followed `heights` stood a block off
the road's edge at every change of level. What a follower wants is
`[r.top(*cell) for cell in r.line]`.

**26.3 stores a default state as its bare id, and the id alone is not the
state.** From DataVersion 5006 (`BlockStateFieldNamesFix`) a palette entry
is `id`/`properties` instead of `Name`/`Properties`, a state equal to its
block's default is written as just the id string (`minecraft:water` *is*
`water[level=0]`, `minecraft:grass_block` is `snowy=false`), and a list
holding both forms wraps each bare id as `{"": id}` so the NBT list stays
one type. Reading the id as "a state with no properties" makes every
default fence, stair and grass block look different from the same block
in an older chunk, so `connect_blocks` rewrites them, digests trip, and a
stair rule read off a 26.3 building matches nothing. The library
therefore restores the defaults on decode from a table generated from
the game's own `reports/blocks.json` (884 blocks carry properties), and
writes bare only what equals its defaults. The form is chosen **per
chunk from its DataVersion**, never from the game version: a world played
across an update holds both codecs side by side, and each chunk must be
written in the form the game will read it in. The jar is unobfuscated;
`javap -p -c` on `net.minecraft.world.level.block.state.BlockState`
answers a codec question in seconds, and `net.minecraft.data.Main
--reports` (launcher JRE, classpath from the version's json) is how the
defaults table is regenerated.

**A 26.4 section's biomes are one a block, and a width search that will
take any width reads them anyway.** 26.4 (DataVersion 5136; its
`MoveNoiseBiomesFix` targets schema 5116) stores a section's `biomes` as
4096 entries, one a block in the blocks' own order, where every game
before kept 64, one a 4x4x4 cell. What a cell held moved to
`noise_biomes`, which the game keeps only while a chunk waits for its
biomes step, and the same fix renamed the chunk's `Status` to `status`.
The library read every section as 64 entries and found a width to fit:
`_infer_bits` tried the palette's own width, then any up to 64, and a
2-entry palette packed one a block, 64 longs, reconciles at 33 bits a
cell, so `get_biome` answered a biome out of the first 64 longs' low bits.
Nothing raised. In a copy of CastleWorld's r.0.-1 (1,024 chunks, all
26.4's, read 2026-12-10) 7,165 of 24,576 biome containers hold more than
one entry, every one misread that way, and 147,482 cells hold blocks of
more than one biome -- up to four in one cell of the fixture -- which no
answer a cell could give. The rename was quieter and worse: read under
`Status`, no 26.4 chunk had a status, so none was finished, a paste stayed
out of all of them, `chunk_status` said None, and every craft writer
would have refused the whole world as ungenerated. The count is now the
chunk's DataVersion (`blocks.BLOCK_BIOMES_DATA_VERSION`), never the
array's length, as the state codec's is; the width search tries only the
widths a container of that count is ever written at, so the misread
refuses, naming the array; and a chunk before the game's biomes step has
no biomes a block, its all-plains placeholder never answered as one,
which is where the game's own upgrade leaves every older chunk until it
loads it (`fixtures/legacy/upgraded.nbt` is status empty, its biomes under
`noise_biomes`, which is how `test_legacy` broke). The tightening also
found `set_many` growing the palette before it unpacked, which only the
lenient search had covered for. The game writes `status` as the *last*
key of a chunk where `Status` was the first (its compound's hash order,
read off `fixtures/v26_4/`), so an empty chunk built for 26.4 puts it
there; a chunk made 26.4 by renaming the key in place reads the same and
digests as no chunk the game writes. The Unity app reads through the C#
twin, so a DLL built before this misreads every 26.4 world the same way:
rebuild it from a checkout that passes conformance.

**An update moves the game's own code under the probes, and they say so
by refusing.** 26.4 made water one fluid with `SOURCE` and `LEVEL`
properties: `canPlaceLiquid` takes a `FluidState` and
`Fluids.FLOWING_WATER` is gone, so `tools/probe_block_shapes.py`'s Java no
longer compiled, and it now asks every water state that is no source.
`tools/probe_level.py`'s older gate refused 26.3 until `OLDER_NAMED` had
its entry (26.3's `isPushable` names only the pistons, read off its jar)
and until it filled a property the newer game added at its default (the
jukebox's `playlist_mode`). `tools/probe_legacy_chunks.py` found no biome
until it looked in `noise_biomes`, where 26.4's upgrade leaves an old
chunk's. Each stopped with the cause named and wrote nothing. Every water
rule craft ports came through unchanged but one, which nothing refused
and a bytecode diff found: water at any level beside blue ice turns to
brittle ice when it is placed and at its next neighbor update
(`LiquidBlock.shouldSpreadLiquid`, javap 26.4), and brittle ice breaks to
air under whatever stands on it, so `survey.contained` names it (kind
`"blue_ice"`) and a seal of brittle ice gives way. Diff the bytecode of
every class a model ports, not only the ones a probe exercises.

**Ice over air is a lid, and light opens it.** The frozen lake had 71
ice cells sitting directly on air — rooms and caves cut under the lake
bed with the ice as their ceiling — when it was lit on 2026-09-21
(`tools/frozen_lake/plan.json`, counting the open lake its mask kept in
the box x -392..-278, z 152..288). Ice melts at block light 11, so
lighting the lake to thaw it would have poured the lake into them. A
lid must be held at 10 or less, and a source has to stand far enough
away that its light has fallen to 10 by the time it arrives (five blocks
for a surface pickle cluster, four for one a block down); the cells
between lids then stay frozen on purpose. `simulate_block_light` with
the plan as an `overlay=` is what finds this before anything is written,
and `plan_lights(..., at_most=dict.fromkeys(lids, 10))` places the
sources so: its taxicab ceiling is exactly that five-and-four rule.
`Builder.basin` asks it of its own lamps without being told: every
`minecraft:ice` over air within their reach (`find_blocks`, then the
taxicab bound from the places a lamp could go, a lamp of light `L`
reaching past 10 only within `L - 11`) is held at 10, and a basin its
lamps cannot light without melting one is refused. A lid the world
already lights past 10, and still would with the basin laid, melts
whatever its lamps do, so it is named in `BasinResult.melting` and neither
held nor refused on: the basin answers only for the light it adds, as
`_audit_plan` does for what it leaves -- and a lid lit by lava the basin
fills with water is held like any other. Read again on 2026-10-22,
`water_body` finds 95 lids in that box: 47 of the plan's 71 (the rest
have thawed onto water since, most of them round (-362, 228)) and 48 in
water the plan's mask left out, a strip along x=-326 among them -- a
count is a date and a definition, not a fact about the lake. A
top-down render draws ice over air and ice over sand the same color.

**A body of water is joined under its surface, so a flood at the
waterline is not the lake.** The floods written by hand in `tools/` --
`lake/lakelib.py`'s `surface_flood`, `lake/lakeplan.py`'s mask, the frozen
lake's plan and survey -- each walked one plane, the waterline, column to
column, which is the lake as a picture from above draws it.
`craft.water_body` floods in three dimensions through every cell that
holds water as the game loads it, and the bodies come out bigger than the
pictures. JeffWorld's big lake (seeded at (-596, 62, -56)) takes in the
fortress moat beside it, whose surface stands a block higher at 63,
through water that meets under the waterline: 1,182 of the lake's 38,177
columns lie in `lakeplan.py`'s protect box for that moat, and of the
columns at the waterline the body has three that lakelib's flood at 62
never reaches (38,084 against 38,081), joined only below it. The frozen
lake leaves its own box at z=152 and drains down a one-wide shaft to
y=6, and unbounded passes two million cells; the walled city's moat is
6,870 cells within its box, 12,513 within sixteen of it, and has joined
frozen water by sixty-four. So `water_body` is bounded on purpose --
`within=` the rectangle the question is about, and past `limit=` a
`Refused` that says to pass one -- and filtering its `columns` by
waterline is what gives one surface; a writer that follows water, as a
road's split check does, bounds itself the same way and refuses water it
could not follow far enough to say.

**Falling water is amount 8 at every level, and flowing water never
waterlogs -- but two sources do.** `LiquidBlock.getFluidState` reads
`min(level, 8)`, so `water[level=9]` and `water[level=15]` are the same
fluid as `level=8`: falling, amount 8, and reaching the sides with 7
wherever it lands. Counting a falling cell as 8 less its level past 8
calls the level-9 water beside the Roman town's drain a 7, and reports a
flow it feeds as cut off when the game keeps it.
A container -- a stair, a slab, a fence -- takes only a source
(`SimpleWaterloggedBlock.canPlaceLiquid`; never a double slab), so a dry
stair beside one source, or beside any flow, is a wall the water stops at.
But a cell two sources reach through their walls, over a block that is
solid or a source, becomes a source itself (`getNewLiquid`, under the game
rule `WATER_SOURCE_CONVERSION`, on by default), and a dry container there
is waterlogged: a new source where the plan drew a dry step. And the tag
water asks a cell for, `washed_away_by_fluids`, holds water and lava
themselves, so "can water enter it" is true of a flow beside a flow --
`contained` asks "holds no water" besides, or it reports water running
into water. `survey`'s one amount model is what `contained` and `starved`
both read, and `tests/test_survey.py` holds every level 8..15 to it both
ways. The model reports every side the game's rules let water into, where
the game takes only the sides nearest a way down -- a refusal it would not
need, never a leak missed. A plan of the world's own blocks has no leaks
by construction, so what checks the model against real water is what it
puts in `standing` from such a plan: over the cells of JeffWorld's settled
big lake, city moat and frozen lake (377,836 of them, read-only) that is
74 sides, and the game's own `getSpread` accounts for every one -- 57 are
that over-report, and 17 are cells the game itself will run water into at
its next block update there. Those 17 are **not repaired**: settling or
sealing them is world work, and the owner's choice. Nine are air at z=0
in the ruined portal beside the big lake, (-737, 62, 0), (-736, 62, 0),
(-734, 62, 0) and (-729..-724, 62, 0), each beside one of the lake's
sources at z=-1 -- six over the portal's blackstone, and the three at
x=-736, -734 and -726 over air; (-754, 63, -1) and (-753, 63, -1) are beside
a bank's falling water at z=0; (-561, 63, -4) beside the fortress moat's
edge at (-560, 63, -4); (-518, 63, -31) and (-517, 63, -32) beside a
source in the sand bank at (-517, 63, -31); (-270, 66, 238) beside the
city moat's source at (-269, 66, 238); and (-350, 45, 221) and
(-348, 45, 222), over a hole by the frozen lake, beside a flow at
(-350, 45, 222) and falling water at (-349, 45, 222) (all read
2026-10-22, and again on 2026-10-23).

The walled city's moat is the falling-water shape at its largest: eleven or
twelve blocks of `level=8` under one skin of sources, poured in from the
top, so it is not `still`, and no bubble column stands in it --
`BubbleColumnBlock.canOccupy` takes a liquid block only where its fluid is
a source (javap, 26.3), so magma on its bed raises a column no further than
the sources at its foot. No writer that checks its water lays that shape:
a source written over air falls, and `contained` names every one a
`"falls"` leak, so the plan is refused (`set` and `fill` still write what
they are told). `Builder.basin` is the replacement -- every cell a
source, from a floor up, the floor lined over any hole -- and a moat laid
by it is still from bed to surface (`tests/test_basin.py` lays one twelve
deep in the trench the skin would have fallen into).

**Water meets a wall at the grid layer on the face, and only the game's
own test can say which.** Whether water passes from one cell into the
next is `FlowingFluid.canPassThroughWall`: the two collision shapes'
faces where the cells meet, merged, must not cover it. Water's design
read a face as `getCollisionShape().getFaceShape(face)`, and the probe's
own proof refused that model: a pointed dripstone, offset at the origin,
keeps an empty grid layer outside its cell, so the game lets water pass
north into an extended sticky piston where the face shapes say the two
together are whole. The game's `Shapes.mergedFaceOccludes` cuts a shape
at its own grid layer nearest the face, and only where the shape ends on
it, so a fence, a block and a half tall, shows its top nothing. And
chains and bamboo collide on thirty-seconds, which the light-face reader
refuses outright; the water masks count only the sixteenths a shape
covers whole, rounding inward. None of it is taken on trust:
`tools/probe_block_shapes.py` runs the game's private `canPassThroughWall`
itself over every ordered pair of the 338 distinct collision shapes along
all six directions -- 685,464 calls -- and writes nothing on one
disagreement, and it calls `canHoldAnyFluid` by reflection rather than
restating it, whose tag holds water and lava themselves (above).

**A drain's magic floor writes into the ground, and the water it leaves
beside it comes back.** The two drains written by hand -- the Roman town's
(`tools/roman_city/jw_groundwork.py`, `drain`) and the secret lab's
(`tools/secret_lab/m1_groundwork.py`, `wetfill`) -- took the bed to fill
from off `OCEAN_FLOOR`, and where that map stood at the plane or above it
fell back on a floor nothing measured, 58 and 60, and filled dirt from
there up. On the pristine snapshots (read-only, 2026-10-22) that floor lay
under a bed at the plane or above it in 151 of the Roman loop's 1,887
columns and 66 of the lab's 3,573: 604 and 264 cells under the bed
rewritten with dirt. Each cut the water over its plane to air, beside
water it left standing, which runs back in at the next block update --
the lab's plaza was laid over it, and 22 cells of it still stand at y=65
under the plaza's smooth quartz (JeffWorld, read 2026-10-22) -- and a fill
can take away a flow's feed, which the game re-reads and dries
(`getNewLiquid`; a source it never re-reads). `Builder.grade` is a drain
now: `drain=True` stands every wet column on the bed the column reader
finds, refuses a lid, refuses a fill that starves flowing water
(`survey.starved`) unless `allow_dam=True`, refuses a cut that leaves
water against air unless `seal=` walls it off where it stands, and names
the water it left `beside_drained`. `tests/test_grade.py` runs both loops
as grades (Roman: `cut=False, fill=False, drain=True, retain=None,
clearance=0`; lab: `cut=False, fill=True, drain=True`) over a pond whose
bed is the plane, and nothing under a bed moves; a target under a bed
takes the column down to it, bed and all, as a cut would, and is counted
drained. The scripts stay historical.

**Water a script wrote stands until something updates beside it, so its
leak is invisible until it happens.** The game moves water on a scheduled
tick, which `LiquidBlock.onPlace`, `updateShape` and `neighborChanged`
set (javap, 26.3; water has no random tick), and a block written outside
the game schedules none: it stands where it was put until a block beside
it changes, and then runs. JeffWorld's aqueduct
(`tools/roman_city/jw_groundwork.py`, `aqueduct`) holds its channel at
(477, 73, 451..495) with its south end open onto air at z=496 -- nothing
of the arcade or its springhouse stands south of it -- and the
castellum's spout basin at (467..472, 64, 442..448) stands over an air
trench at y=63, x 469..471, fourteen of its twenty cells of water over
nothing and one more on an oak log (read 2026-10-22: `contained` over the
world's own cells puts each of the fourteen in `standing`, beside the
spout's own fall from (472, 69, 445), the fifteenth it names there). Both
have stood since they were written, and both pour the first time a block
beside them changes. So the writers that lay water
check it before anything is written -- `extrude` refuses a channel's open
end unless `spill=` names the cells it falls through, `furnish` a tub
with a gap or a spout running past its piece's `spill`, `basin` a gap in
its bank -- and a channel is laid level, since one laid down a slope runs
out of itself at every step. JeffWorld's Roman fountain at (350, 350) is
the other side of it: the source on its pillar runs into exactly the
eight cells beside and under it, and with those as its spill it is held.
Neither leak is repaired: world work, the owner's.

**A mix is a proportion and a picture, and a die keeps only one.** A die
per cell gets the weights right and the picture wrong: television static.
The lake bed was redone for it (`tools/lake/rebed.py`), and the Roman
forum floor in JeffWorld still is static — of its 2,913 paved cells, 24.9%
of neighbors match, against 29.6% for independent draws from its mix.
Thresholding smooth noise at the weights gets the picture and loses the
weights, because value noise piles up mid-range: over `ROAD_MIX`, andesite
goes from 25% to over half and mossy cobblestone from 5% to none.
`craft.style.Mix(clump=)` rolls once per `noise.patch` instead, which
keeps both.

**A mix is a field, not a draw.** A list of `(block, weight)` pairs is
drawn from the session's `rng` in write order, so every list-mixed surface
is a function of every draw before it: paving one more row of a 6×6 floor
early in a session re-rolled 96 of the 131 surface cells of a road laid
after it -- as many as two unrelated rolls would. A `Mix` handed to `set`,
`fill`, `level_pad`, `road` or `pave` is picked at each cell it lands in,
so the same Mix over the same cells is the same blocks in any session, and
the same bytes, because a Mix fill is a sweep in `y, z, x` order, never a
`save.fill`, and the order a sweep writes is its palette's (see "Set
iteration order reaching the bytes" above). The lists stay
lists, drawn exactly as before, since changing how they draw would change
every build already made with them. And a pick belongs to a cell, so a Mix
is never one exact state: a placement of one, or a stair, vault or
railway rule given one, is a `TypeError`, because which cells a door
writes and what a stair replays depend on the one block each is. (The
rules that came later -- `Roof`, `Facade`, `Opening`, `battlement`,
`Piece` -- take one in their whole-block roles, picked at each world cell
as the plan is made, and nothing replays it.) Teaching the plan's name check to read a
Mix took away the early refusal every one-block argument had been getting
from it for free. A flight's `rail=` is set only where the floor beside the
well is found, so a Mix rail over a well with no floor round it was taken
without a word and the flight built. Each such argument now refuses a Mix
itself, before anything is read, and `tests/test_style.py` holds each one
to that with any chunk read made to fail.

**The game's test server answers three ways wrong until it is driven the way
the game drives itself.** Read off the 26.3 bytecode with javap and then run
(2026-11-22). First, a structure is not placed as
an offline write leaves it: its cells are, but the runner then fences it in
barrier blocks with full updates, notifies the comparators beside every block
entity, deletes every scheduled tick in the box, and lets two setup ticks run
before the test's first line. A stale dust line on the top face was a cross
by tick 0 while the same line one cell in stayed stale, a hopper had already
moved an item, and a comparator stored wrong stayed wrong, its correcting tick
deleted. So a case keeps one inert cell on all six sides of what it judges.
Second, the server ticks as fast as it can, so a fixed wait is no wait: 40
ticks passed before worker threads had generated a chunk forced 30 blocks
away. Every wait on the world is a condition, the runner's own readiness test
(`isPositionTicking` and `areEntitiesActuallyLoadedAndTicking`). Third, a
chunk can tick without running scheduled ticks: those also need the chunk's
entities loaded, which never happened in the chunks phase 0 seeded from a
region file and forced from inside a test, so a lamp stayed lit and a
comparator read 0 for 2,000 ticks while its piston moved and its hopper
emptied. A player's tickets load entities, so the framework's mock player
stood near that site -- registered with `ServerChunkCache.move` after it is
teleported, or the chunk map never sees it move and nothing spawns or loads
round it (0 monsters in 4,000 ticks in a dark room 35 blocks away, until it
was). Fresh chunks are otherwise: forced by ticket from inside a test with no
player anywhere in the level, every cluster `probe_machines.py --calibrate`
measured on 2026-11-23 -- 2 x 2 clusters 16, 256 and 4,096 chunks out --
came ready, entities loaded and ticking, inside its 60 s, as they did again
in the bench's own calibration launches, so the bench stands no players
(`PLAYER_REACH = "none"`); a seeded region still wants one: a run on
2026-11-23 forced the seeded chunks of a fixture copy with a registered
player three blocks off, and they were ready after 648 ticks (532 when it
was run again the same day); none has been tried without one. And the
runner keys its scheduled runnables by the runnable
in a hash map and runs those due on one tick in no fixed order, so the driver
is a pump run once a tick: protocol 1's one distinct runnable per tick,
scheduled before the first, and the bench's protocol 2 one
`GameTestSequence` event that throws until its execution has written its
result, which the sequence retries the next tick, so nothing goes into the
runner's map at all.

**The test server ticks while chunks generate, so a wait is a condition and
a bound is in seconds.** Phase 0 met the first half (above); the bench met
the second. `ServerLevel.setChunkForced` is a ticket and then a synchronous
`getChunk` to full status (javap, 26.3), and every execution of a batch
starts in one server tick, so forced that way about 4,400 chunks generated
one after another inside a single tick -- 37 s of it -- in the driver's first
development runs, and the bound on the await meant to cover them never
applied. Forced by the ticket alone (`ServerChunkCache.updateChunkForced`)
the server keeps ticking while worker threads generate, about 110 chunks a
second in those runs and 73 to 129 a second over the launches that vendored
the bench and LampSwitch, startup and save counted in; so the driver forces,
then awaits the runner's own readiness test with a bound in wall-clock
seconds -- 300 for a case's copies, 60 for a calibration cluster -- and never
counts ticks, which pass without waiting for anything. Every cluster
`--calibrate` forced on 2026-11-23 came ready inside its 60 s.

**A hash class is a residue, and a site can lie between classes.** The
game's default wire evaluator gathers the seven cells a dust updates in a
`HashSet<BlockPos>` and walks them in its buckets' order, and a piston
clears the cells it vacates in a `HashMap`'s (javap, 26.3), so where a
machine stands decides the order its neighbors hear of a change, and a race
between two of them can go either way by site. `Vec3i.hashCode` is `(y +
31z) * 31 + x` and a 16-bucket table takes bits 0-3 xor bits 16-19, so every
order a layout can meet is a function of its low corner's hash mod 2^20, its
residue; where no cell of its box grown by one carries across a multiple of
2^16 in the low sixteen bits, an interior site, it is a function of the 256
classes `low + 16 * high`. A site whose footprint crosses the carry lies in
none of them: (W + 31H + 961D + 993) / 65536 of all sites, 6.0% for a 3 x 2 x
3 layout, 19.2% for LampSwitch facing south or north and 17.8% east or west,
35.4% for a line 23 long in z, and every site of a narrow layout 68 or more
deep. The bench ran every layout holding dust or a piston at all 256 classes
and 16 seamed residues an execution, ten executions (2026-11-23), its driver
recording each copy's hash and the wire set as the game iterated it, every
one as `scenario.position_hash` and `wire_set_order` model it; and
`bench.locational` -- two pistons racing for one cell, the winner whichever
neighbor the dust's set meets first -- split 1,320 copies to 1,400, the west
piston at 128 classes and 4 residues and the east at the other 128 and 12,
each copy as the model named it. So a verdict lists the classes and residues
it ran at (`scenario.covers`), and a site at a residue it did not run at is
`static`, the refusal naming the shift onto one it did (`nearest_interior`).

**A wake that asks an observer about its own face makes it fire.** The
bench's wake gives every cell of a box one shape update and one neighbor
update, which is how a cell written stale is found: a machine at rest wakes
with no change. `ObserverBlock.updateShape` starts a pulse whenever the
update comes from the side it watches and it is unpowered (javap, 26.3), and
`Block.updateFromNeighbourShapes` asks every side, so the plain pass would
fire every observer, and no machine holding one could ever wake at rest. The
wake leaves observers out of its shape pass; a real change still reaches
one, through the `setBlock` of the neighbor that changed. The bench holds
both halves (2026-11-23): `bench.observer_rest`, an observer watching stone,
woke with no cell changed in all 10 copies, and `bench.observer_fires`, the
same observer watching a line of dust the wake makes a cross, fired two
ticks after its wake in all 2,720 -- a wake that records what changes rather
than judging it, so it teaches the play table nothing, and `proven.PLAYED`
names no observer.

**A repeater's `facing` is its input side, so a part takes `toward=`.**
`DiodeBlock.getInputSignal` reads the block at `pos.relative(FACING)` (javap,
26.3): a repeater "facing west" takes its signal from the west and gives it
east, the opposite of what anybody reading "facing" as "pointing" writes,
and every render draws both alike. A wall torch, a wall lever and a wall
button face away from the block they hang on, the same trap. So no `Part`
takes a raw facing -- `facing=` is a `TypeError` naming the argument to use
-- and `Part.repeater(at, toward="east")` writes `facing=west`. The game held
the mapping on 2026-11-23: the repeater rig toward each of the four sides lit
its lamp exactly 2 ticks after the lever (4, 6 and 8 at delays 2 to 4), and
each twin, the same rig with its repeater turned round, never lit its lamp
in any copy; LampSwitch's twin, its one repeater reversed, failed the same
way in all eight turns, none of 2,720 copies holding, and `Builder.machine`
refuses it as failed in the game (check 3), whatever `proof=` says; its static
check would refuse it too (check 12), its lamp a declared sink no lever
reaches.

**A default dust is a dot, and a dot powers nothing beside it.** The game's
default `redstone_wire` has all four sides `none` (the defaults table
generated from the game's own report), and a dust's sides decide what it
powers: one that points nowhere powers the block under it and none beside
it. So dust written bare -- by `set`, a bulk fill, a paste, the app -- powers
nothing sideways until a block update redraws it, and the game redraws it
only when something beside it changes. `Part.dust` writes a cross unless
`dot=True`, and a `Circuit` derives every dust's sides and settles its power
by the game's own wire rule over itself before anything is written, refusing
a dot something joins. The game held it on 2026-11-23: a lone dust over
smooth stone a ceiling lever powers, a lamp on each of its four sides, lit
all four within 2 ticks as a cross in every one of 2,720 copies -- 256
classes and 16 residues, ten times over -- and as a dot lit none in any.

**A digest is of the rule, the same placed or unplaced; `placed_digest` is
the layout as built.** A verdict is pinned to the layout it judged, and one
rule is placed in eight turns and hands, each its own structure in the game.
`Circuit.layout_digest()` is the sha256 of the rule's own cells, each state
complete and its lines counted from its own corner, so it does not move when
the circuit is placed or moved, and every verdict of a rule is keyed by it;
`placed_digest()` is the same text of the cells as the frame lays them --
the turned layout the game actually placed, which each verdict records. A
verdict whose `placed` is not the layout about to be written says nothing of
it, pass or fail, since that is what craft's turn of a state moving would
look like, so `proof_of` gives `run` only where the two agree and `static`,
naming both digests and the rerun, where they do not. The runs bear it out:
`fixtures/machines/amenities.json` holds LampSwitch's eight turns under one
pin and eight placed digests, its twin's under another, and every pin and
placed digest read back off the vendored fixtures is the circuit's
`layout_digest()` and the turned circuit's `placed_digest()` -- 16 of 16
there and in `itemways.json`, 146 of 146 in `parts.json` (read again on
2026-11-28, once every family was vendored anew; phase 1's `parts.json`
held 54).

**A run verdict is a layout at a turn, a hand, a hash class and a game.**
What the game ran was one structure, its update orders fixed by where it
stood, in one game, and `run` claims exactly that, so `proof_of` asks all
four before it says it: the verdict at this turn and hand must have placed
the layout about to be written (above); the site's hash class, or at a seamed
site its residue, must be among those it ran at; and `level.dat` and every
chunk the machine stands in must be at the DataVersion that ran it, since
nothing yet shows the game's own fixer turns an older chunk into the case
that ran. Any one missing is `static`, which the default `proof=` refuses,
saying which and how to earn it -- the rerun, the shift onto an interior
site, or `proof="static"` said out loud -- and a verdict of `fail` is
refused whatever `proof=` says. The game gave LampSwitch sixteen verdicts
this way on 2026-11-23, eight passes and its twin's eight fails, each a turn
and hand over 2,720 copies with a trace of its own, and the shipped table
reads `run, 26.4.1` at interior sites of classes 0, 137 and 255 in every
turn of a 26.4.1 world, and `static` at a seamed residue it did not run at,
naming the shifts. In a 26.4 world, older than the verdicts, it reads `static` at
those interior sites too, reason `older_world`.

**A schematic's size is the file's word.** Width, height and length are three
numbers in the file, and both twins set memory aside for them before looking
at the blocks. Run at `9846598` on 2026-12-23, a 139-byte `.schem` claiming
500x256x500 took either twin 512 MB before it was refused, and one claiming
4096x1024x1024, whose cells come to 0 in an `int`, opened in the C# as a box
of that size holding no blocks. So a reader holds the claim against the file
first: a `.schem`'s against the length of its block data, an entry being one
to five bytes (`_read_varints`), a litematic's regions against their longs,
and what costs the file nothing -- the blocks a structure leaves out, the
space between regions -- against a ceiling of 2**28 cells (`_check_cells`).
Cells a file holds have no ceiling, and unpacking stops by default at the
longest array .NET makes, so what the C# saves both twins open, but for a
structure file made from more explicit voids than the ceiling. `max_bytes`
and `max_cells` are for a caller reading files from strangers, and neither
bounds memory by itself: a list of empty compounds took 88 times its size
once decoded. World files are read as they were, a chunk unpacked whole. All
639 files on hand (18 `.schem`, 8 `.litematic`, 613 `.nbt`) read the same
before and after, in both twins.

**A paste's box is not its cells.** A paste leaves every `structure_void`
cell as the world has it, yet `_write_paste` journaled a paste with its air
on as its whole box, voids and all, and with its air off every cell but an
air -- a void among them -- and `finish()` settles exactly what the journal
holds. Voids are no rarity: a structure file with cells left out of it, a
litematic's uncovered cells, and every paste `Builder.machine` makes, which
is one tight box a chunk with a void in every cell it does not write. Run in
memory at `eb4cec8` (2026-11-23), a paste of `lamp, void, lamp` over a gold
block kept the gold and journaled the void, a one-cell paste of a void
carrying a minecart journaled its cell -- so `finish()` would have connected,
rebuilt the maps, dropped the POI and relit nine chunks round a chunk where
no block was written -- and an L of 22 cells journaled 32. `_write_paste`
journals the whole box now only where no void was skipped
(`voids_skipped`), and otherwise cell by cell, never a void: 144 stamps save
the same bytes as before, a void-carrying paste journals 57 cells for the 57
it writes where it journaled 60, and a paste of voids carrying an entity
journals nothing where it journaled 8.

**A plan of several pastes half-writes when one is newer than `level.dat`.**
The lower tier refuses a schematic made by a newer Minecraft than the world
per paste, as that paste's turn comes, so in a plan of several the pastes
ahead of the newer one have landed when it refuses -- and a machine is one
paste a chunk, each at its chunk's own DataVersion, in a world whose chunks
need not all be one version. Run in memory at `eb4cec8` (2026-11-23), a 26.2
save with one chunk restamped 26.3 and a lamp pasted into each chunk at its
own version: `_commit` raised "made by a newer Minecraft (DataVersion 5023)
than the world (DataVersion 4903)" after the first lamp stood, one write
journaled in one chunk. Every check of a plan belongs before its first
write, so both refusals are made there now: `Builder._paste_of`, through
which `stamp` and the machine writer make every paste, refuses a newer
schematic before `_commit` sees the plan, and `Builder.machine` refuses
every chunk it would write in that is newer than `level.dat`, naming each.

**A block entity keeps what it reads and nothing else, without a word.**
Given to a hopper, the game drops a key it does not know (`Bogus:1b`), an
item it has no entry for (`minecraft:iron`) and a slot past its five
(`Slot:7b`), and saves what is left; it keeps 64 ender pearls in one slot,
though they stack to 16. A misspelled key and a dropped item look alike
afterwards: an empty slot. So a contents value is held to the game's own
re-serialization case by case -- `tools/probe_contents.py` loads every case
of its corpus on 26.2, 26.3, 26.4 and 26.4.1, saves it twice, and writes nothing
unless every key given comes back -- and `craft.contents` refuses all four
before anything is written, the overfull stack included: no player makes
one, and a sorter counted for stacks of 16 would misread it (the witnesses
`w.unknown_key`, `w.unknown_item`, `w.slot_past_size` and `w.overstack` of
`fixtures/contents.json`, read from 26.2 and 26.3 on 2026-11-24, from
26.4 too on 2026-12-10, and from 26.4.1 on 2026-12-20).

**A comparator reading a container is float32 arithmetic in slot order,
and exact arithmetic misses the boundary.** The game sums each filled
slot's count over its stack's size in slot order, divides by the slots and
steps the result, every operation in `float`
(`AbstractContainerMenu.getRedstoneSignalFromContainer`). A hopper holding
a stack of 4 stone whose `max_stack_size` component is 7 and one of 6 whose
component is 12 is 3/14 full, exactly on a step, which exact arithmetic
reads as 4: float32 lands just under the step, and the game reads 3 (`fixtures/redstone.json`'s hand case
`the_stack_size_component_rounds_as_float32`, to which the model was held
on 2026-11-24). So `redstone.container_strength` rounds to float32 at every
step as the game does, and sums a double chest's halves in the game's
order, its right half first, since summed the other way they can read
another level.

**A hopper line keeps its timing in every tick order, and a container two
hoppers reach does not.** A hopper moves one item and then waits
`HopperBlockEntity.MOVE_ITEM_SPEED`, 8 ticks; one that was empty when an
item arrived acts 7 ticks after it, since `tryMoveInItem` sets its cooldown
to 8, less one where it has already ticked that game tick (javap, 26.3), so
a hand-off takes as long whichever of the two block entities the game
ticks first. HopperRun's five hoppers are made in another order in each of
its eight turns, and in every turn the first item reached the chest 29
ticks after the put and the 64th at 533, the bytecode's numbers to the
tick, in every copy (`fixtures/machines/itemways.json`, written by `python
tools/probe_machines.py --version 26.3 --all` on 2026-11-28, and again on
2026-11-29 with every trace and measure as before). Two hoppers
acting on one container are another matter: the one the game ticks first
moves first, and the game ticks block entities in the order they were made
-- a structure's in `StructureTemplate.buildInfoList`'s `(y, x, z)` order
of its cells (javap, 26.3), a world's in the order a chunk loads them, which
no hash class covers. In that run `bench.ticker_race` split four turns to
four, every one of its copies won by the hopper that order names. Its two
racers stand at one height and apart along x or z alone, so the race shows
the order along one axis at a time. `bench.ticker_race_2`'s two racers stand
apart along x and z both, at one height, and on 2026-11-29 (the same
command) it passed in all eight turns, 10 copies each, every copy's item
the one of the hopper first in `(y, x, z)` order, in four turns where `(y,
z, x)` would have named the other (`TickerRace2Tests`): x before z is the
game's as run. y before x still rests on the bytecode alone, since no run
has raced two hoppers at two heights. Outside the bench a layout whose hoppers
act on one container is refused (`scenario.ticker_ordered`), but for a
*tap*: a hopper S that one hopper P pushes into and the hopper F under it
pulls from, no hopper pushing into F, S pushing into a container with none
over it, F pushing into none, both enabled, and, read off the schematic's
stored block entities, S empty and both off their cooldowns -- with F
stored with room where a hopper pulls from it -- a slot empty, or a
stack short of its size -- since a full F waits on that hopper's schedule. There the order moves only the tick of F's pull,
by one, never which hopper takes an item. A hopper cart draining F, and
a filter whose room changes in play while something drains it, one that
fills or one emptied of a whole stack, stay dynamic with the rest API.md
lists, which a rule on a tap rules out itself.

**The wake counts a comparator's stored output, never a container's
contents.** A block entity whose saved data the bench's wake changes counts
as a change only where it is neither a container nor ticked by its block,
so a comparator's `OutputSignal`, which moves at rest only where it was
stored wrong, counts, and a hopper's items or cooldown, which its own tick
moves, do not. The same run showed both halves. Each of the twelve frame
rigs' twins -- its frame turned one eighth more than its comparator was
written to read, hung where no comparator reads it, or empty -- woke with
the comparator's `OutputSignal` corrected to what the frame shows (4 to 5 in
the third turn's) and the dust in front of it settling to match, two changes
counted, and failed by them (`fixtures/machines/parts.json`);
`bench.hopper_cooldown`, a hopper written at the template's
`TransferCooldown` -1, woke with the -1 rewritten to 0, recorded and not
counted, and failed only at its scenario's `Unchanged("rest",
block_entities=True)` (`fixtures/machines/bench.json`).
So a case that wants a container held still says so, with `Unchanged(...,
block_entities=True)` or `Holds`; a wake of zero says nothing of what a
container holds.

**The game rewrites what it owns, so a machine is written as the game would
leave it.** A hopper the game has ticked once holds `TransferCooldown` 0
while idle, locked or not (`HopperBlockEntity.pushItemsTick`, javap, 26.3):
written at the template's -1, `bench.hopper_cooldown` was found at 0 in all
10 copies and failed, as it was built to, while `bench.hopper_cooldown_rest`,
written at 0, held in all 10 (`fixtures/machines/bench.json`, 2026-11-28).
A minecart stood a rail's height up, as `MinecartItem.useOn` stands one,
falls the sixteenth to its cell's floor at its first tick off rails
(`OldMinecartBehavior.tick`, through `applyGravity` and `comeOffTrack`), and
an item frame's stored `Rotation` is replaced from its `Facing` whenever it
loads (`ItemFrame.readAdditionalSaveData` and `setDirection`) -- both read
off the bytecode (javap, 26.3), and both borne out by a run on 2026-11-29:
`python tools/bench_machine.py --make-seeded DIR --away` stood the sample's
frame at its cell's center with its yaw turned a quarter and lifted its cart
half a block off the ground, and `--seeded` over it
(`fixtures/machines/seeded/away.json`, `SeededAwayTests`) found the frame,
at the first read, back on its face with its `Rotation` from its `Facing`,
byte for byte what the writer writes, and the cart, 100 ticks on, on its
cell's floor with `OnGround` 1b.
So the writer writes each where the game would leave it -- a hopper at 0, a
cart on its cell's floor with `OnGround` 1b, a frame at the yaw and pitch
its facing gives -- and `Contents.read` and `Occupant.read` take what the
game rewrites as play. The runs bear out the converse, that what is written
as the game leaves it is kept as written: a scratch read-back of a stamped
HopperRun and frame-and-cart circuit on 2026-11-24, and `python
tools/bench_machine.py --seeded` over the same two written by
`Builder.machine` on 2026-11-28 (`fixtures/machines/seeded/hopper_run.json`),
each found every hopper at 0 before the put and after it, the cart's
`Motion` `[0.0d,0.0d,0.0d]` and `OnGround` 1b through 600 ticks, and the
frame at `Rotation` `[180.0f,0.0f]`; the second's game kept every byte the
writer stored, held again in
`SeededTests.test_what_the_writer_stores_is_the_games_own_text_of_it`.

**How much heap the test server needs depends on the order it runs its
batches in, and running out still exits 0.** The runner runs a launch's
batches in an order new to each launch -- a hash map's, whose keys hash by
identity (`GameTestBatchFactory.divideIntoBatches`, javap, 26.3). The first
attempt at `python tools/probe_machines.py --version 26.3 --all`, on
2026-11-28, gave the server the harness's default 4G: its first launch ran
out of heap straight after six batches of 4,740 to 5,975 forced chunks had
run back to back, while its second, the same cases in another order,
finished every test. The launch that ran out exited 0 with no report, since
the game's test main returns once it has started the server thread
(`GameTestMainUtil.runGameTestServer`, javap, 26.3), and the run refused
only on the results it was missing, 396 harness faults. So
`probe_machines.py` gives every launch `SERVER_HEAP`, 16G, which the worst
order taken whole -- the 55 positional
cases alone in 14 back-to-back batches of 2,391 to 5,979 chunks -- ran in
twice that day with no fault, and a server that runs out stops at once, a
harness fault naming its heap (`game_harness.EXIT_ON_OUT_OF_MEMORY`,
`game_harness.log_faults`). The second attempt passed at 16G with no
`OutOfMemoryError`, though neither of its launches drew more than four
heavy batches in a row. Phase 3's `--all`, on 2026-11-29, ran 42 batches a
launch, 144,246 and 144,012 chunks, at the same 16G with no
`OutOfMemoryError` in either server's log. The sixth group's `rams` and
`adders`, whose cases are the largest yet, were run at `--heap 24G`, and
so is every `--all` since: 26.4's, on 2026-12-10, with no harness fault
in either launch, H1's, on 2026-12-14, both servers exiting 0 and every
gate holding, and 26.4.1's, which ended on 2026-12-22, every gate
holding.

**A stroke is three ticks, two of them a block that belongs to no machine,
so a box is still only when it holds no moving piston.** A lever thrown at
tick t gives the piston its neighbor update at once, but what that queues
is a block event, run at t + 1 (`checkIfExtend`, `triggerEvent`; javap,
26.3): `moveBlocks` then sets a `moving_piston` with a block entity in
every cell the stroke fills, and the base says `extended=true` at once;
the block entity adds half the travel a tick
(`PistonMovingBlockEntity.TICKS_TO_EXTEND` 2) and sets its block down at t
+ 3, and a return is the same three. Read at t, nothing has moved; read at
t + 1 or t + 2, the cells hold blocks of no rule. So a scenario waits on
`Still` -- no moving piston in the box and no scheduled tick pending, on two
readings running -- and the writer counts a machine it finds out or
mid-stroke (`BuildFinish.machines_not_at_rest`) rather than comparing it.
The game held the arithmetic on 2026-11-29 (`python tools/probe_machines.py
--version 26.3 --all`): every piston rig in `fixtures/machines/motion.json`
that measures a stroke, and RetractableBridge in all eight turns
(`fixtures/machines/pistons.json`), went out in 3 ticks in every one of its
2,720 copies, and the twelve pushing rigs, the five other sticky rigs and
the bridge came back in 3 -- the two blocked rigs, the jammed one and the
quasi one never move, and the four that push a line of twelve or carry or
leave a block measure the way out alone -- and the bridge's `mid`, a snapshot
taken a tick after the lever, holds the two moving pistons and the base
already extended.

**A piston's `facing` is the way it pushes.** The arm leaves by the side the
base faces (`checkIfExtend` resolves the push from `pos.relative(FACING)`;
javap, 26.3) -- the opposite of a repeater, whose `facing` is its input --
and a render draws a piston's face as a square of color whichever way it
points. So `Part.piston` takes `pushing=`, the side its arm goes out of,
under the name of what it does, and refuses `extended=`, since a machine
is written at rest. On 2026-11-29 (the same command) a piston and a sticky
piston pushing out of each of the six sides each moved its block one cell
that way in all 2,720 copies, and each plain piston's twin, the same rig
with its piston a quarter turn away, left the cell it was built to fill
empty in every copy (`rigs.MOTION_TWIN_FAILS`); a sticky rig's twin is a
plain piston pushing the same way, which shows the pull, not the facing.

**A block at a piston's face never powers it, and a piston reads past its
own cell.** `PistonBaseBlock.getNeighborSignal` (javap, 26.3, 0-141) asks
each neighbor but the one the piston faces, then its own cell as a
neighbor below, then each neighbor of the cell above but the piston's own
cell. So a redstone block at the face powers nothing; one two above powers
it, and so does one diagonally above and ahead; and one straight above
powers a piston facing sideways, as a neighbor, but not one facing up,
where it stands at the face and is no neighbor of the cell above. The
first three are hand cases of `fixtures/level_stage.json`
(`power_in_front_powers_nothing`, `power_two_above_extends`,
`power_above_and_ahead_extends`), which the model, the game over the
probe's grid and the game inside its test server answered alike on
2026-11-29 (`python tools/probe_level.py
--version 26.3 --older 26.2`); the facing-up answer is the jar's own,
asked through the probe's Java on 2026-11-28, and the 4,096 drawn pistons
of the level stage's run, every facing among them, agreed with the model that
gives it (`redstone.quasi_powered`). It is why RetractableBridge feeds its
piston from beside it at its own level, through a block of casing over a
dot of dust (below), and why none of the cells its quasi reach reads
shows a signal.

**A powered piston that does not move waits for an update.** A piston
written powered and retracted against a block it cannot push is at rest by
the game's own rule: `checkIfExtend` queues nothing where the resolver
fails, and nothing asks again until a neighbor changes. A piston powered
only by what its quasi reach sees is the same: the lever's own updates do
not reach it, so it stands armed until something beside it changes. On
2026-11-29 (`python tools/probe_machines.py --version 26.3 --all`) the
jammed rig -- a piston powered by a block of redstone behind it, obsidian
before it -- woke with no cell changed in all 2,720 copies, while its twin,
cobbled deepslate in the obsidian's place, went out at the wake, three
cells changing; and the quasi rig, powered from two above, stood armed
after its lever until a second wake set it going, three cells changing,
while its twin, its lever a cell higher, never moved. So the writer's rest
check refuses a piston of the machine's held back at rest, since it fires
the moment what holds it goes, and a piston written stale is not at rest
whatever it looks like.

**A dust kept a dot feeds the block under it and nothing beside it, which is
how a piston is fed at its own cell.** A dust gives its power to the block
it stands on whatever its sides, and a dot gives nothing sideways
(`RedstoneWireBlock`). RetractableBridge's lever stands on a block over a
dot of dust, which powers the block of casing under it beside the piston,
at the piston's level: of the cells the piston's quasi reach reads, none
shows a signal, so the piston answers one input in both directions, which
is what the static model reads. The game held it on 2026-11-29 (the same
command): the bridge went out and came back as the lever was thrown and
thrown back in every one of 2,720 copies in each of its eight turns, at
every hash class and residue the run stood it at.

**A sticky piston pulls only what stands on its arm, and only a block the
game both pushes and pulls.** Its return pulls the block two before it
where that block can be pushed toward it without being destroyed and
reacts `PUSH_PULL`, or is a piston, and otherwise takes only its arm
(`triggerEvent` 427-527; javap, 26.3); `motion.resolve` says why in
`PushSet.unpulled`. The pull rigs of `fixtures/machines/motion.json` held
all four outcomes on 2026-11-29 (the same command), each in 2,720 copies:
glazed terracotta pushed out and left there (`left_out`), a piston pulled
back whatever its push reaction (`pulled_piston`), obsidian two before the
arm left where it stood (`left_ahead`), and nothing two before it, the arm
gone (`arm_gone`); each twin, the same rig with a block that is pulled, or
a piston that is not sticky, failed at that step in every copy.

**An immovable block beside slime blocks nothing, and one ahead of a line
stops it.** The resolver drags what stands beside a sticky block only where
it can move, and skips the rest (`addBlockLine`; javap, 26.3), while
anything in the line it pushes must move or the push fails. The rig
`part_sticky_pull_blocked` shows both in one: slime with obsidian on it
and stone above the cell it is pushed into goes out leaving the obsidian
where it was, and coming back, the stone it drags meets that obsidian, so
the pull fails and the slime is left out with the arm gone. It held in all
2,720 copies on 2026-11-29 (the same command), and its twin, with no
obsidian, brought both back; the level stage's hand cases
`obsidian_blocks_the_line` and `bedrock_blocks_the_line`, and the 20,480
drawn configurations with obsidian and bedrock in their pool, agreed three
ways the same day (`python tools/probe_level.py --version 26.3 --older
26.2`).

**The resolver never sees a retracting piston's own arm, so a level that
records its writes cannot ask a stroke.** `moveBlocks` sets the arm's cell
to air before it makes the resolver (javap, 26.3), so a sticky piston's
pull is resolved with no arm in the way; asked of the raw world, with the
arm still standing, the same resolver fails (`tests/test_motion.py`,
`test_retracting_raw_the_arm_blocks_the_pull`). A level that records its
writes and withholds them, as the level stage's does so that one update's
answer is exact, hands the resolver the arm the game has already removed,
and would report refused a pull the game makes. So `tools/probe_level.py`
asks the resolver retracting with the cell before the piston empty, and
never asks a stroke; what it leaves, the pull's composition, the pull rigs
held in the game (above). Its run on 2026-11-29 said as much in its last
line: "not asked: what a stroke moves once it starts, any tick, any
entity".

**A piston clears the cells it leaves in a hash map's order, and a straight
push leaves none.** `moveBlocks` gathers the cells it moves in a
`HashMap`, takes out each destination and the arm's cell, and gives what is
left air and its shape updates in the map's order (javap, 26.3), so a
stroke that leaves cells behind -- a sticky block carrying a branch, a
sticky piston pulling -- updates them in an order the site fixes, and a
straight push leaves the map empty. `bench.clear_order` is built so that the
order decides which of two observers fires first and so which of two
pistons takes the cell between them; on 2026-11-29 (`python
tools/probe_machines.py --version 26.3 --all`) its 2,720 copies split 1,320
to 1,400, the 256 hash classes 128 to 128 and the 16 residues 4 to 12,
every copy's winner the one `scenario.bucket`'s order named, while every
piston rig and the bridge left one trace across all of its copies.

**A moving piston's block entity carries the block and the stroke, and
`source` marks the arm.** A tick into the bridge's extension (its `mid`,
2026-11-29, `fixtures/machines/pistons.json`) the deck's cell holds a
`moving_piston` whose block entity stores `blockState` (the deck block, in
26.3's form, a bare id where the state is its default), `components`,
`extending` 1b, `facing` (1b, up), `progress` 0.0f and `source` 0b; the
arm's cell holds one carrying the head, `type` and `short` and all, with
`source` 1b. The game marks the arm so, as it marks the base itself when a
retraction turns it into a moving piston (`moveBlocks`, `triggerEvent`;
javap, 26.3), and no machine of this phase is written mid-stroke: a moving
piston in a rule's cells is refused, and found in a world it is counted as
not at rest (above).

**A casing class opens on its second member.** Two blocks the generated
facts cannot tell apart run the same machine the same way only as far as
the facts are complete, so `proof.py` grants `equivalent` to a casing the
game never ran only once two members of its class have passed at that turn
and hand and none has failed. On 2026-11-29 (`python tools/probe_machines.py
--version 26.3 --all`) LampSwitch's cross on andesite and HopperRun's each
passed in all eight turns with the stone rule's measures in every copy
(`lit_after` 2 and `dark_after` 6; `first_in_chest` 29 and `all_in_chest`
533), and the probe wrote the two classes open (`proven.CLASSES`). The two
members of LampSwitch's class stood at disjoint seamed residues in every
turn, so at a seamed site the grant rests on the one that stood there, and
`str(proof)` says so.

**The game hangs a frame where its `block_pos` says, whatever `Pos` it was
stored at.** Where a stored frame's `block_pos` is within 16 blocks of the
cell its `Pos` falls in, the game sets its `Pos` from that block and its
facing as it loads it (`BlockAttachedEntity.readAdditionalSaveData`,
`setDirection`; javap, 26.3). `python tools/bench_machine.py --make-seeded
DIR --away`, on 2026-11-29, stood the sample's frame at its cell's center,
`[-466.5, 64.5, 10.5]`, and `--seeded` over it
(`fixtures/machines/seeded/away.json`) found it at the first read at
`[-466.5, 64.5, 10.96875]`, flat against its block; the cart lifted half a
block in its cell kept nothing of the lift, on its cell's floor 100 ticks
on with `OnGround` 1b. So `Occupant.read` reads such a frame as the frame
it is, and what the game rewrites, "The game rewrites what it owns" above
says.

**An item sorter is a tap, held to what its layout stores, and a placed
structure shows one tick order.** Every item sorter has a filter hopper F
pulling from a stream hopper S that another hopper P pushes into: two
hoppers acting on one container, which `scenario.ticker_ordered` names as
ticker-ordered, so the probe refused every sorter outside the bench. The
bytecode says this shape is safe (`HopperBlockEntity`, javap, 26.3): an
item pushed into an empty S sets S's cooldown to `8 - k`, so S pushes it on
7 ticks later in either order; F, idle, pulls it in the tick it arrives or
the next, then waits 8, and the next item comes at least 7 behind. So which
hopper takes each item is the same in every order, and only the tick of F's
pull moves, by one. But that holds only of a layout stored the way the
argument needs, and the first draft of the exemption passed layouts whose
outcome the order decides. A model of the three hopper methods -- a model,
not the game -- gave a chest of 20 over S the filter 21 and the line 19 in
three tick orders and 20 and 20 in the other three, split an S stored
holding one item three orders to three, and let an F stored at a cooldown
of 8 take four of five items or five; and the design's checker found that a
full F with a hopper under it waits on that hopper's schedule. So a tap is
read off the schematic's stored block entities, never its states alone: one
pusher, the hopper under S pulling, S pushing into a container with none
over it, F pushing into none, both enabled, S stored empty, both off their
cooldowns, and F stored with room. A placed structure ticks F before P in
every frame -- F is a block lower, and `(y, x, z)` sorts y first -- so
`fixtures/machines/sorters.json` (written by `python tools/probe_machines.py
--version 26.3 --family sorters` on 2026-11-29) shows that order alone, its
three sorters at every measure of the arithmetic in all 2,720 copies of
each of their eight turns. The other order was shown by a development run
the same day: the sorters of three kinds and of one, their empty hoppers
stored with no block entity so that the game made those, and their tickers,
before every stored one, held in 32 of 32 copies in all eight frames with
every count the same and each slice one tick early (31, 550 and 749; 727,
670 and 869), and with the lead alone made first, slice 0 alone moved (31,
727). No fixture can hold that order -- `scenario._keepers_without` refuses
a block-entity block stored with none, and the run lifted it in scratch --
and the seeded run, which reads counts and no tick, says nothing of it.

**A sorter's gate is written loaded, so what goes in is what the chest
gains.** A gate hopper that unlocks pushes the item it holds and pulls one
from its filter in the same act (`HopperBlockEntity.tryMoveItems`: push,
then pull, then a cooldown of 8; javap, 26.3), and the lock is back 6 ticks
after the pull -- comparator 2, repeater 2, torch 2 -- before the gate acts
again. So a filter at rest holds 41 of its kind, the most a five-slot
hopper with its four named sticks reads as 2 (`analog.items_for`), and its
gate 1: each item of the kind that reaches the filter sends exactly one
into the chest. Written empty, the same slice keeps the first 42 of each
kind it is fed, filling itself to that rest, and its chest comes up 42
short of what went in (read off the same arithmetic, never run).
`ItemSorter` writes the 42 with it, which the
example says and asks to be left there. The game bore it out twice on
2026-11-29: in every copy of `sorters.json`'s passes each chest held its
whole feed at `all_<i>` and nothing else at the end, each filter 41 of its
kind and 45 in all and each gate 1; and the seeded run
(`fixtures/machines/seeded/machines.json`, `tools/bench_machine.py
--make-machines`), a sorter of three kinds written by `Builder.machine` into
a copy of `fixtures/modern/` and fed in place, found 72 iron ingots, 16 gold
ingots and 16 redstone in the three chests, the 3 coal in the overflow
chest, every filter at 41 and every gate at 1.

**A stacked piston pair on one top line moves together, the lower one by
quasi-connectivity: 3 ticks out and 3 back.** PistonDoor feeds its four
sticky pistons from one line of dust on its lintel. Each upper piston has a
powered lintel block over it; each lower one has nothing powered beside it,
and is powered only because `PistonBaseBlock.getNeighborSignal` asks the
cells round `pos.above()` as well (javap, 26.3), as `redstone.quasi_powered`
reads it -- and it hears of that only when the piston over it changes, which
could have cost the lower pair a tick, or left them armed. It does neither:
`fixtures/machines/doors.json` (written by `python tools/probe_machines.py
--version 26.3 --family doors` on 2026-11-29) has the door shut 3 ticks
after the pull and open 3 after the second in every one of 2,720 copies in
each of its eight turns, a moving piston in the upper west doorway cell a
tick after the pull, and gate 8 replaying all four travels each way, `128
travels of 16 cases replayed, 0 still poses with none`; the twin, its lower
west piston not sticky, left that leaf in the doorway in every copy. The
same run's door, written by `Builder.machine` and worked in place in the
seeded run, read shut at `closed` and open at `opened`, its box at `open` as
it stood at first.

**A case's executions share one clock, so a scenario sets it once, first.**
The runner starts a case's five executions in one batch and each then waits
on its own chunks, so they run staggered in one level with one clock, and
`GameTestHelper.setTime` sets that clock for every test of the batch. A
clock one execution sets after it has begun lands mid-step in the others.
The core set's first group met it in a development run of 2026-11-30 (its
design's `proto/sensors.py`): NightLights and DaylightClock, each setting
the clock twice in one scenario, failed in six and four of their eight
frames, another execution's `SetTime` landing in this one's wake; set once,
as the first step (`proto/sensors2.py`), both held in 10 copies of 10 in all
eight. So `scenario._at_rest_rule` lets a `SetTime` stand only as step 0,
before the wake -- every execution then sets the same time at its own tick
0, the tick it is placed -- and refuses one anywhere else, saying why; and a
time-reading rule is proven by scenarios that each live at one time. The
vendoring runs of the families `lights` and `clocks` that day set the clock
that way in every scenario that sets it, and every rule case held in every
copy. What no single case can show, then, is a machine going to night and
coming back: DaylightClock's `dawn` is run from its night stand
(`DaylightClock.night()`), the one case shape allowed to start away from
rest, and the round trip in one world is the seeded run's (`python
tools/bench_machine.py --make-clocks`, `--then time 18000` and `--then
time 6000`), vendored that afternoon.

**A daylight detector reads the sky on a beat of 20 game ticks, so a measure
from the clock is a spread and a `Delay` from the detector is exact.** Its
block entity re-reads the sky only when `getGameTime() % 20 == 0`
(`DaylightDetectorBlock.tickEntity`, javap 26.3), and where that beat falls
against a case's ticks is the launch's game time, so the same case turns at
a different tick in each copy. In the clocks family's vendoring run (`python
tools/probe_machines.py --version 26.3 --family clocks`, 2026-11-30) the
daylight clock's lamp lit between 5 and 24 ticks after the clock was set to
18000 and went dark between 11 and 30, its traces differing copy to copy,
while the repeater turned exactly 2 ticks after the detector did and the
lamp lit exactly 4 after the detector fell at dawn, in every one of the 80
copies of each. A scenario holds one such `Delay`: a second starts only
once the first is over, by when what it counts from has passed, and a
development run of the design's review that day (`daylight_delay.py`)
failed its second for that reason. So `probe_machines.deterministic_required`
does not ask one trace of a layout holding a detector, whose arithmetic is
held by the `Delay` instead, and its record says `deterministic: false`
where the traces differed. The night lights, which wait 21 ticks or more
before they read anything, came out one trace in every case that passed
all the same.

**An observer's output is a pulse, never a level.** `ObserverBlock.tick`
powers it and schedules one more tick 2 on, which clears it (javap 26.3), so
what it feeds sees 2 ticks of power, which a lamp holds for 4 more. The
sensors family's run (2026-11-30) held ObserverTap to it in all 24 of its
cases, 10 copies of 10: the lamp lit 2 ticks after either throw of the
lever, still lit at 7 and dark at 8. So the catalog's "concealed lighting
with observers" was built with none: SwitchedLights carries the lever's
level up a wall through two torches, and lit its four lamps 4 ticks after
the pull and kept them lit until 8 after the push back in 2,720 copies of
2,720 in each of its eight turns (the lights family's run, the same day);
the observer's rules are ObserverTap and DaylightClock, where an edge is
what is wanted. The static model follows no pulse, so a net through an
observer is unjudged and its rule written only at `run`. An observer is
written unpowered, always: one written into a chunk powered, with no tick
scheduled, is never cleared -- only its own tick and `onPlace`, when the
game itself places one, clear it, and an offline write runs neither -- and
the rest model names a stored powered one `"stuck"`.

**Two comparators in subtract mode make a latch, and its lock repeaters keep
a margin of two ticks.** The well-known hopper clock keeps its direction in
a redstone block between two sticky pistons, which cannot be written at
rest, since one of them stands out. HopperClock keeps it in its two
comparators instead: each reads its own hopper from behind and takes its
side input from its own hopper's lock line, the line the other comparator
drives, so comparator A says "A holds items and is not locked", and that,
through a repeater, locks B. The margin is the lock repeaters' delay of 3
(javap 26.3): when A has pushed its last item at `e`, comparator A's side
is high at `e + 8` and B is unlocked only at `e + 10`, so B's first item
reaches A after comparator A is already held down; at delay 2 it would land
in the tick the side rises, and the order of the two within that tick would
decide whether the latch holds -- the arithmetic's answer, since no run has
tried delay 2. The clocks family's run (2026-11-30) held it at 1 and 5
items in all eight turns, 2,720 copies of 2,720 a turn, the hoppers ticked
in both orders across the turns: the lamp rose at 6, 26 and 46 and at 6, 90
and 174, as `16 items + 4` says, and stopped mid phase every nugget was home
within `70 + 16 items`; a development run of the design's review that day
(`hopper_stop.py`) had stopped it at 59 phases in both tick orders, every
item home each time and the clock starting again as from rest.

**Rain reads as dusk.** The game blends the sky light level toward its night
level in rain and in thunder (`WeatherAttributes`, javap 26.3, 2026-11-30),
so an inverted daylight detector under open sky reads about 3 at noon in
rain. The night lights come on in a storm, and the daylight clock blinks as
one starts and as it ends: "night" is the sky, not the clock, and an
inverted detector reads above 0 from about 12040 to 23960 by the jar's
`data/minecraft/timeline/day.json`. No run has made rain -- the bench pins
the weather clear (`game_harness.BENCH_RULES`) -- so this is the bytecode's
answer, and the writer says it in `MachineResult.unjudged` of every machine
holding a detector, as the examples say it in their `use()` lines.

**A trapdoor answers in the tick of its update, and the probe's grid cannot
hear it open.** `TrapDoorBlock.neighborChanged` (javap 26.3, 0-129) reads
`hasNeighborSignal` and, where that is not the trapdoor's `powered`, writes
`powered` and `open` both to it at once, with no tick scheduled; a hand
opens a wooden one whatever the lever says (`useWithoutItem`, `toggle`),
and the lever's next change sets it again. So `HatchEntrance` expects each
trapdoor open in the tick of the pull and shut in the tick of the push
back, and the game held it in every copy of the hatch's 24 rule cases
(`python tools/probe_machines.py --version 26.3 --family entrances`,
2026-11-30): 10 of 10 at width 1, iron and oak, and 2,720 of 2,720 at width
2, in all eight turns, each twin -- the blocks that carry the lever's power
glass -- failing in every copy; the seeded run of that evening read the iron
hatch open and powered in its lever's own tick. Where `open` moves, the
trapdoor also plays its sound and sends `BLOCK_OPEN` or `BLOCK_CLOSE`
(`playSound`), and the sound is drawn through `level.getRandom()`, which
the probe's grid refuses as a read of the world. So `trapdoor_update` asks
of each neighborhood the three states of four that play nothing -- the two
at rest and the one that sets `powered` alone -- and leaves the fourth
unasked, which it counts and checks: in the run that wrote it (`python
tools/probe_redstone.py --version 26.3`, 2026-11-30) 1,024 of its 4,096
neighbor updates, every one a pose whose `open` and `powered` are equal,
one a neighborhood, or the run would have refused. A model that read the
signal wrong would part from the game in one of the three it asks; the
opening itself is held by the premises' digests of the trapdoor's methods
and by the hatch's runs. A sculk sensor hears that game event, and the
writer's sensor rule counts no trapdoor (`standing._HEARD`), which
`HatchEntrance` says.

**Dust on a trapdoor its own line opens is play, so the settle calls it
unknown.** A shut top trapdoor has a rigid top that dust, a repeater, a
torch or a lever stands on, and an open one none (`block_facts`: `dust` 3
shut, 2 open), while what it conducts and gives is the same either way. The
settle read every cell's footing and every dust's shape once, from the
cells as laid, since no play property had ever moved either; the trapdoor's
`open` is the first. With the family put in roughly, in a scratch copy, a
settle of a lever, dust, dust on a top trapdoor and a lamp opened the
trapdoor and still gave that dust power 14 and the lamp lit (the group's
design review, 2026-11-30). The game pops the dust instead, which shuts
the trapdoor again: nothing settles. So a settle that moves a trapdoor
reads again, over the cells with each such trapdoor at its other `open`,
the footing of every family cell and the shape of every dust within a cell
of it -- of what it drops too, a dust that may reshape pointing every way
it can -- and each cell that reads otherwise becomes a sticky `Unknown`
naming the trapdoor, with all it feeds, the rounds run again until nothing
is added; a held cell -- a lever on the trapdoor its own throw opens --
included. A cell that reads the
same stays judged: the hatch's own rim dust stands beside its trapdoors
and reads nothing of their `open`, so the hatch's net is reached, the one
net of the group the static checks judge. `trapdoor_settle` holds the
refusal to the game: in 64 of its 256 circuits one dust of the spine's line
lies on a top trapdoor in place of its block, and thrown, the model must
give that dust and everything it feeds as unknown naming the trapdoor, and
the game's `survives` of that dust over the open trapdoor must be false --
which it was in all 64 (`python tools/probe_redstone.py --version 26.3`,
2026-11-30). A machine built that way is refused at `static` as not
judged; a rail on a trapdoor is no cell of the signal model, and stays the
survival audit's.

**A piston pushed beside a powered block extends as it lands.** A moving
piston that sets its block down gives it shape and neighbor updates
(`PistonMovingBlockEntity.tick` 80-192, javap 26.3), so a piston carried
into a cell beside a powered block is powered there, and its block event
runs the next tick, since a block entity ticks after the tick's block events
(`ServerLevel.runBlockEvents` runs its queue until it is empty, so an event
queued by another block event runs in the same tick, and one queued by a
block entity in the next). The 3x3 door's front piston is fed that way: a
repeater of delay 2 powers the obsidian under the cell the back piston
pushes it to, the back piston goes out at 8 ticks behind its repeater of
delay 4, the front one lands beside that obsidian at 10 and goes out at 11,
and the honey and the center leaf stand in the doorway at 13 -- `closed` 13
in every one of the 2,720 copies of each of its eight turns (`python
tools/probe_machines.py --version 26.3 --family doors3`, 2026-11-30).
Everything else is powered at the pull; the front piston only where the
back one pushes it to.

**Honey drags what stands beside it, so it rests between obsidian, and the
rows open first.** A sticky block drags what stands behind it in its line
and beside it, and skips what cannot move (`PistonStructureResolver`;
"An immovable block beside slime" above). The 3x3 door's honey rides the
middle row with the center leaf ahead of it and drags the leaf home, which
is the only way to fill a center cell two from every edge and empty it
again with a sticky piston that pulls one block. Resting, it stands at the
west jamb with four obsidian anchors over and under its two resting cells,
which it cannot drag, and the cells before and behind its line are kept
clear by the rule's volume (`clear`), since honey would drag a block out
of them. Shut, it stands in the west middle doorway cell, beside the top
and bottom rows' west leaves, which a pull of the honey would drag along:
so opening, the rows go back first, behind repeaters of delay 1, at 2
ticks, and the front piston, behind a repeater of delay 2, at 4, with the
cells beside the honey air. The door opened at 14 ticks in every copy of
every turn of that run.

**A sticky piston that has pulled once is pulled home and pulsed to pull
again: the observer's pull.** Opening, the front piston's retraction at 4
brings the honey and the leaf one cell, and the back piston's at 8 pulls
the front one home; the pair is a cell short. An observer watching the back
piston sees it change and pulses the block behind the front piston's home,
which is reached as the front piston lands there at 10: it goes out at 11
into the cell the leaf left, the pulse ends at 12, and it comes back with
the honey and the leaf, home at 14. An observer's output is a pulse of 2
ticks ("An observer's output is a pulse" above), which here is exactly one
extension and its return; a level would hold the piston out. Every edge of
it is the arithmetic `PistonDoor3.arithmetic()` gives, worked out from
the bytecode, and the run gave `opened` 14 in all 43,520 copies,
its twin, the front piston not sticky, leaving the honey and the center leaf
in the doorway in every one.

**A double extension has no stroke and no pose.** A `Stroke` is one
piston's extension from the rule's rest and its return, and gate 8 replays
one round of travels between two poses the game left. The 3x3 door's front
piston travels twice, its second travel starting where its first ended, and
the back piston's return brings the front piston back and not the leaves,
so the motion check would fault a declared stroke for it, and no round of
travels from the rule's rest gives the game's shut pose. So `PistonDoor3`
declares no stroke and its scenario takes no snapshot after a `Still`: its
proof is the scenario's `Expect`s -- the honey and every leaf where the
shut door holds them, every piston out, then every doorway cell air and
every block home -- check 13 names ten lines not judged (nine pistons with
no stroke, and a pair through one cell), gate 8 compares nothing (the
`doors3` run of 2026-11-30 printed no gate-8 line), `verify` reads the door
as its rule only open, and no static check can refuse its twin, which the
game fails in every copy. The seeded run's `finish()` left 19 findings not
judged of it, against the hidden door's 2: that door's two pistons each
make one stroke, which the motion check holds and refuses of its twin.

**A lock whose key is an item frame is proven as a truth table.** The
bench pulls levers and presses buttons, and no step of it turns an item
frame. So `CombinationLock` is asked one written layout at a time, each
(dial, key) pair a layout of its own whose comparators are stored at the
outputs the rule works out: `Snapshot`, `Wake`, `Wait(30)`, then the lamp
and the torch lit or dark, and nothing changed. A wake of no change is the
proof that every stored comparator output is the game's own, as the frame
rigs' wakes are. Seventeen pairs -- equal at 0, 3 and 7, and every
adjacent pair both ways -- in all eight turns, and the twin, a relay turned
round, 144 cases, held 10 copies of 10 each with wake 0, the twin failing
`opens` in every copy (`python tools/probe_machines.py --version 26.3
--family locks`, 2026-11-30). No dust and no piston, so one copy an
execution and a verdict covering every site. The seeded run shows less
than it seems to: no seeded step -- a lever, a wait, a read, the clock --
makes a comparator read a frame again, so the lock stands as written for
the whole run and a wrong key reads lit as well, as a development check of
that day found. That the lock reads its key is `locks.json`'s; a turned
frame relighting the lamp about 14 ticks later is the arithmetic's, which no
run shows.

**An open trapdoor over a ladder is the ladder.** `survey.step_kind` reads
an open trapdoor as a wall, which is the safe reading wherever it is not
climbed, so a walk over the open hatch would find its shaft sealed.
The game climbs it: a body in an open trapdoor's cell climbs where the
block below is a ladder facing as the trapdoor does
(`LivingEntity.trapdoorUsableAsLadder`, javap 26.3), and its open shape is
the same panel, 3/16 thick, a ladder of that facing has
(`TrapDoorBlock.getShape`, `LadderBlock.getShape`). So `HatchEntrance.passage`
lays a ladder in each open trapdoor's cell for its open walk, which must
reach the shaft's foot and come back with no jump, and its shut walk, the
rest cells, must not reach it, jump or not; `step_kind` is not changed, so
no other walk reads a trapdoor otherwise. The substitution is the rule's,
held to the facings the rule lays by its test, and its premises are digested
in `fixtures/redstone.json`, so a game update that moves them is named; no
run has climbed the hatch, which is the owner's hand test.

**A positional machine needs an interior site, so a site is checked for
its hash class before its ground.** The 3x3 door's first site in
CastleWorld, its box's low corner at (-31, 62, -74), was seamed, and so was
every origin of the flat ground the design had first chosen: the box is 13
across, 9 up and 5 out, so facing south (W + 31H + 961D + 993) / 65536 of
all sites, 9.3%, carry across a multiple of 2^16 in the hash's low bits, and
facing east or west, 21.0% ("A hash class is a residue" above). The design's
review found it by `scenario.site_class` over the placed circuit (None at z
-73 to -75), and the cure was a move onto an interior class, two blocks
north, class 231: the kind of shift `scenario.nearest_interior` names, and
the writer's refusal at a seamed residue the door did not run at with it. The
suite's own scene met it too: `examples/piston_door_3x3.py --at 8 -4`
stands on a seamed residue, 0xff860, and the first shift it names, (0, 0,
4), is interior. The writer would have written neither seamed site at the
default proof, its verdicts covering 16 residues and every class, so every
place this group writes one -- the seeded world's doors at classes 15 and
11, the examples' tests, the CastleWorld sites the design chose -- is
checked for its class first, and moved by the shift the refusal names.

**A second session over a machine laid before names `--y`, because the
column reader stands on the machine's top.** Every machine example takes
its floor from `--y`, by default the ground at `--at` (`Builder.ground`),
and the column reader stands on a roof as on a hill ("A keep-out dies with
its session" above): once a machine stands there, its top is the ground.
Run again over its own machine with no `--y` -- to rewrite a farm that has
grown, or to lay it under another name -- an example plans a second machine
on top of the first, and the writer refuses it. On the suite's 26.3 scene
on 2026-12-01, `examples/smelter_array.py`, `cane_farm.py` and
`gourd_farm.py`, each written at `--at 8 8` on ground at y=63 and then
dry-run there again under another `--name`, read the ground at 66, 69 and
68 and planned 3, 6 and 5 blocks up, and each was refused, exit 2 and
nothing written, the first machine's hopper or observer standing two
blocks from the second's cells as a signal source or reader it does not
own; with `--y 63` each found every cell already standing (16, 85 and 87)
and wrote none. `tests/test_group3_examples.py` writes each farm over
itself that way, a cane and a fruit grown in it first, and both are left
standing. The floor to name is one under the low corner of the box the
first session's first line printed -- for a rerun over CastleWorld's
farms too. The three take `--count` (3 by default; the array 1 to 25, the
farms 1 or more, past 3 at `tiled`) and `--casing` (`minecraft:stone`),
the array `--ore` (raw iron, raw gold or raw copper, the blocks the same
whichever) and the gourd farm `--gourd` (`pumpkin` or `melon`); their
doorsteps, local and designed facing south, are `(count, -1, 2)`, `(2,
-1, count + 1)` and `(3 count, -1, 2)`, each the floor block one beyond
the chest's stand (API.md, "The example"). "One under the low corner" is
not the elevator's, the 4x4 door's or the bolt's rule: each stands cells
below its floor or in it. On the suite's 26.4 scene on 2026-12-10, each
written at `--at 8 8` over a floor of 63 and run again there with no
`--y`, the elevator at rise 3 read the ground at 70 (75 at rise 8), the
door at 70 and the bolt at 66 -- the floor plus the rise plus 4, plus 7
and plus 3 -- and each was refused, exit 2, nothing written, 5, 34 and 1
of its cells taken by the first machine; with `--y 63` each wrote none.
The floor to name is the low corner of the box the first line printed
plus 2 for the elevator, whose engine's observers and dust stand under
its floor, plus 5 for the door, whose lower pistons are buried, and the
low corner itself for the bolt, whose box begins at its floor course, and for the cart station, whose box begins at its floor course too: `examples/cart_station.py` reads the ground at `--at` as its home end block once it stands, and `tests/test_group10_examples.py` writes six units at `--at 8 8`, then a second session with `--y 63` writes nothing and leaves the cart where it rests, and one with no `--y` is refused, exit 2, nothing written. The trading hall needs no `--y` on a rerun: its aisle is open to the sky, so the ground at `--at` is still its floor, and a second session with no `--y` finds every cell and every villager standing and writes none. The bamboo farm's
example names `--y` in its `use()` line for the same reason:
`tests/test_group8_examples.py` lays it at `--at 8 8`, grows a piece in
its first cut cell and lays it again over itself with `--y` the floor
its first session stood on, which writes nothing and leaves the piece
standing, counted grown, and refuses a rerun with no `--y`, exit 2 and
nothing written. The later track's eleventh group adds two more. The
unload station's floor is the low corner of the box plus 1, not plus 2:
its box begins at the detector's trench, one block under its floor
course, and once it stands the ground at `--at` is its home end block, so
`tests/test_group11_examples.py` lays four units at `--at 8 8` over a
floor of 63, the box's low corner at 62, and a second session with `--y
63` writes nothing and leaves the cart where it rests, while one with no
`--y` is refused. The bomber's floor is the low corner itself, but a
second session over it is refused, under any `--name`, until the first
session's worksite is retired (`python -m heaton_voxel worksite retire
<world> bomber --delete`) or rolled back: the writer refuses a blast box
that meets another worksite's box, since a restore of one would undo the
other, and the worksite the example leaves, the columns of the bomber
and four blocks round them, always meets its own blast box. Retired, a second session
with `--y` writes nothing over a bomber at rest and rearms one found home
with its charge spent; a rollback takes the bomber and its blast back,
and the example then lays a fresh one. And through `examples/bomber.py` a
drop with a floor must hold 14 or more empty cells under the priming cell
in each of the nine columns round it (`DROP`), where rule S alone asks 9:
the session protects a ring round the bomber from `y - 4` to `y + 4` of
its floor block, within the blast box across, and the box reaches 8 up
from the burst, so in the scene pits 9, 12 and 13 deep were refused as
meeting the ring (`beside the bomber, <side>`) and 14, 15 and 20 deep
written. The example's first line names the hash class of the bomber's
obsidian shell's site, as its proof line does, and never its bare box's,
which every other example's first line names: a bomber's proof is read at
its shell's site, and a bare box at an interior class can be a shell
across a seam (`--at 8 -1` in the scene). Its first draft named the bare
box's class beside a proof naming the shell's; both name the shell's now.
The later track's thirteenth group's two examples refuse a second session
with no `--y` themselves, before anything is opened, since the writer's
own refusal there points the wrong way. Once a bubble elevator stands the
column reader at `--at` stands on its glass ceiling, and a second laid
there would stand its soul sand in the glass, which the writer refuses
offering `overwrite=True` -- cutting the first one's ceiling out -- so
`examples/bubble_elevator.py` refuses a session with no `--y` whose
ground at `--at` is glass, naming `--y`, the low corner of the box, under
a `--name` no session over it has used: a refusal the group's design did
not name, added as it was built. Once a water harvest field stands the
ground at `--at` is its farmland, and the writer's refusal there is of
cells holding water, which says nothing of the floor, so
`examples/water_harvest_field.py` refuses a session with no `--y` where
farmland stands in any of the 64 cells under the bed or a dispenser in
any of the 8 under its dispensers, every one read -- a trampled corner
hides nothing -- in words that begin "a field laid before stands at
--at, ...", naming `--y` the floor that field stands on, one under its
farmland. It refuses three more sites
in its own words, read before the session as the world stands: a biome
`craft.biomes.freezes` names, by the biome's name; a bed found flooded,
in the lever's words -- push it back, pull it once more, the dispensers
take their water back -- since the writer's own refusal of wet cells
offers `grade(drain=True)`, earthwork; and, over a dry bed, a dispenser
holding anything but one water bucket, since the writer keeps a dispenser
as it stands and would lay the field again with empty buckets in it --
in three wordings: one emptied bucket, its water gone some way but back
into it, to put a water bucket back; other contents, to leave exactly one
water bucket; and contents that do not read here, to empty it and leave
one. Each is exit 2 and nothing written. Where it is cold, its line says,
the freeze check is by the biome's name alone while the game freezes by the
temperature at the cell's height, and a block light of 10 or more in row
0's own cells (y 65 at `--y 63`), where the eight sources stand and
`Biome.shouldFreeze` reads it, keeps a bed left flooded from freezing. The
later track's eighteenth group's arithmetic unit is, like the trading hall,
one whose second session may leave `--y` out: no cell of a unit of any width
stands in the column `--at` names, so the ground there is its floor still,
where the group's design expected the lamps' tops to read as ground and every
session with no `--y` to be refused. A second session names the unit's own
`--bits`, `--facing` and `--casing`, each where it is not the default, and
another `--name`, and writes nothing where the unit's levers stand as it was
laid, `carry` and `xor` alone on. With any other way of standing the example
refuses, naming each lever to turn back: the writer throws each source of a
net from how the levers stand in the world, so over a unit in use, which has
nothing wrong with it, it would refuse a net as unreached. What
`examples/alu.py` refuses besides, in its own words and before its worksite is opened, is a session that would lay
another unit into the one that stands: with no `--y`, any unit at that `--at`
on another floor, or of another width, turn or casing; with one, a unit that
shares a cell with it. The writer's own refusal of another width or turn
offers `overwrite=True`, and a session naming another casing, or leaving
`--casing` out over a unit that is not on stone, it would not refuse at all
but lay every casing cell again (`tests/test_group18_examples.py`).

**An item caught in a block leaves by the nearest open side, and straight
up through everything when there is none.** An item entity whose box meets
a collision shape stops colliding and moves at 0.1 to 0.3 a block a tick
toward the nearest of north, south, west, east and up whose block is no
full collision shape, and with none of them open, up; it still falls
(`ItemEntity.tick`, `Entity.moveTowardsClosestSpace`, javap 26.3). Both
farms of the core set's third group met it in their design's development
runs of 2026-12-01. A cane popped in a piston's path is squeezed against
the wall beyond it; in a single column, or the end column of a row against
an end wall, its box overlapped a wall on both sides and it rose through
the glass cap onto the roof -- 1 to 4 of 32 copies lost a cane at one
column, sealed or not, while two and three columns lost none, since every
cane there had an open cell beside it along the row (the design's
`cane.py` runs 2 to 5, tracked tick by tick by `cane_track.py`). So
`CaneFarm` stands an empty buffer column, mud over a hopper and no cane,
at each end of its row, and every cane cell has an open cell on both
sides: the `canes` family's run that day held every rule case in 2,720 of
2,720 copies in all eight turns. A gourd ticked on with no stop fruited
again within ticks over what its last fruit dropped, which was then inside
a whole block with no side open and rose out of the farm, in 1 to 5 of 32
copies with one shell of walls or two (`gourd.py` runs 1 and 2); the cure
was the scenario's, a `Grow` that stops when the stem has fruited, since
in play a stem fruits about once in half an hour and the hoppers are done
in a second. No picture shows any of it: the item is gone from where it
was dropped, and a top-down render draws the roof.

**A hopper under mud or farmland picks up what lies on it, so a farm needs
no water stream.** A hopper with no container over it takes the item
entities in a box from 11/16 to 32/16 over its cell, unless the block over
it has a full collision shape and is not in `does_not_block_hoppers`
(`HopperBlockEntity.suckInItems`, `Hopper.SUCK_AABB`, javap 26.3). Mud is
14/16 high and farmland 15/16, so a cane or a fruit's drop lying on either
is picked up through it, and both farms carry their harvest by a line of
hoppers under the floor they grow on into one chest. `fixtures/block_shapes.json`
vendors the tag since the probe's run of 2026-12-01. A pickup moves the
tick an item enters the line and never where it goes, where every hopper
that can reach the item is in one line to one container
(`scenario.ticker_ordered`'s docstring), which is what both farms rest on.

**The bench grows nothing unless it is told to, and what it is told runs
outside the game's own order.** The bench's rules hold `random_tick_speed`
at 0 (`game_harness.BENCH_RULES`), so a case's only random ticks are its
`Grow`s, which the driver's `random_tick` op gives a box once a game tick,
each cell that ticks at random handed its own `randomTick` with the
level's random. It runs in the driver's own call, after the level's whole
tick (`MinecraftServer.tickChildren` runs the test framework's tick last),
while the game's own random ticks fall inside the level's tick, after its
scheduled ticks and before its block events and block entities
(`ServerLevel.tick`, javap 26.3): so a growth and a stroke inside one game
tick are never shown in the game's own order, and every farm scenario
waits ticks between a growth and what it reads. A cane is 16 random ticks
a block, so a column ticked every tick is three high at 31, and
`bench.random_tick` holds the op to that tick: its third cell air 30 ticks
after the step and cane at 31. A first draft of that self-test asked only
for cane within 31, which a driver ticking the box twice a tick passed at
16; the window of one tick fails it, and the real driver gave 31 in
`--family bench --quick` on 2026-12-01, and in the ten copies `--all`
vendored the same day. **It stops when told**: `Grow(..., until=(cell,
block))` ends a copy's ticking in the first tick that cell holds that
block, which is what makes a gourd scenario count exactly, one fruit a
step -- the bench's second half grows a pumpkin stem until it attaches,
then nothing in its box changes for 40 ticks.

**A step with a window is the execution's, not the copy's.** A windowed
step ends when every copy of the execution has met it or run out its
window, and the next step begins for all of them together (`Bench.java`'s
`waitUntil`). Copies that grow at their own pace meet a step at their own
ticks, so a count on its way up cannot be asked of them: the gourd
farm's design asked a melon farm `Holds(chest, melon_slice, 3)` after its
first fruit was cut, reasoning that slices enter one at a time and a melon
drops at least three, and in a development run on 2026-12-01 it held in
51 to 67 of 272 copies a frame -- the share of melons that drop exactly
three, since by the time the slowest copy's fruit was cut every other
copy's chest was past three. Melon slices are not counted; a pumpkin, one
item a fruit, is, and `CaneFarm` reads growth on its first column alone,
since a fourth column's reading would come after the cut.

**A trace that is chance must not be held, and one that is not must
be.** Gate 5 held every rerun case's trace to its committed one, but a
case judged on its assertions alone records a trace where its copies
happened to agree and none where they did not (`verdict_of`): the
NightLights twins' `midnight` records were committed 4 with a trace and 12
without, as the daylight detector's 20-tick beat fell, so the first
`--all` since the detector families were vendored would have been refused
on them. `same_case_faults` now holds the verdict always and the trace
unless `trace_by_chance` is true of the case -- a daylight detector in its
layout, or a `Grow` in its scenario. That is narrower than
`deterministic_required` on purpose: of the 316 committed records the
probe judges on its assertions alone (counted 2026-12-01), 196 -- all of
`locks` and `parts`' frame and plate rigs -- each recorded one trace, never
moved, and are held, so a move there is news. `--all` on 2026-12-01 moved
the detector records' traces, groups and spreads, four NightLights twins'
first failure and five such twins' `deterministic` flag and count of cells
their wake changed, and nothing else of a verdict. The same chance
overfilled a record: the gourd farm's twin, whose stem fruits on a random
tick, left 673 to 809 traces a frame of 2,720 copies in the family's first
run (721 to 821 in the committed one), all failing at `cut0_0`, and kept
whole they made the first `gourds.json` 72.6 MB, 65.2 MB of it traces that said only when
a stem fruited; a failing record whose trace is chance keeps every group
up to `CHANCE_GROUPS`, ten, and past it only those its listed failures
were met in, and the family's second run wrote 340,087 bytes.

**A furnace gives each face its own slots, so three hoppers on it are no
race.** `AbstractFurnaceBlockEntity` (javap 26.3): up `{0}`, what it
smelts; the sides `{1}`, its fuel, which takes fuel, or an empty bucket
while it holds none; down `{2, 1}`, taking through the bottom what came
out of slot 2 and, of slot 1, only an empty or a water bucket. A hopper
over it pushing down, one beside it pushing in and one under it pulling
each reach slots no other does, so for what it smelts and burns the order
the game ticks their block entities in moves the tick an item moves on, by
one, and never where it goes or how many are made --
`scenario.ticker_ordered` passes such a furnace, as it passes a tap, and
two hoppers on one face keep the sentence they had. A bucket is the
exception: a wet sponge finished while slot 1 holds an empty bucket fills
it with water, so whether a water bucket is made can turn on that order,
and the probe refuses, outside the bench, a case that brings a wet sponge
where a hopper reaches a furnace's slot 1. The
`smelters` run of 2026-12-01 bore it out in every frame, one trace a
frame: the first ingot in the chest at 210 ticks at every count, and the
last at `610 + 7 (n - 1)` in the four frames where the turned line's next
collecting hopper comes first in `(y, x, z)` order and `610 + 8 (n - 1)`
in the other four -- 617 or 618 at two units, 624 or 626 at three. The
same faces are why the array is fed at each furnace: slot 0 takes any
item, and one a furnace cannot smelt stays and stops it, so `ore=` is one
of `stock.SMELTS`. And the line sets a ceiling: a hopper passes one item
every 8 ticks, 25 in the 200 a furnace takes, and every ingot crosses the
last hopper, so a tick model of the line (a model, not a run) parts from
the arithmetic from 26 units in the four frames of 8 and from 28 in the
four of 7, and `SmelterArray` lays 25 at most (`MOST`).

**A stem reads raw brightness, and a shell that shut the sky out shut the
farm down.** A stem grows only at raw brightness 9 or more
(`StemBlock.randomTick`, `getRawBrightness(pos, 0)`, javap 26.3): the
darkness of the hour is not subtracted, so open sky counts at night, and
nothing else is asked of the sky. The gourd farm's first layout stood a
second shell of casing outside and over its glass. Its design review's
development run on 2026-12-01 put stone in place of its lamp, and the stem
never fruited in 600 ticks, 0 of 272 copies in every frame: the second
shell let in no sky, and the lamp had been the farm's only light, while
with the lamp the same farm fruited in every copy. With one shell, the
two glass cells beside each fruit open above, the farm grew with stone
for the lamp in 272 of 272 copies a frame, so `GourdFarm` has one shell,
the owner sees the fruit appear, and the lamp is kept for a farm under a
roof and for spawns. Every bench site stands under open sky, so the
vendored runs cannot tell a farm with the lamp from one without; the lamp
is held by `simulate_block_light` over the rule, 14 at the stem and 13 in
its fruit cell.

**An observer watches the stem, never the fruit.** A gourd farm's piston
arm passes through the fruit's cell, so an observer watching that cell
would see the arm come and go and fire again without end
(`ObserverBlock.updateShape`, read and not run). The stem's cell changes
twice a fruit -- to the attached stem as the fruit grows, back to the stem
at age 7 at its next update once the fruit is gone
(`AttachedStemBlock.updateShape`) -- and never for the arm, so
`GourdFarm`'s observer sits over the stem, watching down, and its twin,
the observer watching up, never cuts a fruit: 0 of 2,720 copies held in
any frame of the `gourds` run.

**A fruit grows over mud, never farmland.** Farmland survives only where
the block over it is not solid or is in `maintains_farmland` -- the crops,
the stems, a moving piston, the fence gates -- and a pumpkin or a melon is
neither, so a fruit grown onto farmland turns it to dirt a tick later
(`FarmlandBlock.canSurvive`, `updateShape`, `tick`, javap 26.3), and with
it goes whatever grew there. Mud is in the fruit tag
(`supports_pumpkin_stem_fruit`, `supports_melon_stem_fruit`) and is no
farmland, so each stem's open side is mud. The rule went into the survival
audit too, as `"covered farmland"` (`survey.unsupported`, its tag copied
in `_KEEPS_FARMLAND`): farmland under a solid block the tag does not name
is a finding, as a slab laid over a crop row would be. Dry farmland is no
finding: a random tick turns it to dirt only bare, and
`survey.near_water` asks the game's `isNearWater` of it, answering `None`
where it could not read a cell. Farmland stays moist with water within
four blocks at its level or one above, which the gourd farm's boxed-in
source gives it, read at `moisture` 7 after every round of every case.

**A farm is lit against spawns, because its floor is a spawn floor.**
Mud is a monster's floor and a cell holding cane is room to spawn in, so
with no block light a cane farm spawns a monster in any column by night,
and all day under a roof -- a creeper two blocks from the chest behind
glass, a zombie dropping into the hoppers -- and a gourd farm on its mud
the same (`survey.spawnable` over the design's layouts, 2026-12-01, which
listed every cane column without the lamps). Both farms stand a glowstone
lamp in each unit -- over each cane column's water and under its piston,
14 in each first cane cell; beside each stem, 14 at the stem -- which
conducts nothing and nothing powers, so no signal moved: the families ran
with it in every copy, and `spawnable` lists no cell of either farm's
claim.

**A launch's bound grows with what it forces.** The harness stopped every
server at a fixed 1,800 s (`game_harness.TIMEOUT`), a bound against a
server that hangs which every family's own run and every calibration had
fitted inside. The first `--all` of the core set's third group, 194
batches and 363,402 chunks a launch, was stopped at it in both launches on
2026-12-01 with about half its cases back, server exit -1, and refused on
3,040 faults after 3,769 s, writing nothing -- the check worked, and the
hour was lost. Each launch is now bounded by its plan (`launch_bound`:
that 1,800 s, and 0.03 s a forced chunk and 5 s a batch more, about three
times the slowest rate measured), which the launch line and the dry run
print, and the second `--all` ran launches of 3,480.4 s and 3,740.0 s
under bounds of 13,673 s and 13,706 s and wrote all fourteen families.
The 26.4 `--all` of 2026-12-10, at `--heap 24G`, ran launches of
13,601.2 s and 14,758.6 s, 349 batches and 1,052,196 and 1,054,768 chunks,
under bounds of 35,111 s and 35,189 s, both servers exiting 0.

**An observer behind its piston powers that piston and nothing else, so no
sticky block is ever powered.** An observer gives its signal only out of
the side opposite the one it watches (`ObserverBlock.getSignal`, javap
26.3), and a piston reads every neighbor but the one it faces
(`PistonBaseBlock.getNeighborSignal`), so an observer sat directly behind
its piston drives that piston alone. `FlyingMachine`'s flat engine of
eight blocks is built so, and it matters twice: honey conducts nothing,
so an engine that powered its piston through its sticky block would not
fly in honey; and slime conducts, so whatever is hung on a powered slime
row is primed by the first pulse -- TNT on a machine's slime, on
2026-11-20. The design's development runs of 2026-12-01 flew the engine
in slime and in honey alike (`core-set/group4/proto/fly.py` and
`fly2.py`, `--quick`, nothing written), and the `flyers` run that night
(`python tools/probe_machines.py --version 26.3 --family flyers`) held
every heading in both, 2,720 of 2,720 copies in all eight frames. Nothing
is hung on this rule's engine; a payload is the later track's, and it can
build on that.

**A pulse shorter than a stroke leaves the block where it was pushed.** A
sticky piston whose power ends while the block it pushed is still a moving
piston two before it, extending the same way, and under half way, or
already ticked this game tick, or the level mid-tick, sends event 2
(`checkIfExtend` 97-208, javap 26.3; past those, event 1, an ordinary
return), and `triggerEvent` ends that block's travel where it stands and pulls
nothing (360-420). An observer's pulse is 2 ticks and an extension lands 2
after its block event, so a piston an observer fires always drops what it
pushed, and that is the whole engine: the trailing half's piston pushes
the lead half and leaves it, while the lead half's piston, whose arm
pushed nothing into an empty gap, pulls the trailing half up. The motion
model keeps no tick and cannot know a pulse was short, so the return says
it: `Travel(piston, False, True)`, `dropping`, the caller's word -- a
rule's `"drop"` -- never the model's, and an extension that drops is
refused. The game holds the word: gate 8 replayed both flights of every
one of the 152 flyer cases at their flight poses in that run, `gate 8: 0
travels of 152 cases replayed, 304 flights, 0 still poses with none`,
every cell the model's flight wrote as the game left it.

**A lever over an observer over a down-facing piston holds the piston
out, so the top dock lights a lamp.** A piston is powered by what would
power the cell above it too (`getNeighborSignal`, quasi-connectivity), so
a lever in the cell the top observer of an upright engine watches powers
the piston under that observer for as long as it is on, and the piston,
once out, does not come back. With a bare lever there, the design's
prototype stalled on its first way down: `fly_up_bare_3` failed in every
copy in all eight frames, while the same layout with a lamp held in every
one (`proto/fly2.py`, development run of 2026-12-01). So the top lever
hangs on obsidian over a redstone lamp and the observer watches the lamp.
A lever gives its direct signal only to the block it hangs on, so the
lamp is lit and strongly powered by nothing, and a lamp goes dark on a
tick scheduled 4 on: the leg the top lever's push back starts is 4 ticks
longer, `back_2` 38 resting low and `out_2` 38 resting high at distance
3, in every copy of the `flyers` run. The lever hangs `distance + 6` up
with nothing to stand on, which is why a hand port may now say nobody
walks to it (`Port.walked`).

**A block left in a flyer's corridor strands the engine or pops the far
lever.** The design's first hand test told the owner to leave a block in
the corridor and watch it pushed along. Its review's development run of
2026-12-01 (`core-set/group4/review/rv.py`, `--quick`, nothing written)
ran the level engine at distance 3 with a cobblestone left in the
corridor: ahead of the sticky row, the row the far stop stands in, it was
pushed to the stop and the engine stopped one block short of the dock,
whole, where neither lever reaches it -- the far lever's cell is no cell
an observer watches -- and ahead of the observer row it was pushed into
the far lever's cell and popped the lever off; each in 32 of 32 copies in
all eight frames. The motion model with the dropped return gives both
(`tests/test_motion.py`). So the writer refuses a block in the corridor
at check 9, and `describe()`, the example's `use()` line and API.md say
what one does; with a block in its corridor the circuit cannot declare
its flight, so no such case was vendored, and the way back -- break the
block, then place one where the leading observer faces, or break the
block where the lever hung -- is the mechanism's answer, not run.

**A machine that flies stays inside its layout, so its class is the
whole corridor's.** The layout is the flight, dock to dock: every cell the
engine takes is a cell of the footprint its hash class was taken with, so
the bench's box, its copies, the claim and the class are the layout's as
for any machine, and gate 8.5 holds no block outside them. At an interior
site no cell of the corridor crosses a carry, so the engine `k` cycles
along meets the bucket orders of class `(low + k h) mod 16` with the same
high nibble, `h` 1, 31 or 961 by axis, and distances 1, 2 and 3 stand
every position the engine takes -- first cycle, middle, last -- at all 256
classes. In the `flyers` run every case left one trace across its 256
classes and 16 seamed residues: so far the engine's behavior does not
depend on its site at all.

**The longer a flight along z, the more of its sites are seamed, and
`proof="static"` does not write a flyer.** The seamed share is `(W + 31 H +
961 D + 993) / 65536`, so a level flight heading north or south is seamed
at 15% of sites at distance 3, 34% at 16, 57% at 32, 99.9% at 61 and at
every site from 62; heading east or west, or upright, under 10% at each of
those. At a seamed residue no verdict ran at, the default `proof=`
refuses the write. The general refusal offers `proof="static"`, which is
no way past it for this rule: a flyer declares no net, and what starts
each travel is always named not judged, a fault below `run`, `equivalent`
or `tiled`. So a level flight of 62 blocks or more heading north or south
cannot be written from the shipped table at all. The way past it is a
verdict recorded at the site (`tools/bench_machine.py --schematic --site
--record`, API.md "A flight at a seamed site"), which
`tests/test_bench_machine.py`'s `FlyerSchematicTests` holds as far as it
goes without the game, at distance 70 facing west; no run has taken a
flyer by it into the game. The bomber was the route's first game run, on
2026-12-20 (its group's G-5, a development run whose record is in the
notes): `Bomber(6).bench()` in its obsidian shell at the frame origin
(8, 64, -8), the shell's site seamed at residue 0xfe1e0, passed in 2,730
copies of 2,730, ending `gate 8: 0 travels of 1 cases replayed, 2
flights` and `gate 9: 1 cases contained, 0 tripped as built`, and with
its file merged `proof_of` gives `run, 26.4` there, where the shipped
table gives `static`. The route holds gate 8 and gate 9 both: its first
run of that command, before the fix, held gate 8 alone, so a bench record
of an explosive plan went unheld to the containment every run of every
family is held to, and recorded the same bytes all the same.

**Distance is a tile.** A flight is one slice of corridor repeated -- two
`flight` cells and the six `clear` cells round them -- so `FlyingMachine`
declares `Tiles` with the distance its count, and the game ran 1, 2 and 3
of each heading in each sticky block: `proven.TILINGS` gained six tilings
in the `flyers` run, each at counts 1, 2 and 3, and any other distance is
`tiled` at an interior site. The tiles hold no item, so no filling class
opens (`proof.unit_fillings` is `()`). A level slime flight of 12 passed
in a development run of the design (`proto/fly2.py`, `--quick`, 124
ticks a leg, in all eight frames), and is not vendored.

**Flights travel in a file, so the destruction gate does.** A circuit's
flights are intent no digest reads, as strokes are. Left out of a
schematic's intent, as the design first had them, a flying machine sent
through `to_schematic` and `from_schematic` kept its layout digest, so
`proof_of` still gave it `run`, and lost `destructive` and check 13: any
Builder could write it with no flag and no worksite (the design's review,
read from the code). Flights are written now as `Flights`, and a port
nobody walks to as `Walked`, only where the circuit has them, so every
schematic written before keeps its bytes, and the bench's route past a
seam exists because a flyer's file carries its flights. What a file
cannot close is a circuit of a flyer's cells that declares no flight --
read off a world by `Circuit.read`, or built from parts -- which is found
`run` by its cells and written with no flag, its pistons named not judged
(read from the code, not run). The pins that hold those bytes are of the
uncompressed NBT: a digest of the `.schem` file is a digest of the gzip
that wrote it, whose header and stream move with the Python version, and
it failed all twelve of its pins under Python 3.14 while 3.12 passed
(2026-12-01).

**A wall torch powers the cell under it.** A lit standing torch gives its
signal every way but down; a lit wall torch every way but toward the block
it hangs on (`RedstoneTorchBlock.getSignal`, `RedstoneWallTorchBlock.
getSignal`, javap 26.3), so down too: dust under one reads 15 and a lamp
under one lights. The design's fact table first said nothing came out
below a torch, which a decoder laid by it would have met as a phantom
signal; its review settled dust under a lit wall torch at 15 by the
static model (`core-set/group4/review/wt.py`), which has both torches
right and is held to the game in `fixtures/redstone.json`. So
`SevenSegment`'s layout stands nothing that reads power under a wall
torch unless that is its input, and `tests/test_seven_segment.py`'s
settle over all sixteen codes would catch a slip.

**A decoder is proven as a Gray path read after a wait, and the blink a
static hazard leaves between reads is no fault.** A decoder of torch NORs
has static hazards: segment `f` is dark before and after the flips 1 to 3,
3 to 7 and 11 to 15, and can show lit for a fraction of a second between,
since a term that goes off is 2 ticks ahead of one that comes on through
an inverted rail, and which of two torch ticks due in one game tick runs
first is the order they were scheduled in, the layout's and the site's
(`ScheduledTick`'s order, javap 26.3; `core-set/group4/review/hazards.py`,
a timing model with every such order tried, not a run). A consensus term
does not remove it, every turn-on through an inverted rail being 2 ticks
behind a turn-off. So `SevenSegment`'s scenario walks the cyclic Gray path,
one lever a flip, and reads all seven lamps `SETTLE` ticks after each --
the longest path from a lever to a lamp, 2 more for a glitch and 4 for a
lamp going dark, never under 20 -- at that tick, never within a window, so
a lamp that only passes through its state does not pass, and a trace,
which records reads and nothing between them, is one trace whether a copy
blinked or not. Burnout counts turn-offs, 8 in 60 ticks, and a torch
turns off at most once a flip, so one flip every 20 ticks is far under it.
The `displays` run that finished on 2026-12-02 read code 0 at rest and all
sixteen flips as `TABLE` says in all 2,720 copies of each of its eight
turns, one trace a case, and its twin failed in every copy at the read at
rest. The owner is told what the scenario knows: a segment may blink
while a lever changes, and every lamp has settled a second later.

**A painting hangs on what is solid, and solid is not what collides.**
`HangingEntity.survives` asks three things of a painting one block square
(javap 26.3): that nothing colliding meets its box, that the one cell
behind it is `isSolid` or a diode, and that no other hanging entity meets
it (`canCoexist`). A dead coral wall fan is solid and has
no collision, so a painting hangs on one and a walker passes through both:
`PaintingDoor` hangs its two pairs on two fans in the doorway, and the
walk, which reads blocks alone, reads a fan as air. The twin was harder
than the door. The design's twin, the fans taken out, is no circuit, since
a circuit refuses a painting hung on air as it is made; a fan turned away
from its jamb would hang the paintings on nothing once the game took it
away, but no static check reads a fan's footing -- `survey.unsupported`
judges none -- so the writer would write it without a word. The twin is
the upper fan a repeater standing on the lower one: a diode bears a
painting on its side but stands only on a rigid top
(`DiodeBlock.canSurvive`), which a fan has not, so the game takes it away
at its first neighbor update, the two upper paintings drop at their next
check, and the writer's footing audit refuses it. The `paintings` run of
2026-12-09 held both in every copy of all eight frames. Only the eight
variants one block square are run: a structure places a painting with an
even side a block off the cell it was saved at (`Painting.snapTo`), and
the bench places by structure.

**A dropped painting's item leaves at random, so a twin counts it on a
floor two cells wide, where its trace holds.** An item is made with
a random motion of up to 0.1 a block a tick across and along
(`ItemEntity`'s constructor, javap 26.3). In a development run of
2026-12-09, one copy a frame, the painting door's twin held in its west
frame -- what it dropped was not where the scenario counted -- and the
gate refused it as proving nothing there; two more runs, over a floor
three by three counted over it alone, counted one of the two dropped
paintings, not two, in 26 of 80 copies. So `PaintingDoor`'s floor reaches
two cells round the doorway and its `Lying` counts over all of it. A
case whose layout hangs a painting is judged on its assertions alone,
and its trace is held on a rerun like any other's, not freed as a
detector's and a `Grow`'s are (`probe_machines.trace_by_chance`): over
that floor, five by five, four development runs of the family at five
repeats left one trace a case, the same in every run, every twin
counting both its paintings (`probe_machines._ENTITY_PHASE`). The
vendoring run's twin then failed in every copy, two paintings lying
loose at `hung`, one trace a frame.

**A copper bulb flips where the grid cannot ask it, so a rising signal is
named and never followed.** `CopperBulbBlock.neighborChanged` and
`onPlace` act only on a `ServerLevel` (javap 26.3): where the signal
reaching a bulb rises they cycle its `lit`, and where it falls they clear
`powered` alone. The probe's grid is no server level, so `bulb_update`
asks a bulb its shape updates, `hasNeighborSignal` and what a comparator
reads, and never its neighbor update; it counts the poses it leaves
unasked by the one the model gives -- 1,370 of 4,096 rising, 678 falling,
2,048 at rest on 2026-12-09 -- and the flip is held by the premises'
digests of the bulb's methods and by `JebDoor`'s game runs. The settle
makes a rising bulb and all it feeds a sticky `Unknown`, so a net through
one is not judged statically, and the Jeb door is written only at `run`.
What makes the bulb a toggle is the button: a stone button holds its line
20 ticks (`ButtonBlock.ticksToStayPressed`; a wooden one 30), longer than
the 6-tick stroke, so a press while the door moves shows the bulb no
second rising edge, and the door shut 6 ticks after a press and open 4
after the next in all 2,720 copies of each of its eight turns. A seeded
run presses no button at an absolute cell, so `--then press` stands a
lever in the button's place for that long and puts the button back,
which gives the cells round it what a press does, and refuses a press an
observer watches, since the cell then changes four times, not two.

**A lectern is read through its wall and never by its pulse.** A
comparator reads past one conductor to a block with an analog output
(`ComparatorBlock.getInputSignal`), so `BookKey` reads its dial through
the face block in front of it; a page turn powers a lectern for 2 ticks,
strongly downward alone (`LecternBlock.signalPageChange`), which no reader
of the lock stands under, so the lock sees the page and never the pulse.
What it reads is `floor(14 f) + 1` in float32, `f` the page over the pages
less one (`LecternBlockEntity.getRedstoneSignal`): a book of 15 pages
reads each page apart, and from 16 pages on two pages read alike, which is
why a key's book is 2 to 15 pages. The reading is the codec's too: a
writable book of more than 100 pages reads as 100, and a written one whose
title the codec refuses as none, which `lectern_analog` asks at the
codecs' bounds. And a lectern stored powered is never cleared, since
nothing schedules its tick, so a part writes it unpowered and the rest
model names a stored powered one `"stuck"`. The 2026-12-09 run of
`probe_redstone.py` found `LecternBlock.getSignal` gone from the game's
bytecode and `isSignalSource` and `ownSignal` new to its premises: the
sweep decided them, every answer agreeing. No bench step turns a page,
so the book key's door is written only at its key page, the one door the
game ran, and that it shuts at any other rests on the model's settle, the
lamp's table of seventeen pairs and the owner's hand test.

**A block a diode faces feeds the dust beside it; a block dust powers
does not.** A repeater or a comparator facing into a block powers it
strongly, and dust on top of a strongly powered block, or beside it, takes
15 from it; dust that points into a block or stands on it powers it only
weakly, so a diode behind that block reads it and a torch on it goes out,
but no dust takes power from it (`RedstoneWireBlock`, `DiodeBlock`, javap
26.3). The RAM's first cell had its latch facing the block a data line
ran over: the latch powered that block strongly, the line took it, and a
design review's development run (`--quick`, 2026-12-09) found the cell
writing the line's value into every word of its column, which the static
model gave too. Every latch of `Ram` faces one dust of its own instead,
pointing into the block its read torch stands on, and nothing stands on
that dust (`tests/test_ram.py`, `test_no_latch_faces_a_block_that_dust_stands_on`);
`--family rams` then held the RAM in 2,720 copies of 2,720 in every frame.
A picture cannot tell the two cells apart: the one dust is beside the
latch either way, and only which block it lies on decides.

**A locked repeater is a bit.** A repeater is locked while a diode faces
into its side (`RepeaterBlock.isLocked`, which reads the level, never the
repeater's own `locked` property), and a locked diode's tick returns at
once and schedules nothing, so it keeps its `powered` whatever its input
does; unlocked, its next neighbor update reads the input again. So each
of `Ram`'s sixteen bits is a repeater `L` with a lock repeater `K` facing
into its side, and what the RAM holds is sixteen `powered` values. The
lock line behind `K` is an OR of two repeaters -- the word's not-selected
line and the not-writing bus -- with no torch in it, so a word is
unlocked only while it is addressed and the button held, and moving an
address lever with the button up unlocks nothing. Its first draft spent
two torches there and fit in a smaller box on paper, not drawn; drawn
whole it is 61 repeaters and 24 torches in 32 by 5 by 28. The twin -- one
`K` turned round and its `L` written unlocked -- follows its data lever, and
the game found `q2` lit at the first read with data set and nothing
written, in every copy. No scenario reads `locked`, and none needs to:
the play table kept its eighteen entries and the repeater's `{"powered"}`.
The static model calls a lock that moves as a circuit settles `Unknown`,
so the write is never judged and the RAM is written only at `run`.

**A subtracting comparator is "and not" only where its side is no weaker
than its rear.** A comparator's side reads a block of redstone as 15,
dust as its power whatever its shape, and any other signal source by its
direct signal into the comparator, so a repeater or a comparator facing
into the side counts and a plain powered block does not
(`SignalGetter.getControlInputSignal`, javap 26.3); subtract mode gives
`max(rear - side, 0)`. With a rear of 15 that is `rear and not side` only
when the side is 15 too: dust that has run a few cells, or a comparator's
weaker output, leaves a remainder, a signal where the gate should give
none. The calculator's first slice had `K = P - S` with its side weaker
than its rear (the design's review), so `Calculator` feeds every side of
every comparator through a repeater facing into it, 15, and no side is
dust: `tests/test_calculator.py` holds all 24 sides to that, catches a
side fed by dust beside a stronger rear, and settles twelve sums with no
side weaker than its rear. `--family adders` then read all 256 sums as
plain addition in every copy of every frame.

**One layout is one rule's.** `TFlipFlop` with its lamp and a toggle row
of one are the same six cells, one layout digest (`86bcebc9c706...`), and
the probe refuses one layout pinned at one frame by two families
(`verdict_table`) or by two rule ids of one fixture (`scenario._fixture`).
The group's design first planned to run both, which its review caught before any run.
So `TFlipFlop` owns the layout and its circuit declares the toggle tiling
at a count of 1; `memories` runs toggle rows of 2 and 3 and no row of one;
and the tiling's counts are gathered by tiling digest across families
(`tiling_table`), its 1 from `flipflops` and its 2 and 3 from `memories`,
which is how `proven.TILINGS` came to thirteen. A toggle row of one finds
the flip-flop's verdict by its layout (`tests/test_memory_array.py`,
`test_a_toggle_row_of_one_is_written_on_the_flip_flops_verdict`). A rule
that is another's unit at a count of one is the commonest way to meet
this: look for the digest before planning a second family's samples.

**The dropper flip-flop is not cheap, so the bulb alone answers "(bulb;
dropper)".** A dispenser or a dropper fires on a tick scheduled 4 after
its signal rises, and two scheduled in one tick run in the order they were
scheduled (`DispenserBlock`, javap 26.3). Pulse a pair together
and both fire 4 ticks on in a fixed order: from one of the two states the
item is passed and passed back in one tick, so a bare pair does not
toggle. The forms that do need a shaped pulse or a gate on which dropper
holds the item, an item a comparator reads, and a container two things act
on -- a second machine, not a second form of this one, and nothing here
has run it. The waxed copper bulb flips on a rising signal in the tick of
the update (`CopperBulbBlock.checkAndFlip`), holds no item and never
weathers, so `TFlipFlop` is a button, the bulb, a comparator and a lamp,
and the catalog says why the dropper is not built.

**Dust on a sideways piston drops when that piston extends, so a pusher is
never fed by dust standing on itself.** Dust stays only on a sturdy top or
a hopper (`RedstoneWireBlock.canSurviveOn`), and a piston's base is sturdy
on all six faces retracted and on its back face alone extended:
`block_facts` gives a piston facing east `sturdy` 63 retracted and 16
extended, the west face, with no top among it (a piston facing down keeps
its top, 2). So dust laid on a pusher that pushes sideways goes as the arm
goes out, the pusher loses its power in that tick and comes back, and
nothing reads it extended. The bolt's third development round (2026-12-10)
fed its second east pusher so: in all eight frames 0 of 32 copies held,
`x1` never read `extended: true`, and the hopper never took the item.
`PistonBolt` feeds that pusher through a block of casing over it, the dust
on that block, since a full block asks nothing of what is under it. Two
more things the owner's hand test meets. A chest minecart cannot be set
on the bolt's start cell by hand: `MinecartItem.useOn` fails on any block
outside the game's `rails` tag (javap, 26.4), and the bolt is rail-less,
so it runs one way, once, and is sent again by laying the machine again
over itself, which writes a fresh cart holding the item. And the writer's
net check judges no pusher of the bolt: every pusher may travel as the
circuit settles, so every sink of its net is named not judged without the
game's verdict, and `proof="static"` does not write it.

**A deck is never slime, because a moving slime block throws what it
carries.** A moving block carries every entity it meets by its own
progress (`PistonMovingBlockEntity.moveCollidedEntities`, through
`moveEntityByPiston`), and where the block it moves is slime it also sets
the entity's speed along the push to a block a tick (the `SLIME_BLOCK`
test at offset 90, `setDeltaMovement` at 262; javap 26.4). So a rider on
a slime deck is flung off it at the first travel, and a deck of honey is
left behind, since slime does not stick to honey. `PistonElevator` sticks
a deck of a plain full block to its engine's lowest slime and refuses a
deck of slime or honey by name. The vendoring run of `lifts` on
2026-12-10 dropped an iron ingot on a smooth stone deck and found it over
the deck at the upper floor a tick after each leg up was still, and at
the lower floor 11 after each leg down, in all 2,720 copies of every rule
case in every frame. A slime deck was never run: the bytecode decided it.

**A button that powers a block can be pressed in a seeded run, and one
an observer watches cannot.** A seeded run presses no button at an
absolute cell, so `--then press` stands a lever in the button's place,
pulls it on and off across the button's hold and puts the button back;
the cell then changes four times where a press changes it twice, which an
observer watching it sees, so `press_watchers` refuses such a press. The
elevator's second prototype had an observer watching each of its four
buttons: it passed in the bench (`proto/lift.run2.log`, 32 cases, 32
copies of 32), and no seeded run could have pressed one. Its rule hangs
each button on a block of casing that powers a dust, and the trigger
observer watches the dust: the button powers the block it hangs on
strongly, and dust beside, on or under a strongly powered block takes its
signal from it. The seeded run of 2026-12-10 pressed all eight buttons of
the two lifts so, 16 presses, and every block and sameness asked held.
So a rule that is to be seeded puts a block between every button and
every observer.

**Honey and slime drag the floor and the wall beside a carrier's rest
cell, and a door run in air never shows it.** A sticky block drags every
block beside it that can move, and the 4x4 door's double extenders
carry honey and slime through cells whose neighbors, in a world, are its
floor and its wall. The door's first two prototype rounds stood it in
air, where there was nothing to drag, and passed. The group's design
review put it to the motion model: standing free each back piston moves
three blocks, its front piston, its carrier and its leaf; with ordinary
blocks before and behind the carriers' rest and transit cells, each
bottom back piston carries four blocks of floor and subfloor up with its
carrier and each top one two blocks of wall face, seven and five in all;
with obsidian there, three again (`motion.resolve`, run again 2026-12-10).
Nothing static would have caught it: the door declares no stroke, and
`Unchanged("rest")` passes in a world, since the floor comes back when the
door opens. So `PistonDoor4` lays sixteen cells of obsidian before and
behind the carriers, the threshold and the lintel's face, its development
rounds ran boxed in stone beside standing free, and its tests resolve
every back and front piston with stone in every empty cell round it. The
writer's motion check found one more: a bottom front piston's stroke
alone from rest pulls its carrier back beside the other column's leaf,
which the carrier drags, and that column with it, unless the block under
the bottom back piston is obsidian (`BASES`), which the rule lays.

**Two dusts side by side power nothing across.** A dust that joins a dust
beside it points at it, and gives its power only to what it points into
and the block it stands on (`RedstoneWireBlock`). In the 4x4 door's first
prototype round, run on twelve levers in air on 2026-12-10, the two top
pulls' last dusts stood side by side behind the door: they joined into a
line along it, pointed at each other, and powered nothing across it, so
neither top front piston was pulled at home and opening left the top
columns a cell short -- the top honey still in the doorway's top row where
the scenario asked air -- in all eight frames, 0 copies of 32 holding.
Led instead each to a block on the jamb side, the next round passed in
all eight frames, 32 of 32, and the rule's top pulls run along the door's
depth to the block beside each front piston's home, one dust pointing
into it. A dust's shape is what its neighbors make it, so two feeds drawn
side by side are one wire in the game.

**Quasi-connectivity makes a top and a bottom extender two machines.** A
piston reads the cells round the cell over it as well as its own
(`getNeighborSignal`), so what powers a piston depends on which way is up,
and the double extender under the 4x4 door is no mirror of the one over
it. A top back piston cannot be held by a block over it, which would also
power the front piston under it at home, so a repeater faces into the air
cell over it and holds it by quasi-connectivity alone; a bottom back
piston is held by the block under it, which nothing below reads. A top
front piston, pushed a cell, is held by the anchor beside the cell it is
pushed to; a bottom one, pushed, by quasi-connectivity from the transit
anchor over its own cell, since the rest anchor beside it would power it
at home too. And at home a top front piston is pulled through a block
beside it, a bottom one through the rest anchor by quasi-connectivity, a
block beside it arming the back piston under it. A piston powered by
quasi-connectivity alone still hears its power end, because
`PistonHeadBlock.neighborChanged` passes the update on to its base (javap
26.4). The rule's docstring keeps the whole power map, and its test holds
that no threshold or face obsidian is powered at either lever position.

**A cart's own speed is clamped, so a bolt's speed is its arms.** A
minecart's speed is clamped to 0.4 block a tick
(`OldMinecartBehavior`'s `ABSOLUTE_MAX_SPEED`, the behavior while
`MINECART_IMPROVEMENTS` is off, as in the bench and in CastleWorld) and
halved on the ground off rails (`AbstractMinecart.comeOffTrack`), while a
moving block or piston arm carries it by the block's own progress, half a
block a tick, whatever the clamp (javap 26.4). So a rail-less bolt is
fast only by displacement: an arm a block, and how close together the
arms come. The bolt's first capped round set one east and one south
pusher firing 2 ticks apart and 1 tick apart: each delivered 2 ticks
after the second lever, so the overlapped pair was a tick sooner, in
every copy of all eight frames, and only then were the other rounds
spent. Its rule has each next arm enter the cell the cart is arriving in a
tick behind the last, so the hopper takes the item `length + 1` ticks
after the pull, 9 at 8 blocks and 17 at 16 in every copy of the vendoring
run, against the 10 and 20 the design's bar of 1.25 ticks a block,
a powered-rail diagonal's, allowed. What the clamp leaves a bolt is that
one way: the cart never carries speed of its own from one arm to the
next.

**A note block is a block of its own line.** Note blocks along a line
of repeaters are how anybody plays a tune in the game, and the line
carries through them: a repeater facing a block powers it strongly, so the
repeater before a note block powers it and it plays, the note blocks
beside it read it in the same tick, and the repeater after it takes it as
its input (`RepeaterBlock`, `NoteBlock`, javap 26.4). So `NoteSequencer`
holds no dust, no torch and no piston, a verdict covers every site, and
each beat is the line's arithmetic, `2 (after_0 + ... + after_k)` game
ticks after the lever both ways. The note block's own write is the part
nothing but the game can ask: `NoteBlock.neighborChanged` sets `powered`
in the tick of its update with no tick scheduled, through
`Level.setBlockAndUpdate`, which the probe's grid does not answer, and a
rise sounds the note through `Level.blockEvent`, which it refuses. So
`note_update` asks a note block its shape updates and `hasNeighborSignal`
at every one of its 4,096 cells and its neighbor update only at the 2,048
the model reads at rest, leaving the 1,302 that rise and the 746 that fall
unasked, which the run of 2026-12-11 counted and printed (`python
tools/probe_redstone.py --version 26.4`); the write is held by the
premises' digests of the note block's five methods (`GROUP8_PREMISES`) and
by the `notes` family's run the same day, every note block of the sample
powered at its beat's tick and unpowered at it after the push back in all
10 copies of each of eight frames, its twin silent from beat 4 in every
copy. No run hears a note: the scenario reads `powered`, and which note
sounds is the block under it, which a shape update from below sets and the
bench's wake corrects where a note block was stored with another, the
static model calling that a fault at rest.

**A shot one or two redstone ticks before the next volley arms costs that
volley its measure.** A dispenser arms at its neighbor update and shoots
on a tick scheduled 4 on (`DispenserBlock`, javap 26.4), and a scenario
step that waits for something starts once the step before has ended. So
`FireworkShow`'s scenario asks for volley `k`'s arming only once volley
`k - 1` has fired, at `T_{k-1} + 4`, and a volley 2 redstone ticks behind
it has armed in that tick, one 1 behind two ticks before it: its arming is
over before anything asks, and carries no measure. Such a show is still
written, at `proof="static"`, and its rockets fire; it is refused only as
a sample of the game's (`FireworkShow.unmeasured`), and the sample's gaps
after the first volley are 3, 5, 4 and 7, so the `shows` run of
2026-12-11 measured every arming, 4, 10, 20, 28 and 42 ticks after each of
two pulls, each dispenser holding one rocket fewer 4 ticks after it armed,
in all 10 copies of each of eight frames.

**A rocket is no item, and no step counts it.** A dispenser shoots a
firework rocket as an entity of its own (`FireworkRocketEntity`), never an
item entity, so a scenario's `Lying`, which counts item entities, never
sees one, and nothing the bench reads sees a rocket climb or burst. What
the game was asked is what the dispensers hold: one rocket fewer at each
volley's shot in the `shows` run, and 15 in each dispenser after the first
pull and 14 after the second in the seeded run. Where a rocket bursts --
`10 (1 + flight) + nextInt(6) + nextInt(7)` ticks up, or, with stars, at
once on the first block it meets -- and that a burst with stars hurts anything living
within 5 blocks in line of sight are the bytecode's (javap 26.4), read and
never run, which `FireworkShow.describe()` and the example's `use()` line
say, keeping three cells over each dispenser clear and refusing a site
with anything over one.

**The observer farm lost a piece about once in 1,940 harvests, so bamboo
is cut by a lever.** The farm the catalog's row first asked for fires each
piston from an observer watching its own stalk. An observer cannot watch
the cell its own arm cuts, so it always cuts two pieces, and the second
falls onto the arm: the group's prototype of it lost 19 pieces in 36,864
harvests over 12,288 copies of three harvests, each left on the stalk,
high in the shaft, outside every named region or gone, and no vendoring
run at 2,720 copies a frame passes that. `BambooFarm` caps each stalk two
high under glass, so one piece a column grows, and cuts a whole row at
once from one floor lever: 10,752 column harvests at 1 to 3 units lost
none in a development run on 2026-12-11, and the `bamboos` run that day
held every harvest of 1, 2, 3 and 7 units in all 2,720 copies of each of
eight frames, the chest gaining every piece within `60 + 32 count` ticks
of each push back. The observer trigger is not built, which is the
owner's to revisit.

**A conductor beside a piston's quasi cell leaves the piston armed, by
hash class.** The farm's line of dust lies on glass and powers no block,
so each piston is powered by quasi-connectivity, from what would power
the cell over it: the dust on top of that cell, and any conductor beside
it at its own level that dust on it powers (`getNeighborSignal`). A
piston hears of a change only from the cells that update it, so the dust
over its own quasi cell reaches it and the next dust along the line does
not, and dust depowers through the default evaluator's `HashSet`, in an
order the site fixes. Where a conductor stands beside a quasi cell, the
piston's last update can come while the next dust is still above 0,
reading that conductor powered, and the piston is left out, armed, with
nothing to update it again. A development run of the group's design
review on 2026-12-11, every class and residue once, 272 copies a frame,
split it exactly: the glass farm at 1, 2 and 3 units held in 272 of 272
in all 24 frames, two units with stone under the stalk columns' dust
alone, directly over each piston, in 272 of 272 in all eight, and two
units with stone under the dividers' dust alone, beside each quasi cell,
failed in every frame, 49, 98, 98, 50, 50, 98, 98 and 50 of 272 holding,
by hash class -- the farm's first prototype, stone under the whole line,
having held in no frame. So every cell of the line's bed is glass, the
casing never reaches it, and `BambooFarm` refuses, naming the cell, any
conductor horizontally beside a quasi cell. No static check would have
found it: the signal model settles a line to one answer whatever order
the game updates it in.

**One line of dust carries seven units, and the static check would not
have said so.** The lever gives the dust beside it 15 and every dust one
less a cell, so the dust over column 0's piston has `16 - 2 count`: 2 at
7 units and 0 at 8, where that piston never fires. In a development run
on 2026-12-11 seven units held in 32 of 32 copies in all eight frames and
eight units in none, the chest never reaching its count. Nothing else
stops a longer row: from 2 units the static check calls every piston's net
not judged, which passes at `tiled`, so a farm of 8 would have been
written on the tiling's verdicts and cut nothing in its first column.
`BambooFarm.MOST` is 7, a count above it refused in words that say to lay
two rows, each with its lever and chest.

**`proof="static"` writes the farm at one unit only.** The static check
cannot judge a piston's net with another piston of the machine's in it,
so it judges and reaches the farm of one unit and leaves every piston's
net unjudged from two on, a fault below `run`, `equivalent` or `tiled`.
So on stone the farm is written at `run` at 1, 2, 3 and 7 units, which
the game ran, and at `tiled` at 4, 5 and 6, on the tiling of one unit the
game ran at counts 1, 2, 3 and 7; `proof="static"` writes it at one unit
alone, in any casing, and a farm of two or more in a casing the game did
not run is written by no proof, `examples/bamboo_farm.py` offering no
`--proof` and refusing such a casing.

**A floor laid straight onto a solid ceiling was no floor at all, and the
reader answered with the ceilings instead.** `floors_behind` takes the
rows of full cubes in the layer just inside a wall and threw out any row
next to another, on the grounds that "a run of such rows is a wall or a
mass, not a floor". A plank floor laid onto a lantern, plaster or stone
ceiling is exactly two rows together, so every story of a building made
that way was thrown out. JeffWorld's green tower (683..709, 1293..1308)
is 21 upper floors over sea-lantern ceilings, and read `()` -- and
`Massing.read`, which finds a tier's stories with it, said "0 upper
floors" for a 22-story tower. Half-built, the same tower read *worse*
than nothing: before its floors were laid the only full rows inside the
wall were the seventeen lantern rings, each isolated, so it returned
seventeen ceilings as floors, every one of them a row nobody stands on.
That is the direction that costs time -- a confident wrong answer, not a
blank. A run of two is now a ceiling and the floor on it, and the floor
is the upper row; three or more is still a mass; and the two clear rows a
story needs are measured to the *bottom* of a run, so a ceiling that
close over the floor below is no story. The cost, named in the docstring
and pinned by a test so it fails as stale if anything ever tells the two
apart, is a wall-length run of full cubes standing *on* a floor -- a
counter the length of the room -- which pairs with the floor under it and
reads one row high; a floor over a ceiling is ordinary and that is not.
Checked against every real building to hand before and after: the
CastleWorld office and setback towers, the Palace Hotel (12 tiers both
ways) and the pasted block all read exactly as they did, and the green
tower went from `()` to its 21 floors. What is still beyond it is the
half-built case, where one layer of blocks genuinely cannot tell a lone
ceiling from a lone floor; `Wall(stories=)` by hand is the answer there.

**The overworld's clock is not the level's clock.** The bench's
environment check reads back the clock each test environment set, and the
pristine driver read it by `Level.getDefaultClockTime`, which asks the
level's own dimension type for its clock and, in the nether, which has
none, answers 0 (`Optional.orElse(0)`, javap 26.4). The environment sets
the overworld's clock whatever level a test stands in, so the first two
attempts of the H1 pilot's P-bench (2026-12-13) were refused on every
nether case: `the overworld clock stood at 0, and bench/night_spawn pins
it at 6000/18000`. The driver reads `Level.getOverworldClockTime` now,
and a scenario that sets or reads the clock is refused outside the
overworld, since the driver sets the overworld's alone.

**A step's own tick is before its growth.** A `Grow` hands its box random
ticks from the call after its step, so an `Expect` with no window, read in
that step's own tick, finds what the growth was to change as it was laid.
`bench.grow_until_state` first asked its ripe wart so and failed in every
copy of P-bench's first two attempts, the wart read at age 0; it asks
within the growth's 1,200 ticks now, as `bench.random_tick` asks its
stem, and passed in all its copies in the third.

**An A/B of two drivers needs the old driver twice.** The kit's first
comparison of the pristine driver with the new one, in P-rule2, listed
2,011 paths of the canes family's results and 6 of the clocks' as
differing. None was the driver: a case whose trace is chance (a `Grow`, a
detector's 20-tick beat) differs between two launches of the *same*
driver, and the comparison had nothing to tell the two apart. `ab.py`
runs the pristine driver twice and lists only a path that differs between
the drivers and not between the two pristine launches, and then it found
`0 paths differ beyond chance` and `0 record fields moved` in all eight
families it was given.

**A raid puts its wave in whatever chunks tick, so a reach's forced
margin is the case's too.** A reach forces whole chunks, which run past
the claim, and every one ticks entities. `Raid.findRandomSpawnPos` asks
nothing of a claim: of where chunks are concerned, only `hasChunksAt` and
`isPositionEntityTicking` (javap 26.4), so the
first attempt of P-spike, a raid at reach 96, had its wave put about 98
blocks out, in forced chunks past the claim: every case passed, the sweep
read the claim alone, and gate 9 called the raid contained while raiders
stood outside it. Under a reach the end sweep now takes everything in the
copy's forced chunks outside the claim as `strays`, which gate 9 reads as
an escape, the planner gives each reaching copy its forced chunks alone,
and the raid case stands at `RAID_REACH`, 110, which holds every spawn its
wave can choose.

**Discarding a chest cart spills it.** `Entity.discard` removes a chest
minecart through `chestVehicleRemoved`, which drops its stacks
(`Containers.dropContents`, javap 26.4). P-spike's second attempt swept a
cart of 1,727 iron ingots at its end and found 94 to 100
`minecraft:item` in the forced chunks outside the claim, the cart's own
contents, which the sweep had made and then called strays. Every discard
the driver makes empties a container entity first and takes what its own
discard makes nearby (`swept.made`, which gate 9 refuses, so a sweep that
leaves something behind fails the run), and the cart cases gave one trace
over five copies in the final run.

**Dark spawning brings bats, so a night case names what may arrive.**
Under `night_spawn` the game spawns a bat, the `ambient` mob, in the dark
within a copy's reach as readily as a monster: the pilot's yields run,
over a mob tower at 6,000 ticks, tripped gate 9 with `left: minecraft:bat`
in both its cases. A plan's `leaves` names the types the sweep may find
arrived without a finding, and `bench.env_night_spawn` names the bat.

**A mob farm's claim has a roof.** P-yield, the tower's shell at reach
128 with the surface round it filled to `mushroom_fields` (which spawns
no monster) and a player stood, counted 13.5 monsters on average in the
room at night and 4.5 more inside the claim outside it, on the tower's
roof, against 13.6 and 0 at noon, and 0 past the claim either way. So
the biome is how a farm case keeps the world's monsters out, and what
spawns on the case's own structure is the case's.

**A batch decides whether a monster lives.** `Mob.checkDespawn` (javap
26.4) does nothing with no player in the level and, with one anywhere,
discards at once a monster that is not persistent whose nearest player is
more than 128 off. The bench's copies stand 128 apart and more, so before
H1 a plain zombie in a case with no player would have lived or died by
whether another case of its batch stood one. `bench.mob_alone` and its
twin hold the rule that cures it, a batch of players or of none: in
P-bench's launch the zombie of the case alone was there at tick 200 in
every copy, and the twin's, a player stood 140 off at reach 144, was gone
in every copy.

**A clock read writes the game time into the trace.** The `clock`
condition's event writes `clock` and `game_time` beside its other
fields, not inside `detail`, which the probe's `normalize` leaves out,
and two executions never stand at one game time. So in P-bench
`bench.clock_wait` and its twin each recorded `traces differ` across
its five executions while every copy held or failed as built.
`bench.env_turning` recorded it too, for another reason: it holds no
clock condition, and its lamp lit 47 ticks after the clock was set to
12000 in one execution and 40 in the other four, the daylight
detector's 20-tick beat, which the detector lesson above already
covers. It changes no verdict; a rerun of such a case keeps no single
trace to compare.

**A turn is handed on whatever ends an execution.** Executions of a clock
case take turns, and one that ended by a fault without handing the turn
on would leave every later one waiting out its bound. P-turns ran
`pilot.turns_fault`, whose await of 0.001 s fails every execution, and got five
`chunks not ready` faults, none of them the runner's timeout; its
`pilot.turns_day` placed each of five executions in the game tick the one
before ended, each reading the clock at 12000 at its own tick 0. That is
why `handOn()` runs in a `finally`.

**A charge can be planned.** The design held TNT back until a run showed
a guarded charge stays the case's. P-x8 showed it three ways:
`bench.discard` primed a TNT at tick 1, discarded it at 11 and found its
box unchanged at 201; `bench.fuse_guard` let a fuse run down and the guard
took it at fuse 10, `containment: fuse_guard` its only failure, and no
`fuse_guard_outside`; and the fourth group's slime engine carrying a TNT
onto a powered obsidian fuse, east of, over and south of its landing and
with none, each held in 32 of 32 copies facing south: none primed in
flight, exactly one primed at the fuse where there was one, and the
engine whole at its far dock. An explosive case must still be
walled in obsidian on all six faces of its box, the owner's rule, and
stands alone in its batch.

**A self-test teaches the play table, and a fixture that grows is no list
of committed cases.** H1's cascade held every gate, and its acceptance
stopped it on two things nobody had written down. `probe_machines`'
`played_union` takes every passing record, the bench's among them, so
`bench.grow_until_state`, which grows a nether wart, put the wart's `age`
in the shipped `PLAYED`: the first entry no machine taught, and every
machine now reads a wart's age as play (accepted by the owner on
2026-12-14). And 24 tests turned red that said nothing of a machine: some
read every record of `bench.json` as a case from before the change, and
the rest counted what stood before a group over the families named before
it, which the bench always is, so the 71 self-tests vendored after group 8
landed in every group's "before". `tests/test_probe_machines.py`'s
`BENCH_BEFORE_H1` names the twelve self-test rules that stood before
them, and every such count goes through its `before_h1`. The acceptance's
list of chance fields was a guess too: `wake_changes` had moved by chance
on 2026-12-01 and was not on it.

**A dropper hears its own tap and nothing else, so the tap above must be
off when its own falls.** A dropper is powered by what would power its own
cell or the cell over it, and acts only when something updates it: rising
with `triggered` false it schedules its shot 4 ticks on, and falling it
clears `triggered` (`DispenserBlock.neighborChanged`, javap 26.4). So a
column of droppers passing items up is fed one tap a dropper -- a block a
repeater powers beside it, which touches no other dropper -- and the wave
up the taps must lag more than half the period and less than the whole:
when a tap falls the tap above must already be off, or the dropper still
reads power through the cell over it, never clears `triggered`, and fires
once and never again. `DropperElevator`'s chain lags 8 ticks a level
against the clock's 12, 2 and 4 ticks to spare, and every rule case of the
`droppers` run of 2026-12-14 held in 2,720 copies of 2,720 in every frame,
the first ingot in the chest `8 H + 8` ticks after the pull and the
sixteenth `8 H + 188`, in every copy.

**Dust that changes updates every cell within taxicab distance 2 of it,
and a torch as far.** `DefaultRedstoneWireEvaluator.updatePowerStrength`
gathers the dust's cell and its six neighbors in a `HashSet` and updates
the neighbors of each, and `RedstoneTorchBlock.notifyNeighbors` updates
the neighbors of all six cells round the torch (javap 26.4), so a dropper
two cells from dust in a straight line at its level, diagonal to it at its
level, or a level up or down and one aside is updated by every change of
it, though no picture shows them touching. The lift's first development
run (`lift1`, 2026-12-14) had its return run two cells from the column,
its dust in a straight line two from a dropper: that dust fell 4 ticks
after the dropper's own tap fell, while the tap above was on, so the
dropper read power through the cell over it, triggered again, and after the stop was
left `triggered=true` with nothing to update it, one dropper a unit, at 2
and 3 units, in every copy -- 0 of 32 holding, failing only at the last
step. Moved a cell out (`lift2`), every copy held. The static model read
both layouts at rest, since nothing is wrong at rest; so `DropperElevator`
refuses, as its circuit is made, any dust or torch within taxicab 2 of a
dropper, the three shapes named, and a diode facing a cell beside one.

**A cutting stroke comes back with its cut cell empty, and is still a
stroke that returns.** Check 13 replays each declared stroke out and back
and holds every cell of it, after the return, to the rule's rest. A
piston that cuts a crop leaves that cell empty where the rest has the
plant, so as the code stood every cutting stroke was a fault -- "pulled
back, (8, 66, 8) holds minecraft:air, where its rest has
minecraft:nether_wart[age=3]" -- and the writer would have refused the
harvester at any proof. Declaring the stroke `returns=False` makes that
fault go, and is wrong: gate 8 then stops asking the game for the
retraction. So a crop's cell is a part of its own (`Part.crop`): its cell
grows its own plant, a stroke may enter it, its return is expected with
the cut cell empty and every other cell as the rest has it, and the cell
found empty is the row at rest after a harvest, which the writer plants
again when the machine is laid over itself.

**A row of pistons on one glass bed is fed as bamboo's is: one plant a
tile and 14 to a lever.** `PistonHarvester`'s pistons stand side by side,
each powered by quasi-connectivity from the glass cell over it, which its
own dust lies on, so its tile is one plant, and the lever's line is the
only limit: plant 0's dust holds `15 - count`, 1 at 14 plants and 0 at 15,
where in the design's development run `harv1` its piston never fired, 0 of
32 copies holding, while 14 held in 32 of 32. The `harvesters` run of
2026-12-14 held 1, 2, 3 and 14 plants in 2,720 copies of 2,720 in every
frame, the far end run and not argued, and 15 is refused in `BambooFarm`'s
words: lay two rows.

**A young plant counts a cut exactly, and a ripe one only to a range.**
Nether wart drops one piece below age 3 and 2 to 4 at it
(`loot_table/blocks/nether_wart.json`, 26.4), so the harvester's scenario
places its plants young for two rounds and counts the chest exactly, `2
n`, and holds the ripe round to `4 n` to `6 n` in all. In the design's
development run `harv-full` 348,160 cuts of young plants put 348,160
pieces in the chests, none lost; in `harvripe2` a ripe row of 14 put 34
to 50 in its chest. A range makes the case judged on its assertions, its trace free on a
rerun, as a `Grow` does.

**A count is read after a wait, never by a window.** Where a popped piece
lands, and so the tick a hopper picks it up, is the level's random: in
`harv-full`, in eight frames one copy of 272 had its last piece reach the
chest a tick or a hopper's beat apart from the rest -- 7 and 14 ticks, 70
and 71, 838 to 846. A `Holds` with a window passes the moment the count
is met and fails one a tick late, so the harvester waits the line's time
and then counts once: every piece crosses the last hopper, one every 8
ticks, so `2 n` young pieces take `16 n` ticks and up to `4 n` ripe ones
`32 n`, and its waits are `60 + 32 n` and `60 + 40 n`. Reading too soon
came up short: `harvripe1` read 14 ripe plants' chest `8 n + 80` ticks
after the cut and found 24 of the 34 to 50 they dropped, 0 of 32 copies
holding, while every empty hopper after the wait shows every piece
arrived. The seeded run counts the rows' chests the same way, after the
scenario's wait, to a range (`--holds-between`).

**A powered rail's write is asked of no grid, and a waterlogged rail's
update of none.** `PoweredRailBlock.updateState` sets `powered` through
`Level.setBlockAndUpdate`, in the tick of the neighbor update with no tick
scheduled (javap 26.4), and the probe's grid does not answer that call.
So `rail_update` asks a powered or an activator rail its shape updates,
`hasNeighborSignal`, its chain both ways and whether it survives at every
one of its 4,096 cells, and its neighbor update only where the model
reads it at rest or removed -- 2,269 of them -- leaving the 1,039 that
rise and the 788 that fall unasked, counted and printed by the run. The
write itself is held by the premises' digests (`GROUP10_PREMISES`) and by
the `stations` family's run, where each stop reads powered in the tick of
its press. A waterlogged rail is asked nothing: `BaseRailBlock.updateShape`
schedules the water's tick, which nothing here follows, so the model
gives one `Unknown`, `Part.rail` writes every rail dry and a circuit read
back refuses a wet one.

**A cart is written 0.0625 over a rail, or the game rewrites it.** A
minecart written on its cell's floor over a rail with `OnGround:1b` is
moved at its first tick to `Pos` y + 0.0625 and `OnGround:0b`; written
there, it is unchanged from tick 0 through 100 in all eight frames (the
design's `station4` and `station5`, 2026-12-14). So `Occupant.nbt(...,
on_rail=True)` writes it there, and a cart read back a sixteenth up and
off the ground is the cart it is.

**A stop wants a conductor behind it.** A cart at rest on a powered rail
is given 0.02 a tick away from a redstone conductor at the rail's end
(`OldMinecartBehavior`, javap 26.4), which is what starts it: the end
block the button stands on is that conductor, and the button powers the
stop through it. So `CartStation` refuses a casing that carries no signal,
in its own words, beside every refusal the role `line` makes.

**A cart at rest stands anywhere in its stop's cell, so a count over the
rail beside a stop counts the cart.** A cart braked against its stop's
end block rests half a block from it, at 1.49 or `L + 0.51`. At counts 1,
2 and 3 every trip ends so; at count 12, 62 rails, a trip that starts
against its end block takes 189 ticks and stops about 0.14 short of the
far block, and the trip back from that short rest takes 200 and ends
against its block -- the whole of the 189 and 200 cycle, which the game
gave in every copy of the `stations` run, 192 the first trip from a cart
written at its stop's center. A cart's box is 0.98 wide, so the short
rest reaches 0.13 into the rail beside the stop, and a count over that
one rail read 1 after each such arrival (the design's review, `rv1`,
2026-12-14). So every count of where the cart is not starts two cells
past the stop it is at, and nothing -- the scenarios, the writer,
`verify`, `--entity-at` -- names an offset: each reads the cell, and
`--same-blocks`, not `--same`, holds a seeded station's box, since a cart
home again rests at x -498.51 where it was stored at -498.5.

**The far button acts only in the last second before arrival.** A stone
button holds 20 ticks. Pressed `d` ticks into a trip of `T`, with `d` up
to `T - 23` the button at the far stop changes nothing; at `T - 22` to
`T - 20` its hold ends as the cart arrives, which rests off-center in its
stop's cell, its box up to 0.38 into the next rail; from `T - 19` on the
stop is powered as the cart arrives and sends it back to rest at the stop
it left (`rv1`). An off-center cart is still at rest and still sent by
its stop's button. `CartStation.describe()` and `use()` say it, and no
run pressed the far button with a rider aboard.

**A villager's type the game lacks reads as plains, without a word, and
one written without `CanPickUpLoot` picks nothing up.** The contents
probe's entity sweep (`ask_entities`, 2026-12-14) loaded a villager of
type `minecraft:nowhere` as plains and reported nothing, and one written
without `CanPickUpLoot` holds `0b`, where a villager the game makes holds
`1b` (`Villager`'s constructor, `Mob.readAdditionalSaveData`, javap
26.4). Both are witnesses of `fixtures/contents.json` now
(`w.villager_type`, `w.villager_loot`), `Occupant.villager` refuses a type
the game lacks before anything is written, and writes `CanPickUpLoot:1b`.

**A claim is read at a fixed tick, never by a window.** When an
unemployed villager takes its stall's job site is chance: over 400
villagers in the design's `hall4`, the first stall was employed 0 to 19
ticks after its spawn in 343, and every stall of every hall by 116. A
`Present` with a window passes the tick it is met, so its trace moves
with the chance, and the hall's scenario waits 400 ticks and reads every
stall once, then 600 more and once again, which kept one trace a case in
`hall3` and in every copy of the `halls` run.

**A track and a stall are derived, so a file cannot lose them.** A
circuit's tracks are, for each cart on a rail, the run of rail parts
joined through its cell, its stops the run's dead ends, and its stalls its
villagers' cells (`Circuit.tracks`, `stalls`), never declared and never
written into a schematic, so a file round trip or a `Circuit.read` gives
them back from the cells alone -- the lesson the flights taught, where a
flying machine's flights left out of a schematic's intent let any Builder
write it with no flag. The claims they make, the cell over every rail and
over each villager, are held as the circuit is made.

**A hall is a village, and its window stops no baby zombie.** Claimed job
sites make a village to the game, which draws a zombie siege and a raid
(`VillageSiege`, `Raid`, javap 26.4), and a baby zombie is under a block
tall, so a trading window one cell high lets one into a stall (the
design's fact 18, never run). Nothing in `TradingHall` is built against
either: its `describe()` says both, the writer names what comes for its
villagers not judged whatever the proof, and a fence or a door at the
aisle's ends is the owner's (the group's owner question 7).

**A composter and a cauldron have no rest rule, so two professions are
the samples' alone -- and a lectern is a source.** The signal model gives
a composter and a cauldron `Unjudged`, and below a trusted proof the
writer makes every unjudged cell a fault, so a hall holding a farmer or a
leatherworker (`TradingHall.RUN_ONLY`) is written only as the mixed three
or the twelve, the samples the game ran. The design stopped there; the
build found a third: a lectern is a signal source, and a hall declares no
net, so the writer's signal check leaves what it reaches not judged
(`declared nets: none`), and a hall holding a librarian (`NO_NET`) is
written only as a sample or a librarian row on stone with plains
villagers at `tiled`. So another casing or type is written, at
`proof="static"`, only for a hall of the other nine professions, and the
twelve with either changed is refused -- the owner's to widen (the
group's owner question 5), by a net declared from each lectern or a
static rule for a lectern under none.

**From under a rail that lies on a hopper, only a torch reaches it, so
the unloader keeps one.** An unloading stop's rail lies on its hopper,
which carries no signal, so with no dust in the machine the stop reads
power only through the end block beside it. The comparator reading the
hopper stands at the hopper's level, and a diode reads and feeds its own
level; a block it powers there would power a lamp, a rail or dust over
it, but powers no block over it, since one block passes no power to
another, so a powered block under the end block leaves the end block, and
the stop, unpowered. A lit torch is a source, and strongly powers the
block over it, a wall torch too (`RedstoneTorchBlock.getDirectSignal`,
which the wall torch inherits, javap 26.4), so `UnloadStation`'s detector,
laid out from those rules, has exactly one, a wall torch under the far end
block. That torch stands beside the hopper, and a powered
block beside a hopper locks it, so it may be lit only while the hopper is
empty: the detector subtracts -- a prompt copy of the comparator's level
into a subtracting comparator's side, a late copy through three repeaters,
the last of delay 4, into its rear, and a third comparator giving 15 less that one --
so the torch lights for the 10 ticks after the hopper has passed its last
item and at no other time. A hopper passing a stream is never read empty,
since it pushes and pulls in one act, so the detector never fires
mid-load. The plan had sketched the wiki's torch-and-repeater unloader,
whose rail stands powered while the hopper is empty; ours rests
unpowered, and the game held it in every copy of every frame at 1, 2, 3
and 12 units (`unloads.json`, 2026-12-20), the last item in the chest
216 ticks after the cart arrived at every count.

**A charge rides under the slime, and the fuse stands at the far dock.**
The plan drew a TNT on top of a flying machine, primed mid-flight. A
primed TNT starts 0.2 up (`PrimedTnt`, javap 26.4): on top of the engine
it sits on the engine, and hung under a slime it has 0.02 of room and
falls at once. A moving piston sets its block down through `setBlock`,
which runs `TntBlock.onPlace`, so a charge set down beside a powered cell
is primed in that tick, and no sticky block of the engine is ever powered
(group 4), so nothing the engine does primes it. So `Bomber` hangs its
charge under its lead slime and stands the fuse, obsidian a powered
repeater faces into, beside the cell the charge lands in at the far dock:
in every one of 2,720 copies of every frame at distances 2, 3 and 4
nothing was primed in flight, exactly one charge was primed under the
landing, and the engine docked whole and came home (`bombers.json`). The
motion model was taught the same: `Flown.primed`, and `flight_signals`,
whose first draft took the whole engine out before asking, as the
design's words had it, and so missed a source of the world's powering a
slime the engine carries, which conducts to the pistons beside it; it takes out only the engine's own signal sources now. The
twin is the fuse's repeater turned round, not a charge beside the launch
dock as the plan had it: no cell of the engine stands beside that dock's
powered block. And a signal is not all that primes a charge: fire beside
it does (`FireBlock.checkBurnOut` calls `TntBlock.prime`), lava by the
fire it lights, an explosion and a burning projectile, none of which the
rest rule reads, so the writer asks the fire and lava within reach of
every cell the charge stands in at any pose.

**The shell is surroundings, and the bench's alone.** The probe refuses
an explosive case not walled in obsidian on all six faces, so the bomber's
verdicts are of `Circuit.shelled()`'s layout, another digest in a larger
box than the machine's. `proof_of` takes digests and a site, never a
circuit, so the substitution is made in one place, `proof_subject`, which
the writer calls for every argument it hands `proof_of`: the site's hash
class, its seam and the shifts a refusal names are the shell's box's, and
more sites are seamed. The example's first draft named the bare box's
class in its first line, beside a proof line naming the shell's: at
`--at 8 -1` in the scene the bare box is interior while its shell is
seamed, so the line offered no shift and the writer refused. Both name
the shell's now. The writer refuses a shelled circuit by name, whatever
the proof, so the bench's form is never written and never shelled twice,
and the seeded world holds no bomber, since protocol 1 has no fuse guard
and a seeded charge would have to stand in its shell. What stands round
the bomber in a world is the writer's to judge: rule S and the blast box,
a static rule on the bytecode's numbers that no run has made. The shell's
floor is counted from the lowest fall cell, 3 cells of air under the
charge, and its first form counted it from the claim's lowest cell, the
fuse repeater's base, which gave 4 while every word said 3; `Bomber.drop()`
reads the depth off the box now, never argued.

**A tiling's head holds the same at every count.** `Circuit._tiling_lines`
says a stack of the item class as its class in the unit alone, and as
itself in the head and the tail. The storage hall's first design wrote its
cart holding what the bays sort, and the cart stands in the head, so halls
of 1, 2 and 3 kinds would have made three tiling digests of one count
each, and `tiled` would never have opened past them. The design's review
caught it before any run. So the hall's cart holds one `LOAD` whatever
its bays -- the sample's three kinds and 3 strays, a kind with no bay
going to the overflow chest -- and `stores.json` vendored the hall's one
tiling at 1, 2 and 3 (`proven.TILINGS` 23). A rule whose tiling holds an
entity, or anything said as itself, holds it fixed.

**A chest cart's drag is its load's, and no vendored run varied the
load.** A chest cart with no loot table slows by `0.98 + (15 - signal)
0.001` a tick, `signal` what a comparator reads of its contents
(`AbstractMinecartContainer.applyNaturalSlowdown`): 0.995 empty, 0.994 at
signal 1, 0.98 full, where an unridden plain cart's is 0.96
(`OldMinecartBehavior.getSlowdownFactor`). So `CartStation`'s measures are
another cart's, and none carries over by argument. Every load run reads
signal 1, so the verdicts show one drag out and one home and nothing of
load: the load is no parameter of either rule (`SAMPLE`, `LOAD`), since a
cart's contents are in the layout text and another load would be another
layout with no verdict. A full cart, 27 stacks of 64, made the trip at 1
and 12 units in a development run of the design's (`full-cart.txt` in
the notes): at the far stop 20 and 158 ticks after the press, 1 and 2
later than `SAMPLE`'s, its 1,728 items in the chest 13,824 ticks after it
arrived, and at rest at home 33 and 169 ticks after the last. That is
said as a development run wherever it is said, never as a verdict; a
second vendored sample with a full cart is the way to make it the game's,
and the owner's to ask for.

**`tnt_explodes` off turns the bomber into its twin, and a save keeps it
in a file of its own.** `TntBlock.prime` reads `GameRules.TNT_EXPLODES`
first and returns false where it is off, and `onPlace` takes the block
away only where `prime` answered true (javap 26.4): the engine carries its
charge to the far dock and home, as the twin does. A save keeps its game
rules in `data/minecraft/game_rules.dat`, under `data`, as
`minecraft:tnt_explodes` -- CastleWorld's is `1b` -- so the writer reads
that file with the lower tier's NBT reader for any circuit holding a
charge: off refused, absent taken as the game's default, on, and named in
`unjudged`, and a file that does not read refused, naming why. The first
draft let a cut-short file's `struct.error` out as a traceback, since the
reader raises more than `NBTError` on a short payload; every exception the
reader raises is a file that does not read now.

**A flow's level does not say which sources made it, so water is
captured, and a capture is no verdict.** Flowing water a script writes is
taken by the game as written until a block beside it changes ("Water a
script wrote" above), so a machine's flows have to be the ones the game
would make, and a level alone cannot be worked out here: how far a flow
reaches, where it falls and which side it takes are the game's
`getNewLiquid` and `getSpread` over every cell round it. So the later
track's twelfth group lays each water rule's sources alone -- what a
player lays -- and keeps what the game made of them: `--family captures`,
held by gate 10, writes `captured.py`, and every `Part.stream` reads its
state from it, refused where the table does not hold it. A sources layout
that passes its capture is by that pass no machine at rest, since the game
changed it, so the capture is kept out of `proven.py` -- no verdict is
pinned to it -- and out of `fixtures/machines/` itself, in a directory of
its own, `captured/`, since the probe's `committed_families()` and the
tests' family scans list the `.json` files of that directory, and a
capture listed there would be read as a family of machines. And it runs
first and alone, since no water rule's circuit builds until its table
does, which is why every run compiling one is refused until the capture
names its game and driver. On 2026-12-20 the game made 8, 16 and 24 cells
for a stream of 1, 2 and 3 units, the last at tick `40 n`, and `rise + 1`
for a lift, every column at tick 20 and the head's flow at 5, the same in
every copy of every frame, and each settled state was the rule's own laid
water cell for cell.

**A fall under every row, so one unit is one tile.** The plan put the
stream's hopper under the eighth water cell, its last flow running onto
it. Then row 0 is unlike every row above it, which falls into the row
below, and a tiling whose head holds a different row is a different text
at each count (the storage hall's lesson). So the hopper stands one
lower, under a one-cell fall, the well, which is row 0's fall as every
other row's is the fall into the row below: every unit is the same eight
water cells -- a fall of level 8 and flows 7 down to 1 -- and the cheeks
of row 0 stand beside its end wall touching no water, there only so that
every unit is the same cells. The other form ran in the design's first
development round and delivered, and is not built; the stream is one
tiling, run at 1, 2 and 3 units and `tiled` to 16, and its capture one
unit of eight cells at step `(7, 1, 0)`.

**A closed joint made the ride differ by frame.** Where one row of a
stream drops into the next, the design's first round ran two joints: open,
the air past a row's last flow open over the row below, and closed. Both
delivered, but at 3 units the stream with closed joints put its first item
in the chest 100 ticks after the drop in some frames and 103 in others,
where every stream with open joints gave one tick in every frame. A
measure that moves with the frame is
no arithmetic, so `ItemStream` has open joints, a glass cheek either side
of each, which the prototype's open joints had and the first draft's table
left out.

**A thrown stack goes in a block up, never at the feet.** A thrown stack
leaves the hand 1.32 over the thrower's feet, 0.3 along the look and 0.1
up (`LivingEntity.createItemStackToDrop`, javap 26.4), and falls from
there, so an opening whose floor is at the thrower's feet is under its
path. The lift's first design set its sill there: in the design review's
development run, none of ten throws at five pitches went in, and with the
sill one block over the thrower's ground all six of three throws did, as
did each of three thrown stacks of 16 in the design's last round, both
executions each. By the review's arithmetic a throw from the ground tops
out about 2.9 over the feet, 3.8 at the best of its random, so nothing
thrown from the ground clears a wall 3 up either -- which is why the
stream, whose walls stand 3 up at the chest's end, is fed from above. So
the lift's soul sand stands on the floor in a pedestal of glass, its foot
a block up, its sill an iron trapdoor's bottom half in the foot's wall,
and the example checks the floor block before the sill is one a player
stands on with room over it. A spawn's `Motion` does not turn with a
frame, so no scenario throws: the rule's `rise` drops its stack in the
foot cell, and the throw is the design's runs and the owner's hand test.
An item that stops on the sill is not one answer: set there, it reached
the chest in one of four executions, so `use()` says to pick it up and
throw it again.

**A port cannot face into its own circuit.** The lift's inlet was first
drawn as a port on its foot cell, where a stack goes in. Every side of the
foot is a cell of the circuit -- soul sand under it, glass on three sides,
the sill on the fourth, the next column over it -- and the circuit's port
check (`_ports` in `machines/circuit.py`) refuses a port whose face meets
a cell of its own circuit, so the port is on the sill's cell, met from the
north, and the scenario's and the twin's `Drop` names the foot cell by
cell, never the port, since a drop at the port's cell is a drop on the
sill.

**Only a source in a liquid block freezes, so a lid keeps a stream in any
biome.** `Biome.shouldFreeze` freezes a cell only where it is a water
source of a `LiquidBlock` with block light under 10, and
`tickPrecipitation` asks only the cell under the `MOTION_BLOCKING` top
(javap 26.4): flows and bubble columns never freeze, nor does a source
under a block. So the stream's one source stands under a glass lid and the
lift's under its ceiling, and neither rule asks its biome anything; the
stream's channel is left open, so its owner sees the ride and anything
over it can drop in.

**A busy machine starves a large launch, and the run is made again.** A
token test times out at 1,000,000 ticks (`game_harness.TOKEN_MAX_TICKS`)
while the driver's await is 300 s, and a server holding only tiny cases
idles at about 37,000 ticks a second, so a case whose chunks are not ready
in about 27 s comes back with no result -- `bench: running on tick 0` --
and the server exits with the count of failed tests mod 256. In the
design's third development round, at a load of 34 to 69 from other agents'
work, 90 and 74 of 144 cases came back so, while its sixth, 10 cases and
50 chunks, came back whole at a load of 67: it is the many chunks of a
large launch that a busy machine does not make in time. The first
vendoring attempt at `--family streams`, on 2026-12-20 at a load of about
22, met it -- 52 executions of 11 cases came back `running on tick 0`, its
second launch's server exiting 52 -- and the probe refused it on 76
harness faults, nothing written; made again at a load of 4 to 8, it came
back whole in 58.11 s. Nothing is wrong with a case that fails so. The
bound is `tools/game_harness.py`'s, and raising it would change every
committed case's test instance, so nothing was changed: a family is
vendored at a low load, and a run that comes back with such faults is made
again.

**A calibration is the first thing a run does, and it was the last thing
the run judged.** Before any case, `probe_machines.py` calibrates: two
launches of chunk clusters forced at distances, `calibrate_alone` among
them, a lone cluster in a server of its own, to show that the chunks a case
forces come ready in time. What that found it kept with every other fault,
and judged them all at the end. The first 26.4.1 `--all`, begun on
2026-12-20 at 19:38 at a load of about 38 from another project's jobs, met
the busy machine in its first minutes -- `calibrate_alone: ... bench:
running on tick 0`, the lone cluster's chunks not ready within the driver's
await -- then ran its two launches anyway, 28,976.8 s and 31,110.2 s, in
which every one of its 2,012 cases gave its expected verdict, and was
refused on that one fault at 13:29 the next day, 64,244 s after it began,
nothing written and no work directory kept. A vendoring run with a
calibration fault cannot pass, so it now stops there, before any launch
(`refused before any launch: the calibration did not pass; nothing run,
nothing written`), while a development run still runs and names the fault
at the end (`tests/test_probe_machines.py`'s `MainTests`). Made again with
`--keep` at a load of 3 to 6, from 2026-12-21 20:05 to 09:18 the next
morning, 47,566 s, its calibration came ready at every distance and it
wrote all forty family fixtures. A check that dooms a run is asked before
the work it would waste.

**The walk fell down a column that pushes, and a row up keyed on the
footing never left the foot.** `step_kind` reads water and a bubble column
as `air`, so a walker fell through every column to its floor: right of one
that drags, wrong of one that pushes. Over the later track's thirteenth
group's elevator, before its groundwork, a walk from the doorstep reached
both shafts' feet and never the landing. `StepSpace.rises` makes a column
over soul sand a way up and never a way down, but the design first keyed
the row up on the block the walker stood on, and a rider walks into a
shaft onto its soul sand, a solid block: keyed that way the walk never
left a shaft's foot, the landing reached in 0 of 9 walks (the design
review's `t8.py`, 2026-12-22). The row up is asked of the cell at the
walker's feet, whatever it stands on, as a rung is held by the cell at the
feet (`held = climbable(cx, cy + 1, cz)`) and never by the block stood on,
and `tests/test_bubble_walk.py` walks every shaft from the solid block
under its column, which is where a rider starts.

**A walk that counts a fall comes home off any open edge, so a passage is
walked in the rule's own box.** `reachable` counts a fall of up to 40 cells
as a move. The elevator's landing has no rail, and the sill beside each
top opening is open on its outer side, so walked over open ground the way
home from the landing was a fall of eight outside the west wall, whatever
the down shaft did: with soul sand and rising columns under both shafts,
the landing was reached and nothing stranded at rises 3, 8 and 32, and so
too with a glass rail two high round the landing, since the sill is
outside it (the review's `t8.py` and `t10.py`). Walked in the rule's own
three columns (`t11.py`), the same three read as the rule means: the rule
reached and not stranded, the twin not reached, both columns rising
reached and stranded. So `BubbleElevator.passage` walks the box of its
own columns, as `HiddenDoor.passage` walks the column of its opening, and
`WaterHarvestField.passage` the step's column alone: a walk with a jump
round the field comes in over the north-west corner's wall two high -- a
drop of two onto farmland, which a landing body tramples -- and passes
with the step gone. A walk proves the way the rule states only where no
other way is in its box.

**A need named for one part says that part's words of another.** The
design first gave a crop's light the daylight detector's need, `("sky",
cell)`, since both are judged by open sky over the cell. The writer keys
three things on a sky need -- the not-judged line about what the sky and
the clock give "its daylight detector", a clock's chunk borders (a
circuit with a sky need is a clock without the signal model being asked
for a loop), and fault words that open "the daylight detector at ..." --
and a dry lay of the field at its CastleWorld site, a crop's need put in
as `sky`, drew a detector's line and a clock's at the borders x=352 and
z=-400 (the review's `t2.py`). So a crop on farmland needs `("light",
cell)`, a kind of its own, judged at check 5 by the same column scan
(`_over_column`), shared, in the crop's own words, with no not-judged line
and no clock, and the detector's words stood byte for byte. A need's kind
is what the writer reads as meaning, not only what it scans.

**A wall one high loses a thrown drop.** A drop is thrown:
`Block.popResource` sets it within a quarter block of its cell's center,
`ItemEntity`'s constructor gives it 0.2 up and up to 0.1 across, and in
water it has no gravity and rises (`setUnderwaterMovement`), so one popped
beside a wall one high can come down on its top. In the design's `field1`
(2026-12-22), 22 of 32 fields between side walls one high lost an item
over a wall; with walls two high, 10,416 fields over the design's three
runs harvested 666,624 crops and lost none, and the vendoring run held
2,720 copies of 2,720 in every frame of every case. The south wall stays
one high over the hoppers, 1.1 blocks from the nearest crop, further than a
thrown drop travels while it is over a wall's top, and is the way in. No
picture shows a drop leave: a chest a few short does.

**1,360 fields outrun a tick's 65,536 fluid ticks, so a load takes turns
under the clock plan.** The level runs at most 65,536 scheduled ticks of a
kind a tick (`ServerLevel.MAX_SCHEDULED_TICKS_PER_TICK`, javap 26.4.1),
and leaves the rest for the next. A case's five executions start in one
batch, 272 fields each, and a draining bed is 56 fluid ticks a step, so
five are 76,160 a step: the design's `field2`, eleven cases in three
batches, five to a batch, came back with 8 harness faults in five of them,
`overdue: 0 block ticks and 12800 fluid ticks past their tick` the worst,
which gate 1 refuses. The driver is frozen,
so the cure went in the scenario: `SetTime(6000)` and `AwaitClock(6000,
0)`, met at once and read by nothing of the field, make a case stand
alone in its batch (`probe_machines._alone`) and its executions take
turns (H1's `Copies.TURNS`), 15,232 fluid ticks a step, and `field3`,
the review's `rfield1` and the vendoring run came back clean. It costs
each case a batch: 4,408 s for the family, against about 3,600 planned,
and about 70 minutes on every `--all` after it. A machine that moves much
water is sized against the tick's budget as well as the copies' chunks.

**A ladder keeps a shaft dry where a door has no part.** The plan sketched
each opening of the water elevator as signs or doors. A door or a fence
gate reads a signal and has no part or rest rule (`parts._plain` refuses
both, "doors and gates, phase M1"), and a wall sign keeps a block entity
no part writes. A ladder is a plain block and a `SimpleWaterloggedBlock`,
which takes a source alone, as a sign does, and the one column cell beside
it is a source that never makes a second -- a cell becomes a source only
where two reach it over a solid block (`FlowingFluid.getNewLiquid`) -- so
it stays dry while a body walks through it, 3/16 thick on the jamb, on the
sturdy face of glass `LadderBlock.canSurvive` asks for: `lift1` held every
ladder dry in every copy for 800 ticks, and the vendoring run in every
copy of every frame. `block_facts` says the same of a ladder, a wall sign
and an open trapdoor -- containers that take a source -- so the generated
facts answer such a question before a part is sought.

**The classic chicken cooker fails twice in 26.4.1, so ours throws its
eggs down into water.** The cell anybody builds -- hens over a hopper, a
dispenser throwing the eggs across a slab under lava, a hopper under the
slab -- loses on both ends. A grown hen burning drops its meat and its
feathers as two stacks, and a hopper takes one item entity an act and then
waits 8 ticks, while an item has 5 health and lava takes 4 a tick: under a
plain hopper the meat reached the chest in 18 of 40 copies, feathers alone
in the other 22, in the design's development run `farm1` (2026-12-23). A
hopper cart acts every tick and is not grid aligned, so it is not asked
whether the block over it is full (`HopperBlockEntity.suckInItems`, javap
26.4.1): under the slab it took both in 40 of 40, and `ChickenCooker`
gathers by one, a bin. And an egg thrown sideways leaves the dispenser 0.6
over the cell's floor (`dispense_behavior/default_projectile.json`), over
a slab through the chicks, and an egg that hits a mob on the ground lifts
it: one egg at one chick on the slab left it in the lava, health 0, in 32
of 32 (`farm5`), and of 144 eggs thrown into the classic cell 0.59 chicks
stood at 2,000 ticks, where 18.53 stood with glass for the lava
(`farm3`, `farm4`). So the cooker throws its eggs down into a run of water
one wide under a ceiling, which carries what hatches onto the slab: of 144
eggs 9.19 chicks reached it, and 5 to 11 cooked chickens were in the chest
in every one of 32 copies (`farm6`).

**`Spawn` cannot stand a mob on a slab.** A scenario's `Spawn` sets a mob
at its cell's floor center, which on a bottom slab is inside it, and the
chick fell through to stand in the hopper bowl under it, grown and
unharmed, in 10 of 10 copies of `farm1`. So no case spawns on the slab:
`cooks` spawns its chick in the cooker's water, which carries it onto the
slab 9 ticks later, and the water is also the way every hatched chick
comes, so the stage shows the same path the eggs use.

**A window counts from the stimulus, so a later window must cover the
earlier ones.** Every `within` of an `Expect`, a `Holds` or a `WaitUntil`
counts from the scenario's last stimulus, not from the step before it; a
`Present`'s and an `AwaitClock`'s, and a step's written `since="step"`,
count from that step's own first reading
(`probe_machines._window_origin`), which is why `cooks`' `gone` reads 392
after `on_slab` and 401 from the chick's spawn. The cooker's 16-egg clock in
`farm1` threw its last egg at 191 ticks in 160 of 160 copies and failed in
every one, its `disarmed` step read on a window that had run out. And the
dispenser a hopper feeds an egg at a time is empty between two of the
hopper's beats, so `Holds(dispenser, EGG, 0)` within 400, asked first,
was met 9 ticks after the put, and the scenario then read the dispenser 60
ticks on still `triggered`, eggs still coming (the design review's `rv1`).
`fires` asks the hen hopper empty first (`fed`, 179) and the dispenser
after it in the same window (`thrown`, 189).

**Lava's own tick outlasts a default wake.** A neighbor update makes lava
schedule its fluid tick 30 ticks on in the overworld and 10 in the nether,
whether it then moves or not, and the bench's wake, which gives every cell
of a box its updates, fails a case that ends it with a tick pending: the
cooker's `fires` as first written failed in every copy of every frame, `the
wake changed 0 cells and left 1 scheduled ticks pending` (`rv1`), and so
did it with `Wake(settle=20)`, while `Wake(settle=40)` left none (`rv3`).
So every wake over the cooker settles 40, its capture's among them, and
the cooker's water was captured as a trough with no lava in it.

**A staged proof is declared, never derived.** The cooker and the shear
station hold dust, so their signal scenarios run at every class, and the
scenarios with their mobs, which no run could stand 2,720 copies of, at
ten copies as stages. Which scenario is a stage is the rule's word
(`stages()`), because a rule read off the steps is wrong both ways: the
cooker's `brood` holds no `Spawn` or `Stand`, so it would have stood at
every class and its ranged counts would have split the cooker's trace;
and "plans entities" would have made stages of the ten committed
positional cases that do -- `bench.tnt_duplication` and its twin, the
bombers' `sortie` and the stores' `store` -- moving vendored verdicts (a
scan of all 2,084 compiled cases that day). A stage's stimuli are met by a
signal scenario's by cell, never by count or slot, which is what a staged
proof does not hold, and gate 11 asks each staged frame's signal cases one
trace, since that trace stands for every copy the stages did not run.

**A tree asks its neighbors before it grows, and takes a log and no
piston.** The plan's tree farm stood an observer and pistons beside the
trunk, as a drawing of one does, and it could not have grown a tree. Before
a birch places anything it asks its own cell and then every cell of the 3
by 3 round its trunk, from one over the sapling to one over its top, to be
air, a block of `replaceable_by_trees` or a log
(`TreeFeature.getMaxFreeTreeHeight`, javap 26.4.1), and a try that fails
puts the sapling back without a word. In the design's development run
`tree2b` (2026-12-23) a sapling beside a piston was a sapling still after
2,000 random ticks in 32 copies of 32, and beside an observer in the one
copy run, where one alone and one beside a log had grown. So `TreeFarm`
stands logs there, six rams of crimson stem, each with its sticky piston
behind it, outside the room. Two more things the same reading gave: a
flower within 2 across and 1 up or down (`TreeGrower.hasFlowers`) makes a
nest one time in twenty, which no piston moves, so those cells are kept
clear or floored; and any log within 6 keeps leaves alive, the rams too, so
what the bank does not break hangs on, never in the next tree's way.

**The trunk is the switch, where an observer fires at the planting.** An
observer watching the sapling's cell sees the planting and the sapling's
second stage as well as the tree, and would fire the base piston into the
sapling both times. A sapling conducts nothing and a log does, so a repeater
that is always lit, facing that cell, is cut off until a trunk stands and
carried on when one does: in `treefull` planting, the next stage and the
loss of a sapling fired nothing, and `--family timbers` grew 65,280 trees
and felled every one. Whatever grows into a block that conducts can be its
own detector, and says nothing of what grew before it.

**A held signal over a full rack leaves the bank armed, and a pulse brings
it home.** The first bank was driven straight from the trunk's signal. It
felled every tree the rack had room for, since the push itself takes the log
that carries the signal; but over a full rack the push fails, the log stays,
and the signal with it, so the lower pistons stood powered and held back,
waiting on the next update to fire, and the upper rams stood out, for as
long as the tree did (`tree1b`, 2026-12-23). The bank runs on a pulse now, a
comparator subtracting a late copy of its own input: with the rack full
every piston is home and unpowered 40 ticks on, the tree stands, and that is
a rest the writer and `verify` pass. Where a stroke can be refused, what
drives it must end whether the stroke was made or not.

**A trunk that grew is a stranger to a check that knows only what was
laid.** The motion check replays each piston of a machine over the world as
it stands and called any block pushed that the rule does not lay a fault,
whatever the proof. A farm with its rack emptied and its tree still
standing, which is the first half of starting a full rack again, was
refused so: `4 faults, first: the piston at (10, 65, 8) would move
minecraft:birch_log[axis=y] at (8, 65, 8), which is not the machine's` (the
design's review). With the rack full the same tree passed, since no push
was made. The pops had asked `world_grows()` since the cane farm, and the
pushes ask it now: a block standing where its rule lets it grow is the
rule's own work to push or to pop, and a stone in the trunk's place, or
another tree's log, stays a fault. A rule that grows something is to be
checked with it grown, over every state its keeper can leave, and not at
rest alone.

**A scene whose heightmaps its own edits left stale answers for the world
before them.** The same review stood a trunk of five on the scene's floor by
`set_block`, read the ground in its column as 63, and so bore out the
design, which said a second session over a farm needs no `--y`. No write
moves a map but a rebuild, and `Builder.ground` reads the maps of a chunk
this Builder has not written: with them rebuilt, as the game leaves them,
the ground there was 68, the top of the trunk, and a second session with no
`--y` would have planned a farm on top of the tree. So
`examples/tree_farm.py` refuses one in its own words, naming the floor under
the lowest log, and a test that stands something by hand calls
`rebuild_heightmaps` over it before it reads or saves
(`tests/test_group15_examples.py`). A check made over a scene is worth what
the scene is: make it as the game would have left it.

**A spawner is a need, not a part.** Everything else a machine works by is
laid by it, and a spawner laid by a part would be one nobody found, or the
owner's own replaced by a copy. What a grinder needs is that one stands
there, of a kind whose mobs come out of the drop a blow from death, and
`Circuit(spawners=)` says that and nothing more. It is read off the world by
its block (`ecology.spawner_at`) and never written, so `overwrite=True` is
no way past a spider's, and a spawner whose next mob cannot be said -- none
drawn yet, another mob among its potentials, a rule of its own -- is refused
saying why: could not say is an answer of its own here, as everywhere.

**Fire at both edges of a clock, and a flush rests dry.** A dispenser
holding a water bucket lays its water at one shot and takes it back at the
next, so what a tower holds when it is stopped is the parity of its shots,
and a clock that fires once a cycle leaves half its stops flooded. MobTower
fires at the rise of its clock's line and again at the fall, by two
subtracting comparators, and the clock it stands on always ends low: the
last edge is a fall, so the water is home whatever tick the lever is pushed
back at. A machine that toggles something is to be driven by a signal whose
resting level says which way it was left.

**Two edges close together are one shot.** The design's development run `t3`
(2026-12-24) pushed the lever back at each tick round both edges of the
clock, and one tick in the 22 tried left a flood: two edges so close that
the dispensers shot once for both. A repeater of delay 4 where the line
leaves the clock stretches every pulse to 8 ticks or more and swallows a
shorter gap, and with it 20 consecutive ticks all stopped dry. What depends
on a count of edges is asked at every tick round an edge, never at one.

**A dispenser hears the cell over it, and what breaks it is the power there,
not the block.** `DispenserBlock.neighborChanged` reads the signals at its
own cell and at the one above, as a piston's quasi reach does. In `t1` the
clock stood one cell back, its dust lay on four roof blocks beside the cells
over four dispensers, and those four never heard their own line fall and
never took their water back. The check the design first wrote against it
refused any conductor beside those cells, and so its own layout: 84
conductors stand round its twelve dispensers. So the rule asks, as its
circuit is made, what gives a signal there (`mobtower._overheard`), and is
tried both ways, over the layout that held and the one that did not.

**A survival player hits 3 blocks from the eye, so say which cell to stand
in.** A scenario's `Hurt` asks no reach, and the walk to the window passed
from any of its three floor blocks, so nothing here showed that from the far
one a player reaches no mob at all: it is
`Player.isWithinEntityInteractionRange`, 3 blocks from the eye to the
nearest point of the mob's box (`Attributes.ENTITY_INTERACTION_RANGE`, javap
26.4.1), and a creative player's is longer, so a hand test in creative says
nothing of it. The grinder's `describe()`, its example and API.md all name
the near cell, `(8, -1, 10)`. Where a machine is worked by a body, its reach
is a thing to be asked, as its head room is.

**`overwrite=True` empties what the owner keeps, and `set` over a chest
leaves the chest's items stored.** A second session over a grinder finds its
chest full, and with `overwrite=True` the writer lays the rule's own empty
one over it: a farm run a second time to mend a wall would have thrown away
its loot. So `lamp_switch.lay` passes it to nobody, and what a site needs
first is done by `before=`, by named cells, with the machine written
`dig=True` alone. And a block written over a chest by `set` or `fill` leaves
its block entity in the chunk, where a stamp takes it out with the block, so
an old dungeon's chest set to air still holds its loot table in a cell of
air; the grinder's session takes each old chest out by a stamp, and `lay`
reads every block entity in a `before`'s boxes back from the disk, one left
behind in a cell that no longer holds its block among them.

**A mob farm shares the world's tries with every dark cell in 128 blocks, so
height is the site.** The game picks a chunk, a column and a height for each
try, and a monster stays only within 128 blocks of a player, so a tower's 96
cells are worth what they are of all the dark within that reach of whoever
stands on its deck. Counted at the beach in CastleWorld from a post on the
sand, 67,046 other cells compete: the tower would have about one try in 700.
From y 198 there are none. But a try's height is drawn from the world's
floor to the column's highest block, so a roof in the sky spreads the tries
over more air, and the bench's yield, 32 items in ten minutes with its tower
near the floor of a flat world, is to be expected there at a third or so,
which is arithmetic nothing has run. `MobTower.competition` counts the first
for a site and the example says it; the second is said as a guess wherever
it is said at all.

**A wait on the clock writes the game's time into the trace, and a quick run
cannot show it.** `flushes` opened with `SetTime` and `AwaitClock`, met at
once, so that each case would stand alone in its batch and its executions
take turns, as the water field's do. The field's cases are judged on their
assertions; a staged frame's signal case must leave one trace, since that
trace stands for every copy its stages did not run (gate 11), and the wait's
event holds the clock and the game time, which no two executions share. The
first `--family towers` ran 2,781 s, gave every case its expected verdict,
and was refused with ten traces a frame, nothing written. `--quick` makes
one execution, so its run beforehand passed the gate and said nothing: what
turns on two executions alike is asked with two. The case stands alone by
its environment now, `turning`, which needs no wait.

**A light that a footstep turns on is a light.** The generated facts give
each state its own emission, and redstone ore's resting state gives none, so
a grinder's room lined with it is dark in every check here and lit the
moment the first zombie comes down on the floor (`RedStoneOreBlock.stepOn`),
after which its spawner brings nothing. The casing is asked in every one of
its states, not the one laid, and so is a respawn anchor's.

**A ladder in the open is climbed down by falling off it.** The tower's
ladder runs 37 blocks beside open air under a roof with no rail, and a walk
that counts a fall as a move comes home from the roof off its edge, whatever
the ladder does. As with the bubble elevator, the passage is walked apart,
in the rule's own column, the open side read as solid, so what it proves is
the ladder.

**A fall's damage is floored, so a sheet two blocks lower kills nothing.**
The later track's seventeenth group's gold farm (`machines/goldfarm.py`)
kills by a fall alone, and its design first rounded the damage the wrong way.
It is `floor(fall + 1e-6 - 3)` (`LivingEntity.calculateFallDamage` and
`calculateFallPower`, javap 26.4.1).
Nor is the fall the sheet's height: the water stands at up 25 on a bed whose
top is 24 blocks over a hopper's rim, so what steps off it falls 24 blocks,
a little more into the hopper's bowl, and takes 21, where a zombified piglin
has 20 health. The twin's sheet stands at up 23, a fall of 22 and 19 damage,
which leaves each one alive with 1 health. In the design's development run
`p1a` (2026-12-27) every piglin was dead in 16 copies of 16 from the sheet
at 25, and none in 16 of 16 from the one at 23, each at health 1.0. So a
farm's drop is said as the blocks fallen, from the surface stood on to the
surface met, and never as the height of the water. And a fall says what it
leaves alive: a leader has more than 20 health, and a piglin riding a chicken
comes down with it. In the vendoring run 15 of 320 copies of `spawns` ended
with one piglin alive beside its chicken, standing on the hoppers in a sealed
slot, so that scenario asks at most two alive and never none, `falls` spawns
plain piglins to ask that all die, and `use()` tells the owner what waits
there.

**A golem is summoned onto any floor in reach, whoever laid it, so the zone
is the writer's to judge.** The iron farm's platform was right in its first
development run (`i1a`, 2026-12-27), and golems still came to stand where no
water would take them: its glass roof covered the chambers alone and left the
tops of the shell's walls bare, one block wide, and the case failed in 21 of
24 copies. The game asks ten columns within 8 blocks of a villager for the
first solid floor from 6 over it to 6 under, and never whether a golem 1.4
wide has room beside it (`Villager.spawnGolemIfNeeded`, `SpawnUtil`, javap
26.4.1), so the top of any full wall will do. Glass over the walls too, and
it held in 22 of 24 (`i1b`). In a world a bank or somebody's roof is the same
wall top. So the rule states its floors (`Circuit(summons=)`), the port
finds every floor there is (`ecology.golem_floors`), and the two are held to
each other as the circuit is made and again over the world at check 5, one
fault a floor, and by `finish()`. Where a machine's work is done by a rule of
the game that looks past the machine, port the rule and ask it of the world.

**A villager held in sight of what it fears never leaves its panic.** The
quick way to frighten one is to pen it at the slot, and the development run
`pen` did: with plain villagers and a turning clock it gave no golem in any of
its 3 copies, the watcher in `PANIC` from the first dawn and never asleep
again, where three must have slept within a day.
`VillagerCalmDown` ends a panic only where nothing it fears is within 6
blocks (`SAFE_DISTANCE_FROM_DANGER`, 36.0, a square), and nothing sends a
panicked villager to bed. Moving the zombie away is no cure: four blocks
further back (`R3`), a villager that saw it calmed at once and hardly asked,
and `nights` held in 23 copies of 40 and the day case in 28 of 80. So the
villagers walk a room mostly within six blocks of the zombie and see it only
through a slot. And the case that pens a watcher, `golems`, does it with glass
the farm never lays, and proves the summoning, the water and the kill of
**that** pod alone; `nights`, which pens nobody, is what proves the pod as
written. A case that stands something in for a mob's own choice says what it
stood in for.

**A day may bring no golem, and a window a day long fails on the day it
doesn't.** Which villager looks, when, and where ten random columns fall are
all chance, and the tail is long: over the development runs `R1` and `R4` 3
copy-days of 120 passed with no golem at all. The first `nights` asked for
iron within half a day of its second dawn and a golem within a day of its
third, and lost a copy in 40; ten copies a frame in eight frames would have
lost one in most vendoring runs. It waits up to 60,000 ticks for the golem
now, two and a half days, and reads the chest once, after it. `R4`, at a
window of 48,000, held in 80 copies of 80, its slowest golem 29,600 ticks in,
and the vendoring run in 80 of 80, its slowest 11,669. A scenario on a chance
with a tail
is sized by the tail and asks one thing at the end of it, and the owner is
told of the day with nothing, not the median alone.

**A bed is two plain blocks, and it holds no block entity.** The group's
first design planned a contents kind for beds, a probe run and a committed
fixture moved. 26.4.1 has no `BedBlockEntity`:
`block_facts.block_entity_of` gives None for every bed,
`iteminfo.check_block_entity` refuses the id, and 120 villagers slept in beds
laid as plain states (`R1`). The generated facts answered it before a line
was written; ask them first. What a bed does have is another half, which the
game wants, so a circuit refuses a lone one as it is made; and `occupied`,
which is who sleeps there and so play, which one night's snapshot in `nights`
taught the shipped `PLAYED`.

**The lure is proven against no lure, and a walk from its far end.** Nothing
in a portal pushes a piglin out of it. With no turtle egg (`noegg`, a
development run) four of six still stood there 3,760 ticks on; with one, six
of six were dead in 16 copies of 16. So the egg is the machine, and it reads
`mob_griefing`. How far it draws is `MoveToBlockGoal.findNearestBlock`'s
loop and not the 24 its goal is made with: 23 across, and from 4 under the
mob to 2 over. The first `walks` at 21 wide set its six in the columns
nearest the egg, where the reach was never asked, and would have passed for a
portal of any width; it sets them in the three furthest now, and they were
dead 349 to 452 ticks on in every copy. A test of a reach starts where the
reach ends.

**The bench's flat ground is low enough for slimes.** Under `noon_spawn` with
a player standing by, a slime spawned on the ground beside the gold farm in one
development copy of 16 (`p1a`), every count held, and gate 9 refused the copy
for a mob nobody had named. The test server's world is flat and near its
floor, where slimes spawn by day. So a case that lets the game spawn
names in its plan's `leaves` what the ground makes as well as what the
machine does, the slime beside the dark's bat: in the vendoring run 36 of the
320 copies of `spawns` held a slime or more, 65 in all.

**Without dust a signal goes up and never down, and two cannot cross in one
level.** A repeater and a comparator power only the cell they face, at their
own level, and a torch, standing or on a wall, strongly powers only the block
over it (`craft.redstone`'s `output_sides`), so a layout of repeaters,
comparators, torches and blocks changes height only by a torch, upward and
inverted -- what a lit wall torch gives the cell under it lights a lamp there
and feeds no wire -- and a cell where two wires meet is one block, which
merges them. So such a layout is planned by levels, each crossing bought by
going up, and a row that runs a level's length cuts that level in two: the
later track's eighteenth group's arithmetic unit has its function lines at the
bottom, the carry chain two levels up and the zero chain and the answer one
over that.
What it bought is that no case of it is positional, ten copies a frame and a
verdict at every site, where the RAM and the calculator, which hold dust,
took 5,595 and 5,439 s, the unit's whole family 109. `tests/test_logic.py`'s
`IdiomTests` settle each idiom, and `logic.faults` names what breaks one.

**A comparator's side reads what points at it and nothing that is merely
powered.** Its rear reads a strongly powered block, a lever's cell and a
torch's; its side reads dust, a block of redstone, or a source whose strong
signal points at the comparator (`SignalGetter.getControlInputSignal`), which
of the parts of a layout with no dust is a diode facing straight in. So a
powered block or a lit torch drawn at a side does nothing, and the comparator
passes its rear as if no side were there
(`test_a_comparators_side_reads_no_block_and_no_torch`), and no picture shows
it. `logic.faults` names the other slip, something at a side that the game
does read and that is no diode facing in.

**A rule whose gates are all shut at rest reaches nothing, so it is laid with
some open.** The static check throws each source of a net alone from how the
levers stand -- the rest the rule is written at, or, over a machine that
stands, whatever somebody left them at -- and a lamp behind a gate another lever holds shut
stays dark whichever one is thrown: the net is unreached, and the writer
refuses the machine exactly as it would its twin. The arithmetic unit with
every function lever off is that, and its first design was written so until
its review settled it. It is laid adding instead, its `carry` and `xor`
levers written on, and a lever stored on is at rest like any other: the game
woke it with nothing changed in every copy of every frame (`--family alus`),
and `tests/test_logic.py`'s `LeverStoredOnTests` hold both halves, the gate
open and shut. So a rule that gates is asked what one lever shows from its
rest before its rest is settled, and its example refuses a second session over
one in use in its own words, since the writer's would blame the wiring.

**A settle time is the slowest way only while every repeater is at delay 1.**
A repeater holds a pulse shorter than its delay for the whole of it
(`DiodeBlock.tick`), so a blink on a quick way, met by a repeater of delay 4,
can end after the slowest signal has come, by up to `2 * delay - 2` ticks a
repeater: two levers thrown in one tick into such a line settle 22 ticks on
where the slowest way and the lamp's own 4 say 18
(`test_a_slow_repeater_holds_a_hazard_past_the_slowest_way`). The arithmetic
unit's `settle` is worked out from the slowest way, so every repeater of it is
at delay 1, and `tests/test_alu.py` holds it to that.

**A lever read in two places is two inputs.** Each number's lever of the
arithmetic unit feeds one comparator from its own cell and another through the
block it hangs on, which is what lets one lever serve a cross-fed pair with no
wire. A machine that stands in for the lever must drive both, and either
alone gives wrong answers that look like arithmetic
(`tests/test_alu.py`'s `DrivenTests`, which leave out each half in turn). So
`Alu.inputs()` names cells to be driven together, never "the lever's block".

**How wide a ripple is built is the static check's to say.** The later track's
eighteenth group's arithmetic unit is 1 to 8 bits wide, `Alu.MOST` 8, and
nobody chose the 8: `redstone.settle` follows 63 repeaters, comparators and
torches from a lever to a lamp (`logic.SETTLED_ELEMENTS`), and the unit's
slowest way, `sub` to the zero lamp, passes `31 + 4 bits` of them, 63 at 8 bits
and 67 at 9. The design guessed about 10 before the slice was drawn. So 8 is at
once the widest unit and a width the family has a case for, and on stone the
widths are `run` at 1, 2, 3 and 8 and `tiled` at 4 to 7 alone, with nothing
`tiled` past the widest run. `tests/test_alu.py`'s `LengthTests` work the 8 out
from the parts again, and `tests/test_group18_runs.py`'s `WidthTests` hold
which widths are which. A limit that comes of another tool's reach is derived
where it is used, so that it moves when either does.

**The most a scenario meets is no bound.** A torch that goes out 8 times in
60 ticks burns out, and when many levers of the later track's eighteenth
group's arithmetic unit (`machines/alu.py`) change in one tick, each bit's
blink reaches the zero lamp's torch 8 ticks after the next one's. By the
parts' own delays (`logic.turnoffs`, a model and not a run) no torch goes out
more than 4 times in the unit's scenarios, and a count over mostly random
settings gave 4 too, which read as a limit and is none: a search that climbed
toward the worst, over a million changes among the six named functions at 8
bits, met 6, and that is the most met and no proof. And one setting no
function names burns the torch: with `and`, `carry` and `xor` on and both
numbers 0, every number lever turned on in one tick puts it out 8 times in 56
ticks at 8 bits, and 7 at 7. `tests/test_alu.py`'s `BurnoutTests` hold every
scenario under 8 with every step settled, two changes that gave 6, and the one
that gives 8; the 4 and the search were counted in scratch, and no test holds
either.
So a worst case is searched for and not sampled, and its number is said with
what was tried: 4 in the scenarios, 6 the most met under the named functions,
8 from a setting nobody names.

## Design decisions worth not relitigating

**Change detection is a content hash, not dirty flags.** `NBT.is_modified()`
serializes and compares against the hash taken at load. Flags at the editing
entry points would be marginally faster and *wrong* — nothing stops
`chunk.data["x"] = y` bypassing them, and a save that trusted a flag would
silently drop the edit. Measured cost of hashing a 62 MiB world: 61 ms.

**Laziness is layered.** Opening a save indexes region files without reading
them; a region reads chunk bytes without decoding them; a chunk decodes on
first access to `.data`. `release()` flushes edits back into bytes and frees
the tree, so a whole-world pass stays flat in memory.

**Iterating a dimension opens every region.** `for region in dim` deliberately
reads unopened files; a sweep that silently skipped them would look like a
clean pass over an empty world. `dim.loaded_regions()` is the cheap subset.

**Writes are atomic.** Temp file in the same directory, `fsync`, `os.replace`.
A plain write truncates first, so an interruption would destroy a multi-megabyte
region with no copy anywhere. On Windows the rename is waited out for up to
2.55 s when another process holds either file, since Defender and the search
indexer open each file as it is written: the Unity app's backup check failed
two runs in six on 2026-11-14 restoring a region saved a moment earlier,
"Unable to remove the file to be replaced". A copy would get past the hold by
giving up the atomicity, so it is never the fallback (PORTING.md has both
twins' rules).
