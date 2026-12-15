# API contract

What a program in `examples/` — or any other consumer — can rely on. The three
modules are layered, and you should reach for the highest one that does the
job:

```
heaton_voxel.world     MinecraftSave     whole save, global block coordinates
   |
heaton_voxel.blocks    Blocks            one chunk's blocks and biomes
   |
heaton_voxel.nbt       NBT, Chunk, Tag*  region files and raw tag trees
```

Most examples only need `world`. Drop to `blocks` for per-chunk work
(heightmaps, palettes, histograms) and to `nbt` for anything the block layer
refuses or does not model. Every name below is also re-exported from the
top-level `heaton_voxel` package.

Beside the layers sit two more modules. `heaton_voxel.schem` moves boxes of
world through Sponge `.schem` files (WorldEdit's format) — it is format
knowledge and re-exported like everything else; its entry points also hang
off `MinecraftSave` as `export_schem`/`import_schem`. Above the
deterministic layers sits `heaton_voxel.craft`, the judged tier:
`craft.build` constructs and `craft.render` draws top-down area maps and
vertical cutaway PNGs of any of it. Both are imported explicitly
(`from heaton_voxel.craft import render_area`), never re-exported: their
palettes and colors are game knowledge and taste, unlike the formats.
See the end of this file for both.

---

## Conventions that hold everywhere

**Coordinates.** `world` speaks **global block coordinates** throughout,
negatives included. `blocks` speaks **chunk-local `x`/`z` (0–15)** with a
**world `y`**, because that is how the data is laid out. `nbt` speaks
**region-local chunk coordinates (0–31)**.

Derive indices with `>>` and `&`, never `int(x / 16)`:

```python
chunk_x  = x >> 4      # block  -> chunk        (-1 -> -1, not 0)
local_x  = x & 15      # block  -> within chunk (-1 -> 15)
region_x = chunk_x >> 5
```

**`None` means absent. An exception means present but unreadable.** This
distinction is load-bearing: a chunk that exists but is too old to parse must
never look like empty space, or a tool will happily bulldoze a decade-old
build. Anything that reports "nothing here" separates the two.

**Nothing is written until you ask.** Mutating a tree changes memory only.
`MinecraftSave.save()` / `NBT.save()` is the only thing that touches disk, and
it refuses by default to write into a world Minecraft has open.

**Take the world path as an argument.** No example hardcodes a save.

---

## `heaton_voxel.world` — whole saves

### `MinecraftSave`

```python
save = MinecraftSave.load(path, *, dimensions=None, eager=False)
```

Indexes region files without reading them. Each is opened the first time a
chunk inside it is wanted. `eager=True` reads everything up front.

**A save in the layout before Minecraft 26.1 opens where it stands,
read-only.** Until DataVersion 4772 (`DIMENSION_STORAGE_DATA_VERSION`) a
world kept its overworld in `region/` beside `level.dat`, the nether in
`DIM-1/region`, the End in `DIM1/region`, its players in `playerdata/`, and
its weather, clock, border, spawn and difficulty as fields of `level.dat`;
every 1.13 to 1.21 world nobody has opened since is that way, current-format
chunks and all. `save.layout` is then `"old"` and `save.read_only` says
why. Every reader answers what the game's own `FileFixerUpper` would make
of the save (`tools/probe_old_layout.py` asks it, `tests/test_old_layout.py`
holds every reader to it): `difficulty()` names `Difficulty` as
`LevelDatDifficultyFix` does, `weather()` and `day_time()` read the old
fields (one clock, the overworld's), `spawn_position()` reads `SpawnX`..`Z`
or the `spawn` compound, `world_border(dim)` gives every dimension the one
border `level.dat` holds, flat `Border*` keys or the `world_border`
compound of 4544, the nether's centered an eighth as far out, and the player
is `playerdata/<uuid>.dat` of the one `level.dat` holds -- the copy the game
keeps -- else `level.dat`'s own (which the game's move drops), else the first
of `playerdata/`. `save()`, every setter and every writer raise
`ReadOnlySave` (a `ReadOnlyChunk`), or report every chunk as one they will
not write, the way they report a chunk Minecraft 1.17 saved. A save holding
region directories in both layouts is refused, as is one whose `level.dat`
is newer than the old layout. Open it in a current Minecraft to move it.

| method | returns | notes |
| --- | --- | --- |
| `player_position()` | `(float, float, float)` | exact entity position; `y` is the feet |
| `player_block_position()` | `(int, int, int)` | **floored**, so correct west/north of origin |
| `player_rotation()` | `(float, float)` | yaw, pitch in degrees; yaw 0 = south, 90 = west |
| `player_dimension()` | `str` | e.g. `"minecraft:overworld"`; a number, as a player before 1.16 names it, read as the game's `LegacyDimensionIdFix` reads it |
| `spawn_position()` | `(int, int, int)` | world spawn |
| `set_spawn_position(x, y, z, *, dimension=None, yaw=None, pitch=None)` | `(int, int, int)` | move the world spawn; unstated dimension/facing are **kept**, not reset |
| `game_type()` / `set_game_type(mode, *, include_player=True)` | `str` / — | `"survival"`, `"creative"`, `"adventure"`, `"spectator"`; the setter also updates the single player's own mode unless told not to |
| `allow_commands()` / `set_allow_commands(allowed)` | `bool` / — | cheats |
| `difficulty()` / `set_difficulty(name)` | `str` / — | `"peaceful"`…`"hard"`; the setter **refuses while locked** |
| `hardcore()` / `set_hardcore(value)` | `bool` / — | |
| `difficulty_locked()` / `set_difficulty_locked(value)` | `bool` / — | the way through a refused `set_difficulty` |
| `weather()` | `WeatherState` | `.kind` is `"clear"`/`"rain"`/`"thunder"`; raw timers on the fields |
| `set_weather(kind, *, duration=None)` | — | `/weather` semantics: ticks, `None` lets the game roll the next change |
| `day_time(dimension=None)` | `int` | that dimension's clock in total ticks; day = `//24000`, time of day = `%24000` |
| `set_day_time(time, dimension=None)` | `int` | absolute ticks, or `"day"`/`"noon"`/`"night"`/`"midnight"` advancing to the **next** occurrence, never backward |
| `world_border(dimension=None)` | `WorldBorder` | read-only; **per dimension**, overworld by default. A dimension with no border file answers with the defaults (`stored=False`) rather than raising |
| `resolve_coordinates(tokens, axes=None)` | `tuple[int, ...]` | user-typed coordinates, `~`/`~5`/`~-3` player-relative; tokens cycle x,y,z unless `axes` (e.g. `"xzxz"`) says otherwise |
| `get_block(x, y, z, *, dimension=None)` | `BlockState \| None` | `None` if ungenerated, out of height range, **or unreadable** |
| `set_block(x, y, z, block, *, dimension=None)` | `bool` | writes **exactly** the state given; `False` if it could not be written |
| `place_block(x, y, z, block, *, dimension=None)` | `bool` | places like the game places an **item**: beds/doors/tall plants get both halves, connections settle, a water source waterlogs (flowing water does not); see below |
| `surface_y(x, z, heightmap="MOTION_BLOCKING", *, dimension=None)` | `int \| None` | heightmap lookup, never a scan; `None` = no surface to report |
| `histogram(c1, c2, *, dimension=None, keep_loaded=False)` | `HistogramResult` | box census; uniform sections count in constant time |
| `find_blocks(c1, c2, names, *, match="name", dimension=None, limit=None, keep_loaded=False)` | `FindResult` | where a block is; sections whose palette lacks it are never unpacked. See below |
| `fill(c1, c2, block, *, dimension=None, prune=True, keep_loaded=False)` | `FillResult` | see below |
| `replace_blocks(c1, c2, mapping, *, dimension=None, prune=True, keep_loaded=False)` | `ReplaceResult` | rewrite only the states a `{state: state}` mapping names; stays out of unfinished chunks and drops the block entities it orphans; see below |
| `unfreeze(c1, c2, *, dimension=None, keep_loaded=False, deep_snow=False)` | `UnfreezeResult` | rewrite the three states **freezing** writes — the snow layer, ice, `snowy=true` — and nothing that merely looks wintry; see below |
| `get_biome(x, y, z, *, dimension=None)` | `str \| None` | at the chunk's own resolution: the 4×4×4 cell before 26.4, the block from it. `None` on the same cases as `get_block`, plus a section with no biome data and a 26.4 chunk the game has not made biomes for yet (see `Blocks`) |
| `set_biome(x, y, z, biome, *, dimension=None)` | `bool` | writes the whole 4×4×4 cell containing the block, in every chunk -- its 64 blocks in a 26.4 one; `False` where `get_biome` gives `None` |
| `fill_biome(c1, c2, biome, *, dimension=None, prune=True, keep_loaded=False)` | `BiomeFillResult` | see below |
| `reset_lighting(c1, c2, *, dimension=None, neighbors=True)` | `LightResetResult` | call over every **edited** area before saving; see below |
| `connect_blocks(c1, c2, *, dimension=None, stairs=True)` | `ConnectResult` | call over every area where fences, walls, panes, bars, gates or stairs were **placed**; see below |
| `rebuild_heightmaps(c1, c2, *, dimension=None, keep_loaded=False)` | `HeightmapResult` | rewrite all four maps from the blocks, by the game's tags, byte for byte what it stores for a map that was right; y ignored, whole chunks; ungenerated and unfinished chunks are skipped and listed (`missing_chunks`, `unfinished_chunks`) |
| `invalidate_poi(c1, c2, *, dimension=None)` | `int` | drop cached bed/workstation/bell/portal records so the game rescans the chunks on load; y ignored |
| `delete_chunks(c1, c2, *, dimension=None)` | `ChunkDeleteResult` | remove chunks from all three trees so Minecraft **regenerates** them; y ignored, chunk-aligned; see below |
| `spawn_entity(id, x, y, z, *, yaw=0, pitch=0, extra=None, dimension=None)` | `bool` | adds an entity with the structural NBT (exact `Pos`, `Rotation`, **fresh `UUID`**) handled; `extra` for kind-specific tags |
| `entities_in(c1, c2, *, ids=None, dimension=None, limit=None, keep_loaded=False)` | `EntityQueryResult` | the read twin of `spawn_entity`; absent storage is **not** a failure. See below |
| `export_schem(c1, c2, path, *, origin=None, entities=False, biomes=False, version=3, ...)` | `SchemExportResult` | box → `.schem` file; see the schem section |
| `import_schem(source, at, *, anchor="origin", entities=True, paste_air=True, relight=True, heightmaps=True, ...)` | `SchemImportResult` | `.schem` file or `Schematic` → world; see the schem section |
| `save(*, force=False, touch_modified=False, force_all=False, before_write=None)` | `int` | files written |
| `dimension(name=None)` | `Dimension` | defaults to the player's, then overworld |

Reporting: `region_count`, `loaded_region_count`, `chunk_count` (loaded only),
`memory_estimate()`.

`block` arguments accept a `BlockState` or a string like
`"minecraft:oak_stairs[facing=north]"`.

`save()` writes only files whose bytes actually differ, decided by hashing.
Editing one chunk in a 397-file world rewrites one file. Player data is saved
too if it was read and changed, and so are `level.dat` and the split settings
files. `force=True` overrides the session-lock check; `force_all=True`
rewrites even unchanged files.

`before_write` (`beforeWrite` in C#) is called with the absolute path of
every file the save is about to replace, create or remove -- a region's
`.mcc` sidecars, the region itself, then any sidecar it no longer refers to
-- once the save is sure to write that file and before any of them is
touched. An exception from it stops the save there: every file written
before it was offered first, and nothing after it is written, so the edit is
still in memory to save again. It is what a backup taken of each file before
it changes is built on; the Unity app's backups are:

```python
kept = {}
def keep(path):
    if path not in kept:
        kept[path] = open(path, "rb").read() if os.path.exists(path) else None
save.save(before_write=keep)   # a file created by the save is kept as None
```

The settings accessors target the current save layout (Minecraft 26.x), where
weather and the per-dimension day clocks live in `data/minecraft/weather.dat`
and `world_clocks.dat` rather than inside `level.dat`; a save in the layout
before 26.1 is read from `level.dat`'s own fields, as above, and never
written.

**The border is not one of those two.** It belongs to a dimension, not to the
world, and each has its own at
`dimensions/minecraft/<dim>/data/minecraft/world_border.dat` — which is why
`world_border()` takes a dimension the way `day_time()` does. The game writes
those files unconditionally from a world's first save, so on any current save
the file is there and `stored` is True even for a border nobody has moved.

`world_border()` is still the one exception to the refusal rule: a dimension
with no file answers with the **default** border (walls at ±29,999,984)
rather than raising, and flat `Border*` keys in `level.dat` are still read
rather than shrugged off as defaults. The
returned `WorldBorder` carries `center_x`/`center_z`/`size` (the full
diameter) plus the warning and damage settings, derives
`min_x`/`max_x`/`min_z`/`max_z`, and answers geometry:
`contains(x, z)`, `distance_to_edge(x, z)` (signed — negative outside), and
`clamp(x, z, margin=0.0)` for pulling a point back inside the walls.

### `fill` and `FillResult`

Corners may be given in **any order**; the box is inclusive and may span any
number of chunks, sections and region files. Sections landing entirely inside
the box are replaced wholesale with a single-entry palette, which is why a
solid fill is constant-time per section rather than per block.

A fill is **not all-or-nothing**, and the result says exactly what happened:

```python
result.blocks_filled        # int
result.sections_replaced    # int — took the constant-time path
result.chunks_modified      # int
result.missing_chunks       # [(cx, cz), ...]        never generated
result.unreadable_chunks    # [((cx, cz), reason)]   there, but unparseable
result.blocks_out_of_range  # int — outside the world's height, or in the above
result.complete             # bool — everything was written
```

**Check `complete`, and report `unreadable_chunks` separately from
`missing_chunks`.** They mean opposite things to a user.

Ungenerated chunks are skipped, never created — an invented chunk would have
no terrain, heightmaps or lighting.

`keep_loaded=False` (the default) releases each chunk after writing it, so an
arbitrarily large fill stays flat in memory.

### `replace_blocks` and `ReplaceResult`

A state-for-state rewrite: every cell in the box whose state the mapping
names becomes that state's target, and every other cell is left as it
stands. A mapping naming every state in a box is a fill, which is how the
app's Fill is built — what it gains over `fill` is the two rules below.

```python
result = save.replace_blocks((x0, y0, z0), (x1, y1, z1), {
    "minecraft:dirt": "minecraft:coarse_dirt",
    "minecraft:chest[type=left]": "minecraft:chest[type=single]",
})
result.blocks_replaced         # int
result.sections_replaced       # int — collapsed to one entry, as a fill does
result.chunks_modified         # int
result.block_entities_removed  # int — orphaned by a change of block id
result.missing_chunks          # [(cx, cz), ...]        never generated
result.unfinished_chunks       # [(cx, cz), ...]        not finished; left alone
result.unreadable_chunks       # [((cx, cz), reason)]   there, but not writable
result.blocks_out_of_range     # int — in any of the above, or past the world
result.complete                # bool — every block in the box was read
```

- **Keys match as the 26.3 codec reads them**: each state with its block's
  defaults filled in (`BlockState.canonical()`), so `"minecraft:furnace"`
  names `furnace[facing=north,lit=false]` in a chunk of either codec. A key
  without a namespace is the game's. Targets are written canonical too, so
  one target spelled two ways enters a palette once. Two keys naming one
  state with different targets are refused.
- **A chunk the game has not finished is left alone** and reported, as
  `import_schem` leaves one, since the game generates over what is written
  there. A 1.13–1.17 chunk is refused as a write and reported among
  `unreadable_chunks`.
- **Block entities**: where a cell's block *id* changes, its stored block
  entity is dropped; where only properties change (a chest turned) it is
  kept, contents and all.
- The writing order is total, so the same replace writes the same bytes.
  **No aftercare** — `connect_blocks`, `rebuild_heightmaps`,
  `invalidate_poi` and `reset_lighting` are the caller's, as after `fill`.

### `fill_biome` and `BiomeFillResult`

Same shape as `fill` — inclusive box, corners in any order, spans anything,
skips ungenerated chunks, collapses fully-covered sections — but biomes live at
**4×4×4 resolution**, so the counts are in cells and the box is grown outward
to cell boundaries before anything is written. A 26.4 chunk stores a biome a
block (`Blocks.block_biomes`), and the fill means the same there: every block
of each covered cell is written, and the counts stay in cells, so one result
adds up across a world played over the update. A 26.4 chunk the game has not
made biomes for yet is left alone, its cells counted in `cells_out_of_range`.

```python
result = save.fill_biome((1, 69, 1), (6, 70, 6), "minecraft:snowy_taiga")
result.written_box          # ((0, 68, 0), (7, 71, 7)) — the box actually written
result.cells_filled         # int — cells, not blocks
result.sections_replaced    # int — took the constant-time path
result.chunks_modified      # int
result.missing_chunks       # [(cx, cz), ...]
result.unreadable_chunks    # [((cx, cz), reason)]
result.cells_out_of_range   # int
result.complete             # bool
```

**`written_box` is the one to check.** The smallest writable unit is a cell, so
a box that starts mid-cell writes the whole cell — the four blocks either side
of a coordinate share an answer, and there is no finer granularity in the
format. Rather than coerce silently, the result reports the real extent.

This is a genuine 3D box, not a column operation: biomes vary with height (that
is how cave biomes work), so re-climating a surface area top to bottom means
passing the vertical bounds explicitly.

Biome ids are **not validated** against the game's registry — an unknown id
writes cleanly and fails when Minecraft loads the chunk.

Changing a biome does not retroactively change the world. Snow layers and water
are already-placed blocks and stay put; grass and foliage color is client-side
and follows the new biome; weather and mob spawning follow immediately.

### `unfreeze` and `UnfreezeResult`

Rewrites the three states Minecraft's freezing writes, and **nothing else**:

```
minecraft:snow[layers=1]               ->  minecraft:air
minecraft:ice                          ->  minecraft:water[level=0]
grass_block/podzol/mycelium[snowy=true]->  the same state with snowy=false,
                                           where no snow is left above it
```

**This is not an undo, and no save can make it one.** Two writers produce
those states, through the same `Biome.shouldFreeze` / `Biome.shouldSnow`
gates: `ServerLevel.tickPrecipitation` on a cold chunk tick, and worldgen's
`SnowAndFreezeFeature` — `Feature.FREEZE_TOP_LAYER`, shipped as the
`minecraft:freeze_top_layer` placed feature and listed by `snowy_taiga` and
every other cold biome. Generated snow and weather snow are the same bytes,
so over a naturally cold biome this is a **de-icing**: the weather lays back
what it clears, and so would regeneration.

**`snowy` is positional.** `SnowyBlock.isSnowySetting` is
`state.is(BlockTags.SNOW)` on the block *above* — and that tag is
`{snow, snow_block, powder_snow}`, not the layer alone. So the flag is
cleared only where nothing in the tag is left standing above the ground once
the thaw is done, whether that block is outside the box or one this call
deliberately spares. Writing `snowy=false` under a surviving snow_block
would be a state vanilla never produces and never repairs: `updateShape`
fires only on a neighbor change, so the ground would render dirt-sided
forever.

**Only `layers=1` is a freeze product.** `tickPrecipitation` deepens snow to
the `maxSnowAccumulationHeight` game rule and no further, and 26.2 registers
that `registerInteger("max_snow_accumulation_height", UPDATES, 1, 0, 8)` —
default **1**; worldgen places `Blocks.SNOW.defaultBlockState()`, also one
layer. On a default world every `snow[layers=2..8]` was stacked by a player,
so it stays and is reported as `deep_snow_kept`. Pass `deep_snow=True` for a
world that raised the rule.

**What it never touches is the point.** `snow_block`, `powder_snow`,
`packed_ice`, `blue_ice`, `frosted_ice` and `powder_snow_cauldron` all stay
— one live world here holds 1,289,399 snow_blocks and 2,381,441 packed_ice,
and a thaw that ate them would take snowy hillsides and real builds with
them. Most of them freezing never writes at all; the cauldron is excluded by
choice rather than innocence, since `tickPrecipitation` does call
`Block.handlePrecipitation` and `CauldronBlock.handlePrecipitation` fills a
cauldron with powder snow on `Precipitation.SNOW`. A container's level is
not ground covering.

```python
result = save.unfreeze((x0, y0, z0), (x1, y1, z1))
result.snow_removed      # int — layers taken off
result.ice_melted        # int
result.snowy_cleared     # int — the cosmetic flag on the ground below
result.deep_snow_kept    # int — snow[layers=2..8] left standing
result.chunks_modified   # int
result.floating_water    # int — melted ice that was standing over air
result.missing_chunks    # [(cx, cz), ...]
result.unreadable_chunks # [((cx, cz), reason)]
result.complete          # bool
```

`floating_water` is a **report, never a refusal**: a frozen lid over a drained
lake thaws into water hanging in the sky, which is invisible from a top-down
render and rarely what anyone pictured. The block below is read from the
world, not from the box, so a lid on the box's own floor is still judged
correctly — as is the block above, for the `snowy` question.

Like `fill`, this writes states and stops — **no aftercare runs**. Afterwards:
`connect_blocks` (ice is a sturdy full cube, so melting it changes how the
fences, walls and panes beside it connect), `rebuild_heightmaps` (a snow layer
is part of `WORLD_SURFACE` — the motion-blocking maps sit under it — so
removing it lowers that surface), and `reset_lighting`.

### `create_chunks` and `ChunkCreateResult`

```python
r = save.create_chunks(corner1, corner2, *, dimension=None, biome=None)
r.chunks_created, r.created_chunks, r.regions_created
r.existing_chunks, r.unfinished_chunks, r.unreadable_chunks   # left as they stand
r.data_version, r.min_y, r.max_y, r.biome, r.complete
```

Builds a finished chunk of air wherever the box (block corners, y ignored)
has none, so a world can be built on past the ground the game generated. A
built chunk is the game's finished chunk with nothing in it -- every key the
game writes, in its order, held to all three fixtures' -- with its status
`minecraft:full` (`Status`, its first key, before 26.4; `status`, its last,
from it), so the game loads it as it stands and never generates over
it; one biome (the dimension's own when not given: plains, nether wastes, the
end); the height of the dimension's other chunks (`Dimension.section_range`,
or the vanilla height of a vanilla dimension holding none); heightmaps rebuilt;
and `isLightOn` 0 with no light stored, so the game lights it on first load,
as after `reset_lighting`. Region files are made as needed, and a vanilla
dimension the world never visited is made too; `save()` writes them.

Only a chunk with **no terrain record** is built. A finished one is left and
listed in `existing_chunks`; one the generator set aside part-way in
`unfinished_chunks` (the game finishes it on load -- `delete_chunks` first to
build there afresh); one that cannot be read in `unreadable_chunks`, with
why. `complete` says every chunk the box covers is now finished. Chunks are
stamped with the newest DataVersion of a finished chunk the library has read
off the game -- 26.2's (4903), 26.3's (5023) or 26.4's (5136),
`blocks.EMPTY_CHUNK_DATA_VERSIONS` -- not newer than level.dat's
(`blocks.empty_chunk_stamp`): the world's own where it is one of those, and
otherwise the one before it, 26.4's for a world newer than 26.4, which the
game upgrades on load as it upgrades every older chunk; a world last saved
before 26.2 (4903) is refused, since its chunks may carry fields these do
not. Build on them with
`fill`, `set_block` and `place_block`, then `rebuild_heightmaps`, as after
any edit.

### `delete_chunks` and `ChunkDeleteResult`

Removes whole chunks so Minecraft generates them again on next visit. Block
coordinates in any order, **y ignored** — a chunk is a column and the whole
column goes.

```python
result = save.delete_chunks((5, 0, 5), (20, 0, 20))
result.deleted_box            # ((0, 0), (31, 31)) — chunk-aligned, no y
result.chunks_deleted         # int — terrain records removed
result.chunks_absent          # int — nothing there to remove
result.entity_chunks_deleted  # int
result.poi_chunks_deleted     # int
result.regions_touched        # int — (rx, rz) places, not files
```

**All three trees are cleared, and that is not optional.** `EntityStorage`
reads `entities/` without consulting the terrain chunk, so leftover villagers
and armor stands reappear floating in fresh terrain; `PoiSection.refresh`
returns early on a persisted `Valid: true`, so stale points of interest are
never rescanned and villagers keep claims on beds that no longer exist.

Deleting never decodes a chunk, so one too damaged to read deletes like any
other — usually the reason for reaching for this. An emptied region file is
left in place: a file with holes in it is exactly what the game writes for
ground nobody has visited.

**This is not an undo.** Regeneration runs the *current* version's generator,
so what comes back is new terrain, not what was there before. Take a
`Worksite` snapshot first.

### `reset_lighting` and `LightResetResult`

**Chunk light is baked.** The game stores computed light per section and
trusts it for as long as a chunk's `isLightOn` flag stands, so editing blocks
leaves light that describes the world as it was: a torch placed in a newly
carved room lights only its own block, a removed roof leaves the room dark at
noon. After editing an area, hand its lighting back to the game:

```python
save.fill((x0, y0, z0), (x1, y1, z1), "minecraft:stone_bricks")
save.reset_lighting((x0, y0, z0), (x1, y1, z1))   # same corners will do
save.save()
```

Light is stored per chunk, so whole chunks are reset and the y coordinates
are ignored; corners may be in any order. `neighbors=True` (the default)
widens the reset one chunk outward, because light propagates up to 15 blocks
across borders and a relit chunk beside an unmarked one pulls the neighbor's
stale darkness back in.

```python
result.chunks_reset        # int — flag cleared, stored arrays dropped
result.arrays_removed      # int — stale BlockLight/SkyLight arrays removed
result.chunks_skipped      # int — ungenerated: nothing to reset, not an error
result.unreadable_chunks   # [((cx, cz), reason)] — stale light that CANNOT be cleared
```

Ungenerated chunks are skipped on purpose — generation lights a chunk when it
builds it. Unreadable chunks (damaged, or a 1.17 chunk, which is read and
never written) are the ones to look at:
their stale light cannot be cleared, so an edit beside one may keep a dark
seam at the border. The per-chunk primitive is `Blocks.reset_lighting()`.

### `place_block` — building, as opposed to writing

`set_block` writes exactly the state it is given, which is the right
primitive for a format library and the wrong tool for construction: vanilla
*items* place more than one block and derive state from surroundings. For
building code, use `place_block` and never think about either problem:

```python
save.place_block(x, y, z, "minecraft:red_bed[facing=south]")  # both halves
save.place_block(x, y, z, "minecraft:oak_door[facing=west]")  # both halves
save.place_block(x, y, z, "minecraft:oak_fence")              # connected, and
                                                              # neighbors updated
```

It completes multi-block things (beds toward their `facing` — the given
cell is the foot unless `part=head` says otherwise; doors and tall plants
upward, the tall plants being every two-block plant the game places whole:
sunflower, lilac, rose bush, peony, tall grass, large fern, pitcher plant,
small dripleaf and tall seagrass, while a pitcher crop is planted as one
block), refuses **atomically** when any cell would fall outside the
generated world (a bed can never end up half-placed), settles
neighbor-derived state on the placed cells *and* their neighbors using
the same validated rules as `connect_blocks`, and sets `waterlogged` the
way the game's own placement does (explicit `waterlogged=` is respected;
fence gates never waterlog — vanilla's rule). A capable block waterlogs
only into a water **source**: `water[level=0]` (a bare `minecraft:water`,
as a legacy chunk stores one, is that default), seagrass, tall seagrass,
kelp, a bubble column, or a block that is itself waterlogged. Flowing
water (`level` 1–7) and falling water (8–15) are another fluid, and a
stair dropped into a stream displaces it and stays dry, since waterlogging
it would write a new source into the stream. The game's own exceptions
come with it: corals and the conduit also take falling water, the small
dripleaf takes any water (each half its own cell's), and the light block
and a double slab never waterlog. A campfire that takes water is placed
out, `lit=false`, unless `lit=` is given. A block wet by default — a sea
pickle, a coral, a conduit — placed where its rule finds no water is
written `waterlogged=false`, as the game writes it, rather than left bare
to read back wet. When a block that can take water is placed with
`waterlogged` unsaid, water under it at a level, or a `waterlogged`, the
game does not have raises `NBTError` with nothing written; a block that
takes none (stone, a double slab, the light block) never reads it. A
`craft.Builder` plan reads that water for every placement it holds before
its first write, so the refusal never comes halfway through one. Both cells of a
pair are overwritten; this is an editor, not survival mode, and no support
rules are simulated. `connect_blocks` remains the batch pass for areas
built with raw `set_block`/`fill`.

### `connect_blocks` and `ConnectResult`

**Connection states are stored, not derived.** A fence's `north=true`, a
wall's post flag, a stair's corner `shape` — vanilla recomputes these only
on a *block update*, so blocks written directly into a save render exactly
as stored: bare fences stand as disconnected posts until something nudges
them. After placing any fences, walls, glass panes, iron or copper bars,
fence gates or stairs, hand their derived state back the same way lighting
is handed back:

```python
save.fill((x0, y, z0), (x1, y, z1), "minecraft:oak_fence")
save.connect_blocks((x0, y, z0), (x1, y, z1))
save.reset_lighting((x0, y, z0), (x1, y, z1))
```

The pass rewrites exactly what a vanilla neighbor-update would: fence sides
(wooden with wooden, nether brick with nether brick, gates along their bar,
full solid faces — a stair's back and a double slab included), wall sides as
`none`/`low`/`tall` and the post flag the way the game's `WallBlock` derives
them from the block above (below), pane and bar sides, gate `in_wall`,
and stair corner shapes per the game's own `getStairShape`. `waterlogged` is
deliberately untouched — it is placement history, not derived state; set it
when placing into water.

A wall reads the block above it by shape, not by name. A side it joins runs
`tall` where that block's collision underside covers the side's strip — a
solid block, a leaf, a bottom slab, the joined side of a wall above — and
`low` otherwise (a top slab, an open trapdoor, a torch, the sky). The post
follows `WallBlock.shouldRaisePost`: a wall above with its post up raises
this one's outright; an end, a lone block, a T, an L or a lopsided cross
raises one; a run tall on both sides of an axis is flush; and otherwise the
post rises only under what is in `wall_post_override` (torches, signs,
banners, pressure plates) or covers the post's center (a lantern, a pot).
Those answers come from `heaton_voxel.wall_cover`, a table **generated**
from the game's own shapes and tags by `tools/generate_wall_cover.py`
(edit neither twin by hand), which also asks the game's own `updateSides`
and `shouldRaisePost` what a wall under every block state becomes, joined
on every set of its sides, and refuses to keep a table under which the rule
here answers otherwise even once.

What is solid to join is the game's own answer too, from
`heaton_voxel.connect_faces`, **generated** by
`tools/generate_connect_faces.py` out of the same probe run: every state's
`isFaceSturdy(SupportType.FULL)` faces, stairs included, so a straight
stair offers its facing side, an inner corner that side and the flank
beside it, and an outer corner — a quarter step — nothing at all. What the
game excepts from every connection, however full its faces
(`Block.isExceptionForConnection`: the fourteen leaves, the two pumpkins,
the jack o'lantern, the melon, the barrier — and *not* a shulker box), is
the one name list left, held to the game block by block by
`tests/test_connect.py`.

What joins as a pane, and what a pane, bars or a wall joins whatever its
faces, is the game's `IronBarsBlock` (`attachsTo` and
`WallBlock.connectsTo` ask the class, not a name), and in 26.4, as in
26.3, it is exactly the ids ending `_pane` or `_bars`: iron bars, the eight
copper bars, the glass pane and the sixteen stained ones. `tests/test_connect.py`
holds those endings to every block the game shapes as a pane. Until
2026-11-28 the family was `_pane` or iron bars by name, which never joined
copper bars and cut every pane, bar and wall beside one short of it.

Every neighbor is read exactly as it stands, which is what the game's own
update does. Since a stair's full faces follow its `shape`, a connector the
pass reaches *before* the stair beside it (top-down, then z, then x) reads
the shape that stair was written with, not the one this pass settles it to;
where a bulk build left stair shapes unsettled, a second call takes those
connectors with it and its own result is then empty.

The rules live in `heaton_voxel.connect` and are game knowledge, validated
against **22,616 vanilla-placed blocks with zero disagreements**; unknown
blocks count as "not solid", so drift errs toward a free-standing post,
never an arm reaching at nothing -- and an unknown block above a wall
raises its post and runs no side tall. Give the box a one-block margin around
new construction — neighbors are read beyond it, but only blocks inside
are rewritten. Sections with nothing connectable in their palettes are
skipped, so sweeping a large build costs little.

```python
result.fences_updated / walls_updated / panes_updated / gates_updated / stairs_updated
result.blocks_scanned        # connectable blocks examined
result.total_updated
result.missing_chunks, result.unreadable_chunks, result.complete
```

### `histogram` and `HistogramResult`

The census counterpart of `fill`: same inclusive box, corners in any order,
spanning anything, with the same honest accounting — a count that treated
unreachable ground as zero would look exactly like "nothing there".

```python
result = save.histogram((x0, y0, z0), (x1, y1, z1))
result.counts               # {BlockState: int}
result.top(10)              # most common first
result.blocks_counted       # int
result.chunks_scanned       # int
result.missing_chunks       # [(cx, cz), ...]
result.unreadable_chunks    # [((cx, cz), reason)]
result.blocks_out_of_range  # int
result.complete             # bool — every block in the box was counted
```

A section entirely inside the box holding one uniform state is counted in
constant time, so sweeping a large volume is cheap; everything else unpacks
once per section. `keep_loaded=False` (the default) releases chunks as it
goes, so a census over half a world stays flat in memory.

### `find_blocks` and `FindResult`

```python
found = save.find_blocks((x0, y0, z0), (x1, y1, z1), "_door", match="suffix")

found.matches            # [(x, y, z, BlockState), ...] in a fixed order
found.positions()        # just the coordinates, same order
found.counts             # {BlockState: n}
found.top(5)             # the five most common matched states
found.truncated          # True if `limit` cut the search short
found.sections_scanned   # sections whose indices had to be unpacked
found.sections_skipped   # sections dismissed on their palette alone
found.complete           # False if anything was missed, truncation included
```

`match` picks how a state is compared: `"name"` (the default) ignores
properties, so `"oak_door"` finds every hinge and half; `"state"` compares
the whole thing, property order irrelevant; `"suffix"` and `"substring"`
take a family at a time (`"_stairs"`, `"glass"`). Unqualified names are read
as `minecraft:`, the way the game's commands read them.

The speed is the palette short-circuit: a section stores its distinct states
in a palette *before* the bit-packed indices, so a section whose palette
holds nothing wanted cannot hold the block and is never unpacked. Sweeping a
region for something rare costs a fraction of reading it. `sections_skipped`
next to `sections_scanned` says how much that pruning bought — a low ratio
means the search terms were too broad to prune on.

Order is chunk by chunk, then section, then y, z, x within it — fixed, so two
runs agree and two ports can be compared line for line. Sort it yourself if
you want world order. Sections the world stores nothing for are air and are
skipped, so a search for air will not report the implicit air of a section
that was never written.

### `entities_in` and `EntityQueryResult`

```python
found = save.entities_in((x0, y0, z0), (x1, y1, z1), ids="villager")

found.entities                 # [(id, x, y, z, TagCompound), ...]
found.counts                   # {"minecraft:villager": n}
found.chunks_without_storage   # chunks holding no entities — not a failure
found.unreadable_chunks        # storage that exists and cannot be read
found.complete                 # False only on unreadable storage or truncation
```

Membership is by the block an entity stands in: the stored doubles are
**floored**, so an entity at `x = -0.3` is in block `-1`. Each entry carries
the whole compound, so `VillagerData`, `CustomName` and the rest need no
second pass.

A chunk with no entity storage is a complete answer, not a partial failure —
absent storage means no entities — so those are counted and nothing more.
Only storage that exists and cannot be read makes a result incomplete.

The tags handed back are the live ones while their chunk is loaded, and this
releases each chunk as it finishes; a tag edited after its chunk was released
is edited on a tree the world no longer reads. Pass `keep_loaded=True` when
you mean to modify what comes back.

### `Dimension`

```python
dim = save.dimension()                 # or save.dimension(NETHER)
dim.region(rx, rz, create=False) -> NBT | None  # opens on demand; create builds one in memory
dim.chunk(cx, cz)       -> Chunk | None
dim.blocks(cx, cz)      -> Blocks | None   # None = ungenerated; RAISES if unreadable
dim.writable_blocks(cx, cz) -> Blocks | None  # the same, RAISING ReadOnlyChunk for 1.17
dim.chunk_status(cx, cz) -> str | None     # "minecraft:full" or an earlier stage
dim.surface_y(x, z, heightmap=...) -> int | None   # global block coordinates
dim.release(cx, cz)                        # flush edits, free the tree + caches
dim.load_all()                             # open everything
dim.loaded_regions()    -> iterator        # cheap: only what is already open
dim.section_range()     -> (low, high)     # sections a chunk here spans, read off one
dim.create_chunk(cx, cz, *, data_version, biome, sections=None) -> Blocks
                                           # one finished chunk of air; refuses where one stands
for region in dim: ...                     # opens every region file
```

Entities live apart from terrain — `entities/r.X.Z.mca` beside `region/`,
same Anvil format — and the dimension addresses those too:

```python
dim.entity_region(rx, rz, create=False) -> NBT | None
dim.entity_chunk(cx, cz, create=False, data_version=None) -> Chunk | None
```

An entity chunk's root is `{Position, DataVersion, Entities}`; positions
inside the entity compounds are absolute world doubles. `None` means the
world stores no entities there. `create=True` builds the chunk (and its
region file if needed) in memory; creation requires a `data_version`, and
`MinecraftSave.save()` writes any entity region that changed.

Constants: `OVERWORLD`, `NETHER`, `END`. Beneath `create_chunk`,
`heaton_voxel.blocks.empty_chunk(cx, cz, *, data_version, min_section,
max_section, biome)` is the chunk compound itself, for `data_version` from
`EMPTY_CHUNK_MIN_DATA_VERSION` (4903) to `EMPTY_CHUNK_MAX_DATA_VERSION`
(5136), a version between two of `EMPTY_CHUNK_DATA_VERSIONS` built by the
codec rules it has (the 26.3 state codec from 5006, biomes a block and
`status` from 5116); `empty_chunk_stamp(data_version)` is the version
`create_chunks` stamps a world of that DataVersion's chunks with.

---

### Reversible edits

`save.begin_edit()` (`BeginEdit()` in C#) starts an in-memory history record.
Finish it with `record.complete()`, or call `record.rollback()` after a failed
operation. An incomplete edit prevents `save.save()` and nested edits.

```python
record = save.begin_edit()
try:
    save.fill((0, 64, 0), (5, 70, 5), "minecraft:stone")
    record.complete()
except Exception:
    record.rollback()
    raise
save.save()
record.undo()        # restores memory, including after Save
save.save()          # writes the restored state
record.redo()        # reapplies the completed edit in memory
```

Records capture loaded NBT files and files first opened during the operation:
terrain, entities, POI, lighting, player data, and world settings. The original
file must remain readable until completion. Hold the world lock throughout an
editing session. Reacquire cached chunk/block accessors after beginning or
restoring a record. Apply records in stack order; the caller owns the stack,
redo branching, and its memory budget. `changed`, `paths`, and `byte_size`
(`Changed`, `Paths`, `ByteSize`) describe a completed record. History lasts only
in memory and is not a persistent backup. Undoing a region file the edit made
(`create_chunks`, `entity_chunk(create=True)`) before a save leaves no file;
undoing it after the save leaves an empty one, since it restores contents, not
the former absence of a file. A dimension `create_chunks` made from nothing
stays known to the save, holding no chunk. A save that refuses every write --
one in the layout before 26.1 -- records nothing, and still refuses `save()`.

---

## `heaton_voxel.schem` — schematics: Sponge, vanilla structures, Litematica

Boxes of world as files, in the three formats builds are shared in:

* **Sponge `.schem`** -- what WorldEdit's `//copy`/`//schem save` produce and
  `//paste` consumes. Container versions 2 and 3 are read; either is written
  (3, the current spec, by default).
* **Vanilla structure `.nbt`** (`schem/structure.py`) -- what a structure
  block saves and a data pack's jigsaws assemble, held to the game's own
  `StructureTemplate` by `tests/test_structures.py`. A cell the file leaves
  out is one the structure leaves as it stands, and reads as
  `minecraft:structure_void`; a `structure_void` cell is written out of the
  list. States carry every property, `{id, properties}` from 26.3 and
  `{Name, Properties}` before. Of several palettes (`palettes`), the first is
  read and `source_palettes` says how many there were. No offset, no biomes.
* **Litematica `.litematic`** (`schem/litematic.py`) -- version 5 to 7 read,
  7 written, held to litemapy by `tests/test_litematic.py` and
  `tools/check_litematic.py`. Regions may have negative sizes and several
  regions read as one box, the cells no region covers `structure_void`;
  pending ticks are not carried, and one region, `Unnamed`, is written.

`Schematic.load` tells the formats apart by what a file holds; `save` picks
one from the extension (`.nbt`, `.litematic`, anything else `.schem`) or
`format=`. Refused with a clear message: the pre-1.13 `.schematic` format
(numeric ids — a different format, not an old version of this one), Sponge
version 1, Litematica before version 5, any file without a `DataVersion`, and
any `DataVersion` older than 1.18.

**Structure voids.** A paste leaves every `structure_void` cell as the world
has it -- the block's meaning: the game never saves one into a structure, and
places nothing where a structure leaves a cell out -- and counts them in
`result.voids_skipped`. `paste_voids=True` writes them as the block.

```python
result = save.export_schem((x0, y0, z0), (x1, y1, z1), "keep.schem",
                           entities=True)          # SchemExportResult
result = save.import_schem("keep.schem", (x, y, z))  # SchemImportResult
save.save()                                          # nothing on disk before this
```

**Coordinates.** Inside a schematic they are relative to its **minimum
corner** (`x` 0..width-1 east, `y` up, `z` south). The file's `Offset`
records where that corner sat relative to the author's chosen anchor
(`origin=` on export). On import, `anchor="origin"` (default) lands that
anchor at `at` — WorldEdit's `//paste` behavior, and the round-trip
identity: `import_schem(export_schem(c1, c2, origin=p), at=p)` puts every
block back where it was. `anchor="min"` puts the minimum corner at `at` and
ignores the stored offset.

**What a paste leaves behind.** `relight=True` hands the box's lighting
back to the game, and `heightmaps=True` rewrites the four maps of every
chunk whose blocks the paste moved (`result.heightmaps_rebuilt`), so the
game, `surface_y` and every map read the paste rather than the ground under
it. A chunk the game has not finished generating is skipped and listed in
`result.unfinished_chunks`, beside `missing_chunks`: the game generates over
whatever is written there, so it is treated as a chunk that does not exist
yet, blocks, block entities and entities alike, and `complete` is false.

**What travels.** Block entities always ride with their blocks (contents,
text, spawner settings), stripped of their absolute positions and re-stamped
on paste — and a paste *removes* stale block entities from positions it
overwrites. Entities are opt-in on export (`entities=False` default, like
`//copy` without `-e`) and honored by default on import; every pasted
entity gets a fresh `UUID`, remapped consistently across the paste so
leashes, riders and owners inside it stay linked. `Pos`, `TileX/Y/Z`, leash
knots and `sleeping_pos` are translated; other entity-specific absolute
positions (brain memories and such) are copied verbatim. Biomes are v3-only,
opt-in both ways, stored per block and applied per 4×4×4 cell — cells the
box partly covers are recolored whole, as with `fill_biome`. A 26.4 chunk
stores a biome a block, and there each block is exported and pasted as its
own, nothing recolored past the box; `biome_cells_set` counts cells in both
kinds of chunk.

**Rotation and mirroring.** `import_schem(..., rotate=90, flip="x")` (flip
first, then rotate) transforms the copy on the way in; standalone,
`schematic.rotated(degrees)` and `schematic.flipped(axis)` return
transformed copies. Rotations are multiples of 90° about the vertical axis,
positive **clockwise seen from above** (north faces become east), applied
about the schematic's *origin* — so export with `origin=p`, paste rotated at
`p`, and the build swings around that point exactly like WorldEdit's
`//rotate` + `//paste`. Flips run along `"x"` (east↔west), `"z"`
(north↔south) or `"y"` (upside down: halves, floor/ceiling attachments and
hanging things follow). Everything turns together: block positions, the
direction-bearing state properties (`facing`, `axis`, sign `rotation`, rail
and stair shapes, per-face booleans like a wall's `north=tall`, mirrored
chirality — stair corners, chest halves, door hinges), block entities,
biomes, and entities (position, yaw, `Motion`, `block_pos`/`TileX/Y/Z`
anchors, frame and painting facing bytes). The property vocabulary is game
knowledge and value-guarded: states it cannot cover pass through unchanged,
and any that still *look* directional are itemized on
`transform_warnings` (on the returned schematic and on the paste result) —
reported, never guessed at.

**Turning one state.** The vocabulary's three functions are public, in
`heaton_voxel.schem` and at the top level, under the names their C# twins
have (`Transforms.PropertiesRotatedCw`, `PropertiesMirrored`,
`DirectionalLeftovers`), for turning a state with no schematic around it:

```python
from heaton_voxel import properties_mirrored, properties_rotated_cw, directional_leftovers

properties_rotated_cw({"facing": "north", "half": "top"})   # {"facing": "east", "half": "top"}
properties_mirrored({"facing": "east", "hinge": "left"}, "x")  # {"facing": "west", "hinge": "right"}
directional_leftovers([BlockState("mod:thing", {"side": "north"})])  # one warning
```

Each takes a property dict and returns a new one in the same key order (a
per-face key, `north=true`, renamed where it stands), leaving its argument
alone; `directional_leftovers` takes any iterable of `BlockState` and
returns the `transform_warnings` a turn of them would carry.

A flip along `"y"` has two cases a horizontal one does not, since the game
itself has no vertical mirror to copy. It swaps the `up` and `down` *faces*
only of a block that carries both — a mushroom block, a chorus plant, glow
lichen, a sculk vein — because a lone `up` is something else: a wall's post,
the face a vine hangs by, a burning side of a fire, with no `down` to become
(39 blocks in 26.4, its five new walls among them; 34 in 26.3). And where
the game has no upside-down state at all, the property stays as it
stands: a hopper faces down and never up, and a crafter's or jigsaw's
`orientation` tops upward in every one of the twelve the game has, so
only one fronting up or down turns over. `properties_mirrored` takes the
optional `block=` for the handful that needs the name;
`Schematic.flipped` passes it, and without it a hopper would be written
`facing=up`, a state the game does not have.

**Refusals and accounting.** Export **refuses** a box touching ungenerated
or unreadable chunks unless `allow_incomplete=True` (the format cannot say
"unknown"; air-filled gaps are then itemized on the result). Import mirrors
`fill`: missing chunks are skipped and reported, never invented, and
`result.complete` says whether everything landed. A schematic stamped by a
newer Minecraft than the world is refused — the game will not data-fix
blocks inside chunks that already claim to be current; assigning
`schematic.data_version` is the deliberate override. `paste_air=False`
masks the schematic's air (terrain shows through); `relight=True` (default)
hands the pasted box's lighting back to the game and reports it as
`result.lighting`.

### `Schematic` standalone

```python
Schematic.load(path)                    # .schem v2/v3, structure .nbt, .litematic
schematic.save(path, version=3, format=None)  # format from the extension;
                                        # deterministic bytes; v2, .nbt and
                                        # .litematic refuse biomes
schematic.source_format                 # "sponge", "structure", "litematic"
Schematic.new(w, h, l, data_version)    # data_version required, never assumed
Schematic.from_save(save, c1, c2, ...)  # copy without writing a file
schematic.paste(save, at, ...)          # same rules as import_schem
schematic.rotated(90)                   # new Schematic, turned clockwise
schematic.flipped("x")                  # new Schematic, mirrored
schematic.get_block(x, y, z)            # also schematic[x, y, z], get/set
schematic.indices()                     # bulk read: palette indices, y,z,x order
                                        # cell (x,y,z) at (y*length+z)*width+x
schematic.set_block_entity(x, y, z, TagCompound({...}))   # needs "id" inside
schematic.set_biome(x, y, z, name)      # first call fills the whole box
schematic.histogram()                   # {BlockState: count}, air included
schematic.size / volume / palette / offset / data_version / metadata
schematic.block_entities                # {(x, y, z): TagCompound}
schematic.entities                      # entity NBT with *relative* Pos
```

Memory is ~8 bytes per cell. A version-2 file's column biome data is noted
(`had_2d_biomes`) but never applied — it has no vertical dimension to give —
and asking for it raises. `python -m heaton_voxel schem` has `info`,
`export`, `import` and `transform` subcommands; `import` is a dry run
without `--write`, and `transform` rewrites a file rotated or mirrored
(`--rotate 90`, `--flip x`), keeping the input's container version.

Every coordinate the CLIs take — `schem --box/--at/--origin`, `world
--fill`, `render --area/--slice` — accepts the game's relative notation via
`save.resolve_coordinates`: `~` is the player's block position on that axis,
`~5` five past it, `~-3` three short, mixable with absolutes per component.
So `schem import <world> keep.schem --at '~' '~' '~'` is `//paste` where the
player last stood. Quote the tokens (`'~'`, `'~-5'`) — an unquoted `~` is
expanded by the shell into the home directory, which the resolver detects
and refuses with exactly that hint. Worlds without player data still take
absolute coordinates; a `~` there fails saying why.

---

## `heaton_voxel.blocks` — one chunk

```python
b = Blocks(chunk)          # 1.18+ read/write; 1.13..1.17 read-only; else NBTError
b[0, 70, 0]                # -> BlockState   (x, z are 0-15; y is world)
b[0, 70, 0] = "minecraft:glass"
```

| member | notes |
| --- | --- |
| `get(x, y, z)` / `set(x, y, z, state)` | `IndexError` if outside the chunk |
| `get_biome` / `set_biome` | at the chunk's own resolution: per 4×4×4 cell before 26.4, per block from it (`block_biomes`). `NBTError` where the section has none to read, which includes a 26.4 chunk before the game's biomes step (`Section.biomes_pending`); its noise biomes are never answered in their place |
| `set_biome_cell(x, y, z, biome)` | the whole 4×4×4 cell in either kind of chunk; returns the entries written, 1 or 64 |
| `get_noise_biome(x, y, z)` | the cell's entry in the section's `noise_biomes`, read-only: what a 26.4 chunk keeps from the game's noise_biomes step to its features step, and what the game's upgrade moved every older chunk's biomes to. `NBTError` where the section stores none |
| `block_biomes` | `data_version >= BLOCK_BIOMES_DATA_VERSION` (5116, 26.4's `MoveNoiseBiomesFix`): the chunk's sections store a biome a block, 4096 in the blocks' own order, rather than one a cell. Decided per chunk, never by the array's length |
| `block_light(x, y, z)` / `sky_light(x, y, z)` | stored 0–15 light, or `None` where no array is stored — absent means "the game will recompute", **not darkness**; bulk readers use the `Section` methods |
| `surface_y(x, z, heightmap="MOTION_BLOCKING")` | chunk-local lookup; unpacked once and cached per accessor |
| `drop_heightmap_cache()` | after rewriting the `Heightmaps` tags in place, so `surface_y` sees the rewrite |
| `status` | generation stage, e.g. `"minecraft:full"`; anything else has no surface yet. Read from `Status` before 26.4 and `status` from it, by the chunk's DataVersion |
| `reset_lighting()` | clear `isLightOn`, drop stored light; the game relights on load |
| `world_x`, `world_z` | the chunk's origin in global coordinates |
| `min_y`, `max_y` | the world's vertical range in this chunk: `yPos * 16` (the floor every heightmap counts from) up to the top of the highest section carrying blocks. The game stores light one section past each end of the world; a section of light alone is no part of the range, so block and biome access raises `IndexError` there as anywhere outside it, and only `block_light`/`sky_light` reach it |
| `sections` | `{section_y: Section}` |
| `histogram()` | `{BlockState: count}` — decodes everything |
| `prune()` | drop palette entries editing has orphaned |

Writes go **straight through** into the NBT: setting a block usually rewrites a
single 64-bit word. There is no buffer to flush.

**Two palette codecs, chosen per chunk.** From Minecraft 26.3 -- DataVersion
`MODERN_STATE_DATA_VERSION` (5006) and later -- a palette entry is
`{id, properties}` rather than `{Name, Properties}`, a state at its block's
*default* is stored as the bare id (`minecraft:water` is `water[level=0]`,
`minecraft:grass_block` is `snowy=false`), and a list holding both forms wraps
each bare id as `{"": id}` so the NBT list stays one tag type. `Blocks` reads
`DataVersion` once (`b.modern_states`) and every container in the chunk
decodes and encodes in that chunk's form, so a world played across the
update is written back the way the game that made each chunk will read it.
Decoding **restores the defaults**, from `heaton_voxel.block_defaults`
(generated from the game's own `reports/blocks.json` by
`tools/generate_block_defaults.py`; both twins carry it), so a 26.3 chunk
reads exactly as an older one: every property present, in name order.
Encoding writes bare only what equals its defaults, and fills a partial
state (`sea_pickle[pickles=4]`) before storing it, so `water` and
`water[level=0]` are one palette entry as they are one block to the game.
Older chunks are untouched by all of this: what they store is what they
mean, and it is written back byte for byte.

**Minecraft 1.17 chunks are read, never written.** A chunk 1.17 or 1.17.1
saved (DataVersion `LEGACY_MIN_DATA_VERSION`..`LEGACY_MAX_DATA_VERSION`,
2724..2730; `b.legacy`) keeps everything under `Level`, stores a section
only where it holds something, and runs from y=0 to 255. `Blocks` reads it
as any other: `min_y`/`max_y` are 0 and 255, every section from 0 to 15 is
in `sections` (one 1.17 left out holds one entry of air), its states are
the ones it stored (`minecraft:grass` included -- craft's `RENAMED` reads it
as `short_grass`), `status` is as stored (`"full"`, no namespace), its
heightmaps count from 0, and its biome numbers are named the way the game's
own upgrade names them (`heaton_voxel.legacy_biomes`: `mountains` reads as
`windswept_hills`). Every write raises `ReadOnlyChunk`, an `NBTError`: the
accessor's `set`, `set_biome`, `reset_lighting` and `prune`, every
container's mutators, and every world writer, which asks
`Dimension.writable_blocks` and so reports or refuses a 1.17 chunk the way
it always reported one it could not read -- `set_block` and `place_block`
return `False`, the bulk writers name it in `unreadable_chunks` with the
reason, `spawn_entity` raises, an export refuses it or (with
`allow_incomplete=True`) exports air there, and a paste skips its blocks and
its entities. `b.refuse_legacy(doing)` is the check, for code of your own
about to write. Read against the game's own upgrade of the same chunks,
`tests/test_legacy.py`, every block, biome and surface agrees.

**So are chunks Minecraft 1.13 to 1.16 saved** (`LEGACY_MIN_DATA_VERSION`
is 1519, 1.13's release; `legacy_release(data_version)` names the release a
chunk belongs to), the same shape with three differences, each at the
schema of the game's own fix for it: before `LEGACY_ALIGNED_DATA_VERSION`
(2527) a section's indices and a heightmap's entries run on across longs,
a value straddling two where it falls on the seam (`BitStorageAlignFix`),
and are repacked once on read; before `LEGACY_CELL_BIOMES_DATA_VERSION`
(2202) a chunk keeps one biome a column, 256 of them, and each 4x4x4 cell
reads the column at its center, (2, 2) in (`ChunkBiomeFix`); and `finished`
reads the stage names of the chunk's day, `postprocessed` or `fullchunk`
before 1905 and `fullchunk` until 1911. Before 2681 a chunk keeps its own
entities in `Level.Entities`: `b.legacy_entities` is that list (`None` for a
chunk that keeps them in `entities/`), and `entities_in` reads it where the
dimension has no entity storage for the chunk. The 1.13 snapshots before
1519, and anything older, are refused. `tests/test_legacy.py` holds all of
it to the game's upgrade of OldWorld's 1.15.2 and 1.16.5 chunks and of
chunks stamped as 1.13 and 1.14 saved them, cell by cell, and the
per-state upgrade of every palette entry.

### `BlockState`

Immutable and hashable, so it works as a dict key for tallies.

```python
BlockState.parse("minecraft:oak_stairs[facing=north,half=bottom]")
state.name          # "minecraft:oak_stairs"
state.properties    # {"facing": "north", ...}  (a copy)
state.with_properties(facing="south")
str(state)          # round-trips through parse()
state == "minecraft:stone"    # True only when it has no properties
state.canonical()   # defaults filled in, name order: the 26.3 identity
BlockState.from_nbt(tag)        # any palette form; defaults restored for 26.3 forms
state.to_nbt(modern=True)       # TagString for a default state, else {id, properties}
```

`from heaton_voxel.block_defaults import default_properties` answers
"what is this block's default state" for 884 blocks -- a fresh dict in name
order, empty for a block with no properties or one the table has never
heard of (which reads its bare id as a state with no properties, the
harmless direction to be wrong in for a block newer than the table).

### `Section` and `PalettedContainer`

`section.blocks` and `section.biomes` are `PalettedContainer | None`. `biomes`
holds 64 entries, one a 4×4×4 cell, before 26.4 and 4096, one a block, from it
(`section.block_biomes`); it is `None` where none is stored and where a 26.4
chunk has no biomes a block yet, before the game's biomes step
(`section.biomes_pending` says why: what it stores there is the game's
all-plains placeholder). `section.noise_biomes`, 64 entries, is read-only, and
`None` where none is stored. A container's width is read off its array among
the widths a container of its count is ever written at, and any other is an
`NBTError`: a 26.4 section read as 64 entries would otherwise reconcile at 33
bits.

```python
c.palette                 # list of values, in index order
c.bits                    # bits per packed index
c.get(i)                  # one cell, without unpacking the array
c.indices()               # all indices — the expensive path
c.histogram()
c.set(i, value)           # patches one word
c.set_many(positions, v)  # unpacks and repacks once
c.set_all(values)         # replace every cell, rebuilding the palette once
c.fill_all(value)         # collapse to a single-entry palette, no array
c.prune()
```

`section.block_light()` and `section.sky_light()` unpack the stored light
arrays — one 0–15 value per cell, cached — or return `None` where the game
stores none; this is the bulk path a renderer shades from.

Free functions: `unpack_indices(longs, count, bits)`,
`pack_indices(values, count, bits)`, `unpack_nibbles(data)` (light arrays:
two 4-bit levels per byte, low nibble first), `bits_for_palette(size,
minimum)`.

`AIR_BLOCKS` is what the game calls air, its own `#minecraft:air` tag:
`air`, `cave_air` and `void_air`. It is the one set the deterministic
tier tests emptiness with (`schem.AIR_BLOCKS` is the same object), so a
cave reads as empty as the sky does.

**Heightmaps are derived too**: `derive_heightmaps()` reads all four off the
blocks, `{name: 256 heights}` as the game stores them, by
`heightmap_mask(state)` (one bit per `HEIGHTMAP_NAMES` entry: `WORLD_SURFACE`
anything but air, `OCEAN_FLOOR` a block the game's
`blocks_motion_in_heightmap` tag names, and the two motion-blocking maps a
block their tags name or a state that holds fluid; the generated table is
`heightmap_blocks`). `rebuild_heightmaps()` writes them in the game's order,
and `stale_heightmaps()` says how many columns of each map the chunk stores
disagree with its blocks, `{}` for a chunk whose maps are right; a map it does
not store is not stale, since the game derives a missing one when it loads
the chunk. All three refuse a 1.17 chunk. `finished` is whether the game
finished generating the chunk, by `chunk_finished(status)`.

**Heightmaps are wrapped**: `surface_y(x, z, heightmap=...)` on `Blocks`
(chunk-local), `Dimension` and `MinecraftSave` (global). This used to be a
raw-tag recipe every consumer copied — four examples grew four subtly
different versions before it moved here. The lookup is still what it always
was, `unpack_indices(chunk.data["Heightmaps"][name], 256, heightmap_bits(...))`,
unpacked once per accessor and cached; a map whose length contradicts the
chunk's height raises rather than unpacking nonsense.

The names, in `HEIGHTMAP_NAMES`: `WORLD_SURFACE` is the topmost non-air block
(the flower you stand *in*); `MOTION_BLOCKING` the topmost thing that stops
you (the block you stand *on* — water counts, torches do not);
`MOTION_BLOCKING_NO_LEAVES` the same ignoring foliage; `OCEAN_FLOOR` the
topmost solid ignoring fluids — the seabed. A partly generated chunk has
**none of them** — `surface_y` reports `None`; treat that as "no surface
here" and skip, do not scan.

---

## `heaton_voxel.nbt` — files and tags

```python
region = NBT.load(path, *, eager=False)    # .mca/.mcr or a standalone .dat
region.save(path=None, *, force=False, touch_modified=False, skip_unchanged=False)
region.to_bytes()          # no filesystem side effects
region.is_modified()       # hash compare against what was loaded
region.from_disk           # loaded from a file, vs built in memory
region.chunk(x, z)         # region-local 0-31
```

`kind` is `"region"` or `"nbt"`. Regions expose `chunks`; standalone files
expose `root` and `root_name`.

### `Chunk`

| member | notes |
| --- | --- |
| `data` | root `TagCompound`, decoded on first access; `None` if unparseable |
| `parse_error` | why, if it would not decode |
| `loaded` | is the tree currently in memory |
| `release()` | flush edits into the compressed bytes, free the tree |
| `compressed_size` | bytes of compressed payload held; 0 for a chunk built in memory |
| `timestamp`, `compression`, `external` | as stored |

### Tags

Tags subclass their Python counterparts, so a tree reads and mutates normally:

```python
TagByte TagShort TagInt TagLong   -> int
TagFloat TagDouble                -> float
TagString                         -> str
TagList                           -> list   (carries .element_type)
TagCompound                       -> dict
TagByteArray TagIntArray TagLongArray -> array.array
```

Values put into a tree must be tag instances — a bare `5` is rejected with a
message naming the type to use. `encode`/`decode` work on raw bytes; `dumps()`
pretty-prints a tree, and `heaton_voxel.snbt` (below) writes it as the game's
text.

### SNBT — `heaton_voxel.snbt`

```python
parse_snbt(text) -> Tag      # what the game's TagParser.parseFully reads
to_snbt(tag)     -> str      # what Tag.toString() writes
```

SNBT is the text form of NBT that commands, data packs and `/data get`
speak. `parse_snbt` reads the grammar of 1.21.5 and later: decimal, hex
(`0x`) and binary (`0b`) integers with underscores between digits and a
suffix naming the type and, if it likes, the signedness (`255ub` is the byte
-1; hex and binary are unsigned unless an `s` says otherwise), floats with or
without a whole part, a point or an exponent, booleans in any case, quoted
strings with every escape the game has, unquoted words, trailing commas,
arrays (`[B;1b,2b]`, whose elements may be any narrower integer), lists of
mixed types, and the built-ins `bool(x)` (true for any number but zero) and
`uuid("...")` (Java's `UUID.fromString`, leniency and all). Whitespace is
Java's `Character.isWhitespace`, and the game skips it before every piece of
a number literal, though never inside a run of digits, so `- 0 x1F u b` is
the byte 31. Every zero reads as the positive one, as the game's
`FloatTag.valueOf` and `DoubleTag.valueOf` make it.

`to_snbt` sorts compound keys as Java sorts strings (by UTF-16 code unit),
quotes a key only when it must, quotes each string in whichever quote it
needs fewer escapes in, and spells every float and double as Java's
`Float.toString` and `Double.toString` do (`1.0E7f`, `4.9E-324d`), computed
in exact arithmetic. A list of mixed types is stored as the game stores it —
compounds, each item that is not already a plain compound wrapped under the
empty key — and `to_snbt` unwraps those wrappers as the game's reader does.

Both are held case by case to the game's own answers in `fixtures/snbt.json`
(`tools/probe_snbt.py`). Three inputs the game reads are refused, each with
its reason: a `\N{name}` escape (the JDK's Unicode name table is not
carried), nesting past `MAX_DEPTH` (512, where the game's own binary reader
stops), and a `uuid()` digit outside ASCII. `python -m heaton_voxel nbt FILE
--snbt` prints a file's root as SNBT, and a region's chunk with `--dump X,Z`.

### Filesystem helpers

```python
world_is_open(world_root) -> bool     # is Minecraft holding session.lock
find_world_root(path)     -> str|None # walk up to the save directory
atomic_write(path, data)              # temp file, fsync, rename — never truncate
```

**Call `world_is_open()` before writing** if you are not going through
`MinecraftSave.save()`. A world open in the game keeps its own chunk cache and
will discard your edit when it next saves.

---

## `heaton_voxel.craft` — conventions every part of it keeps

What holds across the judged tier, so that what one writer returns, what a
reader reports and what the next writer takes are the same kinds of thing.

**Cells are `(x, y, z)` and columns `(x, z)`.** Global block coordinates,
negatives included, in every argument, result and refusal: a cell is one
block, and a column the vertical line of them a pad, a road's swath, a
scatter's spacing, a roof's footprint and the ground are made of. Pass
whole numbers; a writer that checks refuses a float or a bool by name
rather than round it (a `clearance` of `2.0` once cleared two, and `True`
one). Where a call takes either -- `light_cells`' cells, `water_body`'s
seed, `approach`'s ends -- a column means what the column reader finds
there (the ground, or the waterline over water) and a cell means itself.

**Rectangles are inclusive.** A rectangle is `(x0, z0, x1, z1)` of
columns with both corners in it, so `(0, 0, 15, 15)` is one chunk's 256
columns and `(5, 5, 5, 5)` one column; a box is two `(x, y, z)` corners,
inclusive the same way, as the lower tier's `fill` takes them. The corners
come in either order and are sorted, by every writer and reader but the
first town's shell, `frame_walls` and `clear_interior`, kept writing
exactly what they always wrote and counting from the first corner:
reversed, `frame_walls` writes nothing and `clear_interior` clears a box
past the walls, so give those two the low corner first. An outline that
is no rectangle is any `(x, z)` columns -- `grade`, `basin` and `scatter`
take a `geometry.disc`, a town less its harbor, a column given twice taken
once -- and is planned and written in `(z, x)` order.

**A height names the block you stand on, and your feet are one over
it.** Every height craft takes or gives for a floor is the y of the floor
block: `floor_y` (a `Wall`'s, a `shell`'s and its `stories`, a flight's,
`hang_lamps`'), a pad's `top_y`, a grade's `target`, `pave`'s `y`,
`ground()` and `walk_surface`, `Piece.at`'s `y`, a villager's `y=`, and
`reachable`'s doorstep with `ReachMap.footing(y)`. The cell a body stands
in is `feet_y = floor_y + 1`: a `Piece`'s `dy=0`, the cell a villager
stands in, `SpawnCell.y`, and the cell a floor is lit at -- `pave`,
`light_cells` and `hang_lamps` light the cell over every floor cell to
`light_level`. A wall's rows run from `floor_y + 1` up to its `top`,
inclusive. Water counts the same way from its top: a `basin`'s `surface`,
and the waterline `ground()` gives over a lake, are the y of the top cell
of water. The one height that names the feet is `spawn(x, y, z)`, which
places an entity where `MinecraftSave.spawn_entity` does; the tools that
came before count their own ways (the yellow tower's layouts put the cell
on the floor at `dy=1`, the Roman city's furnishings take the feet cell as
their `y`). A machine counts the
way a piece does: its `up=0` is the feet cell and `up=-1` its floor
course, and it is placed by a frame whose origin is the floor block under
its `(0, 0, 0)` -- `circuit.at(x, y, z)` lays its local `(a, u, o)` at
`(x + a, y + 1 + u, z + o)` -- with the one difference that a machine, unlike
a piece of furniture, may write its floor course.

**A machine is written at rest.** No block of it changes until a stimulus
at one of its ports: every part holds its rest values -- a lever off, a
repeater unpowered and unlocked, a lamp unlit unless the machine itself
lights it, a button and a plate unpressed, a hopper enabled unless the
machine itself locks it, a dropper or a dispenser untriggered, a
comparator at the output its inputs give, a chest single and dry, a barrel
shut, a furnace unlit -- and every dust the one power the game's wire rule
settles it to. Each block entity holds what its part declares, a hopper's
at `TransferCooldown` 0, what the game leaves an idle hopper holding, and
a cart rests on the block under it, where the game leaves one off rails.
No scheduled tick is ever written with it (`block_ticks`), and the game
schedules none for a block written outside it, so a pressed button or a
lamp lit by nothing would stay that way. What the game changes while a
machine runs -- a lever's `powered`, a lamp's `lit`, a dust's `power`, a
repeater's `powered`, a stone button's `powered`, a hopper's `enabled`, a
dropper's `triggered`, what a container holds -- is play, never a fault:
`Circuit.verify` and `Builder.machine`'s occupancy check compare such a
cell modulo `machines.standing.played(block)`, every property a game run
was seen to change (`proven.PLAYED`) and the named choices no run has
observed yet (`standing._PLAY_CHOICES`). So a stone button found pressed
in a cell where a machine has one unpressed holds its block already, and
is left as it stands.

**Every writer plans its whole call, then commits it.** A writer reads
what it needs, plans every cell it will write, and checks the plan whole
before the first of them: the names against the game's registry
(`IllegalBlock`), the chunks and heights it reaches (generated, finished,
inside the world), a worksite's guard, the keep-outs it consults, the
water it would let out (`_contain_plan`), what the game would not keep
(`_audit_plan`) and its own rules -- head room, a walk both ways -- each
as it applies. Only then does it write, in one stated total order (an
outline's columns in `(z, x)`, a `Mix` fill in `y, z, x`), through
`Builder._commit`, since the order a sweep writes is the order of its
palette and so of the bytes. So **a refusal writes nothing and journals
nothing**: one `craft.Refused` (`NoSurface`, `IllegalBlock` and
`IllegalItem` are kinds of it) naming every fault, a plain `NBTError` for an argument wrong in itself,
a `TypeError` for the wrong kind of thing, and the world as it was. A
`Mix` draws nothing from the session's `rng`; a list mix does, and a
refused `pave` or `ornamental_tree` puts it back. `set`, `place` and
`fill` check their own cells the same way and write what they are told,
auditing nothing, which is what `finish()` is for. `finish()` is the
aftercare over what was written, not a writer of a plan: what it refuses
-- a protected zone its connection pass would change, which it puts back
first, and with `strict=True` what its audit finds -- it refuses after
its passes have run, in memory and unsaved.

**What a caller names, the caller has seen.** A writer handed its cells
outright -- `set`, `fill`, a pad's or a grade's or a basin's outline,
`pave`, the shells, a roof, `furnish` -- consults no keep-out, though most
still read what stands in those cells and refuse what somebody built; the cells a
writer places itself -- a road's swath, a railway's line, an approach's
run, an extrusion's band, the seals and rims any of them add -- do, and
`scatter` passes over one (see "A keep-out is a pad or a reservation",
below).

**A pad is a grade.** `grade(outline, target, ...)` is the one earthwork
writer and `level_pad` is it over a rectangle, cut and fill on and the
pad registered, byte for byte as it always built (below). So a pad that
only cuts or only fills, fills with something other than dirt, wears a
mixed surface, has no retaining ring or registers no keep-out needs no
`fill=` or `register=` on `level_pad`: it is a grade,
`grade((x0, z0, x1, z1), y, cut=..., fill=..., subsoil=...,
surface=Mix(...), retain=None, name=None)`, over any columns as well as a
rectangle, and draining besides with `drain=True`. `level_pad` itself
takes a `Mix` surface and ring, and `wall=None` for no ring.

---

## `heaton_voxel.craft.build` — construction, for builders not pipelines

The judged tier (`heaton_voxel.craft`) sits above the deterministic
library, and is imported explicitly because material palettes, roof shapes
and what counts as vegetation are game knowledge and taste — where the
deterministic tier has one correct answer per question, `craft` has
choices, which is also why it is Python-only and outside the C# port. The
`Builder` is a construction session that journals everything it writes.
`heaton_voxel.craft.build` is a package, one module per family (`stairs`,
`vault`, `railway`, `lighting`, `site`, `water`, `shells`, `walls`, `roof`,
`furniture`, `framed`, `planting`, `approach`, `extrude`) with each rule
beside its writer, but every name is imported from `heaton_voxel.craft.build` or
`heaton_voxel.craft`: which file a name lives in is not part of the
contract. The machine program is a package of its own,
`heaton_voxel.craft.build.machines` (below), whose modules are part of
its contract; `Circuit`, `Part`, `Port`, `Net` and `MachineResult` are on
`craft.build` and `craft` as well.


```python
from heaton_voxel.craft import Builder, Mix, ROAD_MIX, LANE_MIX, PLAZA_MIX
from heaton_voxel.craft import MELT_SNOW, NO_SPAWNS, Facade, Frame, Material, Palette, Roof
from heaton_voxel.craft import geometry
from heaton_voxel.craft import CrossSection, Merlon, Piece, Tree

b = Builder(save, seed=7)
b.clear_vegetation((x0, z0), (x1, z1))       # fell trees, strip ground cover
b.level_pad(x0, z0, x1, z1, 64, name="inn")  # terrace + retaining ring
b.level_pad(..., over_water="fill")          # over a pond: filled from its bed
g = b.grade(geometry.disc(9, center=(cx, cz)), 62,  # any columns: cut, fill,
            drain=True, seal="minecraft:cobblestone")   # drain; leaks sealed
g.beside_drained                             # the water the outline cut across
w = b.basin(geometry.disc(9, center=(px, pz)), 62,         # a pond: deepest
            floor="minecraft:sand", lining="minecraft:stone")  # far from shore
w.floor                                      # {(x, z): y}, 0.75 a block per block
b.frame_walls(...); b.floor(...); b.clear_interior(...)
house = b.shell(x0, z0, x1, z1, Facade(STUCCO, pitch=4, phase=0, pier=QUOIN),
                floor_y=64, top=72, stories=(68,), floor=PLANKS,  # walls, stories,
                deck=GRANITE, parapet="minecraft:stone_bricks")    # checked
b.battlement(house.perimeter, house.top + 2,  # on the parapet's row:
             block="minecraft:stone_bricks")  # every corner a merlon
curtain = CrossSection({(-1, 0): STONE, (0, 0): STONE, (1, 0): STONE,
                        (-1, 1): Merlon(STONE), (1, 1): STONE_SLAB},
                       walk=[(0, 0)], footing=COBBLE)  # drawn facing south
b.extrude([(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)], curtain)
                                             # on the ground, walked first
b.gable_roof(sx0, sz0, sx1, sz1, 69, "x")     # a shed's gable, on its own walls
b.place(dx, 65, dz, "minecraft:oak_door[facing=north]")   # via place_block
b.window(...); b.fence_rect(..., gate=(gx, gz, "west"))
b.roof(Roof(rings="square", block=TILE, slab=TILE_SLAB, stair=TILE_STAIR),
       (hx0, hz0, hx1, hz1), 73, attic="hollow")  # a hip from walls topped
                                                  # at 72: one rule, every roof
b.window(wx, wy, wz, "x", block="minecraft:tinted_glass") # no pane: as it is
b.furnish([Piece.seat((0, 0), back="north", stair=OAK_STAIRS).at(cx, 64, cz)],
          room=(x0+1, z0+1, x1-1, z1-1), doorstep=(dx, 64, dz))  # walked both ways
b.palette = Palette(roof="minecraft:granite",             # what every legacy
                    gable="minecraft:smooth_sandstone")   # writer reads unasked
b.gable_roof(...)                            # granite stairs and slab, sandstone
b.gable_roof(..., stair=Material("minecraft:bricks"))     # an argument wins
r = b.road([(ax, az), (bx, bz)], width=3, mix=ROAD_MIX)   # cut, filled, smoothed;
r.stretches                                  # what the ground called for
b.road(gully, allow_dam=True)                # a fill over 3 deep is a dam
b.road(by_the_pond, seal="minecraft:cobblestone")         # a cut it opens: walled
b.road(lane, mix=Mix(LANE_MIX, clump=2))     # a Mix: each cell its pick, no rng
b.fill((x0, 64, z0), (x1, 66, z1), Mix(ROAD_MIX))         # swept cell by cell
b.line_lamps(r.points, width=r.width,        # posts beside it, where the
             post="minecraft:cobblestone_wall",          # flood needs them
             lamp="minecraft:lantern", light_level=NO_SPAWNS)
b.pave(x0, z0, x1, z1, 64, trim=GRANITE,     # plaza floor, lit to stay bare:
       light_level=MELT_SNOW)                # a light names the rule it is for
b.light_cells(street_cells,                  # light what is already there,
              light_level=NO_SPAWNS)         # so nothing spawns on it
grove = b.scatter(geometry.disc(20, center=(gx, gz)), Tree("oak"),
                  spacing=6)                 # a wood, every die keyed on its
b.scatter(lawn, [("minecraft:poppy", 3), ("minecraft:dandelion", 2)],
          clump=4, cover=0.3, apart_from=grove.columns)   # column: clumps,
                                             # each on its soil, none on a path
b.villager("librarian", vx, vz)              # profession + fresh identity,
                                             # typed by the biome at its feet
b.villager("farmer", vx, vz, y=deck_y)       # standing on a deck: feet at y + 1
b.villager("cleric", vx, vz, kind="snow")    # a type given: one of VILLAGER_KINDS
b.spawn("minecraft:sheep", sx, sy, sz)       # ints center on their block
gate = b.framed(Frame((gx, 64, gz), "west")) # a component's own cells, turned
gate.set(2, 0, 1, "minecraft:oak_stairs[facing=north]")   # lands facing east
b.stamp("lodge.schem", (lx, 64, lz), rotate=90, mirror="x")  # pasted, checked
print(b.finish())                            # then save.save()
```

Two rules learned the hard way are built in. **Roads cannot cross pads or
reservations**: every `level_pad` registers its rectangle and `road()`
refuses a swath that enters one, naming the pad — a lane through a lot
carves a channel under the roof, invisible from above; declare deliberate
crossings with `through=("plaza",)`. And **`finish()` is the whole
aftercare litany** — `connect_blocks`, `rebuild_heightmaps`,
`invalidate_poi`, `reset_lighting` over what it wrote, chunk by chunk,
so beds get claimed, fences join, surfaces are true and torches light --
and last it checks every machine the session wrote again, listing what it
finds in `BuildFinish.machines` ("Machines: a circuit placed, checked and
proven", below).

**A road says what it laid, and refuses a dam.** `road()` returns a
`RoadResult`: `points` (the waypoints, as checked) and `width`, which
`line_lamps` and anything else laid along the road follow it by; `line`,
the centerline, `geometry.line` through the points; `heights`, the
profile the road rides, one height per cell of it -- the ground's,
smoothed and anchored, so a high anchor shows as the step it stands above
its neighbors, since the smoothing only lowers and never ramps up to one
-- each the surface of that cell's stretch; `swath`, a read-only
`{(x, z): index into line}` of every column paved, in the order paved,
with `top(x, z)` the height the column was cut to, its stretch's height;
and `kinds` and `stretches`, what the ground called for at each cell and
the same as runs of `Stretch(kind, start, end)`, inclusive indices into
`line`. `heights` is not the surface laid along the centerline: each
column is cut by the first stretch whose square reaches it, so on a road
wider than 1 the surface at `line[i]` is an earlier stretch's --
`heights` shifted `width // 2` cells along a straight road, an anchor's
step with it. The surface laid along the centerline is
`[r.top(*cell) for cell in r.line]`, and on a straight road along x or z
that is the road's surface across its whole width at each cell: what a
hedge or a wall beside it follows. The kinds are `craft.RoadRule`'s,
which is `examples/road.py`'s classifier with its thresholds named
(`RoadRule(shallow_fill=3, tunnel_from=7, skylight=3)`, that example's
choices and no rule of the game's; `rule=` takes another):
water among a cell's columns is a `"bridge"`; ground over the road is a
`"cut"`, and a `"tunnel"` where it stands 7 or more over it; more than 3
blocks of fill between the lowest ground and the road's bed is a
`"bridge"`; the rest is `"grade"`, and a run of 3 or fewer cells between
two tunnels is tunnel too. They are reported, not built: a road cuts a
tunnel open to the sky and fills what a bridge would span. A fill more
than 3 deep under any dry column is refused, before anything is written or
drawn -- a fill that deep across a valley is a dam -- one `Refused` with a
fault for every stretch of the centerline standing on one, naming it, the
depth and the deepest column; `allow_dam=True` builds the embankment, and
rerouting or `anchors=` keeps the road off it. That includes a side-hill,
ground over the road on one side and falling away on the other: the rule
asks about the hill first and calls the stretch a cut or a tunnel, and its
fault says it is a side-hill, the fill on its low side a dam all the same.
A fill over water is `over_water`'s to decide, and not counted as an
embankment -- but water a road fills is a dam of its own two ways, each
refused until `allow_dam=True`. A fill that starves the flowing water it
fed (below) is refused first, on its own `Refused`, as the ground is read
-- and so, once the road is planned, is a causeway laid at the waterline
or under it, whose surface takes the water it stands in. And a fill that
cuts a body of water in two, the water either side of it joined through
the fill today and nowhere else once it is filled, is refused with the
embankments, a fault in their one `Refused` after theirs. A causeway
across a canal is that; a jetty into a lake, round whose end the lake
still joins, is not, and nor is a road along the edges of two ponds, each
left joined round the strip filled out of it. The water is followed with
`craft.water_body`, the fill laid over it as ground, first within 16
columns of the fill and then as far as 65,536 cells, an implementation
bound: water followed into a chunk that is not there, or past the bound,
is refused as water that could not be followed far enough to say. A road
cut below the water beside it -- its channel down past a pond's
waterline, a causeway laid under the surface -- is refused naming every
cell the water would run into, unless `seal=` walls it off where it
stands, as `grade` does (below), the seals outside every keep-out not
named in `through=`; its list surface is read for the check as dirt, which
water enters no more than any whole block. A road is not held to the
survival audit (`_audit_plan`), since a list surface has no block to audit
until it is drawn: a causeway laid at the waterline or a block over it
stands on the water with nothing filled under it, so a surface that falls
-- the gravel in `ROAD_MIX` and `LANE_MIX`, sand -- drops through the
water at the game's next update, which `finish()` reports (and
`finish(strict=True)` refuses) once the road is written. The road's swath,
like a `pave`'s rectangle, is recorded as the session's paths once it is
written, and `scatter` plants nothing on them, nor grows a tree's canopy
over them.

**A pad is a grade.** `grade(outline, target, *, cut=True, fill=True,
drain=False, retain=FROM_PALETTE, surface=FROM_PALETTE, subsoil=DIRT,
clearance=6, over_water=None, allow_dam=False, seal=None, through=(),
name=None)` is the one earthwork writer, and `level_pad` is it over a
rectangle with both flags on and the pad registered: every pad it still
builds it builds byte for byte as it always did, held to that by digest
and by `tests/test_grade.py`'s payload pin. What it refuses now and once
wrote is each of the checks below -- a fill that starves a flow, a bridge
laid into a flow's feed, a cut that lets water out, what a cut leaves
hanging -- and a `top_y` or `clearance` that is no whole number (a
clearance of `2.0` once cleared two, and `True` one). The `outline` is
an inclusive rectangle `(x0, z0, x1, z1)` or any `(x, z)` columns (a
`geometry.disc`, a town less its harbor), planned and written in `(z, x)`
order. Each column taken has its surface at `target`, `clearance` blocks of
air over it and its ground learned there: a dry column above the target is
cut down to it (and the cell over its ground with it), only with `cut`; one
under it filled up to it, only with `fill`; one already there resurfaced by
either; the rest left exactly as they were. Fill under an edge column --
one with a side outside the outline, a rectangle's border -- is `retain`,
the retaining wall (the palette's `retaining`; a block, `Material` or
`Mix`; `None` for none), and `subsoil` everywhere else (never `None`, a
`TypeError` before the ground is read). `level_pad` takes
`allow_dam=`, `seal=` and `through=` (which binds its seals alone) as a
grade does, and `wall=None` now means no ring there too. Water is refused
unless the call says what to do with it: `over_water` as `level_pad` takes
it, or `drain=True` (with `over_water` left out -- a `ValueError`
otherwise), which takes the water out wherever it stands, whatever the
flags: filled from the bed the column reader finds up to the target, cut
to air from there to the waterline, ice, kelp and lily pads with it.
Nothing under a bed is rewritten where the target stands at the bed or
over it; a target under the bed takes the column down to it, bed and all,
as a cut takes dry ground, `cut=False` or not, and counts it `drained`. A
lid -- ice over air -- is never drained. `name` registers a rectangle as a
pad, as `level_pad`'s does (only a rectangle is one); `None` registers
nothing. It returns a `craft.GradeResult`: every column counted once as
`cut`, `raised`, `surfaced`, `drained`, `bridged` or `left` (their sum is
`columns`), `retained` for the edge columns walled, `sealed` for the seals
written, and `beside_drained`, the water left standing beside what was
drained -- the pond the outline cut across -- sorted. Splitting a body of
water is never refused here: the caller drew the outline.

Before anything is written a grade (and so a pad, and a road) reads every cell
it would cut, fill, surface or clear, and one holding what somebody built --
anything `_takes` does not take, and that is not already what the plan leaves
there -- is refused, every one named, unless `overwrite=True`. A keep-out lasts
one session and the column reader stands on a roof as it stands on a hill, so
this is what keeps a later session out of a tower it was never told of: without
it, a plaza drawn over a standing tower on a copy of CastleWorld took about
11,000 blocks out of it and nothing said a word. A road may cross a path this
session laid.

A grade (and so a pad) is also held to three of the
game's rules. A fill from a bed that takes away water a flow was fed by
is refused, naming every cell starved (`craft.starved`: the game re-reads
a flow from what feeds it, `getNewLiquid`, and never a source, so falling
water fed from above keeps its feed), unless `allow_dam=True` -- and so is
a bridge laid at the waterline or under it, whose surface takes the water
it stands in. `pave` and `light_cells`, which have no such argument, refuse
a fill or a bridged floor or light that starves a flow and point at
draining the water first with `grade(..., drain=True, allow_dam=True)`. A
cut that lets water out --
a pond's bank opened, a drain below the waterline of a pond the outline
straddles -- is refused naming each leak, unless `seal=` walls it off
(below); the seals are written after the grade, refused inside a keep-out
not named in `through=`, and held to the same starve check. And what the
cut leaves hanging -- a torch or a ladder on a block it takes, sand over a
hole it opens -- is refused by `_audit_plan`. The two drains written by
hand in `tools/` are grades now, and `tests/test_grade.py` runs them as
such: the Roman town's (`cut=False, fill=False, drain=True, retain=None,
clearance=0`) and the secret lab's wetfill (`cut=False, fill=True,
drain=True`).

**A keep-out is a pad or a reservation.** `b.reserve(x0, z0, x1, z1,
name="grove")` registers a column rectangle without leveling it — a grove, a
garden, a lot for later — writes and journals nothing, and returns the
rectangle sorted. `road()`, `railway()`, `approach()` and `extrude()`
refuse either kind and `smooth_terrain()` holds either kind's columns;
`through=` names either.
The refusal is one `craft.Refused` with a fault per keep-out entered, in the
order they were registered, each naming the first of its columns the writer
meets — a road along its centerline, a railway along its line and, for the
seals beside it, in the order its plan is written, an approach row by row
from its start, an extrusion by the cells its band lays and then its seals
— and how many it reaches.
`line_lamps` passes a post's place in a keep-out over rather than refusing
the call, and `scatter` a column in one, counting it skipped. `railway()` checks
every column its plan writes, the seals walling water off beside the line
included. A name is never shared: `reserve` refuses an empty name or one a
pad or reservation already has, and `level_pad(name=)` refuses a reserved
one, since `through=` could no longer say which it means, and another pad's
unless it is the same rectangle leveled again: a second lot under the first
one's name would take its keep-out with it, and a road would carve straight
through the first. `reserve` also refuses a fractional corner rather than
guess which column it meant. The writers handed their cells outright — `set`,
`fill`, `level_pad`, a `grade`'s or a `basin`'s outline,
`clear_vegetation`, `pave`, the shells, a `battlement`, a `roof`, the
stairs, `furnish`, a `framed` view and `stamp` — do not consult keep-outs,
as what a caller names, the caller has seen; the cells a writer places
itself, a grade's, a road's, a basin's and an approach's seals and a
basin's rim among them, do.

**A refusal is `craft.Refused`, and it names every fault.** It is an
`NBTError`, so existing handlers still catch it, and `.faults` lists every
reason, not just the one the message names, so one pass can fix them all.
Having no ground to build on is `craft.NoSurface`, a kind of refusal.
Catch those two rather than `NBTError` itself, which is also what a damaged
file raises: an `except NBTError` around a judged call turns a broken chunk
into "nothing there". `Builder.place` journals every cell a placement
writes, a bed's head in the next chunk included, so `finish()` settles it.

**Strict writes.** Every block a `Builder` writes is one the game has: an
id the registry lacks, or a property or a value its block does not take,
is refused as `craft.IllegalBlock`, a `Refused`, because the game would
load the id as air and the value as the block's default and say so only in
a log nobody reads. The check is `blockinfo.check_state`, run on every
state a call plans, before its first write and before the chunk checks —
a primitive's one cell, a writer's whole plan, and the states a stair or
vault rule read off a building copies (a `minecraft:chain` newel read off
a chunk saved before the rename is refused, naming `minecraft:iron_chain`).
One refusal names every illegal state in the call at once, each fault in
`.faults` and the nearest real ids in `.suggestions`. The check reads
nothing and draws nothing: a road's or a floor's mix is checked entry by
entry, by name, so a mix with one bad entry is refused with the session's
`rng` where it was -- and so is a `Mix` anywhere it is written, an entry no
cell would happen to pick included. A lamp is weighed first (`pave`, `light_cells`,
`hang_lamps`, `shaft`), so a block the game has that is dark is refused
for giving no light, and only one the game lacks is the `IllegalBlock` —
the call's, naming with it every other block of the call the game lacks.
`allow=` writes what the registry cannot know — a modded block, or one
newer than the game it was generated from — by exact id or by a namespace
ending in `":"`, and an entry that could match no id raises `NBTError` as
the `Builder` is made. It is fixed from then on: `Builder.allow` reads it
and cannot be reassigned, because a state that passed is not checked
again that session, so a different allowance is a new `Builder`. The
lower tier's `set_block`, `fill` and `place_block` stay permissive: they
write whatever they are given.

```python
b = Builder(save, allow=("create:",))
b.set(x, y, z, "create:gearbox")            # modded: written unchecked
b.set(x, y, z, "minecraft:quartz_wall")     # IllegalBlock: quartz_block has no wall
```

**A call writes all of itself or nothing.** Every writer plans its whole call
and checks the plan before its first write. Every state it names must parse;
a typo raises the parser's own `ValueError` while the save is still
untouched. Every state must be one the game has (strict writes, above). Every
chunk it reaches must be generated and *finished*: `Status` `minecraft:full`,
or the bare `full` a hand-made chunk may carry, since the game generates over
whatever is written into a chunk it set aside part-way. And every height must
be inside that chunk's world. A plan that fails is refused whole, one
`Refused` with a fault per chunk it cannot build in (`chunk (2, 0) is not
generated`, `chunk (1, 0) is at minecraft:features, not finished terrain`)
and one per end of the world it passes (`y=320..321 is past the world's
-64..319`). Nothing is written, and a road, whose surface is drawn from its
mix as each column is written, draws nothing from the session's `rng`. A
chunk the check cannot read is corruption, and raises its own `NBTError`. The
writers that read the ground as they plan — `level_pad`, `road`, `pave`,
`clear_vegetation`, and `fence_rect`, `ornamental_tree` and `light_cells`
where they follow the ground — check the blocks they would write first, then
meet a column with no ground there, and refuse with `NoSurface`, still before
anything is written; a column in a chunk that cannot be read is corruption
there too. The writers that read the cells their rule needs before they know
what to write — `spiral_stair`, `switchback_stair`, `flight`, `vault`,
`battlement`, `roof`, `railway` and an iron `doorway`'s buttons — check the plan's states and its
reach before that read, so a stair into a chunk that is not generated, or
past the top of the world, is the same `Refused`, every fault named, and
never the plain `NBTError` of a read that found nothing. A floor and its
lights are one plan, and so are the lights and the snow they melt, and a
chain and its lamp. `set`, `place` and `fill` hold their own cells to the
same checks — for a placement, every cell of it and every neighbor it
settles: a fence placed beside an unfinished chunk is refused when a fence
stands across the border, which the placement would rewrite — and `spawn`
(and so `villager`) the block its entity stands in, before a yaw is drawn.
A plan is written in the order it was made, through the same writes the
primitives make, so it encodes byte for byte as writing it cell by cell did.

**A `Mix` is written where it is picked.** `set`, `fill`,
`level_pad(surface=, wall=)`, `road(mix=)` and `pave(mix=, trim=)` take a
`craft.style.Mix` and write each cell its pick there, `mix.pick(x, y, z)`:
no `rng`, no call order and nothing written before moves it, so the same
Mix over the same cells is the same blocks from any session, and -- written
in the same order -- the same bytes. A list of `(block, weight)` pairs
(`ROAD_MIX`, `LANE_MIX`, `PLAZA_MIX`, or your own) is still what it was,
drawn from the session's `rng` as the columns are written, byte for byte as
before: which is why one more row of a floor paved early in a session
re-rolls every list-mixed surface laid after it, in as many cells as two
unrelated rolls of that list would differ in (1 - Σp²) -- about three in
four of a `ROAD_MIX` road, seven in ten of a `PLAZA_MIX` floor and three in
five of a `LANE_MIX` lane. A Mix `fill` is a
sweep, each cell its own pick, written in `y`, `z`, `x` order and journaled
cell by cell (`blocks_set` counts every cell), never `save.fill`'s section
of one state, so it costs per cell; it is checked once, over the box, as
any fill is. A writer that writes a block it is given into its own cells
unchanged -- `frame_walls`' plinth, logs and infill, a `floor`, a gable's
planks, an `arcade`'s piers, base and cap, a battlement's course and
merlons, a tree's `leaves=` -- picks a Mix
the same way, through the
same write path, and the survival audit a writer runs before it writes
reads a Mix as each cell's pick. What a Mix cannot be is one exact state.
A placement of one -- `place`, or a plan's place op -- is a `TypeError`,
since which cells a placement writes depends on which block it is; so is
a Mix given to a rule (`SpiralStair`, `SwitchbackStair`, `StraightStair`,
`Vault`, `Railway`, and the stairs' `read`s), and one given where a writer
derives a state from its block or reads its light off it: a lamp (`pave`,
`light_cells`, `hang_lamps`, `shaft`, `line_lamps`, `basin`), a chain, an
anchor, a
door or its button, a post, a railway's seal, a shaft's lining, a flight's
rail, a gable's stairs and ridge slab, a window's glass -- each refused
before anything is read, even where no cell would have wanted it.

**A palette is where a writer's materials come from.** `Builder(save, *,
..., palette=None)` holds a `craft.style.Palette`, `b.palette`, and the
eight legacy writers -- `level_pad`, `road`, `pave`, `light_cells`,
`frame_walls`, `floor`, `gable_roof` and `window` -- read every material
their caller leaves out from it: each such argument defaults to
`FROM_PALETTE`, and resolves to its role (the `read by` column of the roles
table under `craft.style`). `palette=None` is `DEFAULT_PALETTE`, the
writers' own old defaults, so a Builder given no palette writes what it
always wrote, byte for byte and draw for draw; anything that is not a
Palette is a `TypeError`. An argument given always wins and passes through
untouched, a name or a `BlockState` as it is -- but for the two
connections a window sets itself, below. A `Material`, given or held
by the palette, is the form the writer writes: its block for a block,
`gable_roof`'s stairs and ridge slab for `stair=` and `slab=` -- so one
family roofs a whole course -- and its pane for a window; every form a
call's Materials lack is one `IllegalBlock` naming them all ("2 forms the
game does not have (stairs of minecraft:calcite, slab of
minecraft:calcite)"), before anything is read. A `Mix` stands where the
block is written as it is, and is a `TypeError` where the writer spells a
facing, a type or a connection onto it or reads its light off it. `None`
means none where it always did -- `pave(trim=None)` lays no trim under a
palette with one, and `pave(light=None)` an unlit floor -- and is a
`TypeError` for any other block argument (`light_cells(light=None)`
included: light_cells exists to set lamps); a surface's `None` is the
palette's, as it always meant the default. A surface (`road(mix=)`,
`pave(mix=)`) is a list of pairs drawn from the `rng`, a Mix, or one block
laid all along; left out or `None` it is the palette's, and an empty list
is an `NBTError` instead of quietly the default. `pave` resolves its light before asking whether
there is one, so a palette's light is a lamp whose `light_level` is
required. `window(x, y, z, axis, *, block=FROM_PALETTE)` spells the
connections along its wall (`east`/`west` for a wall along x,
`north`/`south` along z) only onto a block whose defaults carry all four
sides -- a pane, iron bars -- and writes plain or tinted glass as it is, a
connection being a property those blocks do not have (one the game would
drop, and a strict write refuses). That pair is the window's to set: the
block given is checked as given first, so `glass_pane[east=maybe]` is an
`IllegalBlock` in the window's name, and a side of the pair given as
anything but `true` (`glass_pane[east=false]` in a wall along x) is an
`NBTError` rather than quietly joined. `b.palette` is
settable, unlike `allow` and `guard`, since nothing is cached on it: one
session can build in more than one style. Rule objects -- `Vault`,
`Railway`, the stairs -- are made without a Builder and have no palette;
pass their materials, `b.palette[role]` among them.

**Where the defaults came from.** Each default below is one a real build
used, or a choice made while building with one, kept so that a call naming
nothing builds what it always built; none is a rule of the game's, and each
is meant to be replaced. The table is the materials and the worked
examples' numbers, not every default there is: a minimum a writer refuses
to go below -- a railway's `clearance` of 2, a rider's head being in the
block above, or `HEAD_ROOM`'s three treads -- is the game's, and its
refusal says why.

The commits the table names are from the history before the repository
split of 2026-11-08, which this repository does not hold; a script it
names that is not under `tools/` here is kept in a private archive, as
`CLAUDE.md` says of the one-off scripts it names.

| default | where it came from |
| --- | --- |
| `level_pad`'s grass and stone-brick ring; `road`'s `ROAD_MIX`; `pave`'s `PLAZA_MIX`; `frame_walls`' cobblestone plinth, stripped-spruce corners and white terracotta; `floor`'s spruce; `gable_roof`'s dark oak; `window`'s glass pane | the construction kit the first town and castle builds were distilled into (e107f54, 2026-08-14): the medieval town's materials, `LANE_MIX` among them |
| `pave`'s and `light_cells`' glowstone | the plaza floors first lit to stay bare (48873df, 2026-08-20) |
| `fence_rect`'s and `ornamental_tree`'s oak | the same construction kit |
| `RoadRule(shallow_fill=3, tunnel_from=7, skylight=3)`: the fill under a road's bed that is still grade, the ground over it that makes a cut a tunnel, the gap between tunnels closed -- and so where `road` sees a dam | `examples/road.py` (67647ea, 2026-08-11): its `SHALLOW_FILL`, the air an embankment may swallow, its `TUNNEL_FROM`, and the three-cell gap `smooth_kinds` closes; `road` refuses a deeper fill unless `allow_dam=True` |
| `basin`'s `slope=SHORE_SLOPE`, 0.75 of a block of depth per block from the shore | the big lake around Jeff's island, re-cut on 2026-08-27 (`tools/lake/lakeplan.py`, `SLOPE`): the slope it chose to leave room for its ripple. Any slope up to 1 is cliff-free and taken; past it is the game's geometry, not taste, and refused. `basin` has no material default: its `floor` is always named |
| `Vault(half_span=7, pitch=1)` and its cobblestone slab, block and stairs | the vault over JeffWorld's great hall (x=-63, z=72..121), read off it by `tools/nave/read_nave.py`: profile (0..7), depth (1,1,1,2,1,1,1,4) (9d30260, 2026-08-31; re-read 2026-10-21) |
| `arcade`'s `pier=quartz_block` and `pitch=6` | the hall's own stone; `pitch=6` is a choice, the demonstration hall of `tools/nave/build_hall.py`: the real hall's arcade lines are solid quartz walls and its cross walls stand irregularly, so it has no bay pitch to measure |
| `hang_lamps(drop=3)` and its glowstone; `chain=iron_chain` | the hall's lamps are glowstone, hung by the ceiling they hang from: over the vault's run (z=72..121, read 2026-10-21) mostly three links under its y=76 ceilings, one under y=83, two from the aisle vault and five from the ridge, so `drop=3` is a choice among them (the nave row of the demonstration hall in `tools/nave/build_hall.py`); the chain is the library's, since the hall hangs every lamp on nether brick fences |
| `Railway(boost_every=26)`, its cobblestone bed and redstone power | the Stronghold link, JeffWorld's z=13 line (laid 2026-10-10, made a rule in 829bbf9): boosters on redstone blocks every 26 cells from x=-909 to -753. 26 is that build's choice; no game rule picks it |
| `SpiralStair`'s oak stairs and planks | the stair Jeff began by hand up JeffWorld's glass tower at (-171, -107) (9d30260); `SwitchbackStair` and `StraightStair` took the same oak, though the yellow tower the switchback was read off is birch |
| `doorway`'s oak door, stone button and left hinge | the oak door and left hinge are the suburban house's doorway helper (`tools/suburban_house/furniture.py`, the house finished 2026-08-27, kept in 3c71810); the stone button is a choice, made with the iron door's buttons (6037887, 2026-10-20) |
| `battlement(height=1)` | every crown built so far: the castle example's curtain walls and towers and the Roman city's field towers stand one-block teeth on their course; `battlement` has no material default, its block is always named |
| `Roof(pitch=2, crown="slab")` | `gable_roof`'s own pitch and slab ridge, from the same construction kit (e107f54), which the Roman city's hip and tholos cone and the castle example's spire share; `overhang=0` because the outline is the walls' (`gable_roof` passes 1); `Roof` has no material default, its `block`, `slab` and `stair` are always named |
| `Opening.arch`'s flat head when no `profile` is given: a springer in each end cell of the head row | the castle example's arched windows and keep entrance (`examples/castle.py`, `keep_windows`, `keep_entrance`), whose springers face their jambs |
| `Facade(phase=None)` counting from each wall's low end, and `Wall.ring` giving its corners to the north and south walls | a choice, after `arcade`'s pier on the first column of its run -- though `arcade` counts from whichever end is named first; the lab's buildings passed `phase=0`. `Wall`, `Facade` and `Opening` have no material default: every block is named |
| `Piece.lamp`'s one-block `post`, and `Piece.pendant`'s lamp hung straight from its ceiling (`links=0`) | the suburban house's nightstand, a lantern on one block of stripped oak, and its ceiling lights, a lantern hung straight from the ceiling (`tools/suburban_house/furniture.py`) -- and the Roman city's candelabrum, a torch on one sandstone wall (`tools/roman_city/common.py`). `Piece` has no material default: every block is named |

The first two rows are the eight legacy writers' materials and the roles of
`DEFAULT_PALETTE`, and a Builder with no palette reproduces them exactly;
the rest are literal defaults, replaced by passing the argument. The same
table is in the `heaton_voxel.craft.build` docstring.

**Inside a worksite, a write is one its rollback can take back.**
`site.builder()` (`Builder(save, *, dimension=None, seed=0, allow=(),
guard=None, palette=None, verdicts=None)` with the worksite's guard; it
takes no `verdicts=`, and a verdict file is handed to the Builder it gives
as `b.verdicts = path`) admits every write after those checks and before
the first block moves: one landing in a region file the snapshot does not
hold, or reaching one through the eight chunks around it that `finish()`
settles, or touching a protected zone — even with
the state already there, or through a neighbor a placement re-derives —
refuses the call whole, and so does a spawn outside the snapshot's entities
files.
`finish()` refuses before heightmaps and light when settling would change
a zone. A guard is fixed as the Builder is made (`b.guard`), and one made
for another save or another dimension is refused; see the worksite
section for the rest.

**Every write is journaled, and `finish()` settles what the journal
holds.** `b.journal` records each write once it is in the save — a `set`,
every cell of a `place`, a `fill`'s box — and a refused call records
nothing. `b.journal.written()` lists the cells once each, by chunk and
then `y`, `z`, `x`: what the Builder asked for, not what changed. A cell
set to the state it held is listed, the fences, walls and stairs beside a
placement that `place_block` re-derives are not (`finish()` settles them
anyway), and nothing in it can undo anything. What a build changed is a
content question, and `Worksite.diff` is its answer: every cell whose state
differs from the worksite's snapshot, whoever wrote it (below).
`b.journal.chunks()` is the chunks written in, and `b.blocks_set` is
`b.journal.total`, every write counted each time it is made and a fill as
the blocks it filled. A stage
names what a block of work writes:

```python
with b.stage("pad"):
    b.level_pad(x0, z0, x1, z1, 64, name="inn")
with b.stage("roof"):
    b.gable_roof(x0 + 1, z0 + 1, x1 - 1, z1 - 1, 68, "x")
b.set(x, y, z, "minecraft:bell")
b.journal.tally()     # {"pad": ..., "roof": ..., None: 1}, in first-use order
```

Stages nest (the innermost name counts, and leaving one restores the one
around it), a name is a non-empty string, and a stage scopes nothing but
the count. `finish()` runs over what the journal holds, chunk by chunk:
connection states over each chunk's writes and one block around them,
clipped to the chunk — a fence, wall, pane, gate or stair takes its state
from the blocks across its faces, so nothing farther can change, and the
margin settles the fence across a chunk border as a block update would —
heightmaps and POI on the chunks written in, lighting on those and the
eight chunks around each, and the support audit over each chunk's writes
and two blocks around them, the farthest its checks read. A chunk the
margin reaches that the world never generated is skipped unreported. One
that is not finished is left out — the game generates over it, and nothing
of the build is in it — and, when a fence, wall, pane, gate or stair
stands in the margin there, listed on `connections.unreadable_chunks` with
why, so `connections.complete` does not call that border settled. One that
cannot be read is reported on `connections` and `lighting` and not
audited. Within a chunk the box is one bounding box — of the writes there
and their margin, and of every margin reaching in from the chunks next
door — so a chunk written at y=64 and y=200 is settled through everything
between, and so is the span from a write in one corner to a margin
reaching in across the far edge. A writer that spreads over a chunk, a
`scatter` or a `basin`, therefore puts every fence, wall, pane, gate and
stair standing anywhere in that chunk's box through the pass, the game's
own village walls included — and the pass is the lower tier's, whose
answer to what a fence, a wall or a pane joins as solid is still mostly a
table of names: it departs from the game on corner stairs, on door, ladder
and shelf plates, and on full cubes it does not name (CLAUDE.md has the
count). Earlier work outside those boxes is left as it is — a hand-set
railing ten blocks from the only write in its chunk keeps its states — and
work right beside a write is re-derived like the build's own, so pass
`connect=False` when a pass placed no connecting blocks and runs beside
work you would rather leave alone, and run `save.connect_blocks` yourself
over anything built by hand.

**The ground is read once per column, the way the survey reads it.**
`b.probe(x, z)` is the column's `SurfaceProbe` from the column reader
(`walk_surface`, below), cached for the session as the world was when it was
first read — no write of the Builder's updates it. `b.ground(x, z)` is where
a build stands: the height the session set where it shaped the column (a pad,
a road, paving, smoothing, a felled tree, or `b.set_ground(x, z, y)` from a
script that built it by hand), and otherwise the probe's `waterline`: the
ground under any snow, never a canopy, a torch or a flower standing on it,
and the water's surface over a lake — read the same off the game's maps or,
where a rebuild took them away, off a finished chunk's blocks.
`b.known_ground(x, z)` answers that without reading anything, None where the
session knows nothing; `b.forget_ground(x, z)` drops both the height and the
probe so the next read is fresh, and `b.forget_ground()` forgets every
column. `b.stand_below(x, z, y)` is the floor at or under `y` — a room under
a roof — read from the blocks as they are now and never cached. Where there
is no ground, both reads raise `NoSurface`, whose `.reason` says why
(`"ungenerated"`, `"partial"`, `"empty"`) and `.cell` where; a chunk that
cannot be read is corruption, a plain `NBTError`.

**Water is refused unless the call says what to do with it.** `level_pad`,
`road` and `pave` read the ground under their whole footprint before they
plan, and a column of water or an ice sheet — the probe's `wet` — refuses
the call before anything is written: one `Refused` naming the first and
how many, whose `.faults` are the wet columns' probes. `over_water="bridge"`
builds on the water's surface, where a heightmap's ground always put it,
and leaves the water under the build. `over_water="fill"` fills it from the
bed — a pad's ring wall and dirt, a road's or a floor's dirt, where the
water was — and refuses where the surface asked for lies under the
waterline, which would leave the water standing on the build, and where
an ice sheet has nothing under it to fill from: a lid over whatever is
below. Any other value is a `ValueError`. Ground the session shaped stands
as it was set, so water a script filled is ground; a height left on water
or an ice sheet still standing — the pond a felled branch hung over, a
`basin`, which sets every column's ground at its surface — is read under
itself and refused, bridged or filled like any other wet column. A fill
from the bed that starves the flowing water beside it is refused as
`grade`'s is (above), and so is a build bridged at the waterline or under
it, standing in the water a flow is fed by: `level_pad` and `road` take
`allow_dam=True`, and `pave`'s and `light_cells`' refusals point at
`grade`. `line_lamps` passes a post on water over unless
`over_water="bridge"` stands it on the water's surface, and refuses a
strip over water as `light_cells` does. `light_cells` reads the ground
under its bare `(x, z)` cells the same way and refuses water unless
bridged; it lays no floor, so it has nothing to fill, and `"fill"` is a
`ValueError` there. `villager`, `fence_rect` and `ornamental_tree` take
`y=`, the floor they stand on — a deck, an upper story — with the feet,
the posts or the trunk at `y + 1`, the convention `pave(y)` and
`level_pad(top_y)` keep.

**A plan that lets water out is refused, or sealed.** The water check a
writer runs over its whole plan before it writes is
`Builder._contain_plan(ops, *, what, seal=None, spill=())`, as
`_audit_plan` is the survival audit; `grade`, `level_pad` through it,
`road`, `basin`, `approach` and `extrude` run it, and take `seal=`, and
`furnish` runs it with none -- furniture keeps its own water in, and
clear of anybody else's. `spill` is world cells, from every writer that
takes one: an extrusion's `spill=`, and each furniture piece's own
`spill` cells placed with it. The plan's
cells laid over the world,
read as the writes will leave them (a placement into water taking the
water its rule takes, as `place_block` writes it), and `craft.contained`
run from every cell of water near them. Each `Leak` it finds -- a pond's
bank cut open, a source set beside a stale rim -- refuses the plan, one
`Refused` whose `.faults` are every leak in cell order, unless `seal=`
names a full block: then each leak's water is walled off where it stands,
a seal at its `source` (railway's way), and the seals come back for the
writer to write after its plan, audit and count. The plan with its seals
is checked again, since a seal can open a way of its own -- falling water
over a sealed cell turns to its sides -- and what still gets out is the
same refusal. Two leaks no seal mends, so either refuses the plan with
or without one: lava touching the water, and water running into a chunk
that is not there. Nor is water the plan writes itself sealed, since the
seal would go over the plan, and a seal replaces water alone -- the water,
or kelp, seagrass or a bubble column, which are water at every state --
so a leak whose water is held by something standing in it, a waterlogged
chest, stair or lichen, refuses the plan, naming it, rather than burying
it -- and a refusal without a seal says so of that water, rather than
offering one. A seal water can pass, enter or waterlog (a slab, leaves, a pane, a
door), one that does not stay a wall (sand, gravel or concrete powder,
which fall; ice and frosted ice, which melt; brittle ice, which breaks
under a step; a sponge, which soaks the water up), a `Mix` or a `Material`, and a block the game lacks are
refused before anything is read -- a railway's seal is held to the same
rule, leaves, a grate and a chest among what it now refuses -- and a
modded block, which `allow=` passes and the tables answer as a cube, is
taken at its word: one that says it is waterlogged is refused. The seals'
own cells are the caller's to audit and keep out of
keep-outs. `WATER_SOURCE_CONVERSION` is taken as
on, its default, as `contained` takes it.

**A villager's type is the game's for where it stands.** The game types a
villager by the biome at its feet when it first spawns
(`VillagerType.byBiome`) and takes the `VillagerData` type a save hands it
as final, so a villager written into the snow as `plains` stays one. So
`villager(profession, x, z, *, yaw=0.0, kind=None, y=None)` reads the
biome of the 4×4×4 cell its feet stand in — after the spot's own refusal,
the one `spawn` gives, so nothing is read over the world — and writes
`craft.biomes.villager_type(biome)`: desert in the badlands, snow on snowy
plains or in a grove, plains wherever the game's table names nothing, a
datapack's biome included. A cell that records no biome is an `NBTError`
rather than a guess. The game picks its biome through a seeded zoom
(`BiomeManager`), so within about two blocks of a biome border it may have
chosen the neighbor's type; `kind=` settles any doubt. An explicit `kind`
— `"snow"` or `"minecraft:snow"` — is written as given once it is one of
`craft.biomes.VILLAGER_KINDS`, and any other is an `NBTError` naming the
seven before anything is read, since the game would load it as plains.

**Cave air is air, to the writers and the readers alike.** What a builder
builds into without being told to cut through it, and what a rule read off
the world takes for nothing, is `AIR_BLOCKS`, the game's own `air` tag. So
a stair winds up a shaft through an old cave, a vault extrudes and lamps
hang through a room of cave air, a canopy grows into it; and a stair read
back out of a cave finds nothing in its gaps rather than furniture, and
reads the cave air in an unfinished level as missing treads rather than a
second material. Nor does a chain hang from a ceiling of it: the roof of a
cave is the stone above its air. What a builder clears, it writes as plain
`minecraft:air`.

**`clear_vegetation` fells whole trees, over the ground and nowhere else.**
Every tree block and plant over a column's ground goes, up to the top of
the column however tall the tree (`height=` caps it): its `WORLD_SURFACE`,
or its blocks where this session has built in the chunk, since no Builder
write moves a map. Where the ground is a tree -- the top log, which the
game's map stops at -- or a height a script set on a torch, a rail or a
carpet, the column is walked down to the block the game's
`MOTION_BLOCKING_NO_LEAVES` will land on once the tree is gone, clearing
the trunk on the way, and that is the column's ground from then on. A
waterlogged block leaves its water, as the game's own removal does.
Nothing below the ground is touched, so the hanging roots and glow
lichen under an overhang whose top is the ground, or in a cave, are left
while lichen on an open cliff face goes; and the first ledge or roof over
the ground stops the sweep, so what grows on top of it is left too, while
roots hanging from it into the column over a pad set beneath it go. A huge
fungus's shroomlights are left, since one is a lamp as well, and a felled
cap's ground can stop on one. A village's log walls are logs, and come
down with the trees: keep a village out of the rectangle.
`smooth_terrain` raises a column with what lies under its surface where
that is natural ground, and with dirt over cave air, an ore or a fluid. It
holds every column the probe finds wet, kelp at the waterline and a frozen
pond among them, and its report counts the columns it found no ground in
under `"absent"`, by reason.

**`pave` derives its lighting rather than guessing it.** An outdoor floor is
asked for two things — stay bare through winter, be safe to cross at night —
and each is a block light the game has a rule for, so `light_level` names
the one the light is for and has no default: `MELT_SNOW` (12) melts snow
lying on it, `NO_NEW_SNOW_OR_ICE` (10) lets none settle on a floor
`clear_above` has cleared, and `NO_SPAWNS` lets nothing spawn on it — 1, or
8 in the nether, read for the `Builder`'s dimension (see
[light levels](#light-levels-the-rules-a-lamp-is-for)). Any level 1 to 15 is
taken as well; leaving it out of `pave`, `light_cells`, `hang_lamps`,
`line_lamps` or a lit `shaft` is a `TypeError` naming the rules, before
anything is read (a `basin` given a `lamp=` and no level, or a level and
no lamp, is an `NBTError` saying it needs both), and
`pave(light=None)` needs none. A source set flush *in*
the floor loses one level reaching the air a walker stands in and one more
per block traveled, so across open ground a lamp of strength `L` holds
every cell within `L - light_level - 1` of it; the lattice is laid at
exactly that reach, phase-locked to world coordinates so two calls that
meet tile seamlessly, and each cell it leaves short, in row order, gets of
the lamps reaching it the one that reaches the most cells still short, ties
to the furthest -- so a road or a colonnade the lattice misses is lit at
the full reach, and a wide floor's margin along its edge rather than by a
row of lamps one per column. That is only the proposal. **Every cell is then checked
by the game's own flood** (`craft.light.plan_lights`, over the floor about
to be laid, the dirt under a filled cell and the cover the lights clear) —
the cell over each floor cell, where a walker's feet are — and patched
where the light falls short, so paving that runs behind a building, round
a pillar or over a bump in the ground gets the lamps the arithmetic said it
did not need. On open ground the two agree, and the lamps are where the
arithmetic put them.
Light already in the world is counted, read off the blocks: an earlier
call's lamps, or anybody's, are not doubled, and a lamp broken since is not
credited. A cell with a block standing in it holds no light and needs none
(`PaveResult.blocked`); one that stays dark wherever the lamps go — snow
left lying on it with `clear_above=False`, since a snow layer closes its
underside to the lamp below — is refused before anything is written, and a
refused floor draws nothing from `rng`. `PaveResult.patched` counts the
lamps off the lattice. `light_cells` lights cells that are already there the
same way: a bare `(x, z)` stands on its ground, and one over water or an
ice sheet is refused unless `over_water="bridge"` sets its light into the
water's surface. A lamp is credited with the light it keeps
(`durable_emission`): a lit redstone lamp, dark again at the next block
update with nothing to power it, is refused, and an unwaxed copper bulb
counts as the 4 it weathers down to.

**`line_lamps` lights a road from posts beside it.**
`line_lamps(points, *, post, lamp, light_level, side="both", width=3,
through=(), over_water=None)` walks its waypoints by `geometry.line`, as
`road()` does, so given a road's waypoints and `width` it follows that road
cell for cell, and its **strip** is the road's swath. Every cell over a
strip column — where a walker's feet are — clears `light_level` by the
game's flood, and the level has no default, as `pave`'s has none:
`NO_SPAWNS` keeps the road free of spawns. `post` is what the lamp stands
on, a block or blocks from the ground up, and `lamp` what stands on top;
both are required, since a lamp post is one build's look. `side` is
`"right"`, `"left"` or `"both"`, seen traveling from the first waypoint to
the last; each line cell offers a post on each of its sides, in the nearest
column off the strip square to the step the line takes there, by the
compass word nearest that step — `geometry.heading_of(dx, dz, ties="z")`,
named at the call, so a road heading south-east has its right side west
and its left side east (along a diagonal run either tie offers the same
columns, so the tie shows where the run starts and stops). The strip runs
past each end of the line by half its width, and the line is walked on
that far, so the strip's ends offer posts beside them too and the middle
of a road's end is lit from beside the road, never by a post across it.
A place is passed over, never written, in a pad or a reservation not in
`through`, on water unless `over_water="bridge"`, with no ground, where
anything but air (or a flower, grass or snow at its foot) stands in its
cells, past the top of the world, or where the worksite's guard would
refuse it; no post ever stands in the strip. The
posts are chosen as `pave` chooses lamps: straight-line arithmetic proposes
them — the first cell no post reaches gets the one that reaches the most of
the strip after it, alternating sides on a tie — and `plan_lights` checks
every cell and patches the inside of a bend, the far side of a wall. Light
already there is counted, so a lit road gets no posts; a strip its posts
cannot light is refused with the dark cells as `.faults`. The plan is
audited for what the game will not keep before it is written
(`_audit_plan`): a standing lantern needs the block under it sturdy at
the middle of its top (`LanternBlock.canSurvive`), which a wall or a fence
is, so one on a bottom slab, or `lantern[hanging=true]` on a post, is
refused. Returns a `LineLampsResult`:
`posts` (each post's foot, in write order), `cells`, `patched`, `blocked`,
`passed_over` and `light_level`.

**`road(lanterns=True)` was removed.** It is a `TypeError` naming
`line_lamps`, raised before anything else about the call is checked, read,
written or drawn; `lanterns=False`, the default, is still taken, so the
calls that turned the old post off read as they did. That post — a
cobblestone wall and a lantern every twelve cells, a block off the
swath's +x, +z corner — was one build's look placed by a rule that does
not survive a network: the next road beside it carved it away, and the
road's own swath paved over it or stood it on the paving wherever the road
ran toward +x and +z, or toward -x and -z, at once. Light a road with
`line_lamps`, given its `RoadResult`'s `points` and `width`.

### Basins: water held where it is put

```python
from heaton_voxel.craft import NO_NEW_SNOW_OR_ICE, SHORE_SLOPE, geometry

w = b.basin(geometry.disc(9, center=(px, pz)), 62, floor="minecraft:sand",
            lining="minecraft:stone")    # 0.75 deep per block from the shore
b.basin(lake, 60, floor="minecraft:sand", depth=bands)   # the park's three bands
b.basin((x0, z0, x1, z1), 64, floor=STONE, depth=1,      # a trough, walled
        rim="minecraft:stone_bricks")                    # where its bank is open
b.basin(pond, 62, floor="minecraft:sand", lining="minecraft:stone",
        lamp="minecraft:sea_lantern", light_level=NO_NEW_SNOW_OR_ICE)
w.floor, w.water, w.cut, w.raised, w.lined, w.rim, w.sealed, w.light, w.lids
w.melting
```

`basin(outline, surface, *, floor, depth=None, slope=SHORE_SLOPE,
max_depth=None, lining=None, rim=None, light_level=None, lamp=None,
seal=None, allow_dam=False, overwrite=False, through=())` lays a body of
water over `outline` -- a rectangle `(x0, z0, x1, z1)` or any `(x, z)`
columns, planned and written in `(z, x)` order as a grade's are -- with
its top cell at `surface`, every cell of it a source, on a `floor` set in
each column at `surface - depth`. What stood over the surface -- the ground
a cut went through and the flower or snow on it, a tall plant's upper half
with its lower one, the water of a pond the basin lowers with the lily pad
lying on it, and a snow layer on a sheet it turns to water (frosted or
blue ice: the game keeps none on ice or packed ice, its
`cannot_support_snow_layer`) -- is cleared to air, and the session learns each
column's ground at the surface, which is water: every ground writer after
it reads the column as water, and refuses, bridges or fills it.

**The depth is the distance to the shore.** Left out, a column `d` from the
nearest column outside the outline (`craft.field.distance_to_edge`) is
`max(1, round(slope * d))` deep: the nearest whole depth to the slope's
cone, never more than half a block past it, never less than one. The field
moves by at most one between side neighbors, so at any slope up to 1 no two
neighbors' floors are more than a block apart -- the deepest bed with no
cliff in it, which is how the big lake was re-cut -- and a slope that is
not a number over 0 and at most 1 is an `NBTError`. `SHORE_SLOPE` is that
lake's 0.75 (see the defaults table). `depth` may instead be a whole number
(a tank), a mapping of every column to its depth (columns it names outside
the outline are not read; one it leaves out, or a depth under one, is an
`NBTError`), or a callable of the distance; `max_depth` caps whichever it
is. Given `tools/park/park_plan.py`'s own `depth_map`, a basin puts every
one of the park lake's 499 beds where `build_park.py` laid it by hand --
103, 244 and 152 columns one, two and three deep, `tests/test_basin.py`
holds it so.

**A floor over a hole is a lid.** Each column is read before anything is
planned, the ground it stands on or, under water, the bed (`_stand`). A
floor more than a block over that ground is built up to with `lining`; a
floor on it or under it whose cell below holds nothing up -- what the
game's `FallingBlock.isFree` lets a falling block through, its
`replaceable` tag: any air, water, lava, a bubble column, fire, a snow
layer, grass, a vine, hanging roots, leaf litter, a light block -- or is
ice, which the basin's own lamps could melt, or is sand or gravel standing
on such a hole, which the game drops first and the floor after it, gets one
course of `lining` in that cell, enough to hold a gravity block up. Kelp
holds water and holds sand up, and is no hole. Without `lining` either is
refused, one `Refused` naming every such column -- once the chunks and
heights the plan reaches are known to be there, so a floor under the
world's floor is refused as past the world, not as a lid. `floor`,
`lining` and `rim` are each a block, a `Material` (its block) or a `Mix`,
picked at every cell it lands in. Every cell the basin writes over must
hold what nobody built -- air, ground cover, natural ground, an ore, a
tree, water, lava, kelp, freeze ice, a lily pad -- or the very block the
basin writes there, or is named in one refusal unless `overwrite=True`: a
wall, a rail, a sea pickle somebody set as a lamp, a modded block.

**Then the water, before anything is written.** Water the basin takes out
-- a pond lowered, or filled under a raised floor -- that a flow beside it
was fed by is refused, naming every cell starved (`craft.starved`),
unless `allow_dam=True`. A
cell the new water would run, fall or waterlog into (`craft.contained`) --
a gap in the bank, a cave beside the shore, lava -- is refused, naming
each `Leak`, unless `rim` walls it: the rim goes into every cell beside the
outline the basin's own water would enter that holds air, ground cover, a
snow layer or lava, and never over a rail, a torch or anything built,
which stays a leak. The rim is held before anything is read to being a
wall to water -- whole on every face, nothing water can enter, and not ice
or a sponge -- while a rim that falls, sand on a bank, is left to the
survival audit, which keeps sand on firm ground. Water the basin lets in
from elsewhere -- a river beside a cut lower than its waterline -- is not
the rim's: it is refused unless `seal=` walls it off where it stands, and
a seal that takes the feed of a flow below it is refused for its starve
until `allow_dam=True`. The rim and the seals are refused inside a
keep-out not named in `through=`; the outline is the caller's. Last, what
the plan leaves the game will not keep -- a torch on a bank the cut took,
sand lining over a cave -- is refused (`_audit_plan`). Cutting a body of
water in two is not refused: the caller drew the outline.

**A lit basin keeps the ice near it frozen.** `light_level` and `lamp` go
together -- one without the other is an `NBTError` -- and the lamp is one
block, checked before the ground is read (`_light_budget`): a full block
set flush into the floor (a sea lantern, glowstone, a froglight), or a
block that holds water, set in the lowest cell of water over the floor
(four sea pickles, as the frozen lake was lit; in water one deep that is
the surface itself). The lamps are placed by the game's flood
(`plan_lights`) so every surface cell reaches the level --
`NO_NEW_SNOW_OR_ICE` keeps the water open all winter -- and every
`minecraft:ice` cell over air the plan leaves standing within the lamps'
reach (found with `find_blocks`, and kept where it is no further by the
taxicab bound from some place a lamp could go than `L - 11`, since a lamp
of light `L` can pass 10 nowhere else) is held at 10 or under, since ice
melts at 11 into whatever room it roofs: "Ice over air is a lid"
(CLAUDE.md), here as `at_most`. A lid the world already lights past 10
-- a glowstone beside it -- and still would with the basin laid, its lamps
left out, melts whatever the lamps do: it is not held, nor refused on,
and `BasinResult.melting` names it. One the basin darkens, lit by lava it
fills with water, is held like any other. Given a cluster of four pickles
in every one of the frozen lake's 6,614 surface columns (JeffWorld,
read-only, 2026-10-22), the finder names every one of the 95 lids
`water_body` finds on the lake within its box, and 13 more in the canal
just past it, which `within=` had clipped. (Not the 71 the pickle plan
counted on 2026-09-21, which CLAUDE.md records: 47 of those are lids
still, the rest thawed onto water since, and 48 of the 95 lie in water the
plan's mask left out.) A lid one block off a pond's shore, which the
lantern the lattice would put at the corner lights to 13, gets the lamps
moved; a trough with a lid two off its side has nowhere to put a lamp that
the taxicab bound clears, and is refused, naming its dark cells and the
lids, with nothing written. No lamp ever lights a lid past 10, since every
place one could is held back; a basin whose own floor, lining or rim --
glowstone laid beside a lid -- or whose cut lets the world's light through
would, is refused as "basin would melt the ice near its water".
`BasinResult.light` is the `LightPlan`, `lids` the lids it held, and
`melting` the ones it found melting already.

The order is fixed and nothing is written or drawn before the last: the
arguments; the lamp's light; every block by name; the ground; the chunks
and heights the plan reaches (`_reach`, the write's own refusal word for
word); its lining; what it writes over; the starve check; the rim and
its keep-outs; the lamps; the water (`_contain_plan`, then the seals'
keep-outs and their starve); the survival audit; and the write -- each
column bottom up, lining, floor, water and air, then the rim, then the
seals. `WATER_SOURCE_CONVERSION` is taken as on, as the water check takes
it.
`BasinResult` holds `floor` (`{(x, z): y}` in `(z, x)` order), `water`
(cells of water written), `cut` and `raised` (columns dug into the ground
and built up from it), `lined` and `rim` (cells), `sealed`, `light`,
`lids` and `melting`.

**A moat poured from the top is falling water, and a basin lays sources.**
The walled city's moat in JeffWorld is eleven or twelve blocks of falling
water (`level=8`) under one skin of sources, poured in from above: not
`still`, and no bubble column can stand in it, since
`BubbleColumnBlock.canOccupy` takes a liquid block only where its fluid is
a source (javap, 26.3) -- a magma block on its bed raises a column only as
far as the water over it is a source. No writer that checks its water
lays that shape -- a source written over air falls, and `contained` names
it a `"falls"` leak -- though `set` and `fill` still write what they are
told. A basin writes every cell of its water as a source, up from a floor,
so a moat laid as one is still from bed to surface.

### Planting at scale

```python
from heaton_voxel.craft import Mix, Tree, geometry

grove = b.scatter(geometry.disc(20, center=(gx, gz)), Tree("oak"),
                  spacing=6, seed=3)                # a wood, spaced
b.scatter(lawn, [("minecraft:poppy", 3), ("minecraft:dandelion", 2),
                 ("minecraft:lilac", 1)],
          clump=4, cover=0.3, apart_from=grove.columns)   # flowers in clumps
b.scatter(shore, "minecraft:sugar_cane", density=0.2)     # where water is beside
b.scatter(field, "minecraft:mossy_cobblestone", spacing=9)  # boulders
b.scatter(bed, Mix([("minecraft:poppy", 2), ("minecraft:cornflower", 1)],
                   clump=2), overwrite=True)   # over the grass tufts there
grove.planted, grove.columns, grove.kinds         # what each call returns:
grove.skipped, grove.thinned, grove.crowded      # a ScatterResult
```

`scatter(area, things, *, density=1.0, spacing=1, clump=1, cover=1.0,
seed=0, on=None, avoid=(), apart_from=(), through=(), overwrite=False)`
plants over `area` -- a rectangle `(x0, z0, x1, z1)` or any `(x, z)`
columns, taken once each and in `(z, x)` order whatever order they come in
-- what the park was planted with by hand: woods, meadows, flower clumps
and an understory (`tools/park/build_park.py`). `things` is one block, one
`Tree`, a `Mix` of blocks (picked at `(x, 0, z)`, its own seed and clump
drawing its picture), or `(thing, weight)` pairs of blocks and Trees.
`Tree(kind, *, leaves=None)` is `ornamental_tree`'s tree as a value: a
wood, required, and its trunk four or five logs under a persistent canopy,
`leaves=` naming one where the wood's name does not; the two nether woods
are refused as the Tree is made, since a fungus grows on nylium, a footing
craft holds nothing to (`ornamental_tree` still plants one where it is
told). Two Trees that grow one tree are equal and plant one grove: the
wood's own leaves named outright are the wood's own, so `Tree("oak",
leaves="minecraft:oak_leaves[persistent=true]")` is `Tree("oak")`.

**Keyed, not drawn.** Every die is `craft.noise.cell_hash` at the column,
`y = 0`, keyed on `seed` folded with a CRC of the things and their weights
(written as a `Mix` writes its entries), each roll under its own salt:
`density`, a share of the columns over 0 and at most 1, rolled per column;
`cover`, the same, rolled per `noise.patch` of about `clump` columns (1 to
`noise.MAX_PATCH`), so `clump=4, cover=0.3` plants three patches in ten
whole -- the park's seventy clumps, one flower each -- and from a list one
kind is picked per patch too, in proportion to the weights, by a Mix's own
arithmetic. Nothing is drawn from the session's `rng`, so a call that
draws from it -- a list-mix road, an `ornamental_tree` -- moves no
planting after it, the same area, things and seed roll the same dice in
any session and in any order the area comes in, and regrading the ground
under a planting does not re-roll it. Where the dice land is read, though:
the same call over the same world, session ground, keep-outs, paths,
flight claims and guard plants the same columns and writes the same bytes,
and an earlier call that writes, paves, reserves or plants where it plants
changes what it plants -- two scatters over one lawn plant differently in
the two orders.

**Only what craft holds to the game's rule, on the soil that rule names.**
Before a column is read, every thing is checked by name: a block the game
lacks is the call's `IllegalBlock`, and a thing is planted only if
`craft.survey.unsupported` holds it to what keeps it -- a flower, a tuft of
grass or a fern, a sapling, a berry bush, petals or one of the six tall
plants on the `supports_vegetation` tag; an azalea on `supports_azalea`; a
dead bush on `supports_dry_vegetation`; sugar cane on
`supports_sugar_cane`, with water (`holds_water`) or frosted ice beside
its block; a `Tree` on its sapling's soil, `supports_vegetation`; and a
block the game has that is sturdy on all six faces, that the survival
audit asks nothing of and that does not melt -- a boulder of mossy
cobblestone, a pumpkin, packed ice -- on anything. Ice, frosted ice and
snow layers are refused as boulders: ice turns into a water source on the
lawn at block light 11, frosted ice by daylight, a snow layer goes at 12
(`IceBlock`, `FrostedIceBlock`, `SnowLayerBlock`, 26.3). That is all a
boulder is held to: copper still weathers and a coral block dies out of
water, and a block that carries a block entity is written as its state
alone, as every Builder writer writes one. The tables are survey's, held
there to the tags vendored from the jar. Survey holds a crop, a stem and
bamboo to their own tags too (below, under "Will the game keep it?"), in a
table the survival audit alone reads: `scatter` plants none of them, as
before.
Anything else -- a cactus, bamboo or a bamboo shoot, a mushroom, a lily
pad, a pitcher plant, dry grass, sand, a chest, a modded plant under
`allow=` -- is an `NBTError` naming it, as is a `Tree` with `spacing`
under 3: a canopy reaches two columns out, and a trunk at Euclidean
distance 3 or more is outside every other canopy. Planting by guess is how
ten of TestWorld (2)'s Roman garden flowers stand on its gravel paths
(read 2026-10-22): gravel is natural ground, and no flower's soil.

**Where nothing is planted.** Each column is passed over, never written,
and counted in `ScatterResult.skipped` under its reason, in this order:
`"avoided"` (in `avoid`); `"paved"` (a path this session laid -- a `road`'s
swath, a `pave`'s floor, recorded once written -- since a lane's coarse
dirt, a sixth of `LANE_MIX`, is soil to a poppy; a path laid in an earlier
session goes in `avoid`); `"keep-out"` (a pad or a reservation not named in
`through`) -- each of those three for a tree wherever a column its
canopy reaches is, the twenty round its trunk, since leaves hung over a
road's edge are a hedge across it; then, the dice passed, its ground read
(`probe`, or the height the session gave it): `"no ground"` (a chunk not
generated or not finished, or nothing to stand on), `"water"` (water or an
ice sheet), `"wrong ground"` (a ground block `on` refuses -- a predicate on
its id, `is_natural_ground` unless given), `"off its soil"` and `"dry cane"` (the
thing picked there will not keep on it), `"occupied"` (its cells -- a
plant's one or two, a tree's trunk -- hold anything but air; with
`overwrite=True` ground cover there, lying snow included, is replaced and
the other half of a two-block plant cleared with it, unless something
fragile stands on what it takes, a stack of cane on its foot);
`"claimed"` (a cell it could fill, a tree's whole canopy among them, is a
tread or the head room of a `flight` or an `approach` this session built:
nothing goes there, a leaf no more than a stone, as `shell` and `furnish`
hold);
`"cannot be written"` (its cells, a tree's whole canopy box, reach an
unfinished chunk or past the world) and `"refused by worksite"` (the
Builder's guard refuses them: a file the snapshot does not hold, a
protected zone). A chunk that cannot be read is corruption and raises.

**Spaced by dart throwing.** The columns left are taken in an order keyed
on the cell -- its roll under its own salt, then `z`, then `x`, a total
order -- and each is kept unless a planting kept before it, or a column of
`apart_from` (an earlier call's `ScatterResult.columns`), stands closer
than `spacing`, `dx² + dz² < spacing²`: random sequential adsorption, so
the planting is maximal -- every column passed over for the spacing is
within it of a planting, counted in `crowded` -- and depends on nothing
but the inputs. Whether a column's cells can be written, and whether a
worksite admits them, is asked only of one nobody crowds out, and one that
cannot be written crowds out nobody.

**One plan, audited.** The plantings are written in `(z, x)` order: a
block set in the cell over its ground, a tall plant placed whole, a tree
as `ornamental_tree` grows one, its trunk height a die of its own and its
canopy filling only the cells that hold nothing -- the world's, or a
planting's before it, so a leaf two trees could both grow is the first's,
exactly `ornamental_tree` at each in that order. Under a grass block,
podzol or mycelium the ground's `snowy` flag is written as the block now
on it sets it, as the game's block update would (`SnowyBlock.updateShape`):
cleared where a planting took a snow layer's place, set under a snow block
boulder. The whole plan goes through the survival audit (`_audit_plan`)
before anything is written --
a boulder `on` let stand on a chest is refused there, since a chest under
a conductor will not open -- and a call that would plant nothing is
refused, naming how many columns each reason passed over. `ScatterResult`
holds `planted` (the cell each planting stands in, the cell over its
ground, in write order), `columns` (the same as `(x, z)`), `kinds` (a
count by the block's state text or the Tree's, `"tree:oak"`), `skipped`
(each reason that passed a column over, with the columns, `(z, x)`),
`thinned` (columns the dice passed over) and `crowded`.

### Approaches: steps and ramps on the ground

```python
from heaton_voxel.craft import Material

a = b.approach((px, 61, pz), (px, 64, pz - 6), kind="steps",
               material="minecraft:stone_bricks", width=3)   # a plaza to a bank
b.approach((dx, dz + 5), (dx, 64, dz), kind="ramp",          # a column's ground
           material=Material("minecraft:cut_sandstone"),     # to a doorstep
           fill="minecraft:sandstone")
b.approach(shore, jetty, kind="steps", material="minecraft:oak_planks",
           over_water="bridge")
b.approach(lawn, bank, kind="steps", material="minecraft:stone_bricks",
           seal="minecraft:cobblestone")    # a cut beside a pond, walled off
a.start, a.end, a.heading, a.kind, a.profile, a.columns
a.treads, a.slabs, a.blocks, a.filled, a.cut, a.sealed
```

`approach(start, end, *, kind, material, width=1, fill=None,
over_water=None, seal=None, through=(), overwrite=False, walk=True)` lays
the run between two places a walker must get between -- a plaza and the
bank above it, a road and a doorstep -- cut and filled out of the ground,
and walks it both ways **without a jump** before anything is written.
`start` and `end` are each the block stood on there, `(x, y, z)` (for a
door, the block under its lower half; for a pad, its edge cell), or a
column `(x, z)` standing on its `ground` -- the height this session gave
it, or its probe's -- refused where that is water or an ice sheet. Neither
end is written. They lie on one line along x or z with at least a row
between them -- a diagonal, adjacent ends and anything but those two forms
are an `NBTError`, a dogleg being two approaches to a landing the caller
lays -- and the run is the cells between, `width` columns across each row
(a whole number, rounded up to odd and centered, as a road's is).

`kind` is required: `"steps"` lays a stair of the material's wherever a row
rises and its block where it does not; `"ramp"` climbs half a block a row,
a bottom slab and then a block. `material` is required too, a `Material`
or any block of the family; a form the kind needs and the family lacks is
its `IllegalBlock`, and a `Mix` a `TypeError`, before anything is read.
`fill`, what goes under the surface where the ground is lower, is a block,
a `Material` (its block) or a `Mix`, the material's block when left out
(see the defaults table: the park built its gates up in stone bricks).

**A whole-block step is a jump.** The park's gates (`tools/park/build_park.py`,
`approach`) were made walkable by lifting or cutting each column until no
step was more than a block -- 61, 62, 63 through JeffWorld's north gate,
read 2026-10-22 -- and a block's top is a whole block up, where a walker
rises 0.6 unbidden: from the park's edge at (-9, 61, 172), a walk that may
not jump reaches 8 cells, the edge row and one beside the gate, and one that
may reaches the road at z=168. An approach's profile is one level per row from
side to side (the park's south gate, cut column by column, reads 62, 61,
60, 59 down one column and 62, 63, 63, 63 down the next), monotone from
the low end up, rising at most a level a row as steps or half a block as a
ramp, with its last row flush with the high end -- a tread one under a
full-block end is a jump onto it, `StraightStair`'s "last tread flush with
the exit floor" -- or, for a ramp, its slab half a block under. Where the
low end has something a body cannot pass three over it with room under it
(a door's lintel), the first row is held level with the end, since a walker
stepping down onto it from a row a level higher has their head in that
cell (`HEAD_ROOM`). Of those profiles the one that cuts and fills least --
the cells it changes between holding something and holding nothing, which
over open ground is `sum |level - ground|` -- is laid, and of those the one
that rises latest: the lowest row by row, a total order. Where there is
none it is refused, saying why: too steep (`n` rows climb at most `n`
blocks as steps and `(n + 1) // 2` as a ramp), the lintel, or a waterline
above what the ends let a row stand at. With as many rows as blocks to
climb, the treads are a `StraightStair`'s from the low end's next row,
cell for cell, and run beside the park's own approach over a bank two
blocks over its lawn, the profile, the cut and the fill are the park's --
only the surface differs, a stair where the park left a whole block to
jump (`tests/test_approach.py`).

**The ground.** Every column is read (`_stand`), and one with no ground
raises `NoSurface`. Water and ice are refused unless `over_water` says
what to do (`_build_base`): `"bridge"` lays the row at the waterline or
over it, on the water; `"fill"` fills it from the bed, refused where that
starves flowing water and pointed at `grade(drain=True, allow_dam=True)`.
Each column is filled from its ground up to its surface, the surface laid,
and cut to air over it: a row cut into a bank, solid up to its ground, is
cut open to the sky, up to the cell over the ground -- a flower, the snow,
a tall plant's upper half with its lower -- and every row to at least
`HEAD_ROOM` over its surface. **An overhang is not the ground**: under a
ledge, a tunnel's roof or a cave's ceiling the column reader stands the
column on the overhang's top, so a column with a hollow between the row
and that top is cut only to the head room (and the cover standing on the
top of that cut), the overhang left standing, and a surface laid into the
hollow is filled under, down to what holds it. A level run into a tunnel
bored through a hill fifteen high cuts nothing over the bore, and a run
under a ledge eight over the lawn stays on the lawn and rises late, where
counting the ledge's top as the ground climbed toward it on a causeway
and sliced the ledge through (`tests/test_approach.py`).

**Before anything is written**, each refusing the whole call: the
arguments and every block by name; the keep-outs, a pad or a reservation
the run crosses unless named in `through`; the ground; the profile; the
water and ice under the run; the chunks and heights the plan reaches;
lava -- a plan cell holding it, or one the plan opens beside lava or under
it, air or anything the fluids wash away where it held what kept the lava
out -- which no flag passes and no seal mends, since `_contain_plan`
follows water and lava runs all the same; what it writes over -- air,
ground cover, natural ground, an ore or a tree it takes
(`build._common._takes`, the occupancy rule basin, approach and extrude
share),
and the water and ice of the columns `over_water` bridges or fills; water
or ice in a column whose ground is dry, a spring in the bank, which no
flag speaks for; and anything else, a fence, an eave, a wall, a path, is
refused, every cell named, unless
`overwrite=True` (an eave over the run is somebody's, and the alternative
is `level_pad`'s cut-anything, which would cut one over a door); the cells
a `flight` or another approach this session built claims, which no
`overwrite` passes; a cut that would open a pond's bank to the air
(`_contain_plan`, each `Leak` named) unless `seal=` walls the water off
where it stands -- the seals checked against the keep-outs and the starve
check, as a causeway laid at the waterline is; the survival audit, a torch
on the bank the cut takes or sand over a hole; and, unless `walk=False`,
the round trip, `reachable(..., allow_jump=False)` from `start` over the
run's own columns and its ends and nothing beside them -- so the way back
down is the approach's own, not a drop off its side onto the lawn --
refused unless `end` and every surface cell are reached and walked home
from. A body of water a filled approach cuts in two is not checked: the
split check is a road's.

Then the plan is written, row by row from `start`, each column bottom up,
the seals after. The session learns each column's ground at its surface;
the surface cells and the `HEAD_ROOM` over them join the flights' claims
(`_claimed`), so a later flight or approach, a shell, a piece of furniture
or a planting is refused there or passes it over, the refusal saying whose
claim it is; and the run is a path the session paved, which `scatter` plants
nothing on. Nothing is drawn from `rng`. `ApproachResult` holds `start` and
`end` (the cells stood on), `heading` (the way it climbs, which its stairs
face -- from `start` to `end` where they stand level), `kind`, `profile`
(one `(level, "stairs" | "slab" | "block")` per row, `start` to `end`),
`columns` (the run in write order), and counts: `treads`, `slabs` and
`blocks` (surface cells), `filled` (under the surface), `cut` (cells that
held something and were cut to air) and `sealed`.

### A component through a frame, and a schematic stamped whole

A gatehouse, a stall or a window bay is designed once, facing one way, and
built facing every way the plan needs. `b.framed(frame)` is the session
seen through a `craft.geometry.Frame`: a `Framed` view whose `set(across,
up, out, block)`, `place(...)` and `fill(corner1, corner2, block)` take the
component's own cells and states, designed facing the identity (out is
+z, south), and whose `get(across, up, out)` reads a block back in the
frame's terms (`frame.unstate`). The frame turns each cell and state
together, and the Builder writes the result through its own `_commit`, one
op per call, so a framed write is byte for byte the write made by hand at
`frame.cell(...)` with `frame.state(...)`: the same journal (world cells),
stage, `rng`, guard and `finish()`. One thing more is turned: a property
the state leaves unsaid is at its default -- a bare `minecraft:oak_stairs`
faces north, a bare `minecraft:wall_torch` hangs on the block to its south,
a door that names no hinge is hinged left -- and `Frame.state`, like a
schematic's turn, turns only what a state carries. A framed write turns the
defaults too and writes each one the turn moved, and only those: through a
frame facing west the bare stair is `oak_stairs[facing=east]`, mirrored the
door gains `hinge=right` on both halves, a bare fence or log stays bare,
and a `waterlogged` left unsaid stays unsaid, so a placement into a water
source still waterlogs. `get` reads a bare state back the same way. Its
checks come in the Builder's order: the block as the caller wrote it
(`IllegalBlock` names the state unturned), then the turn (a state with a
direction the schematic vocabulary does not cover, a modded one under
`allow=`, is `craft.Refused` in any frame that turns, naming the state and
the frame), then the chunks, heights and guard over the world cells, each
of those refusals opened by the local cell and the frame. A `Mix` is
picked at the **world** cell and the pick then turned, so four turned
copies of a component lay the same stones, each facing its own way -- the
field is the Mix's, and turning its entries into another Mix would be
another field. A list mix a writer draws from the `rng` is turned entry by
entry and drawn as it would be. A view holds nothing of its own; frames
compose through `Frame.within` (`b.framed(inner.within(outer))`), and a
non-Frame is an `NBTError`.

```python
from heaton_voxel.craft import Frame

for facing in ("south", "west", "north", "east"):      # four gatehouses
    gate = b.framed(Frame(ring_cell[facing], facing))
    gate.fill((0, 0, 0), (4, 5, 0), Mix([("minecraft:stone_bricks", 3),
                                          ("minecraft:mossy_stone_bricks", 1)]))
    gate.place(2, 1, 0, "minecraft:oak_door[facing=north,half=lower]")
```

`b.stamp(schematic, at, *, rotate=0, mirror=None, paste_air=True,
entities=True)` pastes a `Schematic` or a `.schem` path with its origin at
`at`, its stored offset honored as `//paste` honors it. `mirror` (`"x"`
swaps east and west, `"z"` north and south) and then `rotate` (a multiple
of 90, clockwise from above) turn it about that origin as `import_schem`'s
`flip=` and `rotate=` do. Its cells, counted from its origin, land where
`Frame(at, turn("south", rotate // 90), mirrored=True)` puts them with
`mirror="x"`, turned as that frame turns them -- with `"z"` the same a half
turn further, and with `None` unmirrored. Like `import_schem`, a stamp
turns the properties each state carries, so one the schematic stores bare
keeps its defaults' facing; a schematic the game writes, or one exported
from a 26.3 chunk, carries every property. It is written by the lower
tier's paste, so it encodes exactly what `save.import_schem(schematic, at,
rotate=, flip=, relight=False, keep_loaded=True)` encodes, block entities
and entities (with fresh identities) included -- and before that paste,
every Builder check runs over it: every state it writes is one the game
has (`IllegalBlock`, a 1.20 file's `minecraft:chain` named with
`minecraft:iron_chain`); a stamp that turns turns every state it writes
(`Refused` otherwise); its whole box -- air too, even with
`paste_air=False` -- and the cell each entity lands in are in generated,
finished chunks inside the world; and a worksite's guard admits the box as
a block write and each entity as a spawn. A schematic made by a newer
Minecraft than `level.dat` is an `NBTError`, as the lower tier's paste
refuses it, and so are bad arguments (a `"y"` mirror among them: flip the
`Schematic` itself), before anything is read. Biomes are never written,
and nothing is relit until `finish()`, which settles a stamp as it settles
any write. The journal holds the box, counted as the blocks pasted, when
the paste wrote all of it -- `paste_air` on and no `structure_void` in it --
and otherwise each cell written, never a void and with `paste_air=False`
never an air, so a paste of voids that only carries entities journals
nothing and `finish()` settles no chunk for it; `entities_added` counts the
entities; the result is the lower tier's `SchemImportResult`.

**A block entity or an entity does not cross a DataVersion.** The game
reads a stored block entity and a stored entity by the DataVersion of the
chunk holding it, and data-fixes it from there, so one saved by another
version is misread and nothing here can convert it. A stamp is refused,
naming each, for every block entity it would write into a terrain chunk
whose DataVersion is not the schematic's -- whatever `entities=` says,
since a block entity is not an entity -- and, unless `entities=False`, for
every entity whose entity chunk (the one already stored there, or the one
the paste would make at `level.dat`'s version) is not at the schematic's.
`entities=False` leaves the entities out, written and checked not at all.
Blocks themselves are never refused for it: each chunk keeps its own palette
codec, and legality covers the states. Entity storage that cannot be read
is a plain `NBTError`.

**Only a paste clears stale block entities.** A stamp removes the block
entities its paste overwrites, inside its own box, as the lower tier's
paste does: stone stamped over a chest takes the chest's inventory with
it. `Builder.machine`, which writes one paste a chunk, clears the same way
under every cell it writes, and leaves the cells of its voids as they are.
`Builder.set`, `fill` and `place` -- and the lower tier's `set_block`,
`fill` and `place_block` under them -- write states only, and leave a
block entity where the block that owned it was; a per-cell
`save.set_block_entity` is a separate, twinned item still to come.

### Winding stairs and the shafts they go in

A spiral stair is one rule plus a phase, and `SpiralStair` holds them apart
from the blocks so a stair can be *continued* — read one out of the world
and the same object writes the rest of it, in the same hand, on the same
phase, out of the same materials:

```python
from heaton_voxel import craft
from heaton_voxel.craft import NO_SPAWNS, Builder, SpiralStair

b = Builder(save)
b.shaft((x, z), 64, 131, radius=1,           # hollow, line and light it;
        wall="minecraft:stone_bricks",       # carve three levels past the
        light="minecraft:glowstone",         # top step, for headroom
        light_level=NO_SPAWNS)
b.spiral_stair((x, z), 64, 128)              # a fresh oak stair
craft.spawnable(save, (x - 1, 64, z - 1),    # the stair shades what the
                (x + 1, 128, z + 1))         # shaft's light was planned for

spiral = SpiralStair.read(save, (x, z))      # or continue one that exists
print(spiral, spiral.found, spiral.unfinished)
b.spiral_stair(spiral, None, 318)            # None = pick up where it stopped
```

Every level is a 2×2 quadrant of the 3×3 shaft — newel at the center, a
stair in the corner you step off, treads on the other two — and the
quadrant turns 90° per level, so the period is four. Two properties fall
out of that rule and are worth knowing: the tread you land on coming down —
the diagonal beside each step — gets **`HEAD_ROOM` clear blocks above it**,
because its column is not filled again until four levels up, while the step
gets two and then the tread the stair turns onto three levels higher, which
is no ceiling, since a step is entered level from the tread beside it and
never from above; and every step lands on a tread the level below already
put there, because one level's tread is the next one's footing.

| call | does |
| --- | --- |
| `SpiralStair(center, *, turn, start, start_y, stair, tread, newel)` | a fresh rule; `turn` is `"clockwise"`/`"counterclockwise"` **as you ascend**, `start`/`start_y` fix the phase |
| `SpiralStair.read(save, center, *, low, high, tread, newel)` | lift the rule off a stair that exists, and **refuse if it does not reproduce it** |
| `.cell(y)` / `.facing(y)` / `.level(y)` / `.walkway(y)` / `.interior` | the geometry: where the step is, which way it faces, the whole level, the two columns you stand on, the nine columns of shaft |
| `.tread_cells(y)` / `.support_cells(y)` / `.claimed(y)` / `.clear(y, columns)` | the walkway, what the level above stands on (the next step's footing and the newel), and what the stair owns — the whole shaft, at every level, since every gap is the head room of a tread below it |
| `.verify(save, y0, y1, *, missing_ok=False)` | every level that is not what the rule says, as readable complaints |
| `.found` / `.unfinished` | the run `read` lifted this from, and which of its levels were never finished |
| `Builder.spiral_stair(spiral, y0, y1, *, newel, overwrite, headroom)` | build it; `y0=None` continues a stair that was read |
| `Builder.shaft(center, y0, y1, *, radius, wall, hollow, light, light_side, light_level, every)` | hollow, line and light the shaft it goes in |

**`read` verifies before it is trusted.** Continuing a stair means writing
hundreds of blocks from a rule inferred out of a handful, and a misread
rule prints itself all the way up the tower before anybody sees it — so
`read` replays what it derived over every level it found and refuses on the
first disagreement, naming it. It also refuses a run with a gap (a landing,
a second stair, or a mistake — say which segment you mean with `low`/`high`)
and a single step (which cannot say which way it turns). An **unfinished**
top level is expected rather than an error: a stair placed with its treads
not yet is where a hand-built run always stops, so it lands in `.unfinished`
and `y0=None` picks up *inside* it instead of stepping past the hole.

**`spiral_stair` refuses twice, before writing anything.** Something already
in the shaft stops the call by name (carve first with `shaft`, or pass
`overwrite=True`); and any column of the walkway without `HEAD_ROOM` clear
blocks above it stops it too — three, for the reason a switchback's are, so
a shaft carved only two past its top step is a stair you climb to a door
above it and cannot come back down from. Clear means empty, any of the
game's airs, because a spiral's gaps are part of its pattern and `read`
refuses anything in them; the one block passed is the stair's own tread
three levels over each step. A stair that runs into its own ceiling looks
perfectly good in a top-down render. `shaft` derives its lamp spacing the
way `pave` does — a lamp in the wall is `3 * radius + 1` blocks from the far
interior corner, so a source of strength `L` can stand
`2 * (L - reach - light_level) + 1` levels from the next and still hold the
shaft — then checks every cell inside it by the flood, over the shaft as it
will stand, and patches what falls dark with another lamp up the same wall:
the top of a run, and the far side of a newel in a shaft left solid round it
(`hollow=False`), which light has to go round. That derived spacing is a
proposal, and a level the world already lights gets no lamp; `every=` sets
the spacing instead and keeps it, a lamp every `every` levels up from the
bottom whatever the flood would spare, patched only where those leave dark.
A shaft its wall cannot light anyway is refused before anything is carved.

### Switchback stairs

```python
from heaton_voxel.craft import SwitchbackStair, HEAD_ROOM

stair = SwitchbackStair((x0, z0), (x1, z1), axis="z", start="northeast",
                        start_y=68, landing=3,
                        stair="minecraft:birch_stairs",
                        wood="minecraft:stripped_birch_wood")
b.switchback_stair(stair, 68, 186)

stair = SwitchbackStair.read(save, (x0, z0), (x1, z1))   # or continue one
b.switchback_stair(stair, None, 186)                     # None = where it stopped
```

A dogleg: two flights side by side, walked in opposite directions, with a
landing turning you round at each end. The rule is a rectangle — what the
treads sweep, `run` rows long by twice `width` columns across — and a
period of `2 * run`. Because **a turn happens twice a cycle**, the story
pitch such a stair permits is `run` and not the period; that is the whole
reason to keep it as a rule, since the staircase decides where a floor can
go and the arithmetic does not.

| call | does |
| --- | --- |
| `SwitchbackStair(corner1, corner2, *, axis, start, start_y, landing, stair, wood, skip, span)` | a fresh rule over the tread rectangle; `start` is the corner the first flight sets off from, which fixes both its end and its half |
| `SwitchbackStair.read(save, corner1, corner2, *, low, high, axis, landing, wood, skip)` | lift the rule off a stair that exists, and **refuse if it does not reproduce it** |
| `.tread_cells(y)` / `.tread_facing(y)` / `.support_cells(y)` / `.landing_cells(y)` / `.level(y)` | the geometry: the treads, the way you walk, the stringer under the tread above, the turn, the whole level |
| `.claimed(y)` / `.clear(y, columns)` | what the stair owns at a level, and its inverse — **where a floor slab and any furniture may go** |
| `.is_landing(y)` / `.landing_levels(y0, y1)` / `.pitch` | where a floor lands flush with a turn, and how often |
| `.walkway(y)` / `.columns` | the cells you stand on, and every column the stair can touch |
| `.check(save, y0, y1)` / `.verify(...)` | `(disagreements, extras)`, or both lists at once |
| `.found` / `.span` / `.unfinished` / `.extras` | the run `read` lifted this from, what it occupies, its half-built levels, and what stands in its gaps |
| `Builder.switchback_stair(stair, y0, y1, *, overwrite, headroom)` | build it; `y0=None` continues a stair that was read |

**`claimed` is the part no picture shows, and the head room is three.**
Three things own a cell at a level: the tread standing in it, the wood a
tread above will sit on, and the head of whoever is on the treads below.
Standing squarely on a tread your head reaches two cells — but the game
resolves horizontal movement *before* gravity, so for one tick as you step
off, your feet are still at the old height while your box already overlaps
the next cell down the run, and your head is in the **third** cell. Two
cells of clearance is a stair you can climb and cannot descend, which every
render, floor plan and cutaway draws finished. So a sweep laying a story
at `y` must start at `y - HEAD_ROOM`, and `Builder.switchback_stair`
refuses a ceiling closer than that — a ceiling being what a body cannot
pass, as the walk judges it, so a torch or a sign on the stairwell wall is
none.

**`read` tells the treads from the furniture.** A stair read out of a
finished building competes with what people put in it — a seat is a stair,
and a pair of them facing each other across a lounge is not a flight — so
the rule is derived only from the levels offering exactly one flight (one
contiguous row, all of it facing one way), the axis and width are decided
by **vote across the run**, and the replay judges the rest. A block
standing where the rule wants nothing is an `extra` and not a fault;
conflating the two is how a read either refuses a furnished tower or
accepts a broken one. Whole states are compared, but only the properties
the rule *names*: the `facing` of a tread is the rule's, while the `axis`
of the log under it is the aim of whoever placed it, and a hand-built
flight has logs lying every which way.

Both stairs share that read-then-verify half as `StairRule` — `level`,
`check`/`verify`, and the replay that refuses a rule which cannot
reproduce the levels already standing. The refusal is the tool; the
writing is the easy part.

### Vaults, arcades and the lamps that hang under them

A stepped gable drops a **whole** block per block outward, which is why a
roof laid in stairs reads as a staircase. A vault drops **half** a block,
because a bottom slab and a top slab are two different heights inside one
block — slabs give a roof twice the vertical resolution stairs do, and at
that resolution a curve stops looking like steps. `Vault` is that rule, held
apart from the blocks the same way `SpiralStair` is, so a vault can be read,
extended, or lifted off one building and extruded over another:

```python
from heaton_voxel.craft import NO_SPAWNS, Builder, Vault, arch_profile
from heaton_voxel.craft import pointed_arch_profile

b = Builder(save)
b.arcade((cx-3, z0), (cx-3, z1), 64, 76, pitch=6,   # the piers, at a pitch
         pier="minecraft:quartz_block",
         cap="minecraft:quartz_slab[type=double]")  # the impost it springs from
vault = Vault((cx, 80, z0), axis="z", half_span=7, pitch=1, eaves=4)
b.vault(vault, z0, z1)                              # the shell, half a course
b.hang_lamps(cx-3, z0+1, cx+3, z1-1, 80, 64,        # room to light, floor
             drop=7, columns=[(cx, z) for z in range(z0+1, z1)],
             light_level=NO_SPAWNS,                 # the rule it is lit for
             anchor="minecraft:cobblestone_slab[type=double]")  # a boss over each

read = Vault.read(save, (cx, 80, z1))               # or lift one that exists
print(read.profile, read.depth, read.found, read.differences)
b.vault(read, None, z1 + 40)                        # None = extend the run

lancet = Vault((cx, 90, z0), profile=pointed_arch_profile(7, 12),
               close_ends="minecraft:quartz_block")  # walled at both ends
b.vault(lancet, z0, z1)
```

The rule is two short tuples of integers. `profile` is how far the top of
the shell has fallen below the crown at each block outward, in **half
blocks**; `depth` is how thick the shell is at each of those, defaulting to
whatever reaches the top of the column outside it — which is what leaves the
shell gapless seen from the end, and makes the haunch of a steep profile
come out solid without anybody saying so. `pitch=1` is the half-block ramp,
`pitch=2` an ordinary stepped gable, a sequence steepens toward the eaves,
and `arch_profile(half_span, rise)` quantizes a circle to half blocks.
`pointed_arch_profile(half_span, rise)` is the Gothic one: two arcs
centered on the springing line past the crown, meeting at a point,
quantized the same way. It rises at least its half span — at `rise ==
half_span` it is `arch_profile`'s round arch, course for course, and lower
is an `NBTError` — and it falls away from its crown at once where a circle
is level: `(7, 12)` is `(0, 1, 3, 5, 7, 10, 14, 24)` against
`(0, 0, 1, 2, 4, 7, 12, 24)`.

Four materials, each with a job: `slab` is the half course; `block` a whole
one; `stair` the top course of a column that falls a whole block or more to
the next, facing the crown; and `springer` a whole course at an offset
thickened past what the profile needs — the block a vault lands on where it
crosses a pier.

**`close_ends=` walls a run off at both ends.** A fifth material, and no
default: the block the end walls are built of, from the vault's
`springing` — the lowest block any course reaches down into, which is
also where `clear_under` starts — up to the shell, with every top slab
over the wall made a double slab. That is how the walls under JeffWorld's
nave meet its vault: quartz from the springing, and a whole slab over each
wall, the same sixteen cells at z=89, 95 and 111. A wall filled only up to
the underside of the shell, as `tools/nave/build_hall.py` fills its gable
ends, leaves the lower half of each top slab open — four slots per end of
that hall. `b.vault(v, first, last)` closes the courses at `first` and
`last` with `v.section(closed=True)`, held to the same occupancy check as
the shell — with `clear_under`, what stands in the span it empties is cut
for the walls as for the rest of it — and `v.verify(save, first, last)`
holds those two courses to it (`missing_ok` forgives air in a wall too).
Left out, or `False`, the run is open, and builds byte for byte as before.
It is refused as air or `True` (`NBTError`) and as a `Mix` (`TypeError`).
Only a fresh run closes: a continuation's first course is the seam with
the run already standing, which a wall would close off, so a read vault
given `close_ends` and continued (`first=None`) is an `NBTError`. Nor is a
run closed in the world continued. `Vault.read` reads no end walls — a
strict read of a closed run is refused on its whole slabs, and a loose one
comes back open with them among its `differences` — so `b.vault(read,
None, last)` looks at the end course it picks up from, and when that is
closed as `close_ends` closes one, one block from the springing to the
shell and its top slabs whole, refuses by name before anything is written
rather than leave the wall standing across the hall. A gable filled some
other way, as `build_hall.py` fills its own, is not that, and is the
caller's to see.

| call | does |
| --- | --- |
| `Vault(crown, *, axis, half_span, pitch, eaves, profile, depth, slab, block, stair, springer, close_ends)` | a fresh rule; `crown` is `(x, y, z)` and the coordinate along `axis` is ignored |
| `Vault.read(save, crown, *, axis, low, high, half_span, block, springer, strict)` | lift the rule off a vault that exists, and **refuse if it does not reproduce it** |
| `.profile` / `.depth` / `.width` / `.rise` / `.half_span` / `.springing` | the rule, and what it comes to; `springing` is the lowest block level the shell reaches |
| `.top(d)` / `.thickness(d)` / `.column(d)` / `.section(*, closed=False)` / `.cell(along, offset, y)` | the geometry, in half blocks and then in blocks and then in the world; `closed=True` is an end course with its wall |
| `.verify(save, first, last, *, missing_ok=False)` | every cell that is not what the rule says, the two end courses held to the closed section when `close_ends` is set |
| `.close_ends` / `.found` / `.differences` | the end walls' block or None, the run `read` lifted this from, and the cells it does not account for |
| `arch_profile(half_span, rise, *, eaves)` | a circular arch, quantized to half blocks |
| `pointed_arch_profile(half_span, rise, *, eaves)` | a pointed (two-centered) arch, quantized the same way; `rise >= half_span` |
| `Builder.vault(vault, first, last, *, overwrite, clear_under)` | extrude it; `first=None` continues a vault that was read, never past an end closed in the world; returns a `VaultResult`, whose `.closed` is the end walls' block |
| `Builder.arcade(start, end, y0, y1, *, pitch, pier, cap, base, phase)` | piers at a pitch; returns the bay columns |
| `Builder.hang_lamps(x0, z0, x1, z1, ceiling_y, floor_y, *, drop, light, chain, light_level, anchor, columns, overwrite)` | lamps on chains, spaced so the floor clears `light_level` |

**`read` decides the width by vote, not by where you were standing.** A hall
is not the same all the way along: it has gable ends and buttresses, a wall
head often in the vault's own stone, and perhaps a course thickened to a
whole block at every place a lamp hangs from it (`hang_lamps(anchor=)` sets
one). So `read` samples sections across the
run, takes each course by majority, and stops where no majority is left —
that is where the roof stops being one vault. Then it replays the derived
rule over the whole run and refuses on disagreement, because extruding a
vault is thousands of blocks written from one section. `strict=False` hands
the rule back with the departures in `.differences` instead, which is the
setting for reading a building somebody made by hand. `half_span=` widens
the rule deliberately when the outside is regular too.

**`hang_lamps` is `light_cells` from above.** A floor lights itself from
underfoot; a hall lights itself from the ceiling, and the spacing is not the
same: a lamp near a high ceiling has spent most of its light climbing down to
head height before it travels a block sideways. That climb is subtracted from
the reach, the lattice is laid at what is left and every floor cell is then
checked by the flood and patched — a partition or a pier shades what a lamp
across it would light over open floor, so each side gets its own — and a lamp
that arrives at the floor already under `light_level` is a refusal naming
both heights, before a block is written. Light the hall already has is
counted, so asking again over a room its lanterns light hangs nothing, and a
pier's own cells are `blocked`, not dark. A lamp hangs only where it can:
from a ceiling the game would hang a lantern from, with nothing already in
the cells its chain and lamp take unless `overwrite=True` cuts through; other
columns are passed over and counted (`PaveResult.passed_over`), and a room
the rest cannot light is refused, its dark cells the refusal's faults, naming
the first column passed over and why. Under a vault there is nowhere to hang a
chain but the few columns the shell leaves clear, so `columns=` says where
one may go and cells no permitted lamp can reach are refused: that is the
honest answer to a hall too wide to light from one row down its ridge.

**A chain hangs from what a lantern hangs from.** `LanternBlock.canSurvive`
keeps a hanging lantern only while the block above is sturdy at the middle
of its underside and is not a fence gate (`Block.canSupportCenter`), and
`hang_lamps` holds a chain's ceiling to that, by the game's own faces
(`block_facts`): a full block, a bottom or double slab, a
bottom stair, a fence, a wall or a pane will do, and a top slab, a top stair
or leaves will not — the gap is under a *top* slab. The game itself keeps a
chain under anything, so this is a choice, the one that leaves a hung
lantern where it was hung. An id the game does not have is no ceiling, since
it loads as air. `anchor=` is a block set above *every* lamp hung, in place
of what the ceiling course holds there — a boss over each, or the ceiling a
column without one needs — and is refused before anything is read unless a
chain could hang from it too. A vault's own crown, a bottom slab, needs none.

### Walls, shells and openings

```python
from heaton_voxel.craft import Builder, Facade, Opening, StraightStair, Wall
from heaton_voxel.craft import pointed_arch_profile

b = Builder(save)
lancet = Opening.arch(3, 4, springer="minecraft:stone_brick_stairs",
                      profile=pointed_arch_profile(1, 2))   # a pointed head
front = Facade("minecraft:white_terracotta", pitch=4, phase=0,  # bays locked to the world
               pier="minecraft:cut_sandstone", corner="minecraft:cut_sandstone",
               plinth=(2, "minecraft:bricks"), bands={0: "minecraft:spruce_wood"},
               window=lancet, window_stories=(1,))
house = b.shell(x0, z0, x1, z1, front, floor_y=63, top=73, stories=(68,),
                floor="minecraft:spruce_planks", deck="minecraft:granite",
                parapet="minecraft:stone_bricks",
                openings=[("south", Opening.rect(1, 2), dx)])
b.doorway(*house.walls["south"].door(dx))                  # hung in the opening
b.flight(StraightStair((sx, 64, sz), "north", 5), floor_y=68)  # cuts its well
b.battlement(house.perimeter, house.top + 2,               # the parapet's row
             block="minecraft:stone_bricks")
b.cut_opening(house.walls["east"], Opening.round(1, sill=2), az, facade=front)
```

A wall is three things kept apart. **`Wall`** is where it stands: a
straight run from `start` to `end`, `(x, z)` on one axis, its rows from
`floor_y + 1` up to `top`, `stories` stacked inside it (two clear rows each
at least), `outward` the side the outside is on, and `thickness` layers,
layer 0 the run's own line and layer `k` that many blocks inward.
**`Facade`** is the rule its face follows, and **`Opening`** a hole of one
shape. No world in any of the three: `Facade.plan` and `Opening.cells` say
what they would write, and the writers lay them -- `wall` one run, `shell`
a whole building, `cut_opening` a hole in a wall already standing.

**Bays count along the wall's own run, from the world.** A wall's *along*
coordinate is the world's own x for a wall running east and west and z for
one running north and south, never a count from its end. Each column is a
corner (the ends of a wall with `ends`, `thickness` columns each, so a thick
corner is square), a pier where `(along - phase) % pitch < pier_width` --
`arcade`'s congruence -- or a bay. An integer `phase`, a coordinate a pier
stands on, makes two walls agree on every pier wherever they stand, which is
how the secret lab lined its buildings up (`phase=0`); `phase=None` counts
from each wall's `origin`, its low end, which `Wall.ring` makes one corner
for all four -- so two shells side by side agree only when given one phase.
A test per cell of the wrong coordinate is how the lab's stables came out
with two walls all posts and two with none.

| call | does |
| --- | --- |
| `Wall(start, end, *, floor_y, top, outward, thickness=1, stories=(), ends=False, origin=None)` | a run: `.along`, `.rows`, `.floors` (`(floor_y, *stories)`), `.inward`, `.cell(along, y, layer=0)`, `.story(y)`, `.floor_of(story)`, `.door(along, story=0)` |
| `Wall.ring(x0, z0, x1, z1, *, floor_y, top, thickness=1, stories=())` | `{"north", "east", "south", "west": Wall}`, in that order: north and south own the corners (`ends=True`), east and west fill between |
| `Wall.perimeter(x0, z0, x1, z1)` | the closed corner path round a rectangle: where a shell lays its parapet, and what `battlement` takes |
| `Facade(field, *, corner=None, pier=None, pitch=None, phase=None, pier_width=1, plinth=None, bands=None, head=None, window=None, window_stories=None, window_offset=None, margin=0)` | the rule: `.plan(wall)` every cell sorted, `.verify(save, wall, *, dimension=None, missing_ok=False)` what departs, `.kind(wall, along)` `"corner"`, `"pier"` or `"bay"` |
| `Opening.rect(width, height, *, sill=1, fill=None, head=None)` | a rectangle, `head` a lintel over it through every layer; `width=None` fills a facade's bay |
| `Opening.arch(width, height, *, springer, sill=1, fill=None, keystone=None, profile=None, slab=None)` | an arch `height` clear at its crown, its head following `profile` |
| `Opening.round(radius, *, sill=1, fill=None)` | `geometry.disc`'s rule on its side, `2r + 1` across |
| `Opening.cells(wall, at, *, story=0)` | every cell it writes from column `at`, sorted; pure |
| `Builder.wall(wall, facade, *, openings=(), overwrite=False)` | lay one run, `openings` `(Opening, at[, story])`; a `WallResult` |
| `Builder.shell(x0, z0, x1, z1, facade, *, floor_y, top, stories=(), faces=None, thickness=1, openings=(), ground=None, floor=None, deck=None, parapet=None, parapet_height=1, roof=None, attic=None, hollow=True, overwrite=False)` | a building, `openings` `(face, Opening, at[, story])`; a `WallResult` |
| `Builder.cut_opening(wall, opening, at, *, story=0, facade=None, overwrite=False)` | cut and dress one hole; returns the cells written |

- **Courses.** Up a bay each row is the first of the `head`, `(rows,
  block)`, the wall's top rows; a band, `bands={offset: block}`, `offset`
  rows from each upper story's floor row (`{-1: b, 0: b}` is the lab HQ's,
  under and on each floor); the `plinth`, `(rows, block)`, the ground
  story's bottom rows; and `field`. Piers run through every course, and so
  does a corner -- `corner`, else `pier` -- while a corner given neither
  takes a bay's courses, as the Roman insula's carry its plinth and bands.
- **Windows.** `window`, an `Opening`, goes in every bay of every story in
  `window_stories` (None for all), its bottom row `sill` over the story's
  floor, `window_offset` columns into its bay or centered between the piers
  -- the odd column of slack on the high-along side. It is placed whole or
  not at all: every column a bay's, inside the wall's end columns and
  `margin` columns from each end, so a window is never truncated and never
  cut through a pier or a corner. `Opening.rect(None, h)` glazes every
  column of each bay the wall holds instead -- the stables' band of panes.
  A window reaching the next story's floor row, or past the top, a story
  the wall does not have, a window wider than its bay or offset onto a pier,
  and a pier or a window with no `pitch`, are each an `NBTError`.
- **An arch springs from its jambs.** `profile` is a vault's, in half
  blocks: how far the head falls below the crown at each column outward,
  crown first, `(width + 1) // 2` entries -- `arch_profile` round,
  `pointed_arch_profile` pointed, a lancet. Each column is clear to its
  fall; where half a block is left, the block over it is a top `slab`, and
  where the head falls a whole block or more to the column outside -- the
  jamb, past the last -- the block over it is a top `springer` stair facing
  that way, its full side carrying the head down onto the wall, as the
  castle example's windows and entrance spring theirs. With no `profile`
  the head is the castle's: flat, a springer in each of its two end cells.
  A `keystone` sits over an odd arch's crown in layer 0. A `fill` -- glazing
  -- goes in layer 0 only, with air behind it in a thicker wall.
- **Materials are named**, never a palette's (pass `b.palette[role]` for
  one), and `field` is required. A `Material` is its block -- or, for an
  arch's `springer`, its stairs, and its slab where `slab` is left out --
  and a `Mix` goes wherever a block goes in as it is, a facade's every
  role, a fill, a lintel, a keystone and a shell's own courses, picked at
  each world cell as the plan is made. A Mix for a springer or a slab is a
  `TypeError`, and a block of the wrong shape an `NBTError`. A glass
  `Material` in a `fill` is its block, full glass, as everywhere a block
  goes in as it is; the palette's `glass` is a pane only where
  `window(block=)` reads it, so a window of panes is a glass Material's
  `.form("pane")`, as `examples/craft_session.py` glazes its house.
- **What a shell writes, in order:** each story's inside cleared, bottom
  up (`hollow`, on by default, a cut through whatever is there); `ground`
  over the footprint at `floor_y`, a cut too; the four walls of
  `Wall.ring`, each laid by `facade` or by `faces[name]`, every cell in
  `(x, y, z)` order, `openings` cut in them; `floor` on every upper story
  inside the walls; a `deck` over the footprint at `top + 1`; a `parapet`,
  a solid course `parapet_height` high from `top + 2`, on exactly the cells
  of `Wall.perimeter`; or a `roof`, a `Roof` over the walls' outline from
  `top + 1` with its required `attic`. Its `WallResult` gives `walls`,
  `floors`, `top`, `outline` and `perimeter`, and counts `blocks`,
  `already`, `openings` and `kept_open`. An east or west facade naming a
  corner the north and south walls do not build, a parapet with no deck,
  and a deck or parapet with a roof, are each an `NBTError`.
- **What stands in the way.** A cell already holding what the plan puts
  there -- the same game state, apart from what a block update derives --
  is left and counted `already`, and an open cell of an opening with a door
  or a gate hung in it is the hole already there, whatever `overwrite`
  says: a shell laid again over its own doorway keeps the door. Nothing
  else a body walks through is: water, a bubble column, powder snow or a
  cobweb in a doorway is something standing in it. An opening may cut what
  the wall's facade builds (`cut_opening` takes it as `facade=`). Anything
  else is a `Refused` naming every cell before a block is written;
  `overwrite=True` builds through it, and clears an opening to air. A block
  planned into a cell a flight or an approach this session built claims is
  refused whatever `overwrite` says, the refusal naming which, and a
  `hollow` holding one is refused: build the shell before its flights.
- **Then the plan is audited** (`Builder._audit_plan`), and refused if it
  would leave a block the game will not keep or a door shut further than
  it was -- a torch or an iron door's button whose wall a cut takes away, a
  chest put under a floor or a fill that conducts. A fault that stood
  before the call is not the call's.
- **Then the building is used.** Doors are hung after the shell,
  `b.doorway(*wall.door(a), door=...)`, in an opening cut for them; an
  iron door needs a conducting jamb for its buttons, which a glazed bay
  has only beside a pier (`Facade.kind`), and `doorway` refuses one between
  panes. Flights are built after it, through the floor they climb to,
  which `flight` cuts as its stairwell; a shell's `floor` laid after a
  flight leaves the flight's claimed cells open (`kept_open`). A
  `battlement` over `perimeter` at the parapet's top row, `top + 1 +
  parapet_height` (`top + 2` for the default one-block parapet), takes that
  row as its course, so its corners are merlons by construction; a row
  lower, its gaps hold the parapet and it is refused. Its rooms are
  furnished last (`furnish`, below), walked from the door they were given.
  `frame_walls` and `floor` stay the first town's writers, byte for byte.

### Elevations: a wall's face as bands

A `Facade` is one rule for a whole wall: a pier every `pitch` columns, a bay
between them, the same from the plinth to the head. An `Elevation` is for a
wall that is composed: bays of 7, 4, 4, 3, 4, 4, 7, which no congruence says,
or a ground story on a rhythm of its own. It stacks `Band`s from the bottom
up, each some rows, a `Rhythm` across and what each role holds, and a plinth,
a belt course, a crown and a head course are bands like any other. It is a
rule like a Facade, and it replaces nothing: `wall`, `shell` (and `faces=`)
and `cut_opening(facade=)` take either, and a shell may mix them.

```python
from heaton_voxel.craft import Band, Doors, Elevation, Glazing, Layers, Rhythm

bay = Rhythm("pier", ("bay", 4))
long = (Rhythm("post", ("glass", 7)) + bay * 2 + "pier").mirrored(center=("bay", 3))

face = Elevation(
    Band(2, ground, {"pier": Layers(SANDSTONE, SANDSTONE),  # the plinth
                     "open": Layers(AIR, GLASS)}),          # glass set back
    Band(4, ground, {"pier": Layers(BRICK, BRICK), "open": Layers(AIR, GLASS)}),
    Band(None, long, {"post": WOOL, "pier": BRICK,         # the rest of the wall
                      "bay": Glazing(GRAY, LIGHT, GRAY, spandrel=BRICK),
                      "glass": Glazing(GRAY, GRAY, LIGHT, LIGHT)}),
    Band(3, long, {...}))                                  # the crown

b.wall(Wall((x0, z), (x1, z), floor_y=y, top=y + 22, outward="south",
            stories=(y + 6, y + 10, y + 14, y + 18)), face)
```

| | |
| --- | --- |
| `Rhythm(*runs)` | The columns across a wall, each a named role, from its low end: west to east or north to south, whichever way it faces. A run is a role name, `(role, width)` or another Rhythm. Rhythms add (`+`, a run or a Rhythm) and repeat (`*`), and `.reversed()` and `.mirrored(center=None)` make new ones. `.columns`, `.runs`, `.roles`, `.symmetric`, `len()`. A value: equal rhythms are one rhythm |
| `Glazing(*rows, spandrel=None, start=None)` | What a bay holds up each story, repeating, counted from the floor of the story each row stands in, so it follows the wall's stories whatever their heights. With a `spandrel` the floor row is that block and `rows` begin over it, a punched window; without one they run through the floor row too, a curtain wall. `start` is how far over the floor the first row stands, where that is neither: `start=1` reads a ground story's rows from the bottom, since it has no floor row in the wall |
| `Layers(*values)` | What a role holds at each depth, front to back from the wall's line inward: `Layers(AIR, GLASS)` is glass set back behind its piers, `Layers(BRICK, BRICK)` a pier two deep, `Layers(BLACK, BRICK)` a fin before a jamb. Each is a block, a `Material`, a `Mix`, a `Glazing` or `Doors`, and it says exactly those layers whatever the wall's thickness |
| `Doors(door)` | A door hung in every column of a role's run, in the two rows over its story's floor, so the bands that hold it have to be those rows. It opens inward, as `Wall.door` hangs one, and each hinges toward the nearer end of its run, so a pair meets in the middle. An iron door is refused: it needs `Builder.doorway`'s buttons |
| `Band(rows, rhythm, roles)` | `rows` high, or `None` to take what the other bands leave; `roles` maps every role of the rhythm to a block, a `Material`, a `Mix`, picked at each world cell, a `Glazing`, `Doors` or `Layers`. A column with nothing in it holds air, by name, and a writer keeps it clear |
| `Elevation(*bands)` | The bands, bottom up. `.plan(wall)`, every cell with its state, pure; `.verify(save, wall)`, as `Facade.verify`; `.role(wall, along, y)`, the role of a column in the band at a row, as `Facade.kind`; `.describe()`, the rule in words; `Elevation.read(save, wall)`, below |

Every band is as wide as the wall: a rhythm covers its whole wall, corners
included, and one the wrong width is refused rather than cut, since a bay that
did not fit is a decision. `Wall.ring` gives a rectangle's corners to its north
and south walls, so those rhythms carry the corner columns and the east and
west ones run between them. Between them the bands are as high as the wall, and
one may stretch to make up the height, so a rule builds five stories or fifty
with its base and crown keeping theirs; where the others take the whole wall it
comes to no rows, and the crown stands on the base. A role without `Layers`
goes through every layer of a thick wall, as a Facade's courses do.

`Layers` may reach past a wall's own thickness, which is how a wall one block
thick stands on a ground story two deep. So in a `shell` it reaches into the
footprint: it is laid after the hollow, which clears what stood there, a
story's `floor` runs through it, and two walls that reach one cell have to
agree on it or the shell is refused, naming the cell. A corner two square is
that agreement: the long walls own the corners, two columns of `Layers`, and
each short wall's end column meets them.

Refused as a rule is made: no columns, a role that is no name, a width under
one; a band's rows under one, a role the rhythm has and `roles` does not or
the other way about, either of which is one of them spelled wrong; no bands,
and two that stretch; no layers; what is no door, an iron door, and a door
naming its own `facing`, `half` or `hinge`, which are the wall's (each an
`NBTError`); a material that is no block or is `None` or `FROM_PALETTE`, and
a `Mix` or a `Material` for a door (a `TypeError`): every material is named
at the call. Refused when it is laid over a wall, naming both numbers: a band
the wrong width, and bands that do not make the wall's height or pass it; and
a door not in the two rows over its floor.

A writer holds an elevation to everything it holds a facade to: what stands
in a cell, a flight's claim, the audit of what the game would not keep, so
`deck="minecraft:gravel"` over a hollow top story is refused, because gravel
falls, and so are doors over no floor. A door somebody has opened is still the
door that was hung, to `verify` and to a writer laying the rule again: its
`open` and `powered` say how it stands in play. `examples/elevations.py` holds
a sample read off a real building and replayed against it, `OFFICE_NORTH`,
`OFFICE_SOUTH`, `OFFICE_EAST_WEST` and `OFFICE_FACES` for `shell(faces=)`,
with `office_stories(n)` for any number of stories over its ground one.

#### Reading a wall that stands

`Elevation.read` is how a building is studied: it proposes the rule of a wall
and replays it over that wall, and the replay is the reading, as it is for
`SpiralStair.read` and `Vault.read`. A rule that does not reproduce every cell
is a `Refused` with each cell in its faults. It does not refuse a wall with no
rule in it: random blocks come back as many roles and many bands, which says
so, and a block out of place comes back as more rule rather than being hidden.

```python
from heaton_voxel.craft import Elevation, Wall, floors_behind

ring = dict(floor_y=-60, top=-38)
stories = floors_behind(save, Wall.ring(x0, z0, x1, z1, **ring)["north"])
south = Wall.ring(x0, z0, x1, z1, stories=stories, **ring)["south"]

rule = Elevation.read(save, south)         # refused unless it reproduces the wall
print(rule.describe())                     # the bands, the rhythm, the roles
b.wall(Wall((x, z0), (x + 40, z0), outward="south", floor_y=y, top=y + 42,
            stories=range(y + 6, y + 39, 4)), rule)   # stands again, taller
```

`floors_behind(save, wall, *, share=0.6, dimension=None)` reads the stories
from what stands behind the wall: a floor is a row of full cubes in the layer
behind the wall's own, in `share` of its columns. A pane is no cube and neither
is a desk, and a run of such rows is a wall or a mass, not a floor. A wall read
with no stories is one tall story, every row its own height, and comes back as
many short bands.

`Elevation.read(save, wall, *, depth=2, stretch=True, dimension=None)` puts
rows in one band while no two at one height in their stories disagree, and of
the ways to cut the wall into such bands takes the one that says it in the
fewest words, which is what stands a belt course apart from the story over it.
Columns holding the same are a role, named from the first thing in it:
`glass`, `doors`, `courses` for rows of anything else, the block's id, or
`open`. A role that changes up a story is a `Glazing`, read from its lowest
row, over a `spandrel` where its floor row holds what no other row does; a run
of doors hung as `Doors` would hang them is `Doors`, and any others, an iron
door or one hinged another way, keep the states that stand. What a block update
derives is left out, so a joined pane reads as its id, and a door somebody
opened reads as the door.

`depth` is how many layers it may read. It goes past the wall's thickness only
in a row with a column open through it, and only as far as those columns meet
something, because behind a pier or a window is the building, and a rule that
took it would have the furniture in it. Every column of such a row is read
that deep, as `Layers`. `stretch` gives the longest band that repeats
`rows=None`, so what comes back stands on a wall of another height; the same
wall replays the same either way. A cell with nothing to read is an `NBTError`.

```
python -m heaton_voxel elevation <world> --box X0 Z0 X1 Z1 --floor Y --top Y
                                 [--stories Y ...] [--depth N]
```

reads a building's four walls and says each, its stories read from the floors
behind the north wall unless they are given. It reads only, exits 2 for a
refusal, and says so when the world is open: a file the game is writing can
read as torn.

### Towers: tiers, a core and a crown

An `Elevation` says one wall. A tower that steps back has several sets of
walls, one over another, a shaft through all of them and something on top, and
`Builder.tower` lays the whole of that as one call:

```python
from heaton_voxel.craft import (Builder, Core, Crown, Massing, SwitchbackStair,
                                Tier)

stair = SwitchbackStair((x - 2, z - 2), (x + 1, z + 1), axis="z",
                        start="southwest", start_y=y + 1, landing=1)
floors = [y + 8 + 4 * i for i in range(12)]

tower = Massing(
    Tier(x - 10, z - 18, x + 10, z + 18, faces=LOWER, floor_y=y,
         top=floors[7] + 2, stories=floors[:8], floor=PLANKS, terrace=WOOL),
    Tier(x - 8, z - 16, x + 8, z + 16, faces=UPPER, floor_y=floors[7],
         top=floors[-1] + 5, stories=floors[8:], floor=PLANKS))

result = b.tower(
    tower,
    core=Core(x - 3, z - 3, x + 2, z + 2, wall=WOOL, stair=stair, lamp=LAMP),
    crown=Crown(((2, 2), (2, 3), (2, 4), (2, 5)), skin=GLASS, corner=WOOL,
                liner=WOOL, fin=WOOL, reach=-1, inner=4, rise=3, pitch=2,
                lamp=LAMP, lamps=4, cornice=WOOL, brackets=2, deck=WOOL),
    doorstep=(x, y, z + 20))

for level, cells in result.floors.items():
    b.light_cells(cells, light=LAMP, light_level=NO_SPAWNS, clear_above=False)
```

`examples/setback_tower.py` is a whole guarded session, and the part of it that
builds is a third the length of `examples/office_tower.py`'s, which lays the
same things by hand.

| name | what it is |
| --- | --- |
| `Tier(x0, z0, x1, z1, rule=None, *, floor_y, top, stories=(), faces=None, floor=None, terrace=None, ground=None, deck=None, thickness=1, openings=())` | One rectangle: walls from over `floor_y` to `top`, by `rule` and `faces` as `shell` takes them, `stories` floored in `floor`. `terrace` is what the part of its last floor left open by the tier over it is laid in. `.walls()`, `.rule_of(side)`, `.rows`, `.width`, `.depth`, `.rectangle`, `.inside`, `.holds(other)`, `.floor_cells(level, voids=())` |
| `Massing(*tiers)` | The tiers, bottom up. `.top`, `.stories`, `.verify(save)`, `.describe()`, `Massing.read(save, corner1, corner2)`; `.unread` is `{index: why}` for tiers read and given no rule |
| `Core(x0, z0, x1, z1, *, wall, stair=None, ladder=None, doors=None, top=None, height=3, lamp=None)` | The wall round what climbs, the rectangle no floor crosses. `wall` a block or a face rule. `doors` is `{floor: (face, at, width)}`; given a `SwitchbackStair` and no doors, it opens the end of the shaft each flight arrives at, and refuses a floor the stair does not land on |
| `Crown(rings, *, skin, corner=None, liner=None, fin=None, reach=None, inner=None, rise=1, pitch=1, lamp=None, lamps=0, cornice=None, brackets=0, deck=None)` | `rings` is `(rows, inset)` pairs, bottom up, an inset the columns in from the rectangle's edge. Fins run the diagonals from inset `reach`, negative outside the rectangle, to `inner`, `rise` rows high at the foot and `pitch` rows a column higher going in, the last `lamps` steps topped with `lamp`. `.plan(x0, z0, x1, z1, y)`, pure; `.verify(save, x0, z0, x1, z1, y)`; `.height` |
| `Ladder(x, z, bottom, top, *, on)` | A ladder named by the wall it hangs on, `on` a compass word; the state's `facing` follows. `.cells()`, `.wall`, `.verify(save)` |

`b.tower(massing, *, core=None, crown=None, doorstep=None, overwrite=False)`
plans every cell before writing the first, so a tower that cannot stand writes
nothing: a taken cell anywhere is named and stops the call unless `overwrite`,
and the whole plan is audited as a shell is. A tier must stand on one of the
stories under it, or the row over its walls, and within that tier's rectangle;
the core must fit inside every tier it rises through. With a `doorstep`, the
block you stand on outside, the plan is walked without a jump to every cell of
every floor and back before it is written, and a floor it cannot reach whole is
refused by level. It returns a `TowerResult`: `.floors` and `.terraces`, each
`{level: cells}`, core left out, for lighting and furnishing; `.walls`, `.walk`,
`.blocks`, `.already`.

`b.crown(rule, x0, z0, x1, z1, y, *, overwrite=False)` and
`b.ladder(rule, *, overwrite=False)` lay one on its own, each returning the
cells it wrote. A ladder with nothing to hang on is refused by the survival
audit, so build its wall first. `shell` takes `voids=`, columns no floor
crosses: a core or an atrium, counted in `kept_open`.

#### Reading a tower that stands

```python
tower = Massing.read(save, (x0, y0, z0), (x1, y1, z1))
print(tower.describe())
```

    rows 8..79: 21 by 37 at (-416, 229), 15 upper floors
    rows 80..109: 17 by 33 at (-414, 231), set back 2, 6 upper floors
    rows 110..122: 13 by 13 at (-412, 241), set back 2, 2, 10, 10

A row's outline is the rectangle whose edges hold at least `OUTLINE_SHARE`, 75%,
of the row's solid blocks, trimmed from its bounding box, so an arcade's piers,
a sign on a wall and a crown's fins fall outside it and water counts for
nothing; rows sharing an outline are a tier. Each tier's stories come from
`floors_behind` and each of its walls from `Elevation.read`, which replays what
it reads. A tier too small to have walls, or one whose wall does not reproduce,
keeps no rule and says why in `unread`, and a wall that cannot be read at all
raises. On the Palace Hotel in Greenfield it finds twelve from nothing but a
box and every wall it reads replays, 12,226 cells, none wrong.
`python -m heaton_voxel massing <world> --box X1 Y1 Z1 X2 Y2 Z2 [--walls]` prints
it, and `--walls` each tier's rules too.

### Towers worked out: variety from a style

A tower above is drawn: every rectangle and row is somebody's choice. A street
wants many and no two alike, so `design_tower` works one out from a lot, a
height and a style:

```python
from heaton_voxel.craft import design_tower, Material, Scheme, TowerStyle

style = TowerStyle(
    "brick",
    (Scheme("minecraft:bricks", "minecraft:gray_stained_glass_pane",
            trim="minecraft:smooth_stone",
            roof=Material("minecraft:deepslate_tiles")),
     Scheme("minecraft:mud_bricks", "minecraft:brown_stained_glass_pane",
            trim="minecraft:smooth_sandstone",
            roof=Material("minecraft:dark_prismarine"))),
    window="punched", bay=2, pitch=5, tiers=(1, 2),
    roofs=("flat", "hip"), shapes=("box", "ell", "you", "tee"))

design = design_tower((100, 200, 132, 232), 64, 20, style, seed=7)
print(design.describe())
b.grade(design.plaza, 64, surface="minecraft:smooth_stone", retain=None)
result = design.lay(b)            # walked to every floor before it is written
```

`design_tower(lot, y, stories, style, *, seed=0, front="south", shape=None,
roof=None, tiers=None, scheme=None)` returns a `TowerDesign`: its `massing`,
`cores` and `crown`, the `doorstep` and the `plaza` rectangle to level round it,
and what it chose. `lay(b)` is one `Builder.tower` call and the lamps every floor
and terrace needs so that nothing spawns on one, `verify(save)` holds what stands
to its rules, and `describe()` says it in words. What a call leaves out is
rolled with `noise.cell_hash`, keyed on the lot's corner and `seed`, so one lot
and seed is one building in any session and a tower laid before it changes
nothing. A plan a lot cannot hold is not rolled, a roof with no room falls back
on a flat one, and a lot too small for a core, or for a plan named at the call,
is refused.

A `Scheme` is one tower's colors, each named by what it does: `frame`, `glass`,
and `trim`, `tint`, `spandrel`, `floor`, `ground`, `stair`, `landing`, `door`,
`lamp` and, for a hip, `roof`, a `Material` in stairs and slabs. A `TowerStyle` is
a family: its schemes; its `window`, from `WINDOWS` (`punched`, `curtain`,
`ribbon`, `piers` and `grid`); `bay`, the columns a bay would like; `pitch`, four
or five rows floor to floor; `lobby`, one or two stories; and what a design rolls,
`tiers`, `roofs` from `ROOFS` (`flat`, `crown`, `stepped`, `hip`) and `shapes`
from `SHAPES` (`box`, `ell`, `tee`, `you`, `cross`, `twin`). `step` is the columns
a tier steps back. Styles are taste, so none lives in the package:
`examples/tower_styles.py` has six, and `examples/skyline.py` lays a row of them.

**`Rhythm.spaced(width, *, pier="pier", bay="bay", target=3, closed=True,
pier_width=1, ends=None, center=None)`** works out a rhythm for a width: bays as
near `target` as the width lets, within a column of one another, the wider toward
the middle, the same from both ends. `closed` ends on piers, for a wall that owns
its corners (`wall.ends`); `ends` is a pavilion at each end; `center` a role of
its own for the middle bay. An `Elevation` still refuses a rhythm the wrong width:
this decides the bays, and nothing is cut.

**`Fitted(make)`** is a rule made for each wall it is laid over: `make(wall)`
returns the `Elevation` or `Facade` for that wall, so one style stands on any
footprint.

```python
def face(wall):
    across = Rhythm.spaced(len(wall.along), closed=wall.ends)
    return Elevation(Band(None, across, {"pier": BRICK, "bay": GLASS}))

Tier(0, 0, 30, 20, Fitted(face), floor_y=64, top=100)
```

**`rule.recolored({block: block})`**, on an `Elevation`, a `Facade`, a `Fitted`, a
`Crown`, a `Core` or a `Massing`, is the same rule in other blocks, the pattern
untouched: a key is a block by id, every state of it, and a value a block, a
`Material` or a `Mix`. A state keeps the properties the new block takes, and a
`Mix` keeps its weights, seed and clump. A key the rule does not hold is refused,
as a role spelled wrong is, but for a `Fitted`, which cannot say until it has a
wall. So a building read off a save can be repainted:
`Massing.read(...).recolored({...})`.

**`Footprint(*rectangles, less=())`** is a plan that is no rectangle: rectangles
joined, others taken out, a hole being a courtyard. `Footprint((0, 0, 30, 20),
less=[(16, 0, 30, 9)])` is an L. `walls(floor_y=, top=, stories=)` gives the runs
of its outline, named by the way they face, `"south"`, then `"south-2"`, the
north and south walls owning the corners, inside ones too; `columns`, `inner` and
`rim` are its parts, `bounds` the rectangle round it, and `eroded(by)` it a step
further in, an L an L still. Walls here are a block thick, and a wing under three
across or an inside that comes apart is refused. `shell(..., footprint=)` builds
on one, and `Tier.over(footprint, rule, ...)` makes a tier of one; `faces` names
walls by the way they face, or one by its whole name.

**A massing need not be one stack.** Each tier stands on the nearest tier under
it that holds it and has a floor there, so tiers listed side by side over one
tier are two towers on one base. They may not overlap, `tower(core=)` takes a
sequence of `Core`s, each rising through the tiers it fits, and `crown=` stands on
every tier with none over it. A `Tier` also takes `parapet=` and `parapet_height=`
round a `deck`, and `roof=` and `attic=` in its place, as `shell` does.

### Street networks: crossings first, half blocks between

`road` lays one road and knows of no other. A `StreetNetwork` is every street of
a place, drawn once and laid as one plan:

```python
from heaton_voxel.craft import NO_SPAWNS, Street, StreetNetwork, StreetSection

section = StreetSection(7, 2, surface="minecraft:polished_andesite",
                        pavement="minecraft:smooth_stone")
network = StreetNetwork.grid(range(0, 300, 60), range(0, 300, 60), section,
                             name="downtown")
result = b.streets(network)
b.street_lamps(result, post=("minecraft:stone_brick_wall",) * 2,
               lamp="minecraft:lantern", light_level=NO_SPAWNS)
```

`StreetSection(road=7, walk=2, *, surface=, pavement=, raised=True)` is what is
across a street: an odd roadway, a pavement either side and half a block above it
unless `raised=False`, each a block or a `Material` that comes as a slab.

`StreetNetwork(section, *streets, pins=None, name="street")` takes `Street(*points,
section=None)` objects or plain sequences of `(x, z)` points, each straight on from
the last along x or z, since a row is level across a street; a bend is how one goes
round a lake, and a diagonal is refused. It finds its own nodes: ends, bends, and
wherever two streets meet or cross. `pins` holds a node to a height, where it meets
something already there. `StreetNetwork.grid(xs, zs, section)` draws the common case.
Streets that run along one another, crossings too close for their squares and two
streets in one column are refused as it is made. No world in either.

`b.streets(network, *, run=2, clearance=4, retain=, subsoil=, over_water=None,
allow_dam=False, seal=None, through=(), rule=None, overwrite=False)` settles the
crossings first, each a whole block as near its ground as the streets joining them
can climb, then each street between them. A row is level across its width and at
most half a block from the last, one row in `run` at most, a slab on the row it
rises to. Between its ends a profile is the cheapest there is, a half block of earth
under a row worth two changes of level. So a crossing has one height, and a walker
never jumps.

Nothing is written until all of it has passed: every keep-out, ground under every
column (`NoSurface`), pins the streets can join, water unless `over_water` says, a
fill deeper than `rule.shallow_fill` unless `allow_dam=True`, what somebody built
unless `overwrite=True` (a street may cross a path its session laid), water the cuts
let out unless `seal=` walls it off, what the game will not keep, and a walk over
every column both ways with no jump, on the street's own columns and never the ground
beside them. It returns a `StreetsResult`: `heights`, `{node: y}`; `streets`, a
`LaidStreet` each, with its `name`, `points`, `rows` and `tops`; `tops`, `{(x, z): half
blocks}`; `top(x, z)` and `level(x, z)`; `walk`; and `cut`, `filled`, `slabs`, `sealed`.

Every street and crossing is a keep-out from then on, in its own name
(`network.names`), and a path the session paved, so a later `road`, a post or a
planting keeps out of it. `b.street_lamps(result, *, post, lamp, light_level,
over_water=None)` is `line_lamps` over each street's own rows, its pavement open to it, then over each
crossing from its corners, every roadway closed by `line_lamps(avoid=)`, columns a
keep-out is too coarse for. A post on a bottom slab stands in the slab's cell, on
the whole block under it.

Laid over CastleWorld's terraces (2026-11-01), the same five by five grid that
disagreed with itself under `road` at 6 of 25 crossings, stepped up to five blocks at
their edges and could be walked over 71% of without a jump, was 25,025 columns in
twelve seconds, one height at every crossing and every column walked to and back.
That was with `over_water="fill", allow_dam=True`: a straight grid over a lake and a
ravine is refused for both until it is told, or bent round them. There are no piers:
a street over a deep ravine is an embankment.

### Cities: planned from the land, laid from the streets out

Fifty towers on a grid is a pattern, and it falls apart on real ground. A city
here is worked out from what the land allows, drawn, and only then laid:

```python
from heaton_voxel.craft import plan_city, SiteMap, Worksite

site = SiteMap.read(save, (x, z), 420)       # reads; no world in it after
plan = plan_city(site, 50, ZONES, seed=7)    # no world at all
print(plan.describe())
plan.picture("plan.png")                     # look before anything is written

work = Worksite.open(world, *corners, name="city")
b = work.builder(seed=7)
result = b.city(plan)
b.finish()
```

`examples/city.py <world> --towers 50` is all of that, a dry run unless `--write`.

**`SiteMap.read(save, center, radius, *, step=4, dimension=None, keep_out=())`**
samples a square: `heights`, `wet`, `built` and `absent`, what somebody built
being what no earthwork writer takes (`_takes`) and every worksite the save
records. `open(rectangle)`, `relief(rectangle)`, `height(x, z)` and
`samples(rectangle)` ask it things.

**`plan_city(site, towers, styles, *, seed=0, block=76, stories=(6, 40),
parks=0.15, relief=20, section=None, avenue=None, name="city", band=16, depth=6,
tries=12)`** returns a `CityPlan`. Street lines start as a loose grid of uneven
blocks, and each stretch between two crossings is judged alone: it is there if
its whole width is dry and unbuilt and it can follow the ground within `depth`,
so a ravine is not crossed. A block is kept if two of its sides are, so one on a
lakefront has streets on three sides, and the city grows from the best block near
the site's center, the cheapest next that shares a street with it, so streets step
round water by themselves. What a block is, the land says: dry and gentler than
`relief`, one to four lots; wet or steeper, a park; with something built in it,
`left` exactly as it is. Enough more go green to make `parks`, and one near the
middle. Every lot fronts a street, its entrance on the side nearest downtown.
Stories fall away from downtown by rank, dice over that, and a slender lot is kept
short. `styles` is a sequence or `{"core": ..., "mid": ..., "edge": ...}`. Land
that holds too few is a `Refused` saying how many it does.

A `CityPlan` has `network`, `blocks` (`CityBlock`: `rectangle`, `kind` of `towers`,
`park` or `left`, `lots`), `lots` and `spare` (`CityLot`: `rectangle`, `building`,
`front`, `stories`, `style`, `seed`, `zone`, `door`), `parks`, `downtown` and
`bounds`, with `describe()`, `picture(path, scale=2)`, and `avoiding(cells)`, the
plan drawn again with those cells marked built.

**`b.city(plan, *, post=, lamp=, plaza=, run=2, park_biome="minecraft:plains",
over_water=None, allow_dam=True, replans=8)`** lays it from the streets out, each
stage planned whole, in `stage()`s of its own. Streets come first, since they
settle every height; one that meets something the samples missed is refused before
anything is written, and the plan is drawn again round it. Each lot is leveled to
the pavement at its door, flush or half a block under it, and `design_tower` works
its building out at that height. A lot that turns out to hold something is refused
like any other and its tower goes on a `spare`. `blend` then eases the yards and a
`band` of the land outside the streets. Parks are sown: grass, a lit path each way
through the middle, trees, flowers, and `park_biome` so grass is green in a desert.
Last the street lamps, and a walk from the streets to every doorstep with no jump.
It returns a `CityResult`: `plan`, `streets`, `designs`, `towers`, `skipped`, `blend`,
`lamps`, `replanned` and `unreached`. Since stages run in turn, lay one in a
`Worksite` and save what came through: a save open in the game cannot be written.

**`b.blend(columns, *, run=1, clearance=4)`** eases ground into what stands round
it: every height round the set, and every column in it that cannot move, is to be
met at no more than a block in `run` columns, a king's step counting one, and a
column already within that stays exactly where it is. It moves as `smooth_terrain`
moves, its surface kept. Water, ice and what somebody built do not move. A column
something built is in the way of, or whose cut would let hidden water out or leave
sand over a cave, stays put and is counted `held`; heights no slope can join meet
halfway and are counted `steep`. It returns a `BlendResult`.

### Battlements

```python
from heaton_voxel.craft import Builder, merlon_offsets
from heaton_voxel.craft.geometry import ring

b = Builder(save)
tops = b.battlement([(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)], 72,
                    block="minecraft:stone_bricks")      # a closed path
for x, y, z in tops[::4]:
    b.set(x, y + 1, z, "minecraft:torch")                # every fourth merlon
b.battlement(y=80, ring=ring(6, center=(cx, cz)),        # a round tower's rim
             block="minecraft:stone_bricks", height=2)
merlon_offsets(8)                                        # [0, 2, 4, 6, 7]
```

`battlement` lays a parapet course of `block` at `y` and merlons on it,
`merlon` (`block` when left out) `height` blocks tall, with the gaps
between them clear. **Its teeth are counted per straight run, from that
run's own corners**, by `merlon_offsets` — the castle example's rule: every
other cell from the first, the last always, so a run of even length doubles
up beside its far corner — and a run's ends are merlons, so every corner is
one by construction. A crown counted round the whole perimeter as one list,
a merlon on every other cell, alternates cleanly only while every side is
odd; seven of JeffWorld's Roman field towers and the castle example's
gatehouse turrets wear the result, two bare corners each.

| call | does |
| --- | --- |
| `merlon_offsets(length)` | the offsets along a straight run that carry a merlon |
| `Builder.battlement(path=None, y=None, *, ring=None, block, height=1, merlon=None, overwrite=False)` | lay it along `path` or round `ring`; returns every merlon's top cell, `(x, y + height, z)`, in path order |

- `path` is `(x, z)` vertices along straight runs, closed when the last
  equals the first, and walked from its first corner; a vertex it runs
  straight through is no corner and keeps the rhythm. A diagonal pair, a
  turn back on itself, or a crossing at a cell that would be a merlon one
  way round and a gap the other is an `NBTError`.
- `ring` is a round tower's rim in order round it, `geometry.ring(r,
  center=)`: a merlon on its first cell and every other one after, as the
  castle crowns its towers, cell for cell. An odd count cannot alternate
  all the way round and is refused, and so is a ring out of order (two
  cells in a row that do not touch) or with a cell twice. Every
  `geometry.ring` above radius 0 is even.
- `block` and `merlon` are named at the call — no palette's, so pass
  `b.palette[role]` for one — and either may be a `Mix`, each cell its pick
  there, or a `Material`, its block. `block` left out or `None` is a
  `TypeError`; `merlon` left out or `None` is `block`.
- A course already standing is taken as it is: a cell already holding
  what the battlement writes there — the same game state, apart from what
  a block update derives: a fence's, a pane's or a wall's sides, a wall's
  post, a stair's corner shape — is no obstacle and is left as it stands,
  so a wall's solid top course, laid first -- a shell's `parapet`, over
  the cells of its `perimeter` -- is crenellated by laying the battlement
  over it, and the same call made again after `finish()` has
  joined a fence or wall crown up finds it whole and writes nothing.
  Anything else in a course or merlon cell, and anything but air in a gap
  as high as the merlons stand, is a `Refused` naming every cell, before a
  block is written; `overwrite=True` cuts through and empties the gaps.
- Then the plan is audited (`Builder._audit_plan`), as a wall's is: a gap
  cut from behind a torch or a button, or a course that leaves a block the
  game will not keep, is a `Refused` naming each fault, before a block is
  written. A fault that stood before the call is not the battlement's.
  One `y` per call: a battlement that follows the ground is a section of
  a course and a `Merlon`, swept along it by `extrude` (below), whose
  teeth are counted by the same rule.

### Extrusions: a cross-section swept along a line

```python
from heaton_voxel.craft import CrossSection, Merlon

wall = CrossSection.rows(["m.l",             # drawn facing south, top row
                          "sss",             # first: across -1..1, up 1..-1
                          "sss"],
                         {"s": "minecraft:stone_bricks",
                          "m": Merlon("minecraft:stone_bricks"),
                          "l": "minecraft:stone_brick_slab[type=bottom]"},
                         left=-1, top=1, walk=[(0, 0)],
                         footing="minecraft:cobblestone", bury=2)
w = b.extrude([(x0, z0), (x1, z0), (x1, z1), (x0, z1), (x0, z0)], wall)
w.line, w.profile, w.walk, w.merlons         # the centerline and its heights
w.reach.jumped                               # rises the walk needs a jump for
deck = CrossSection({(-1, 0): SLAB, (0, 0): SLAB, (1, 0): SLAB})
pier = CrossSection({(-1, 0): SLAB, (0, 0): SLAB, (1, 0): SLAB,
                     (0, -1): BRICK}, footing=BRICK)
b.extrude([(ax, az), (ax, bz)], deck, follow=73, pier=pier, pitch=6,
          pier_width=2, phase=0, through=("path",))   # an aqueduct over a path
hedge = CrossSection({(r.width // 2 + 1, 1): HEDGE,
                      (r.width // 2 + 1, 2): HEDGE})
b.extrude(r.points, hedge,                   # beside a straight road, on
          follow=[r.top(*cell) for cell in r.line])   # the surface it laid

from sections import AQUEDUCT, AQUEDUCT_PIERS    # examples/sections.py
b.set(ax, 73, az - 1, "minecraft:smooth_sandstone")  # one end built first
b.extrude([(ax, az), (ax, bz)], AQUEDUCT, follow=73, through=("path",),
          spill=[(ax, y, bz + 1) for y in range(g + 1, 74)],  # the other
          **AQUEDUCT_PIERS)                  # falls into a basin at y=g
```

`extrude(points, section, *, follow="terrain", window=ROAD_WINDOW,
max_step=1, anchors=None, pier=None, pitch=None, phase=None, pier_width=1,
over_water=None, through=(), overwrite=False, allow_dam=False, seal=None,
spill=())` sweeps a `CrossSection`
along `(x, z)` waypoints -- closed when the last is the first -- at a height
that follows the ground, one level, or a profile given, and returns an
`ExtrudeResult`. `examples/sections.py` holds four sections read off real
builds -- `ROMAN_WALL`, the JeffWorld Roman city's curtain wall; `LAB_WALL`
and its `LAB_PILASTER`, the secret lab's; `AQUEDUCT` and its
`AQUEDUCT_PIER`, the JeffWorld aqueduct's arcade; and `HEDGE`, the park's
parterre hedge -- each held to the script it is named for by
`tests/test_extrude.py`, cell for cell, and laid over the modern fixture's
own ground.

| call | does |
| --- | --- |
| `CrossSection(cells, *, walk=(), footing=None, bury=0)` | `{(across, up): piece}`: what stands across one cell of the run. Read-only `cells` (a `Material` kept as its block, any air as the cut), `across` (a range), `reach` (the largest `\|across\|`), `walk`, `footing`, `bury`, `water` (whether a piece may write water: a channel) and `lowest(across)` |
| `CrossSection.rows(lines, key, *, left, top, ...)` | the same drawn as text, top row first: character `j` of row `r` is `(left + j, top - r)`; `"."` and `" "` are nothing and never keys, and a character `key` does not name is an `NBTError` naming it |
| `Merlon(block)` | a piece that is a tooth where its line's battlement rhythm puts one and a gap elsewhere; `None` is a `TypeError`, air or a block holding water or lava an `NBTError` |
| `ExtrudeResult` | `line` (the centerline, a closed path's repeated cell dropped), `profile` (the height at each of its cells), `walk` and `merlons` (the walk cells and every tooth's top cell, in write order), `reach` (the walk check's `ReachMap`, or None), `blocks` (written), `already` (named and already as wanted) and `sealed` (the seals written after it, `seal=`) |

**A section is drawn once, facing south.** `up` counts from the profile's
height, the block stood on, so `up=0` is the ground course and a negative
`up` a foundation row; `across` is signed, + to the right of travel -- the
side `line_lamps` calls right, the inside of a circuit walked clockwise.
States are drawn as they stand on a run heading south, and each run turns
them by its own heading through a `Frame`, the properties a state leaves at
their defaults included, as `framed()` turns them: a log drawn `axis=z`
lies along every run and one drawn `axis=x` across it -- logs laid by axis
-- and a bare stair, facing north back up a south run, faces back up every
run. A piece is a block (an id, a `BlockState`, a `Material`'s block), a
`Mix` picked at the world cell and the pick then turned, a `Merlon`, or any
air: a **cut**, emptied where something stands and left where the cell is
already empty. A cell left out is left as it stands; `None` is an
`NBTError`, and a palette's `FROM_PALETTE` or a list of `(block, weight)`
pairs a `TypeError` -- a section names its materials, and has no rng to
draw a list from. A piece may hold water -- a source, a waterlogged block,
kelp -- and is then a channel (below); lava, which no water check follows,
and flowing water (`minecraft:water` at a level from 1 to 15), which the
game makes from its sources, are an `NBTError` as the section is made, a
`Mix`'s every entry asked, and so is a `Merlon` of water. `walk` is the
cells a body stands on, each a block a body
stands on, with nothing solid one or two over it; the third cell of head
room is the walk check's to judge. `footing` (never air, a fluid or a
`Merlon`) fills each across column whose lowest piece is a block, from
`bury` blocks into the ground up to that piece -- `bury` with no footing is
an `NBTError`.

**The band.** Each across value is its own line: the waypoints moved along
their normals, mitered exactly at a right-angle corner, and rasterized by
`geometry.line`, road's rule, which rounds differences only -- so a line
along a road's waypoints moved across is the road's line moved across. A
run may bend while it keeps its heading, every segment of it nearest one
compass word, since then each line is the centerline shifted across; it
turns only at a right angle between runs straight along x and z, and a
closed path is a rectangle. Before anything is read, an `NBTError` names
each of: a turn beside a diagonal, which folds the band over itself or
leaves holes in it (the design found 99.7% of such turns did one or the
other) -- put a straight run either side of the turn; a turn back; a run
too short for the turn inside it, which folds a line back on itself, with
the length it needs; a cell two lines reach, the band come back over
itself (a hairpin), judged on the cells laid -- a pier wider than its
section reaches past it only at a pier; and a closed path that is not a
rectangle. Every cell
takes the height of the centerline cell on its own run with the same
coordinate along it, clamped to the run's ends, so a corner's miter takes
the corner's.

**The profile.** `follow="terrain"` takes the highest ground under the
section at each centerline cell -- each column's `ground`, the waterline
over water -- smooths it with `geometry.smoothed_profile` over `window`
cells either side, clamped to `max_step` blocks a cell (`None`: no clamp),
`anchors` (`{(x, z): y}` on the centerline) pinned and the loop wrapped
round on a closed path, and then lays every turn level over the section's
reach either side, clamping again until nothing moves: the inner line of a
corner skips centerline cells, and a profile climbing a block a cell
through a corner puts `2 * reach + 1` blocks between two cells side by
side on its inner face. Leveled, no two cells of the band side by side
differ by more than `max_step`. An anchor off the centerline is an
`NBTError` (it would pin nothing), and so is one a turn or the clamp cannot
hold -- a high anchor is a step, since the profile only lowers. `follow=y`
lays the section level; a sequence of ints is the caller's own, one per
centerline cell, refused unless it is level through every turn -- so a
road's surface along its centerline, `[r.top(*cell) for cell in
r.line]` given the road's own `points`, serves only a road with no turns.
That, and not the road's `heights`, is the surface laid there: on a road
wider than 1 the profile is laid `width // 2` cells further along, and a
hedge following `heights` would stand a block off the road's edge at every
change of level. `window`, `max_step` and `anchors` with any other
`follow` are an `NBTError`.

**Piers and spans.** `pier` is a second `CrossSection` laid instead where
`(u - phase) % pitch < pier_width`, `u` the centerline cell's coordinate
along its run (x running east or west, z north or south) and `phase` the
first cell's when left out -- `Facade`'s and `arcade`'s world-locked
congruence; `pitch` is required with a pier and `pier_width` under it.
`through` names the pads and reservations the band may cross (any other
a cell laid enters is refused, as a road's swath is), and **nothing is
founded inside one**: the main section spans it, with no footing and no
pier, and its ground is not read.

**The ground is read, never assumed.** Every column laid outside a span is
read before anything is planned. Under `"terrain"`, and wherever a footing
founds a column, the ground is needed: each column with none is gathered
into one `NoSurface` naming the first and how many, its `reason` and
`cell` the first's and its `faults` every column's own `NoSurface`, in
write order. Laid at a height given, a column with no ground at all -- a
deck over a shaft to the world's floor -- is spanned. The secret lab's
curtain wall (`tools/secret_lab/m1_groundwork.py`, `_wall_tops`) took the
plane, 66, for any column it could not read and planned a wall at 73
there; the Roman wall's `smoothed_line` (`tools/roman_city/jw_groundwork.py`)
raised at the first missing column, after its script's earlier stages had
written. Water and ice under the band are refused unless `over_water` says
what to do -- everywhere under `"terrain"`, and laid at a height given
wherever the section or its footing reaches down to the waterline, so a
deck carried over a pond leaves the pond alone: `"bridge"` stands the
section on the waterline, burying none of the water under its footing,
`"fill"` fills the column from its bed with the footing (an `NBTError` for
a section with none), and either is held to what a fill from the bed is
held to, a flow it starves refused unless `allow_dam=True`. Under
`"terrain"` without piers every
column holding a block must be founded -- by its footing, or by its lowest
block standing on the ground -- or it is refused, every one named: give
the section a footing, or carry it level over the dip with `follow=y`
and `pier=`.

**Before anything is written**, each refusing the whole call: the
arguments and the band; the keep-outs a cell laid enters; every block by
name, each state turned for every heading the band runs, a Mix's every
entry (a direction the turn cannot carry is the `Frame`'s `Refused`); the
ground, an extrusion this session laid under the terrain followed, and the
profile; the water under the band; the chunks and heights the plan
reaches; lava written over or opened onto by a cut, which no flag passes;
what the plan writes over -- air, ground cover, natural ground, an ore or
a tree it takes (`_takes`, the occupancy rule it shares with basin and
approach), and the water and ice of the columns `over_water` bridges or
fills -- and anything else refused, every cell named, unless
`overwrite=True`, as is
water `over_water` never reaches, under dry ground or under a span,
refused as water; a block in a flight's or an approach's claim, which
nothing passes; water the plan takes out that
starves a flow or cuts a body of water in two (`_split_faults`, the split
check a road's fill is held to), each unless `allow_dam=True`; water the
plan lets out -- a cut opening a pond's bank, a channel's own water at an
end left open -- every `Leak` `contained` finds outside `spill` named in
one refusal (`_contain_plan`, the one water check), unless `seal=` walls
each one's water off where it stands, as a road's and an approach's
seals do: written after the extrusion, refused in a keep-out not named in
`through`, held to the starve check and audited and walked with it, and
never laid over lava touching water, a chunk not there or the channel's
own water; the survival audit;
and, for a section with a `walk`, the round trip, `reachable` from the
first walk cell over the plan, on the band's own columns only, from the
lowest walk cell to two over the highest. On a low wall the ground inside
a circuit lies within a block of its walk, and a walk free to step down
onto it passes a rise of two by jumping round it; here every walk cell
must be reached and walked home from along the wall itself, so a rise of
two, a step down with a block three over it, and a walk one cell wide that
touches itself only at the corners where a diagonal steps across are each
refused, the walk cells cut off named. A rise of one is a jump, reported in
`reach.jumped`. Both walls in the tools step a whole block, with a slab lip
beside the walk, and the walk check walks a lip as two half steps up each
rise: it stands a body on a bottom slab at the top of its cell, as on a
stair's back.

**Water a section holds lies level, and its ends are the caller's.** A
section, or a pier, holding water -- a canal's channel, an aqueduct's
trough, both of the Roman scripts' aqueducts a block of water between two
of sandstone -- is laid level: `follow="terrain"` is an `NBTError`, and so
is a sequence that steps, naming the cell it steps at, both before
anything is read. Its water is the plan's own and asked where it goes as
a cut's pond is: an open end, a gap in a bank, a trough carried over air
with nothing under its end, each refused, every cell the water would
enter named -- no seal mends a plan's own water -- unless `spill` names
it: world cells `(x, y, z)` its water may run into, as `contained` takes
them, the water carried on down them and the first cell past them the
leak. The fall from an aqueduct's end into the basin under it is its
spill; an end built first, or ground that closes it, holds it like any
bank. JeffWorld's aqueduct holds its water at `(477, 73, 451..495)`, its
north end closed by the castellum it feeds and its south end open onto
air at z=496, south of which nothing of the arcade or its springhouse
stands (read 2026-10-22): it stands only because nothing has updated
beside it, and `contained` over its own cells names that cell in
`standing`. A channel's columns are learned at its water's surface, so the ground
writers after it read them as water, and a block written over the water
at the waterline is learned as dry ground there. `WATER_SOURCE_CONVERSION`
is taken as on, as the water check takes it.

**A battlement that follows the ground is a section.** A `Merlon`'s line is
counted per run from its own corners by `merlon_offsets` -- the corners of
each line, where it changes direction, and an open line's ends -- so on
level ground a course and a `Merlon` lay what `battlement` lays over the
same path, cell for cell, and up a slope each tooth stands on the course
where the course is.

Then the plan is written in one total order -- by the centerline cell each
column takes its height from, then its across value, then its place along
its own line, each column bottom up -- so the same call on the same save
writes the same bytes. A cell already holding what it would get, apart
from what a block update derives, is left as it stands, so the same call
made again at the profile it was laid at (`follow=w.profile`) writes
nothing. Each column's ground is learned as the column reader will find it
with the plan laid -- the highest block that stops a fall: a wall's top, a
ditch's floor, the grass over a course laid under it, never a hedge's
leaves or a torch -- except that a span is not ground, so a deck between
piers or across a keep-out leaves the ground under it as it was. Following
the terrain where the ground is the top of an extrusion this session laid
is therefore refused, every such column named: it would stand a second
extrusion on the first, and the same call made twice would build two
walls. So is a section that cuts into the ground, followed where the
ground is still the floor an extrusion's cut left: a ditch made again
would dig as deep again under its own floor, every time it was made. A
wall following the terrain across a ditch stands on its floor, which is
ground. Lay it again with `follow=w.profile`, and extrude two runs that
meet as one path, mitered at its corner. A later session reads the game's
heightmap, which lands on the wall as well, and is given the profile.
Nothing is drawn from `rng`.

### Roofs: one rule, rising from the outline

```python
from heaton_voxel.craft import Builder, Material, Roof, Wings, arch_profile, rise_of

b = Builder(save)
tile = Material("minecraft:granite")
hip = Roof(rings="square", pitch=2, overhang=1,           # a hip roof
           block=tile, slab=tile, stair=tile, hip="minecraft:granite")
b.roof(hip, (x0, z0, x1, z1), 72, attic="hollow")         # the walls' outline
b.roof(Roof(eaves=("north", "south"), block=tile, slab=tile, stair=tile,
            close_ends="minecraft:smooth_sandstone"),     # a gable, ends closed
       (x0, z0, x1, z1), 72, attic="minecraft:stone")     # and the attic filled
b.roof(Roof(rings="round", rise=rise_of(arch_profile(6, 5)), block=tile,
            slab=tile, stair=None),                       # a dome
       (cx, cz, 6), 80, attic="hollow")
print(hip.verify(save, (x0, z0, x1, z1), 72, attic="hollow"))  # what departs

ell = {(x, z) for x in range(0, 21) for z in range(0, 9)} | \
      {(x, z) for x in range(0, 9) for z in range(0, 21)}
b.roof(hip, ell, 72, attic="hollow")                      # a hip over any plan

gable = Roof(eaves=("north", "south"), block=tile, slab=tile, stair=tile,
             close_ends="minecraft:smooth_sandstone")
bay = Roof(eaves=("west", "east"), block=tile, slab=tile, stair=tile,
           close_ends="minecraft:smooth_sandstone")
cross = Wings([(gable, (40, 0, 70, 10), 72),             # a cross gable: the
               (bay, (50, -8, 60, 5), 72)])               # bay drawn to the ridge
b.roof(cross, attic="hollow")                             # each wing its outline
print(cross.verify(save, attic="hollow"))
```

A roof over a rectangle, a disc or any plan is one rule at one setting: a
rise, in **half** blocks above the floor of `base_y`, over distance from the
outline. `eaves` measures it from one edge (a shed, rising away from it) or
two opposite ones (a gable, its ridge between them; the other two edges are
verges); `rings="square"` from every edge, ring by ring (a hip, a pyramid,
a mansard, tiers) -- over a rectangle, or over a footprint, any plan, where
the ring is how many steps a king takes to walk out of it; `rings="round"`
from a disc's rim, by `geometry.ring`'s rings (a cone, a dome, a spire).
Roofs that meet -- an L or a T of gables, a cross gable, wings at different
heights -- are several of them joined, `Wings`. Of the roofs the builds
wrote by hand, the Roman town's hip, low hip, pediment and cones, JeffWorld's
baths dome and macellum cone, the castle example's spire, the suburban
house's rear gable, `gable_roof` itself and one course of a `Vault` come out
of it cell for cell — the dome but for its finial and the spire but for its
mast; `tests/test_roof.py` runs each script beside the rule. Two differ on
purpose: the Roman shed's stairs face down its slope where a roof's face up
it, and the suburban rear gable laid stone in its two verge columns. The
suburban house's main roof, a cross gable built by hand, is three wings --
main roof, rear gable, front bay -- held in shape to a grid read off
JeffWorld: 1,067 of its 1,073 columns at the rule's height (Jeff left six a
block short) and every top block the rule's but 96, the stone he laid in two
rows of the south slope, the rear verges, and the eight valley cells where
he laid inner-corner stairs and the rule lays plain blocks. One is not the
rule at all: the Roman `common.dome`, whose height follows the exact radius
rather than the ring, around an oculus. The mansard, tiers and upturned
eaves below are settings the rule takes, which no script wrote.

| roof | arguments |
| --- | --- |
| gable | `eaves=("north", "south")` |
| shed | `eaves="north"`: climbs south, its stairs facing up the slope |
| hip, pyramid | `rings="square"` (`hip=` puts a block on the corners) |
| hip over an L, a T, a U, a courtyard | `rings="square"` over a footprint, a set of `(x, z)` columns |
| cross gable, an L or a T of gables | `Wings([(roof, outline, base_y), ...])`, each wing its own rule |
| mansard, flat top | `rise=(2, 6, 10)`: two blocks a ring, flat past the last value |
| tiers | `rise=(2, 4, 6, 14, 16, 18)`: ring 3 stands as a wall |
| upturned eaves | `rise=(4, 2, 4, 6, 8)`: the outer ring lifted a block off `base_y`, tips and corners facing out |
| two slopes | `rise={"north": ..., "south": ...}`: they meet where their planes cross |
| cone | `rings="round"` |
| castle spire | `rings="round", pitch=4, depth=(4,) * r` |
| dome, Gothic spire | `rise=rise_of(arch_profile(r, h))`, `rise_of(pointed_arch_profile(r, h))` |
| pediment | a one-block-long eaves roof, `stair=None`, `crown="block"`, `close_ends=` its stone |
| a vault's course | `rise=rise_of(vault.profile, eave=...)`, `depth` the vault's reversed |

| call | does |
| --- | --- |
| `Roof(*, eaves=None, rings=None, pitch=None, rise=None, overhang=0, crown="slab", block, slab, stair, springer=None, hip=None, depth=None, close_ends=None)` | the rule; `block`, `slab` and `stair` are always named, `None` for no slab or no stairs |
| `.plan(outline, base_y, *, attic, attic_floor=None)` | every cell it writes and the state, in write order; pure |
| `.verify(save, outline, base_y, *, attic, attic_floor=None, dimension=None, missing_ok=False)` | every planned cell that does not hold what the rule says |
| `.rise_at(d, eave=None)` | the rise `d` rings in, in half blocks |
| `rise_of(profile, *, eave=2)` | a vault profile turned outside in: `eave + profile[-1] - profile[-1 - d]` |
| `Wings(wings)` | several roofs joined where they meet: `wings` is `(roof, outline, base_y)` each, `.wings` as given |
| `Wings.plan(*, attic, attic_floor=None)`, `Wings.verify(save, *, attic, attic_floor=None, dimension=None, missing_ok=False)` | a `Roof`'s, over every wing at once |
| `Builder.roof(roof, outline=None, base_y=None, *, attic, attic_floor=None, overwrite=False)` | lay a `Roof` over `outline` from `base_y`, or a `Wings` (neither); returns a `RoofResult` (`blocks`, `stairs`, `closed`, `hollow`, `already`, `springing`) |
| `Builder.gable_roof(x0, z0, x1, z1, base_y, axis, *, stair, plank, slab)` | the stepped gable: a `Roof` at pitch 2, overhang 1, plank ends, the attic hollow, written as it always was and with no check of what stands in its way -- except that its corners may come in either order, where reversed ones once wrote nothing, and a roof one block long writes each plank once |

- `outline` is `(x0, z0, x1, z1)`, inclusive and in either order, for eaves
  and square rings, and `(cx, cz, radius)` for round ones, the disc of
  `geometry.disc` (half rounding). It is the walls' outline; `overhang`
  widens it on every side. `base_y` is the block the rise is counted from:
  a rise of 2 is a whole block in it, so it is the eave course of any
  `pitch` and of a `rise` starting at 2, and a first rise above 2 lifts the
  eave off it.
- Square rings also take a **footprint**: a set of `(x, z)` columns, or a
  list or a tuple of them (what `geometry.disc` returns, a tuple of pairs).
  The forms cannot be confused -- a footprint's members are pairs, a
  rectangle's and a disc's whole numbers -- so `((0, 0), (0, 1), (1, 0),
  (1, 1))` is a plan and `(0, 0, 1, 1)` a rectangle, the same roof. The one
  form that reads both ways is a list or a tuple of two columns:
  `((0, 0), (10, 8))` is a rectangle's two corners as plainly as two
  columns, so where the readings are different roofs it is an `NBTError`
  naming both forms, `(0, 0, 10, 8)` and the set `{(0, 0), (10, 8)}`. A
  column's ring is `field.chessboard` over the roofed columns, less one: a
  king's walk to the outside, which runs a straight 45-degree valley up
  from every reentrant corner where the Euclidean distance puts a bump in
  it, and is the rectangle's ring exactly on a rectangle -- a rectangle
  given as its cells is the rectangle's roof, byte for byte. `overhang`
  widens a footprint as a king walks: every column within it of a wall
  both ways. A **hole** -- columns outside the plan that cannot reach its
  bounding box without crossing it side to side, two walls meeting only at
  a corner closing one as surely as a wall -- is a courtyard, left open
  with the roof sloping down into it (the Roman domus's compluvium, cut by
  hand through a hip); an overhang that would roof one over entirely is an
  `NBTError` naming its first column. An eaves or a round roof refuses a
  footprint, naming `Wings`, as an empty footprint or a member that is not
  a pair of whole numbers is refused. Where ridges meet on a plan -- an
  L's corner, a cross's crossing -- the junction is no crown: it has no two
  opposite neighbors lower, so under `crown="slab"` it stands half a block
  over the slab ridges running into it, as a peaked ring's corners stand
  over its sides on a rectangle.
- `pitch` (2 when neither is given) climbs that many half blocks a block
  from 2 at the eave, and a sequence is a running sum, flat past its end;
  `rise` gives the tops outright, each at least 1, flat past the last, and
  may fall and climb again. Both together is an `NBTError`.
- `crown="slab"` ends a ridge or an apex on a whole block in a bottom slab
  half a block lower, unless that leaves it no higher than a neighbor below
  it — a half-block ramp's ridge keeps its top slab; `"block"` takes the
  rise as it is.
- Each column is laid from its top down to the top of its lowest neighbor,
  so the shell is gapless from anywhere, by the loop `Vault` lays its
  columns with: an eave a whole block deep, a plateau one piece, `depth`
  (half blocks per ring, outermost first) where it is given. A top course
  falling a block or more is a stair facing up the slope; a corner falling
  two ways is `hip`'s block, or a stair facing up its slope, away from
  whichever of its two falls lies along the axis the center lies more
  along — exactly diagonal goes to z (`geometry.heading_of(ties="z")`):
  toward the center wherever it falls outward, a peaked ring's corners
  included. A corner of the outline, which falls only off the roof's edge,
  faces the center too, or away from it on an eave turned up. A footprint
  has no center to face (an L's lies outside it), so there a corner faces
  up its slope along whichever axis the roof runs longer through it, a tie
  to z -- the same choice on a rectangle, since a ring's corner lies more
  along the axis the ring is longer on -- and its eave is turned up where
  the column diagonally inside the corner is the next ring in and lower,
  never because some ring of the plan elsewhere is.
  `springer` is the whole courses `depth` thickens past their reach, never
  an eave's.
- A `Material` in a role is its form for that role, so one family roofs
  the course; a `Mix` is taken in the whole-block roles — `block`,
  `springer`, `hip`, `close_ends` and the attic — picked at each world cell
  as the plan is made, so what is planned is what is written; where the
  rule spells a facing or a type, it is a `TypeError`. A stair or slab role
  given a block the game has of another shape is an `NBTError` (and so is
  `gable_roof`'s), a `None` slab the roof needs is one naming the first
  cell in write order that needs it, and an id the game lacks is the
  write's `IllegalBlock`.
- **The attic is required**: `"hollow"`, the space under the shell left as
  it is — `RoofResult.hollow` counts its empty cells, since dark enclosed
  air under a roof the size of a house is a mob farm with a house under it
  — or a block, filled under every column of the walls' outline from
  `attic_floor` (the springing when left out: the lowest block any column
  reaches down into) up to the shell, a top slab over it made a double
  slab. `close_ends` (eaves only) closes the two end planes from the
  springing up the same way, whatever the attic is.
- `Builder.roof` refuses a cell already holding anything but what it would
  write there — snow on an old roof included — every cell in the faults,
  before a block is written; `overwrite=True` cuts through. A cell already
  right is left as it stands and counted `already`. The roof is not ground:
  the session's ground cache is left as it was.
- **Wings** lays each wing as a roof over its own outline, then gives every
  column the highest top any wing gives it; the first wing listed with that
  top owns the column, and its settings -- materials, crown, depth, how its
  hips face -- lay it, so a tie goes to the wing listed first. Then it is
  one roof: each column reaches down to its lowest neighbor whichever wing
  that is, so a wing's verge over a lower wing becomes a gable face down to
  it and the shell has no gap; where two wings' slopes cross, the valley is
  a column with no lower side neighbor, a plain block as a plateau is (Jeff
  laid inner-corner stairs in his; the rule does not). A wing's end plane
  is closed (`close_ends`) only where it faces out of every wing's walls --
  an end that runs into another wing is inside the roof and stays open --
  with the block of the first wing listed that closes it.
- Each wing keeps what it is alone where a join of tops would undo it.
  Under its walls stands its **building**, from the springing the wing has
  laid alone (the highest, where several wings' walls hold a column): no
  column over them reaches below it, so an eave on a wall line is one
  course deep however low the roof beside it, never a wall built down the
  house to a lean-to's roof; and the wing's ends are closed and its attic
  filled, or counted hollow, from it -- a tall wing's attic never filled
  down through its top stories from a lower wing's eave course. Over
  **open ground** a column reaches down to its own wing's roof alone: an
  overhang beside a lower wing is an eave with air under it. And a wing's
  **eave roofed over** by a higher wing keeps the floor it has alone
  wherever it closes the wing's attic -- everywhere but inside another
  wing's walls, whose roof closes the attic the two share -- so an
  overhang drawn over a lower wing's walls reaches down to that wing's
  eave, a face that keeps its attic shut (draw the lower walls clear of
  the overhang to leave the wall under the eave open).
  `RoofResult.springing` is the whole roof's, the lowest block any column
  reaches down into, and the write is course by course along the first
  wing's ridge. A wing needing a half piece from a rule with `slab=None`
  -- a whole-block wing roofing over a half-block one's walls -- is
  refused naming the first cell in write order, as one roof is. A hip
  over a plan is a footprint, not Wings: the two are the same roof
  wherever the wings overlap to each other's far edges, but where two
  rectangles only touch, their join leaves a trough along the seam. Two
  `Builder.roof` calls over the same columns still refuse each other;
  Wings is the join.
- There is no `Roof.read`: a ring roof is never continued, and a read
  reproduces a building only when its outline is known exactly and nothing
  is cut through it — not the hand-built roofs it would be wanted for. A
  one-axis odd-span gable reads as a `Vault`. `verify` is the sound half.

### Doorways and straight flights

```python
from heaton_voxel.craft import StraightStair

b.doorway(x, 64, z, "south", door="minecraft:iron_door")   # buttons both sides
stair = StraightStair((x, 64, z), "north", 4, width=2)     # first tread, heading, treads
b.flight(stair, floor_y=stair.story_levels()[1], rail="minecraft:oak_fence")
```

`doorway` cuts the opening, places the door whole, and gives an **iron**
door a button on each side, on a wall block that conducts. A button on
glass sticks and opens nothing, so a doorway with no conducting wall beside
it is refused before anything is written -- a `Refused` naming each side
that has none. Then the plan is audited (`Builder._audit_plan`), as a
wall's is: a door with no floor under it, which the game drops at the next
block update, or a cut that leaves a torch beside the doorway on nothing,
is a `Refused` naming each fault, before anything is written. The hung door
is checked from both sides by the same rule the walk check uses.

`StraightStair` is a switchback's run without the turn: tread `k` is `k`
rows along `heading` and `k` levels up, every tread after the first stands
on the wood the level below laid for it, and `claimed(y)` (shared with
`SwitchbackStair` through `StairRule`) includes the head room the treads
below put into every level above them. `story_levels()`, `entry()` and
`exit()` are the floors it joins and the cells you step from and onto;
`well_rail(floor_y)` is where a railing goes round the opening.

`Builder.flight` cuts only the floor named by `floor_y`, at exactly the
cells the stair claims there, and refuses, listing every fault, when a tread
or its wood would land on something, when a step has less than `HEAD_ROOM`
clear above it (the sky past the top of the world is clear), or when the
cells it needs are already claimed by an earlier flight from the same
Builder, or by one of its `approach`es -- the refusal says which. Flights
stacked in one column leave
neither of them head room. Then it walks the plan both ways, from the floor
in front of the first tread to the floor past the last, before a block is
written, so both floors must already be there (`walk=False` to skip).

### Furniture

```python
from heaton_voxel.craft import Builder, Frame, Piece

b = Builder(save)
chair = Piece.seat((0, 0), back="north", stair="minecraft:oak_stairs")
table = Piece.table((0, 0), (1, 1), leg="minecraft:oak_fence",
                    top="minecraft:oak_pressure_plate")
couch = Piece({(0, 0, 0): "minecraft:spruce_stairs[facing=north]",   # its own
               (0, 0, 1): "minecraft:red_wool",                      # cells,
               (0, 0, 2): "minecraft:red_wool"}, name="couch")       # facing south
b.furnish([table.at(x, 63, z),                       # on the floor block at y=63
           chair.at(x, 63, z - 1),                   # its back to the north
           couch.turned(Frame((cx, 63, cz), "east")),  # turned: back west, runs east
           Piece.bed((0, 0), (0, 1), bed="minecraft:red_bed").at(bx, 63, bz),
           Piece.stack((0, 0), (2, 0), block="minecraft:bookshelf",
                       height=3).at(sx, 63, sz)],
          room=(x0, z0, x1, z1), doorstep=(dx, 63, dz))  # walked before and after
spout = [(dx, dy, dz) for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))
         for dy in (1, 2)]                   # where a fountain's spout runs
fountain = Piece(cells, name="fountain", spill=spout)  # cells: its basin,
b.furnish(fountain.at(fx, 63, fz), room=..., doorstep=...)  # pillar, spout
```

A **`Piece`** is a small rule -- `(dx, dy, dz)` cells to blocks, in the
piece's own coordinates -- and **one height convention holds for every
piece: `dy=0` is the cell your feet stand in, directly on the floor block
the piece stands on.** A seat, a table's top or its legs, a bed, the bottom
of a shelf all start there, and nothing reaches below it. A piece is placed
by a `Frame` whose origin is that floor block: `piece.at(x, y, z)` stands it
there unturned, its `(dx, dy, dz)` at `(x + dx, y + 1 + dy, z + dz)`, and
`piece.turned(frame)` turns it -- its cells through `Frame.cell`, one row
up, and its states as a `framed` write turns them, a property left at its
default turned too, so a bare stair (facing north) faces east in a frame
facing west, a bed's head goes where the frame puts it and a mirrored
door's hinge changes sides. A piece placed already is placed again inside
another frame by composing the two (`Frame.within`), so a room laid out
once on a floor at `y=0` of its own frame is turned with the room. The
suburban house's furniture takes the same floor block (its `fy`); the
yellow tower's layouts put the cell on it at `dy=1`, and the Roman
scripts' `y` is the feet cell itself.

**A seat is named by its back.** A stair's full side is the side it faces,
so a chair's backrest is its `facing`: `back="west"` is a bench against a
west wall, sat on facing the room. Named by the way the sitter looks, every
seat comes out backwards -- the curia benches in JeffWorld's Roman forum
face the room with their seats against the walls.

| call | does |
| --- | --- |
| `Piece(blocks, *, name="piece", spill=())` | any piece: `{(dx, dy, dz): block}`; `spill` its own cells its water may run into |
| `Piece.seat(corner1, corner2=None, *, back, stair, ends=None)` | a chair (one cell) or a bench or sofa (a run) of bottom `stair` facing `back`; `ends` an arm past each end of a one-row run, facing the seat |
| `Piece.table(corner1, corner2=None, *, top, leg=None, cloth=None)` | `top` on the floor (a counter), or on a `leg` under every cell -- a fence and a pressure plate or a slab; `cloth` over it |
| `Piece.bed(foot, head, *, bed)` | a bed facing from `foot` to `head`, one placement, both halves |
| `Piece.stack(corner1, corner2=None, *, block, height=1, dy=0)` | `height` rows of `block` from `dy` up: shelves, a wardrobe, a rug, cupboards over a counter |
| `Piece.lamp(cell=(0, 0), *, lamp, post=None, height=None)` | a lamp standing on the floor, or on `height` blocks of `post` (one) |
| `Piece.pendant(cell=(0, 0), *, lamp, ceiling, chain=None, links=0)` | a lamp hung from the ceiling block at `dy=ceiling`, on `links` of `chain`; a lamp with a `hanging` property hangs |
| `.at(x, y, z)` / `.turned(frame)` | the piece placed on the floor block `(x, y, z)`, or by `frame` |
| `.blocks` / `.cells()` / `.placements()` / `.frame` / `.name` | its own cells; a placed piece's world cells, its placements (a bed by its foot), the frame placing it |
| `.spill` / `.spill_cells()` | its own spill cells; a placed piece's, placed and turned with it into world cells |
| `Builder.furnish(pieces, *, room=None, doorstep=None, walk=True, overwrite=False)` | place them, every one or none; a `FurnishResult` |

- **Two-block things are one placement.** A bed, a door and a tall plant
  come whole, given by either half or by both, as the yellow tower's
  layouts list a bed; two halves that do not make one thing are an
  `NBTError`, and so is an upper half given at `dy=0`.
- **Water in a piece is held by the water check.** A piece may hold water
  -- a tub's, a fountain's or a trough's sources, a waterlogged block, a
  bare sea pickle, kelp -- and `furnish` refuses one whose water gets out,
  naming every cell it would run, fall or waterlog into, unless the cell
  is in the piece's `spill`: its own `(dx, dy, dz)` cells, placed and
  turned with its blocks (`spill_cells()`), the water carried on through
  them and the first cell past them the leak -- the air a spout pours
  through into its basin. The suburban house's two tubs in JeffWorld hold
  their water, and its Roman fountain at (350, 350) holds its own exactly
  with the four cells beside its spout and the four under them as that
  spill (both read 2026-10-22). A spill under the floor row, on one of the
  piece's own blocks, or given to a piece with no water is an `NBTError`.
- **Refused as a piece is made** (`NBTError`): air, lava -- which no water
  check follows -- and flowing water (`minecraft:water` at a level from 1
  to 15), which the game makes from its sources: write the sources; a
  `dy` under 0, a seat's `stair` naming
  its own `facing` or `half`, a bed's naming `facing` or `part`, a bed's
  head not beside its foot. Every block is named, never a palette's (pass
  `b.palette[role]`); a `Material` is a seat's stairs or a stack's block,
  and a `TypeError` where a piece writes no one form of it; a `Mix` is a
  `TypeError` anywhere, since a piece is placed and a placement is one
  block. Whether the game has each block is asked by the Builder that
  furnishes it (`Builder(allow=)` passes a modded one).
- **`furnish` places every cell through `place`**, so a stair seat takes
  the corner shape its neighbors give it and a fence leg joins what stands
  beside it, as the game would. Written in piece order, each piece's
  placements in world cell order. Before the first write it refuses, each
  step naming every fault: two pieces in one cell (a bed with an amphora
  on its head, which the Roman insulae left as lone bed feet); a block the
  game lacks, a chunk not generated or not finished, a height past the
  world; a cell holding anything but air -- furniture never writes into a
  wall, the suburban vanity's lesson -- unless `overwrite=True`, while a
  placement already standing as planned, apart from what a block update
  derives, is left and counted `already`; a cell a flight or an approach
  this session built claims, whatever `overwrite` says; and what the survival audit
  (`Builder._audit_plan`) finds the plan would add: a lantern under nothing
  that holds it, a carpet on air, a lone half, a chest under a block that
  conducts power.
- **Then the room is walked**, from `doorstep` (the block you stand on to
  come in) over `room`'s columns, `(x0, z0, x1, z1)`, before and with the
  plan laid over it, by `reachable`, both ways. A cell you could get to
  and back from before -- walking, or with a jump, as onto a dais -- and
  can still stand on after, must still be so: one cut off is **sealed** --
  a bookshelf stack one cell from the wall seals the floor behind it, and
  every plan draws a finished room -- one reached and not left is
  **one-way** (cupboards over the floor beside a slab dais: you step up
  onto it and put your head into them stepping off), and one you walked
  to before and now reach only by jumping **now needs a jump**: a counter
  across the only way through. A cell a piece now stands on is furnished,
  not lost, and so is the floor under a piece's water, a tub's, which
  nobody walks in; a cell one-way before the call is not the call's, as
  the audit leaves a fault that stood before; and a doorstep a piece covers is a
  refusal of its own. `room` and `doorstep` are required unless
  `walk=False`. The walk vouches for nothing past the room's and the
  doorstep's columns, so a piece with a cell outside them is an `NBTError`
  before anything is read -- a shelf next door, across its only way in,
  would seal that room unseen -- and a piece in the room that closes the
  way on into a space beyond it is judged only when `room` takes that
  space in too. Name the room you mean: one whose only way round leaves
  those columns reads as sealed.
- **Last, the water** (`Builder._contain_plan`, the one water check):
  every way water gets out with the plan laid -- a tub's through a gap in
  its rim, a spout's past its basin, somebody's pool through the block a
  piece was placed over with `overwrite=True` -- outside the pieces'
  spill, each a `Leak` in one `Refused`. There is no seal: furniture keeps
  its own water in, and keeps clear of anybody else's.
- `FurnishResult` counts `pieces`, `placements`, `blocks` (both halves of
  a bed), `already` and `written`, and `reach` is the walk with the
  furniture in it. Like `Builder.place`, `furnish` writes states only:
  `overwrite=True` over a chest leaves the chest's block entity behind.

### Railways

```python
from heaton_voxel.craft import Builder, Railway

line = Railway([(-961, 66, 13),    # the end of the line being extended
                (-958, 63, 13),    # down off the platform, one per block
                (-912, 63, 13),    # level across the flats
                (-909, 60, 13),    # down through the portal
                (-744, 60, 13),    # the bore somebody already dug
                (-740, 64, 13),    # up the ramp
                (-687, 64, 13)])   # and onto the surviving line
print(line.verify(save))           # every reason it will not run, before
b = Builder(save)
print(b.railway(line, seal="minecraft:cobblestone"))
b.finish(connect=False)            # then save.save()
```

A line is a rule, like a stair: waypoints in, every block of the line out.
A waypoint's `y` is the **rail's** own block. Between waypoints the line runs
straight along x or z and is level or climbs one block per block; anything
else is refused rather than guessed, so put a waypoint wherever the gradient
changes and at every corner. From the cells the rule derives each rail's
`shape` (straight, curved at a corner, `ascending_<d>` toward the higher
neighbor); a powered rail on a redstone block on every climb and every
`boost_every` level cells; and the head room — `clearance` clear blocks over
each support, the rail's included, and `HEAD_ROOM` on the low side of every
change of level, for the reason a stair tread needs it.

| call | does |
| --- | --- |
| `Railway(points, *, clearance=2, boost_every=26, bed, power)` | the rule; `boost_every=None` lays no boosters, `bed` goes under anything that cannot hold a rail, `power` under each booster |
| `.cells` / `.shapes` / `.boosters` / `.state(i)` | the line, cell by cell, and the rail the rule lays in each |
| `.head_room(i)` / `.running_space(i)` / `.support(i)` | what each cell needs clear above its support, those cells, and the block it stands on |
| `.runs_on(rail, i)` | whether a rail already standing in cell `i` joins the line — how the end being extended is kept |
| `.verify(save, *, overlay=None)` | every reason it will not run: a missing rail, shapes that do not meet, a support that drops a rail, water in or beside the running space, a blocked head room, a walk that only goes one way |
| `Builder.railway(line, *, overwrite, seal, through)` | lay it, refusing before writing anything; returns a `RailwayResult` |

**`verify` checks what no picture shows.** The game keeps a rail only on a
*rigid* top face, which leaves, fences, walls, panes, path blocks, farmland
and bottom slabs are not, though each holds a player. A climbing rail also
needs one level with it where it climbs to. Sand or gravel with a hole
under it falls and takes the rail too. Water beside the running space runs
in the first time anything near it updates. And a ramp in a tunnel two
blocks high walks up and not back down. `overlay=` reads a plan of
`{(x, y, z): block}` laid over the save, so a line is checked before a
block of it exists.

**`railway` goes through the ground the way `road` does**, cutting what
stands in the running space and laying `bed` under whatever cannot hold a
rail; `RailwayResult.removed` lists by block everything it took out. It
refuses a registered pad or reservation anywhere its plan writes, seals
included (`through=` for a deliberate crossing), a rail it
does not own (`overwrite=True` to lay over it — a rail that already runs on
into the line, like a station stop, is kept as it is), cutting the block
another line's rail stands on, water touching the line (`seal=` names a
full block to wall each such cell off with, held to the one seal rule --
see "A plan that lets water out is refused, or sealed" -- before anything
is read, whether or not the line finds any water), and any plan whose
`verify` is not clean. Then it verifies the written line again.

### Machines: a circuit placed, checked and proven

```python
from heaton_voxel.craft import Frame, Worksite
from heaton_voxel.craft.build.machines import LampSwitch

switch = LampSwitch(casing="minecraft:stone")
placed = switch.turned(Frame((x, y, z), "west"))  # y: the floor block under the lever
site = Worksite.open(world, (x0, z0), (x1, z1), name="lamp-switch")
b = site.builder()
r = b.machine(placed, doorstep=placed.world_cell((0, -1, -3)),
              dig=True, name="lamp-switch")  # every check first, then one write
print(r.describe())          # written, standing, cleared; the proof; not judged
print(r.proof)               # run, 26.4: the game ran this exact layout ...
report = b.finish()          # report.machines: every machine checked again
```

`Builder.machine(placed, *, doorstep=None, walk=True, dig=False,
overwrite=False, spill=(), name=None, proof="model", allow_destruction=False)`
writes a placed `Circuit` -- a rule's `.at(x, y, z)` or `.turned(frame)`, or
any circuit's (see `heaton_voxel.craft.build.machines`, below) -- at rest,
the way every craft writer writes its rule: every check over the whole of it
first, every fault of a check named in one refusal, then one write, or none.
A refusal before the write leaves the save, the journal, the claims, the
session's record of its machines, its reservations and `rng` as they were;
nothing draws from `rng` at all. The circuit's every cell is written as the
circuit settled it, each block that keeps a block entity with the contents
its part declares, each item frame and minecart it holds standing or
hanging in its cell, its volume kept empty, and nothing else touched.

**The checks**, in the order made -- the plan's fourteen, as phase 3 makes
them:

0. a session whose worksite was restored: a plain `NBTError`, as from every
   writer;
1. the arguments, before anything is read: `placed` not a placed `Circuit`;
   a flag not a bool; a `doorstep` not three whole numbers, or left out
   while the circuit has a control worked by hand and `walk` is on; `spill`
   not world cells; `proof` none of the five levels; a `name` that is no
   non-empty string, or one a pad or a reservation already has -- each an
   `NBTError`;
2. what nothing here writes yet, read off the circuit and the generated
   facts: a rail, a piston's arm or a moving piston -- no part writes
   either, and a machine is written at rest, its pistons retracted, so
   this is a guard (`it holds a piston's arm -- <where> -- and a machine is
   written at rest, its pistons retracted`) -- and a machine that needs
   something of where it stands, but the sky over a daylight detector,
   which check 5 judges -- one `Refused` naming each. A piston is
   written, and its strokes judged at check 13; a machine that destroys what it
   reaches -- a circuit `destructive`, as one declaring a flight is (a
   flying machine moves itself, and with its far dock broken would fly on
   through the world) -- an `NBTError` without `allow_destruction=True` and
   refused from a Builder no worksite made; and lava or flowing water among its cells,
   an `NBTError`. A block entity and an entity are written ("What a
   machine holds, and what stands on it", below);
3. the proof (`proof_of`, below): the layout looked up by its digest, turn,
   hand and site in the verdict table -- the generated one, with every
   verdict file the Builder was handed merged in (`Builder.verdicts`) --
   against `level.dat`'s DataVersion. A layout the game failed is refused
   whatever `proof=` says; one below `proof=` is refused, saying why and how
   to earn it -- `tools/probe_machines.py`, and for a layout the probe does
   not know, a session's own or a rule in another casing,
   `tools/bench_machine.py --record`, its file handed to
   `Builder(verdicts=)`; the bench alone where a bench file holds the
   verdict at its turn and hand;
4. a world that runs other rules than the test server ran the verdicts by,
   every fault in one refusal: one whose `level.dat` enables
   `redstone_experiments` (`read_flags(save).experimental`), since the test
   server runs the default wire evaluator and nothing here models the
   other; and, for a machine standing a minecart, one that enables the
   `minecart_improvements` experiment (`read_flags(save).experiments`, by
   its feature flag or by its pack), under which a cart moves by other
   rules -- `AbstractMinecart.useExperimentalMovement` picks
   `NewMinecartBehavior` over `OldMinecartBehavior` by that flag -- while
   the test server's flags leave it off (`proven.DISABLED`): `"the world
   enables the minecart_improvements experiment, under which a minecart
   moves by other rules (AbstractMinecart.useExperimentalMovement), and
   the game's test server runs every verdict with it off
   (proven.DISABLED)"`. A machine standing no cart is not refused for it;
5. states, chunks and heights, as `_commit` refuses them: every state one
   the game has, every chunk the cells, the volume and its entities' cells
   reach generated and finished, every height inside the world; and, with
   the chunks read, the sky over each daylight detector
   (`world_needs()`): the dimension the overworld, and every cell over the
   detector to the world's top empty with the plan laid, else one fault
   naming the detector and the first block over it -- stricter than the
   game, whose sky light passes glass, which the fault says;
6. versions, every fault in one refusal, in this order: every chunk its
   cells, its volume and its entities stand in, written or not, and every
   entity chunk it writes an entity into, no newer than `level.dat`, each
   named -- the lower tier refuses a paste into such a chunk only when its
   turn comes, after the pastes ahead of it have landed; every block entity
   it writes stored in a chunk at a DataVersion its contents were read from
   the game at (`contents_facts.PROBED_VERSIONS`, in
   `contents.version_fault`'s words); every entity it writes stored in an
   entity chunk -- the one there, or the new one its paste makes at
   `level.dat`'s DataVersion -- at one an entity was read from the game's
   test server at (`contents_facts.ENTITY_VERSIONS`), one that records none
   named as such; and every item a block entity or an entity it writes
   holds one the game of that chunk has (`Contents.missing`,
   `Occupant.missing`). A block entity or an entity left as it stands is
   not written, so the last three clauses do not ask of it, and the first
   asks only of the chunk it stands in;
7. the proof again, with the DataVersion of each chunk it stands in;
8. no cell of its claim -- its cells, its volume and the cells its
   entities stand or hang in -- claimed already by a flight, an approach or
   an earlier machine of the session, each named;
9. what stands in its cells. First each declared stroke, by the pose it
   stands in (`standing.stroke_poses`): one found `moving` -- a moving
   piston among its cells -- is refused, since nothing here settles a
   stroke; one found `out`, its arm out and its blocks moved, is left as it
   stands, every cell of it counted `already`, the sweep cell holding the
   moved block among them, and `MachineResult.strokes` says so, the rest
   check at 12 then judging the world's own fixed point (a piston out with
   its lever on stands; one out with nothing powering it would come back,
   a fault); `rest` and `neither` go on cell by cell. Then each cell its
   rule lets grow (`placed.world_grows()`, from the circuit as handed,
   since no growth travels in a schematic) holding what grows there -- a
   cane over a farm's first, a fruit in a stem's sweep, an attached stem
   in its stem's cell -- is left as it stands, a void in the paste, and
   counted in `MachineResult.grown`, asked before `dig=` and `overwrite=`
   are: cane, a pumpkin and a melon are vegetation to `dig=`, and asked
   the other way round a second write over a farm would take its harvest.
   A crop's cell (`Part.crop`) is a part's cell like any other: found
   holding its plant at another age it is left as it stands -- a young
   nether wart as *already standing*, since `proven.PLAYED` holds the
   wart's `age`, and not counted in `grown`; a farmland crop, whose age no
   trace has played, by its growth, and counted there -- and found empty,
   the row after a harvest, it is planted as the part says. So a harvester
   laid again over itself keeps what is growing and replants what was
   cut, which is the way to replant it, since a cut leaves each plant's
   cell empty and every plant is walled in: by hand, the gutter's glass
   wall beside a plant is broken, the plant set on the soul sand through
   the gutter and the glass put back (`PistonHarvester.describe()`).
   Then every other cell: each holds its block already, which is left as
   it stands -- a running machine's lit lamp and thrown lever stay as they
   are, compared modulo play -- or air. `dig=True` takes what an earthwork
   writer takes (natural ground, cover, a tree, an ore), and
   `overwrite=True` anything but water or lava, which no machine is written
   into; `MachineResult.removed` counts what went, by block. A block that
   keeps a block entity, the cells its entities stand or hang in, and the
   entities in its claim are judged as "What a machine holds" says (below).
   Any entity in its claim that the rule does not hold refuses the machine,
   since nothing here removes an entity and what one would do to the
   machine is not judged. So a LampSwitch, which holds no entity, is
   refused over an item lying on its line, in the words `"a minecraft:item
   stands at (<x>, <y>, <z>), in the machine's claim: nothing here removes
   an entity, and what it would do to the machine is not judged -- move
   it, or move the machine"`, `(<x>, <y>, <z>)` being the item's `Pos`;
   and one that comes into the claim after the write is listed by
   `finish()`. **A flying machine's engine** -- a circuit declaring flights
   -- is read first by the whole pose it stands in over its claim
   (`standing.flight_poses`): at rest, whole `k` cycles along a flight, a
   moving piston among its cells, or none. Found whole in a pose of a
   flight -- a lever left on and a lamp left lit are the pose still -- every
   cell its rule lays at rest and every cell of its volume that pose fills
   is left as it stands and counted `already`, and `MachineResult.flights`
   says where; found moving, it is refused (`its engine is mid-flight -- a
   moving piston at (x, y, z) -- and nothing here settles a flight`); found
   in no pose with a block of its engine in a cell its rule leaves empty at
   rest, it is refused naming the first such cell, or, where the engine
   stands whole in a pose of a flight, the first cell that pose fails -- a
   stranger in its corridor or a dock gone -- since half an engine is no
   machine to write round. In no pose with none of its engine out of
   place, a site it has never stood on, it is written at rest, cell by
   cell. A block left in its corridor is refused so, and
   `FlyingMachine.describe()` says why (below);
10. what the plan would leave that the game will not keep (`_audit_plan`);
11. water the plan would let out (`_contain_plan`), but into the cells
    `spill=` names and the volume the circuit keeps for a `flow`;
12. its signals, over the world with the plan laid, each block entity and
    entity it writes laid as it will be stored
    (`machines.standing.signal_check`): the surroundings rule, below; then
    rest, every cell of the model's twelve families, the five containers, the
    arm, the moving piston, the observer and the daylight detector judged at rest as its next update leaves it
    (`redstone.rest_state`), and **a jammed piston of the machine's own**
    refused: `<jammed>: a piston held back at rest extends at its next
    update once what holds it has gone -- at once where that stands beside
    it -- and no rule here declares one` (what holds it may be the
    thirteenth block of a line, and taking it away sends the piston no
    update: `checkIfExtend` is called from `neighborChanged`, `onPlace` and
    `setPlacedBy` alone, javap, 26.3), while a jammed piston of the
    world's beside the machine adds no fault; then the declared nets, each
    sink of a signal net reached from its levers (`redstone.unreached`), a
    piston among the sinks read `"extended"` or `"retracted"`, and each sink
    of an items net by the hoppers' routes (`redstone.unreached_items`). One
    `Refused` holds every fault of the check, the surroundings' first. A
    cell or a net the model cannot judge is named in the result, and is a
    fault unless the proof is `run`, `equivalent` or `tiled` -- at
    `tiled` the game ran the rule's tiling at 1, 2 and 3 units, and judged
    what the model does not: an observer's pulse, a furnace's faces;
13. motion (`machines.standing.motion_check`, over the world with the
    writes laid): each piston, in `(y, z, x)` order of its world cell,
    judged from the rule's rest -- a stroke found `out` laid back at rest
    first, one found `moving` named as not judged -- by replaying its
    extension and its return with the motion model (`motion.replay`) and
    finding its faults (`motion.check`, claimed the circuit's `claim()`,
    popping only what grows: each cell of `world_grows()` holding a block
    its rule lets grow there, which a farm's piston cuts as the rule's own
    work -- a crop's plant among them, which a stroke enters to cut --
    while a pop of anything else, or anywhere else, stays a fault):
    a travel the game does not make, one that writes a
    cell the machine does not claim, and one that pops a block, each a fault
    opened `stroke '<name>': ` for a declared stroke. What its own cell
    holds is read first: nothing readable, or a moving piston, is named as
    not judged, and any block but the rule's piston is a fault, the model
    asked nothing. Then what only a declaration can say: a block the
    extension pushes that is no block of the machine; for a declared stroke
    a push set other than its `moves`, the cells the extension leaves other
    than `world_pose(name)`, a block the return pulls back that the
    extension did not move, and, with `returns`, the stroke's cells after it
    other than the rest -- each crop's cell the stroke cuts
    (`world_cuts(name)`) expected empty, the rest having the plant there,
    so **a cutting stroke comes back with its cut cell empty and is still a
    stroke that returns**; declared `returns=False` instead, gate 8 would
    stop asking the game for the retraction -- without it, each moved block
    not standing where the extension left it -- each a fault naming the
    first cell. A piston
    with no stroke is named, what it would move not judged; a travel the
    model cannot judge is named; two pistons whose cells meet are named
    once a pair, since the order strokes fire in is not judged. One
    `Refused` holds every fault; each entry not judged is named in the
    result, and is a fault unless the proof is `run`, `equivalent` or
    `tiled`, as
    check 12's are. **A flying machine is judged by its flights instead**,
    and each piston a flight's cycle names by its flight alone, never as a
    piston declaring no stroke: its engine, laid back at rest first where
    it was found whole in a pose of a flight (one found moving is named as
    not judged), then each flight in the order its chains run, from rest or
    from where the flight it starts `after` ends, replayed by
    `motion.flight` over the world with the plan laid -- its cycle's
    travels, `"extend"`, `"drop"` and `"retract"`, its step, and a limit of
    one cycle more than it declares. Each a fault whatever the proof,
    opened `flight '<name>'`: it is torn -- a later travel blocked, a travel
    the model cannot judge, no piston where the cycle names one; it stops
    before its cycles, naming the block and the cell that stop it; nothing
    stops it after its cycles; the block that stops it is no block of the
    machine, so its stop is the world's; a travel pushes a block it does
    not carry, pops anything or writes a cell outside the claim; after
    cycle `k` a cell of the claim does not hold what
    `world_flight_pose(name, k)` has there, as it may stand in play; and a
    chain out and back whose steps sum to nothing that does not end at
    rest. A flight starting where one that faulted ends is named as not
    judged. Whatever the proof, a flying machine's result also names as
    not judged what starts each travel -- an observer's pulse as the half
    it watches from lands -- and that a pulse of 2 ticks leaves the pushed
    half where its extension put it, which the motion model replays as the
    rule declares it; each chunk border the box of its cells and flight
    volume crosses, opened as a clock's border entry is (`it crosses the
    chunk border x=<16k> in its flight: ...`), since the test server
    force-loads chunks and a half pushed into a chunk the game has not
    loaded is not judged; and an entity in its flight's way and a player
    riding it. Each is a fault below `run`, `equivalent` or `tiled`, so
    `proof="static"` never writes a flyer. `MotionCheck.swept` holds every
    cell a flight's travels write. A circuit with no piston and no flight
    judges nothing here;
14. the walk from `doorstep` to the cell a player stands on to work each
    control worked by hand, and back, with the plan laid (`walk=False`
    skips it, and says so in `unjudged`). **A hand port nobody walks to**
    (`Port.walked` false, which has no stand: a flying machine's top
    lever, hanging in the air) is left out of the walk and of its box and
    named in `unjudged` whatever the proof -- `the walk to port 'recall' at
    (x, y, z): its rule gives it no stand` -- and `doorstep` is asked for
    only where a hand port is walked to;
15. the write: one paste a chunk, at that chunk's own DataVersion, its box
    tight to the cells it writes and a `structure_void` in every other cell
    of the box, so nothing else in it is touched, each block entity it
    writes in that version's form; then one paste an entity chunk, in
    chunk order, a single `structure_void` carrying each entity it stands
    there in that entity chunk's form under a placeholder `UUID` the paste
    replaces with a fresh one ("What a machine holds", below); all made by
    `_paste_of` and written by one `_commit`, whose last check, a
    worksite's guard, may still refuse it whole. A stale block entity under
    a machine cell goes with the block it belonged to, as a stamp's does.

Then, written, the session keeps its record of the machine and takes its
claim under the machine's name, and reads every cell, every block entity
and entity it wrote, its signals and its motion back. A
cell that does not stand as planned there is a fault in this writer, never a
judgment of the machine: an `NBTError` saying not to save, raised after the
record is kept, so that `finish()` lists the same faults and
`finish(strict=True)` refuses. Every `Refused` the writer raises comes
before its first write. With `name=`, a reservation over the machine's
columns follows, which `road`, `railway` and `approach` keep out of.

**`proof=`** is the least proof level the machine is written at, one of
`PROOF_LEVELS`, strongest first: `run`, `equivalent`, `tiled`, `model`,
`static`. The default, `"model"`, accepts anything but `"static"` -- which
says nothing has run the layout, and must be asked for out loud. Phase 3
makes `run`, `equivalent` and `static`, so by default a machine is written
only where the game has run its exact layout at this turn and hand, over
this site's hash class, in this game, or two layouts of its casing class
there ("Proof: what the game was asked", below); a site whose footprint
crosses a hash seam, at a residue the game did not run, is refused naming
the shifts onto an interior one. The core set's third group makes
`tiled` as well: a rule that declares its tiles (`Circuit.tiles`), whose
tiling the game ran at 1, 2 and 3 units, is written at any other count at
`tiled`, which the default accepts ("The tiled path", under "Proof",
below). Every refusal of a proof is
`proof.refuse_proof`'s, in words chosen by the proof's reason. `python
tools/probe_machines.py --version 26.4 --rule <Rule>` is how a catalog
rule's layouts earn `run`, and `tools/bench_machine.py --record` how any
other layout does -- a session's own, a rule in another casing, a site at a
residue no shipped verdict ran at -- its file handed to `Builder(verdicts=)`
("Verdict files", below).

**The surroundings rule** is phase 1's "nothing else powered". Until the
signal model is whole (phase 4), what passes between a machine and the world
beside it is not judged, so a machine is written clear of it:

- the skin: two blocks clear of every signal source and every signal reader
  it does not own, by the generated facts, and an observer of its own
  watching a cell of its own;
- power past a conductor: no piston, sticky piston, dispenser or dropper --
  which answer power at the cell above them as well as at their own
  (`PistonBaseBlock.getNeighborSignal`, `DispenserBlock.neighborChanged`) --
  within two blocks of a world conductor beside one of its signal sources,
  which may carry that part's strong power on to it;
- light: no ice within `e - MELT_ICE` blocks, no frosted ice within
  `e - MELT_ICE + 4` and no snow layer within `e - MELT_SNOW` of a part that
  lights to block light `e` (a lamp's 15). Every other pass of the Builder
  counts a lamp a lever holds lit as dark (`light.durable_emission`), an ice
  lid over a cave floods it once it melts, and frosted ice melts at less
  light the older it is, and one that melts ages the frosted ice beside it;
- updates: nothing within two blocks of a part that changes in play runs
  anywhere `spill=` does not name -- water by the water model
  (`survey.contained`), lava beside a cell it can run into, or with water
  above or beside it, which turns it to obsidian or cobblestone
  (`LiquidBlock.shouldSpreadLiquid`) -- and no block within one of such a
  part is one the game would not keep: what `survey.unsupported` faults, and
  every other block by its generated footing (`block_facts.footing`), a
  footing no rule here reads being a fault as much as one nothing holds. A
  state play changes sends updates, and water or lava a script wrote, or
  sand over a hole, stands only until one reaches it. Every world cell of a
  declared stroke counts among the parts that change in play, and the
  world is read again with each stroke out (`world_pose(name)` laid): a
  block of the world's that hangs on what a stroke moves away -- a torch
  on the deck block's side -- is a fault, `<state> at <cell> stands on
  what stroke 'deck' moves away: ...`;
- sound: no sculk sensor within hearing of a lever, a button or a pressure
  plate, each of which sends a vibration when it is used, or of a piston,
  which sends one from its base when it moves
  (`PistonBaseBlock.triggerEvent`'s `BLOCK_ACTIVATE` and
  `BLOCK_DEACTIVATE`) -- 8 blocks, 16 for a calibrated one, by squared
  distance as the game measures it -- since it answers with a signal of its
  own, past the skin;
- items: no container the machine does not own -- a block whose block
  entity has slots, or a composter -- in a cell a machine hopper takes
  items from (the cell above it) or one a machine hopper, dropper or
  dispenser puts items into (the cell it faces); no entity it does not own
  within a block of either, or of the cell under a machine container, where
  a hopper minecart would take items out of it -- but an item lying over a
  block hopper under a full block, which that hopper never takes up (never
  a container entity, a hopper cart's pull or a cell items are put into);
  and no machine comparator reading a world block by what it holds, or a
  world item frame, behind it and, through a conductor, behind that
  (`ComparatorBlock.getInputSignal`). An entity reaches a cell's box only
  from within a block of it, so no cart or item the game would find there
  is missed. What stands where an `item_in` or an `item_out` port's face
  looks is the world the port meets: named in `unjudged` (`what the world
  feeds port 'in'`), never a fault, and so is an items net's `joins` at a
  hopper pulling from an `item_in` port's cell or `escapes` at one pushing
  into an `item_out` port's.

Every chunk within those reaches -- 8 blocks round a part that lights, 16
horizontally round a control -- must be generated and finished, since what will
stand there is not known; and a block id the game does not have within two
blocks of the machine is a fault, since a modded world may load it as
something else. Each clause refuses
what may prove harmless; a false refusal is the price until the model
judges the world beside a machine rather than keeping it away. `spill=`
excuses lava as well as water, at checks 11 and 12 and wherever `finish()`
checks the machine again, and so does the volume kept for a `flow`.

**Claims.** A machine's cells, its volume and the cells its entities stand
or hang in are claimed under its name (`Circuit.claim()`), and
`machine` refuses another machine there (`_claimant` names "a machine" where
a machine alone claims a cell, and the flight's or approach's claim where
theirs covers it too). No other writer reads a machine's claim yet -- the
flights, approaches, furniture, shells, extrusions and plantings read only
their own, until each has a machine branch -- so `finish()` checks every
machine the session wrote again, and lists what a later write did to one.

| `MachineResult` | what it holds |
| --- | --- |
| `.name` | the machine's word in every message: `name=`, or the circuit's |
| `.circuit` / `.frame` / `.box` / `.ports` / `.claim` | the placed circuit written, its frame, its world box (cells and volume), its ports in world terms, every world cell it takes |
| `.written` / `.already` / `.cleared` | machine blocks written; cells that held their block, left as they stand; volume cells written air |
| `.removed` | what `dig=` or `overwrite=` took, by block |
| `.block_entities` / `.entities` / `.entities_already` | block entities written; entities written; entities of the rule's found standing in their cells as the rule stands them, and left |
| `.kept` / `.unread` | machine blocks standing already, and left, whose block entity holds other contents than their rule's (`overwrite=True` writes the rule's); those whose block entity this library does not read at its chunk's DataVersion, so what it holds is not known -- neither counted among the rule's |
| `.proof` | the `Proof` it was written at |
| `.strokes` | how each declared stroke stood at the write, `((name, pose), ...)` in name order -- `"rest"`, or `"out"` for one found out and left as it stands -- and empty for a circuit declaring none |
| `.flights` | where a flying machine's engine stood at the write (`standing.flight_poses`): `("rest", 0)`, or `(flight name, k)` for an engine found `k` cycles along a flight and left as it stands -- told apart by `k`, 0 only at rest, since a flight may be named `"rest"` -- and empty for a circuit declaring no flight; `describe()` says `flights: at rest` or `flights: the engine stands <k> blocks out along '<name>', left as it stands` |
| `.grown` | how many cells it found holding what its rule lets grow there (`Circuit.grows`) and left as they stand: a cane over a farm's first, a fruit in a stem's sweep, an attached stem in its stem's cell; counted nowhere else, and 0 for a circuit that grows nothing |
| `.unjudged` | `"<cell or aspect>: <why>"` for everything the static checks read and did not judge -- never empty: what a control powers inside the machine beyond its declared nets is not judged until phase 4; where it holds a hopper, a dropper or a dispenser, where items go outside its declared item nets and when a hopper moves them; where it holds an entity, what its entities do once the game loads them; where it holds a piston, what a stroke does to whatever stands in its way that is no block -- a player, a mob, a cart, an item -- and the order strokes fire in; where it holds a daylight detector, the detector's cell -- its power is the sky's -- and what the sky and the clock give it, rain and thunder reading as dusk; where it is a clock -- a loop the model finds among its cells, or a daylight detector -- each chunk border the box of its cells crosses (`it crosses the chunk border x=<16k>: ...`); where it flies, what starts each travel, each chunk border its cells and flight volume cross, and entities and a rider (check 13); each hand port nobody walks to (check 14); and `declared nets: none` only for a circuit holding a signal source or a `power_in` port that declares no net, since one with nothing to drive a net has none to declare |
| `.reach` / `.pasted` | the walk to its controls and back (None where nothing was walked); the lower tier's result of each paste, in the order written |
| `.describe()` | the result one fact a line: what was written, left and cleared, what was taken, what its blocks hold and what stands in it (`block entities written: N; entities written: M (K already standing)`, where it holds either, and a `kept as they stood: ...` line for each of `kept` and `unread` that counts any), for a circuit holding a piston how its strokes stood (`strokes: deck at rest`, `deck out, left as it stands`, or `none declared`), where it left any grown cell `grown, left as they stand: N cells holding what its rule lets grow there`, the proof and, where the Builder was handed any, the verdict files read for it (`verdicts: the shipped table and <file>`), and, for each chunk the machine's block entities stand in at another DataVersion than the verdicts' game, whether the newest game's own chunk fixer turned every case of their kinds read there into its own (`contents_facts.carried`), which says nothing of the chunk's blocks and leaves the proof as it is, the checks made, that the proof line says whether the game has run the machine, and what was not judged |

**`finish()`** checks the session's machines again as its last pass, in the
order written, over the world as it then stands: written cells as written
but for what a block update derives, cells that stood already as they may
stand in play, each block entity and entity it wrote holding what its
rule's holds, no entity in its claim that its rule does not hold, the
volume empty, and the signals by the same signal check with the cells the
write excused. Each fault goes in `BuildFinish.machines`
(`"machine '<name>': <fault>"`) -- an item a later write of the session
put on a LampSwitch's line is `"machine '<name>': (<x>, <y>, <z>): a
minecraft:item stands in the machine's claim, which its rule does not
hold"` -- and `machines_checked` counts the machines;
for a machine proven `run`, `equivalent` or `tiled`, each entry the signal check did
not judge goes in `machines_unjudged` (`"machine '<name>': not judged:
<entry>"`), and below those levels each is a fault in `machines`, so nothing
it did not judge goes unnamed. **A machine holding a piston is read by pose
first**: a stroke found `out` or `moving` is compared as `verify` compares
it -- held conserved mid-stroke, never cell by cell against the rest -- and
named once in **`BuildFinish.machines_not_at_rest`**, never a fault
(`"machine '<name>': not at rest: stroke 'deck' stands with its arm out"`,
or `... is mid-stroke, a moving piston at (x, y, z)`); **a machine found
grown** likewise, each cell its rule lets grow holding what grows there
one line (`"machine '<name>': not at rest: grown: (x, y, z) holds
minecraft:sugar_cane[age=0]"`), never compared nor held empty, and its
other cells held as in play; **a crop's cell found empty** (`Part.crop`),
the row after a harvest, likewise at rest, one line in cell order among
the grown, as `verify(at_rest=True)` says it (`"machine '<name>': not at
rest: cut: (x, y, z) is empty, where its rule plants
minecraft:nether_wart"`), the cell neither compared nor asked for; **a flying machine away from its rest dock**
likewise, by the whole pose its engine stands in, one line, `"machine
'<name>': not at rest: flight 'out': the engine stands 3 blocks out along
'out'"`, or `its engine is mid-flight, a moving piston at (x, y, z)`, its
cells and volume not compared with the rest; then the motion
check over the world as it stands, its faults faults and its entries not
judged treated as the signal check's are, so a later write that stands a
block in the sweep, or an immovable one in the push line, is a fault of the
machine. The repr ends ` <k> machines checked again:
<f> faults, <u> not judged` whenever a machine was checked, followed by `,
<n> not at rest` only where a machine stood away from rest, and
`strict=True` refuses on any machine fault. A session whose journal is empty
-- every machine it laid stood already, or it only carried entities in a
paste of voids -- gets this pass alone, the others empty (connections
`None`, empty heightmap and light results, no POI dropped); one that did
neither still raises "nothing was built". On a 26.3 test scene a LampSwitch
`machine()` call takes about 20 ms and its `finish()` about 10 ms.

#### What a machine holds, and what stands on it

A block that keeps a block entity is written with what its part declares
(`placed.world_block_entities()`, each a `craft.Contents`), and a cell an
item frame, a painting or a minecart of the machine hangs or stands in with the entity
its part puts there (`placed.world_entities()`, each a `craft.Occupant`):
a hopper's items, at `TransferCooldown` 0, a comparator's output, a
lectern's book and page, a frame's item and its turn, a painting's variant,
a cart's load. Each is rendered as the game stores it
where it goes ("`heaton_voxel.craft.contents`", below): a block entity by
`Contents.nbt` at the DataVersion of the chunk it goes into, the game's own
empty block entity of its kind at that version with the intent laid over
it, so a 26.2 chunk is given a 26.2 block entity -- a furnace's times as
shorts, no `speed_multiplier` -- a 26.3 chunk a 26.3 one and a 26.4 chunk
a 26.4 one, in the one
paste of that chunk. Entities are written after the blocks, one paste an
entity chunk, in chunk order, each a single `structure_void` -- in the
cell of the chunk's first entity in `(y, z, x)` order, the one cell of the
claim a worksite's guard admits as the paste's block write, each entity's
cell admitted as a spawn -- carrying each entity the machine stands in
that entity chunk, in that order, rendered by `Occupant.nbt` at the
DataVersion of that entity chunk (the one stored there, or the new one the
paste makes at `level.dat`'s), each holding the placeholder `UUID`
`Circuit.to_schematic` gives it -- `[1752592248, 1701604705, 1667760128,
k]`, `k` its place among the machine's entities counted from 1, so no two
share one, in one paste or across them -- which the paste replaces with a
fresh one. A paste of voids journals no block, so a session that only
carried entities gets `finish()`'s machine pass alone.

**Occupancy**, check 9, cell by cell once each declared stroke's pose has
been read (a stroke found `out` counted `already` whole, one found
`moving` refused); entities are read once over the claim's box, each in the
cell its `Pos` falls in:

| cell | stands there | outcome |
| --- | --- | --- |
| a block that keeps a block entity | its block, holding a block entity of its type with the rule's contents (`Contents.read` at its chunk's DataVersion) | left: `already` |
| the same | its block, holding other contents | left, counted in `kept`; `overwrite=True` writes the rule's |
| the same | its block, holding a block entity this library does not read at that DataVersion | left, counted in `unread`; `overwrite=True` writes the rule's where check 6 lets it |
| the same | its block, with no block entity or one of another type | written, block and block entity (nothing taken) |
| the same | anything else | as any cell: air written over, `dig=` and `overwrite=` as they take, water and lava refused |
| an item frame's or a cart's cell | air | nothing written |
| the same | what `dig=` or `overwrite=` takes, never water or lava | air written, counted in `cleared` and `removed` |
| the same | any other block | refused |
| the same, its entities | one of the rule's id standing as the rule stands it -- a frame facing its way, hung there by its `block_pos` | left whatever it holds (`entities_already`): nothing here removes an entity |
| the same | none | the rule's written |
| any cell of its claim | any other entity -- an item, a mob, a cart of nobody's, a frame hung otherwise | refused, naming where it stands |

What would make the game drop an item frame or a painting of the machine
is refused (`ItemFrame.survives`, and `HangingEntity.survives`, which asks
a painting the same and one thing more: the block behind a painting one
block square must be solid or a repeater or a comparator, read with the
plan laid over the world, a cell that cannot be read refused too). That is a fence, a wall or a shut gate under the
frame, the world's or the machine's own, whose collision rises into the
frame's cell and meets it. It counts as it stands, and as the next block
update beside it (`finish()`'s connect pass makes one) joins it to what
stands there with the plan laid. It is also a painting, an item frame or a
glow item frame of the world's standing outside the claim, hung where the
game hangs it (by its `block_pos` within 16 blocks of its `Pos`), facing
the frame's way, whose box reaches the frame's. The two cannot both hang
(`HangingEntity.canCoexist`): the machine's frame is dropped for a hanging
entity facing its way that meets it, and so is a painting, or a frame of
the world's that is not fixed. Each asks on a clock of its own
(`BlockAttachedEntity.tick`), and the first to ask is dropped while the
other hangs on, so the game may drop the world's painting or frame rather
than the machine's frame -- and where the world's is a fixed frame, which
the game keeps anywhere, it always drops the machine's. A frame reaches
only in the frame's own cell. A painting can reach from 7 cells clockwise
and down to 8 counterclockwise and up of the cell it hangs by, the largest
the game allows, since its variant's size is not read. It is also the
world border, where the frame lies within a block past its walls. The
border's collision is everything past the whole blocks its walls stand in
(`StaticBorderExtent.updateBox`), and the game asks it of a frame, beside a
block's (`HangingEntity.hasLevelCollision`), only near the walls
(`WorldBorder.isInsideCloseToBorder`): a frame whose cell lies in that
collision is dropped where its position is within a block past them, and
never asked further out. A border stored moving runs from its size to
its target once the world loads (`WorldBorder.applyInitialSettings`), and a
frame it would meet that way at any size on the way is refused, since
whether the game asks the frame while the border passes is a matter of
timing. Where the walls stand is `_plan.border_walls`, the one home of that
rule, which `PlanView.in_border` reads too. No wall stands further from the
origin than 29,999,984, the game's default limit (`_plan.BORDER_REACH`); a
dedicated server that lowers it (`max-world-size`, in a file no save holds)
is not judged. A border holding a figure that is no
number -- its center, its size, or a moving one's target -- raises an
`NBTError` naming it, as does a border holding a center the game's own
reading refuses, one past 29,999,984 either way or infinite
(`WorldBorder.Settings.CODEC` reads each center through
`Codec.doubleRange`, and the game stands its default border in place of a
file it refuses), and one that cannot be read; a machine with no frame
reads no border. `finish()` asks all three again over the world as it then
stands -- after a later write, which may bring a fence or a painting -- and
lists what it finds.

**What `verify` compares**, and the writer's read-back and `finish()` with
it:

| | `verify(at_rest=False)` | `verify(at_rest=True)` | read back after the write | `finish()` |
| --- | --- | --- | --- | --- |
| a block state | as written, but for play and what a block update derives | as written, but for what a block update derives | exactly as written | a written cell as at rest; one that stood already as in play |
| a block entity of its block's type | yes | yes | yes | yes |
| what a block entity holds | no: play moves items | typed equal: `Contents.read` at its chunk's DataVersion equal to the rule's value, a hopper's `TransferCooldown` 0 among it | its stored text, `x`, `y`, `z` and `keepPacked` aside, its rendering at its chunk's DataVersion | typed equal where the machine wrote it; not asked where it stood already |
| one entity of the rule's id in its cell, a frame facing its way and hung there | yes | yes | yes | yes |
| what an entity holds | no | typed equal: `Occupant.read` at its entity chunk's DataVersion, a frame's `Rotation` and a cart's play state read as the game rewrites them | its stored compound, `UUID` aside, its rendering | typed equal where the machine wrote it; not asked where it stood already |
| an entity in its claim the rule does not hold | no | a complaint | a fault | a fault |

A session never runs the game, so what it wrote stands exactly until
another write moves it; play moves items only in the game, which is why
`at_rest=False` leaves contents alone. A stored block entity or entity this
library reads raw, or cannot read, is never the rule's, and entity storage
that cannot be read raises its `NBTError` rather than read as nobody there.
The last row holds of every rule, one that holds no entity as much as any:
`verify(at_rest=True)` of a LampSwitch names an item lying on its line,
`"(<x>, <y>, <z>): a minecraft:item stands in the machine's claim, which
its rule does not hold"`, `(<x>, <y>, <z>)` being the item's `Pos`, and the
writer's read-back and `finish()` count it a fault, in the same words.

**Verdict files: `Builder(verdicts=)`.** `Builder(save, *, dimension=None,
seed=0, allow=(), guard=None, palette=None, verdicts=None)` takes beside the
shipped verdict table a verdict file -- a family fixture
`tools/probe_machines.py` wrote, or a bench file `tools/bench_machine.py
--record` wrote for a session's own layout, family `"local"`, read by
`scenario.read_local_verdicts` with every check it makes ("What a verdict
says", below) -- or a table `{layout digest: (Verdict, ...)}`, and the
writer reads its proofs from the two merged
(`machines.proof.merged_verdicts(given, *, onto=None)`, world-free). The
property `Builder.verdicts` is that table: None for the shipped one alone,
read when each lookup is made. Setting a path or a table merges it into
what the Builder holds, in the order handed -- which is how a guarded
session takes one: `b = site.builder(); b.verdicts = path` -- setting None
goes back to the shipped table, and a value refused leaves the table as it
was. Every machine result after it names its files beside its proof line.

The merge is frame by frame of each layout: a frame only one side holds is
taken; a frame both hold is one verdict where the two agree on everything
the game was given and how it ran -- the turn and hand, the outcome, the
layout placed, the scenarios and their digests, whether it is positional,
the game and its DataVersion, the launches and the repeats -- its hash
classes and seamed residues the union of both sides', deterministic where
both are, the held verdict's rule, family and failure kept; any other
difference is an `NBTError` naming the first field that differs, since a
file adds layouts the game ran and never overrides one it ran. Every
verdict must name `proven.GAME_VERSION` and `proven.DATA_VERSION`, and a
file the readers refuse is refused in their words. So a bench run of a
layout at a seamed residue its shipped verdict never stood at earns `run`
there, and nowhere it did not run. What `proof_of` grants from a file's
verdict of the layout itself is what its eight steps grant from a shipped
verdict -- `run` at a covered site, in the file's game, at its frames and
placed digests. A file's verdict of a member of an open casing class also
counts among that member's passes on the class path, so it can widen the
sites at which the class's other casings are `equivalent`; it never opens a
class, since `proven.CLASSES` is the shipped table's alone, and it never
grants `tiled` or `model`. `PLAYED` takes nothing from a file: a
property a recorded run changed that the shipped table lacks stays a
complaint of `verify(at_rest=False)` until a vendored run adds it.

**A flight at a seamed site.** A flying machine
(`machines.flying.FlyingMachine`) holds dust and pistons, so its verdicts
are positional, and its class is taken of its layout dock to dock, so a
long flight is seamed at a share of sites that grows with its distance, `(W
+ 31 H + 961 D + 993) / 65536` of them. A level flight heading north or
south is seamed at 15% of sites at distance 3, 34% at 16, 57% at 32, 99.9%
at 61 and at every site from 62; heading east or west, under 5% at each of
those distances. At a seamed residue no verdict ran at, the default
`proof=` refuses it (reason `site`), and `proof="static"` does not write a
flyer either, since it declares no net, and what is not judged of it --
what its observers start among it -- is a fault below `run`, `equivalent`
or `tiled`; so a level flight of 62 blocks or more heading north or south
cannot be written from the shipped table at all. The way past it is a
verdict recorded at the site, of the circuit as it will stand there:

1. Place the rule at the site, its frame origin `at`, in the frame it will
   fly in, and write that placed circuit as a schematic: `rule =
   FlyingMachine(70)`, `placed = rule.turned(Frame(at, facing="west"))`,
   then `placed.to_schematic(proven.DATA_VERSION).save("flyer.schem")`. Its
   intent carries both flights and both ports turned with it, so the bench
   reads, in the schematic's own frame (facing south), a circuit whose
   flights run along z, its `layout_digest()` the placed circuit's
   `placed_digest()`, which stood at `Frame(at)` holds the placed circuit's
   world cells cell for cell.
2. Map the rule's `trip` through the same frame: `trip.mapped(cell,
   props)`, `cell` taking a cell of the rule to the read-back circuit's own
   -- `placed.world_cell(c)` less the read-back circuit's `world_cell((0,
   0, 0))` stood at `Frame(at)` -- and `props` turning each state's
   properties as the frame turns them (`properties_rotated_cw` once for
   facing west), saved as a scenario file (`Scenario.to_json`).
3. `python tools/bench_machine.py --schematic flyer.schem --scenario
   trip.json --site X Y Z --record flyer.json`, `--site` the frame origin
   `at`, at the default `--frames identity`: the planner stands one more
   copy an execution at the site's seamed residue, and gate 8 holds the
   flight poses, the flights having come with the file.
4. Write the circuit read back from that schematic, never the rule, from a
   worksite's builder with the file handed to it: `b = site.builder();
   b.verdicts = "flyer.json"`, then
   `b.machine(Circuit.from_schematic(Schematic.load("flyer.schem")).turned(Frame(at)),
   doorstep=placed.world_cell(rule.doorstep), allow_destruction=True)`,
   `rule` and `placed` those of step 1. The verdict is pinned to the
   read-back circuit's digest, which the rule placed west does not carry.

This route has been run without the game only:
`tests/test_bench_machine.py`'s `FlyerSchematicTests` places a level flyer
of distance 70 facing west at (100, 64, 100), a seamed site, and holds that
its schematic reads back with both flights stepping south and both ports,
that the read-back circuit stands where the placed one does and the motion
model replays it with no fault, that the mapped trip loads against it and
compiles to a case the protocol runs, and that `--dry-run` at the site
plans the copy at the site's own residue. No run has taken it into the
game, so no bench file of a flyer exists: whether the trip passes at a
seamed residue is the game's to say.

**The example** is `python examples/lamp_switch.py <world> --at X Z [--y Y]
[--facing F] [--mirrored] [--casing ID] [--name N] [--write]`: a LampSwitch
laid the guarded way, its lever at column `X Z` on the floor block `--y`
(the ground there by default), its line on `--casing`
(`minecraft:stone`), a dry run unless `--write`. It prints the site's hash
class before anything is opened -- a seamed site is almost always one no
verdict covers, which the default proof refuses, and the line says how far
to move -- then opens a worksite over the
switch and four blocks round it, protects a ring three to four blocks out,
writes through `machine` with the doorstep three blocks in front of the
lever, finishes, audits the box and checks the worksite, and saves and
accepts only with `--write` and nothing found. A save is read back from
the disk before it is accepted: the box block by block, against what the
session changed, and what the machine holds -- its block entities and what
they hold, its occupants, and any other entity standing in its claim -- as
`placed.verify(save, at_rest=True)` reads it, against the same reading of
the session's world taken just before the save, so that what the session
left standing as it was played (a hopper keeping what it held) reads so on
the disk too. Where either differs it prints
`FOUND: what reached the disk is not what was built`, followed by the
first complaint the disk adds where the machine's reading finds one, and
leaves the save unaccepted beside its snapshot, naming the
`Worksite.rollback` call that puts back what was saved: exit 1 (below).
A dry run keeps even its
snapshot out of the world, and a write that saves nothing takes out the
snapshot directory it made, its manifest first, and `worksites/` if it made
that, and nothing else. The session is one public function of the example,
`lay(world, rule, x, z, *, label, doorstep=None, y=None, facing="south",
mirrored=False, write=False, name, dimension=None, out=print, then=None,
then_result=None, allow_destruction=False)`
-- `rule` a rule with `turned(frame)` and `casing`, or a function making
one once the world and the name are checked; `label` its name in the first
line, whose last word names the strips of the protected ring (`beside the
switch, north`, and a hopper run's `beside the run, north`); `doorstep`
local, or None for a rule worked by no hand; `then` a function of the
placed circuit giving one more line, said right after the result; and
`then_result` the same of the placed circuit and the writer's
`MachineResult`, for a line that says what the result names -- given with
`then` it is a `TypeError`, since a session says one line after its
result. `allow_destruction` is handed to `Builder.machine` as it is: a
machine that moves itself or destroys what it reaches -- a flying machine
-- is written only with it True, and only from a worksite's builder, which
the session's is; `examples/flying_machine.py` passes True, and every other
example leaves it False. The session writes with `dig=True`, so natural
ground and cover -- what an earthwork writer takes: stone, dirt, short
grass, a tree, an ore -- standing in the machine's cells or in the space it
keeps clear, a flyer's corridor and the cells kept clear beside and over
its flight among them, is taken out of its way, written over or written
air, and listed in the result's `taken out of its way` line; only what
somebody built there is refused, naming the cell and the space it stands
in, with nothing written. In a development run on the suite's 26.3 scene
on 2026-12-02, `examples/flying_machine.py --at 8 8 --distance 3 --write`
with stone in a clear cell beside its corridor, (14, 65, 7), and again with
short grass in the corridor, (14, 65, 8), on a grass block, wrote the
machine and exited 0, saying `1 cleared` each time, and `taken out of
its way: 1 minecraft:stone` and `1 minecraft:short_grass`; with cobblestone in the
clear cell over the corridor, (14, 66, 8), it was refused, exit 2,
nothing written (`tests/test_group4_examples.py` holds a block in the
corridor so). The first line, said before anything is opened, is where the
machine stands, which way it faces, its casing (`, on minecraft:stone`)
where the rule has one -- a rule whose `casing` is None, as `NightLights`'
is, is said with none, every other line as it was -- and the site's hash
class. `crossings(result)`, a public function of the example beside it, is
what a `MachineResult` names of each chunk border the machine crosses, in
the writer's own words and order: the entries of `result.unjudged` that
begin `it crosses the chunk border ` (`BORDER`), empty for a machine in one
chunk and for one that is no clock. `examples/hopper_run.py`,
`examples/retractable_bridge.py`, `examples/item_sorter.py` and
`examples/piston_door.py` import `lay` to lay a `HopperRun`, a
`RetractableBridge`, an `ItemSorter` and a `PistonDoor` the same way
(below), the sorter like the run with no doorstep and the bridge and the
door each with one, each with `then`; and the five group-1 examples,
`examples/night_lights.py`, `examples/switched_lights.py`,
`examples/repeater_clock.py`, `examples/hopper_clock.py` and
`examples/daylight_clock.py`, import it with `crossings` to lay a
`NightLights`, a `SwitchedLights`, a `RepeaterClock`, a `HopperClock` and a
`DaylightClock`, each with `then_result`, whose line is the example's
`use()` line joined by `; ` to whatever `crossings` finds -- the night
lights and the daylight clock with no doorstep, since the sky works them,
and the other three each with one. Their default `--name`s are
`night-lights`, `switched-lights`, `repeater-clock`, `hopper-clock` and
`daylight-clock`. The four group-2 examples, `examples/hatch_entrance.py`,
`examples/hidden_door.py`, `examples/piston_door_3x3.py` and
`examples/combination_lock.py`, import `lay` to lay a `HatchEntrance`, a
`HiddenDoor`, a `PistonDoor3` and a `CombinationLock`, each with a
doorstep and `then` -- the three doors' lines walking the passage each is
laid for, the lock's saying how its frames stand -- under the default
`--name`s `hatch-entrance`, `hidden-door`, `piston-door-3x3` and
`combination-lock` ("Doors and lock", below). The three group-3 examples,
`examples/smelter_array.py`, `examples/cane_farm.py` and
`examples/gourd_farm.py`, import `lay` to lay a `SmelterArray`, a
`CaneFarm` and a `GourdFarm`, each with a doorstep and `then`, under the
default `--name`s `smelter-array`, `cane-farm` and `gourd-farm`, each
designed facing south with its doorstep local `(across, up, out)`, the
floor block one beyond where a player stands to take the harvest from the
chest at the row's end, and each written at `tiled` past the 1, 2 and 3
units the game ran: `examples/smelter_array.py <world> --at X Z [--count
N] [--ore ID] [--casing ID]` (3 furnaces, 1 to 25; `minecraft:raw_iron`,
`--ore` raw iron, raw gold or raw copper, which only says what to feed it,
the blocks the same; `--casing` the block under each fuel hopper,
`minecraft:stone`; `--at` the column of the first furnace; doorstep
`(count, -1, 2)`); `examples/cane_farm.py <world> --at X Z [--count N]
[--casing ID]` (3 columns, 1 or more; `minecraft:stone` in every casing
cell; `--at` the column of the first column's hopper, under its mud and
its first cane; doorstep `(2, -1, count + 1)`); and
`examples/gourd_farm.py <world> --at X Z [--count N] [--gourd
pumpkin|melon] [--casing ID]` (3 stems, 1 or more; `pumpkin`;
`minecraft:stone` in every casing cell; `--at` the column of the first
stem; doorstep `(3 count, -1, 2)`). None takes a proof.

**A second session over a machine laid before names `--y`.** `--y` is by
default the ground at `--at` (`Builder.ground`), and the column reader
stands on whatever is highest there, a roof or a hill alike -- over a
machine already laid, its top. So an example run again over its own
machine with no `--y` plans a second machine standing on the first, and
the writer refuses it. On the suite's 26.3 scene (`tests/machine_scene.py`)
on 2026-12-01, each group-3 example written at `--at 8 8` on ground at
y=63 and then run again there under another `--name`, a dry run with no
`--y`, read the ground at 66, 69 and 68 -- the array, the cane farm and
the gourd farm planned 3, 6 and 5 blocks up -- and each was refused, exit
2 and nothing written, by the surroundings rule: a hopper or an observer
of the first machine two blocks from the second's cells, a signal source
or reader it does not own. With `--y 63` each found every cell already
standing (16, 85 and 87), wrote none, and a farm's grown cane or fruit
was left as it grew (`tests/test_group3_examples.py` writes the farms
again so). The floor to name is one under the low corner of the box the
first session's first line printed.

That rule is not the elevator's, the 4x4 door's or the bolt's, each of
which stands cells below its floor or in it. On the suite's 26.4 scene on
2026-12-10, each written at `--at 8 8` over a floor of 63 and run again
there under another `--name` with no `--y`, the elevator at rise 3 read
the ground at 70 (75 at rise 8), the door at 70 and the bolt at 66 -- the
floor plus the rise plus 4, plus 7 and plus 3 -- and each was refused,
exit 2 and nothing written, its cells taken by the first machine (5, 34
and 1, the first of each a dust of the first machine's); with `--y 63`
each wrote none, every cell already standing (51, 61 at rise 8, 220 and
98, and the bolt's cart). So the floor to name is two above the low
corner of the elevator's box, whose engine's observers and dust stand
under its floor; five above the door's, whose lower pistons and their
wiring are buried; and the bolt's low corner itself, its box beginning at
its floor course. The bolt's `use()` line names that `--y`, since a bolt
is sent again by laying it again over itself
(`tests/test_group7_examples.py` writes all three over themselves so).

**`--name` is the worksite's directory**, so it must be one plain directory
directly under the world's `worksites` on every system the world is copied
to (`worksite_directory(world, name, *, example="lamp-switch",
path=os.path)`, a public helper of the example, the library's rule of that
name in the example's words, its refusal offering `example` as a plain
name -- `lay` passes its label hyphenated, so a hopper run offers
`hopper-run`, a bridge `retractable-bridge`, a sorter `item-sorter` and a
door `piston-door`): not empty, `.` or `..`; holding no separator of either kind, no
colon -- on Windows `C:x` is a directory on drive C wherever the world is,
and a colon after a name a stream of a file -- no NUL, and none of `<>"|?*`
or the other control characters (`NOT_IN_A_NAME`); not ending in a space or
a period, which Windows drops, so that `lamp-switch.` would be another
session's `lamp-switch` there; not a device Windows keeps, in any case and
whatever follows a period (`CON`, `NUL`, `COM1`: `DEVICES`, the standard
library's list); not beginning `.retiring-`, which the worksite tools read
as a retire cut short; and resolving directly under `worksites`. A `--write`
under a name whose directory exists and holds no `manifest.json` -- a backup
somebody made by hand -- is refused too: a write neither takes its snapshot
into it nor removes it. Both refusals come before anything is printed. The
rule is the library's: `Worksite.open` holds every name to
`heaton_voxel.craft.worksite_directory`, whose answer the example's own
`worksite_directory` gives name for name, and refuses a directory with no
manifest unless it is empty. The example is the stricter about that: it
refuses even an empty one it did not make, since a write that saves nothing
takes out only what it made. Exit 0
when it saved, or when a dry run found nothing; 1 when a check found
something and nothing was saved (or what reached the disk is not what was
built, and the save is left unaccepted beside its snapshot); 2 when the
writer refused or something failed -- an open world, a casing that does not
parse or that the game has no block for -- with the reason on stderr. That
status is `exit_status(session)`, a public function of the example too: the
status of `session()`, one call of `lay` or of a function laying through
it, as `run` is. `examples/hopper_run.py`, `examples/retractable_bridge.py`,
`examples/item_sorter.py`, `examples/piston_door.py`,
`examples/night_lights.py`, `examples/switched_lights.py`,
`examples/repeater_clock.py`, `examples/hopper_clock.py`,
`examples/daylight_clock.py`, `examples/hatch_entrance.py`,
`examples/hidden_door.py`, `examples/piston_door_3x3.py`,
`examples/combination_lock.py`, `examples/smelter_array.py`,
`examples/cane_farm.py` and `examples/gourd_farm.py` import it beside
`lay`, so every machine example exits alike.

On a scratch copy of FlatWorld on 2026-11-23, `--at 100 -100 --write`
printed `hash class 237` and `proof: run, 26.3`, `finish()` checked the
machine again with no fault, the checks found nothing, and it saved and
accepted. It changed one region file of the copy and added its worksite's
snapshot, every other file left byte for byte; the switch read back from
disk gave `placed.verify(...) == []`.

---

## `heaton_voxel.craft.build.machines` — circuits as values

Redstone built as checked rules. A machine is a circuit of parts -- a lever,
dust, a repeater, a lamp, a hopper, a chest -- with what its blocks hold and
the item frames and minecarts standing in it, the ports a player or another
machine meets it by, the nets its signal or its items must reach and the
space it keeps clear; it is written at rest as one checked plan
(`Builder.machine`, above), and a catalog rule's layouts are run in the
game's own test server to the depth the catalog states (phase 1:
LampSwitch; phase 2: HopperRun; phase 3: RetractableBridge; then the
first two machines that answer the catalog's requests whole, ItemSorter
and PistonDoor), which is what
`proof=` reads -- a circuit a session composes is a layout the game has not
run, and says so until a bench run records its verdict, and a rule laid in
another casing is `equivalent` where its casing class is open and `static`
otherwise. Here are
the values a session names, the scenarios the game is asked, what it
answered, and the rules. Unlike `craft.build`'s families, the module a name
lives in is part of the contract: the names a session types most are on the
package -- `Circuit`, `Found`, `HAND`, `HopperRun`, `ItemSorter`,
`Joined`, `LAYOUT_FORMAT`, `LampSwitch`, `NET_KINDS`, `Net`, `PART_KINDS`,
`PORT_KINDS`, `PROOF_LEVELS`, `Part`, `PistonDoor`, `Port`, `Proof`,
`RetractableBridge`, `Stroke`, `Flight`, `FlyingMachine`, `SevenSegment`,
`Tiled`, `VOLUMES`, `casing_class`,
`casing_members`, `catalog`, `played`, `proof_of` -- and
`Circuit`, `Part`, `Port`, `Net` and `MachineResult` on `craft.build` and
`craft` as well; everything else is imported from its module. What a block
holds and what stands in a cell are the values of
`heaton_voxel.craft.contents` (below): `Stack`, `Contents` and `Occupant`,
on `craft` too.

| module | what it holds |
| --- | --- |
| `layout` | the layout text every verdict is pinned to, and its digest |
| `parts` | `Part`, one cell named by what it does, and `PART_KINDS` |
| `casing` | the roles a casing plays, and whether a block fits one: the one home of a casing's fitness |
| `circuit` | `Circuit` and its `Port`, `Net` (`NET_KINDS`), `Stroke`, `Flight` and provenance values; `casing_class`, `casing_members` |
| `stock` | the item ids the rules and rigs carry: the one hand-written machine file that names them |
| `analog` | the comparator's arithmetic as a machine is built on it |
| `catalog` | every machine the plan was asked for, and each written rule's entry |
| `rigs` | each part's rig, and the twin built to fail beside it |
| `scenario` | the steps the game is asked, cases, hash classes and the verdict lookup; it reads no world and imports none of the world checks |
| `proven` | **generated** by `tools/probe_machines.py`: what the game has run, and what play changes |
| `proof` | `Proof`, `PROOF_LEVELS`, `REASONS`, `proof_of`, `refuse_proof`: what the game was asked of a layout, as a level, and the one home of the refusal's words |
| `standing` | `played`, the signal check, the motion check and `verify`: what a machine is held to before it is written and after |
| `mixin` | `Builder.machine`'s mixin and `MachineResult` |
| `amenities` | `LampSwitch`, the rules of the catalog's last category |
| `itemways` | item routes: `HopperRun`, `ItemSorter` |
| `pistons` | pistons: `RetractableBridge`, `PistonDoor` |

```python
from heaton_voxel.craft import Circuit, Frame, Net, Part, Port
from heaton_voxel.craft.build.machines import HAND

line = Circuit([Part.block((a, -1, 0), "minecraft:smooth_stone", casing=True)
                for a in range(5)]
               + [Part.lever((0, 0, 0), on="down"),         # a floor lever
                  Part.dust((1, 0, 0)), Part.dust((2, 0, 0)),
                  Part.repeater((3, 0, 0), toward="east"),  # its signal leaves east
                  Part.lamp((4, 0, 0))],
               name="lamp line",
               ports=[Port("pull", (0, 0, 0), "north", HAND, stand=(0, -1, -1))],
               nets=[Net("light", ((0, 0, 0),), ((4, 0, 0),))])
print(line.describe())                  # one fact a line, digests last
print(line.text(0))                     # 0 Ld----R>O
line.layout_digest()                    # a4e723a631de...: what a verdict is pinned to
placed = line.turned(Frame((40, 63, -12), "west"))   # on the floor block (40, 63, -12)
placed.world_cells(), placed.placed_digest()         # the layout as it would stand
```

A block that keeps a block entity holds what its part declares, and an
entity part puts an item frame, a painting or a minecart in a cell of its own:

```python
from heaton_voxel.craft import Stack

store = Circuit([Part.block((a, -1, 0), "minecraft:smooth_stone", casing=True)
                 for a in range(2)]
                + [Part.hopper((0, 0, 0), into="east",
                               items=[Stack("iron_ingot", 64)]),
                   Part.chest((1, 0, 0), front="north")],
                name="hopper into chest",
                ports=[Port("in", (0, 0, 0), "up", "item_in")],
                nets=[Net("carry", ((0, 0, 0),), ((1, 0, 0),), kind="items")])
store.block_entities  # {(0, 0, 0): Contents.hopper(items={0: Stack(...)}, cooldown=0),
                      #  (1, 0, 0): Contents.chest()}
store.layout_format   # 2: its layout text carries what the blocks hold
```

`examples/circuits.py` keeps eight such circuits as `SAMPLES` -- a lamp
line, the dust shapes, a garden corner of walls, panes, fences and stairs, a
torch inverter, a tiled repeater chain, two circuits joined, `"containers"`
(every block part that keeps a block entity, empty and at rest, on a smooth
stone course, with an items net from a hopper to a chest) and `"frame and
cart"` (an item frame holding an iron ingot turned three eighths and a
hopper minecart of 64 iron ingots, the corpus's `frame.item` and
`cart.hopper_items`) -- the corpus every frame, file and read of a circuit
is held to, what the last two hold being cases the game was asked about in
`fixtures/contents.json`; `python examples/circuits.py
[--sample NAME] [--mode kind|power|fault] [--legend] [--schem PATH] [--nbt
PATH]` prints them in words and as text and writes one as a `.schem` or a
structure `.nbt` (exit 0, or 1 when a file cannot be written).

### Parts, named by what they do

A `Part` is one cell of a machine in the circuit's own coordinates, holding
one complete canonical state -- every property its block has, defaults
filled, in name order -- and the intent it was named by. **No part takes a
raw facing**, because a wrong one is invisible in every render and the
game's word for a direction is not always the builder's: a repeater's
`facing` is its *input* side (`DiodeBlock.getInputSignal` reads
`pos.relative(FACING)`), as a comparator's is, and a wall torch, a wall
lever, a wall button and an item frame each face *away* from the block they
hang on. So each constructor takes its direction by intent, `at` positional and every intent keyword-only, and a raw
property keyword -- `facing=`, `face=`, `axis=`, `rotation=`,
`orientation=`, `shape=`, `half=`, `hinge=`, `type=`, `attachment=`,
`north=` to `down=` -- is a `TypeError` naming the argument to use instead.

| constructor | writes |
| --- | --- |
| `Part.block(at, block, *, casing=False)` | `block`, every property it does not name at its default: casing, a carrier, a floor, glass. `casing=True` marks a cell a rule may swap for another block of its facts class; `casing=` a role of `casing.ROLES` -- `"line"`, `"course"`, `"leaf"` -- marks it casing and names what the casing does, which the circuit holds the block to ("Casing roles", below) |
| `Part.dust(at, *, dot=False)` | `minecraft:redstone_wire` at power 0, all four sides `side` -- a cross -- or `none` with `dot=True`; the circuit derives the sides and settles the power |
| `Part.repeater(at, *, toward, delay=1, powered=False, locked=False)` | `minecraft:repeater` with `facing` the side opposite `toward`, so its signal leaves by `toward` |
| `Part.torch(at, *, on, lit=True)` | `minecraft:redstone_torch` on the block below (`on="down"`), or `minecraft:redstone_wall_torch` on the block to its side `on`, facing away from it |
| `Part.lever(at, *, on, handle=None, powered=False)` | `minecraft:lever`: `face=floor` on `down`, `ceiling` on `up`, `wall` on a block beside it, facing away from that block |
| `Part.button(at, *, on, block, handle=None)` | the button `block`, hung as the lever, unpressed |
| `Part.plate(at, *, block)` | the pressure plate `block`, unpressed |
| `Part.lamp(at, *, lit=False)` | `minecraft:redstone_lamp` |
| `Part.hopper(at, *, into, items=(), enabled=True)` | `minecraft:hopper` facing `into`, the side it sends items to -- down or one of the four sides, never up (`HopperBlock.FACING` is `FACING_HOPPER`) -- holding `items` in its five slots, its block entity at `TransferCooldown` 0 |
| `Part.dropper(at, *, firing, items=(), triggered=False)`, `Part.dispenser(...)` alike | `minecraft:dropper` or `minecraft:dispenser` facing `firing`, the side it fires out of, any of the six, holding `items` in its nine slots |
| `Part.chest(at, *, front, items=())` | a single, dry `minecraft:chest` whose front faces `front`, one of the four compass words, holding `items` in its 27 slots; a double chest pairs by its neighbors, and its part comes with M4 |
| `Part.barrel(at, *, lid, items=())` | a closed `minecraft:barrel`, its lid on its side `lid`, any of the six, 27 slots |
| `Part.furnace(at, *, front, kind="furnace", items=())` | an unlit `minecraft:furnace`, `minecraft:smoker` or `minecraft:blast_furnace` (`kind` `"furnace"`, `"smoker"` or `"blast_furnace"`) whose front faces `front`: slot 0 what it smelts, slot 1 its fuel, slot 2 what came out. One holding both what it smelts and its fuel would burn, which the rest check does not judge (`craft.redstone`), so a `static` write of it is refused |
| `Part.comparator(at, *, toward, mode="compare", powered=False, output=0)` | `minecraft:comparator` whose `facing` is the side opposite `toward`, as a repeater's, `mode` `"compare"` or `"subtract"`, its block entity holding `output`, 0 to 15, the signal it gives |
| `Part.frame(at, *, on, item=None, turns=0, glow=False)` | an item frame, a glow item frame with `glow`, hanging in `at` on the block to its side `on`, any of the six, facing away from it (`ItemFrame.survives` reads the block behind its direction), holding `item`, a `Stack` of one or None, turned `turns` eighths, 0 to 7: no block |
| `Part.cart(at, *, kind, items=())` | a minecart -- `"plain"`, `"chest"` or `"hopper"` -- standing in `at` on the block below it, a chest or a hopper cart holding `items`: no block, and no facing |
| `Part.piston(at, *, pushing, sticky=False)` | `minecraft:piston`, or `minecraft:sticky_piston` with `sticky`, retracted (`extended=false`), its `facing` `pushing`: the side its arm pushes out of, any of the six, which is the game's own `facing`. There is no `extended=`: a part writes a piston retracted, at rest, and no part writes an arm or a moving piston |
| `Part.slime(at)`, `Part.honey(at)` | `minecraft:slime_block` and `minecraft:honey_block`, the two blocks a piston's resolver drags by, each taking its cell alone |
| `Part.observer(at, *, watching)` | `minecraft:observer` facing `watching`, any of the six, `powered=false`: the game's `facing` is the side whose shape update it answers (`ObserverBlock.updateShape`), and its signal leaves by the side opposite (`getSignal`, `getDirectSignal`), the repeater's trap, so the argument is named for what it does. There is no `powered=`: one written into a chunk powered, with no tick scheduled, is never cleared -- only its own tick clears it, or `onPlace` when the game itself places one (javap 26.3), and an offline write runs neither -- so it is written unpowered, as a button is unpressed |
| `Part.detector(at, *, inverted=False, power=0)` | `minecraft:daylight_detector`, inverted or not, at `power`, 0 to 15: what the sky and the clock give it where it stands, re-read every 20 game ticks (`DaylightDetectorBlock.tickEntity`), declared as a lamp's `lit` is. It holds the empty block entity its block keeps (`Contents.empty`), has no side to aim, and a circuit holding one needs the sky over it (`Circuit.needs`) |
| `Part.trapdoor(at, block, *, against, top=True)` | the trapdoor `block`, always named, any whose own class is `TrapDoorBlock` -- iron, the woods and the four waxed coppers -- written shut, unpowered and dry (`open=false`, `powered=false`, `waterlogged=false`), its `facing` `OPPOSITE[against]`: `against`, one of the four sides, is the side of its cell its panel stands against once open, which is where a ladder under it hangs, since the open shape is `TrapDoorBlock.SHAPES.get(FACING)`, a panel on the side opposite `facing`, the shape a ladder of that `facing` has (javap 26.3) -- the repeater's trap again, so the argument is named for what it does and a raw `facing=` or `half=` is refused. `top` puts it flush with the top of its cell, `half=top`, and False at the bottom, `half=bottom`. There is no `open=` or `powered=`: the game sets both from the signal it reads (`TrapDoorBlock.neighborChanged`), so an open one is play. A copper trapdoor that is not waxed is refused by its own class, `WeatheringCopperTrapDoorBlock`, which is none the signal model judges and which turns each stage but the oxidized one into the next on a random tick, the refusal naming its waxed form |
| `Part.water(at)` | still water, one source, `minecraft:water[level=0]` (`LiquidBlock.getFluidState` reads level 0 as a source; javap 26.3), in a cell of its own -- the water a cane stands beside, the water that keeps farmland moist. It has no side to aim and takes its cell alone, a raw property refused. A source flows out of its cell once the game ticks it wherever a side lets water in, so the writer holds a machine's water in by its one water check (`_contain_plan`, check 11), but into the cells `spill=` names and the volume kept for a `flow`, and refuses lava and flowing water among a machine's cells (check 2). No part writes a flow, lava or a waterlogged block |
| `Part.lectern(at, *, contents, reader)` | `minecraft:lectern` holding `contents`, a `Contents` -- `Contents.lectern(book, page)`, or `Contents.empty("minecraft:lectern")` for none -- its `has_book` written from them -- a comparator reads the book only where the state says it holds one (`LecternBlock.getAnalogOutputSignal`) -- and `powered=false`, its `facing` `reader`: `reader`, one of the four sides, is the side its reader stands on, which is the game's own `facing`, since a lectern placed faces the player placing it (`LecternBlock.getStateForPlacement`). Contents that are no `Contents` are a `TypeError`, another kind's or one read raw an `NBTError`. There is no `powered=`: a page turn powers a lectern and schedules the tick that clears it (`LecternBlock.signalPageChange`, `changePowered`; javap 26.3), and one stored powered with no tick scheduled is never cleared, so it is written unpowered, as an observer is |
| `Part.bulb(at, block="minecraft:waxed_copper_bulb", *, lit=False)` | a waxed copper bulb, any of the four, its own class `CopperBulbBlock`, `lit` as declared and `powered=false`. There is no `powered=`: the game sets a bulb's `powered` to the signal that reaches it, in the same update that flips its light where the signal rises (`CopperBulbBlock.checkAndFlip`, javap 26.3), so `lit` is its rest value, the toggle's state, and the writer's rest check judges `powered`. A copper bulb that is not waxed is refused by its own class, `WeatheringCopperBulbBlock`, which no rest here judges and each stage of which but the oxidized one weathers into the next on a random tick, the refusal naming its waxed form |
| `Part.painting(at, *, variant, on)` | a painting one block square, `variant` one of `contents.PAINTING_VARIANTS` by id or bare name, hanging in `at` on the block to its side `on`, one of the four sides, facing away from it: no block. It hangs where `HangingEntity.survives` keeps it -- nothing colliding in its cell, and the block behind it solid or a repeater or a comparator -- which the circuit holds as it holds a frame's, and the writer over the world |
| `Part.note(at, *, pitch, instrument)` | `minecraft:note_block` holding `pitch`, 0 to 24, as its `note`, and `instrument`, one of the twenty instruments the block under a note block gives it, written `powered=false`. There is no `powered=`: the game sets a note block's `powered` to the signal that reaches it at its neighbor update, in that tick with no tick scheduled (`NoteBlock.neighborChanged`, javap 26.4), so a machine writes one unpowered and the writer's rest check judges it; and no `note=`, which is `pitch` (`TypeError` naming the one to use). A head's instrument is refused: a note block sounds one only with the head standing over it, a cell a rule keeps clear. A part knows one cell, so it cannot see the block under it: the rule lays the block that gives `instrument`, and a note block stored with another instrument is not at rest, which the writer refuses. It meets the game in `NoteSequencer`, no rig of its own |
| `Part.crop(at, plant, *, age=None)` | one plant of `parts.CROPS` -- a plant the writer lays and the machine's own work removes -- at `age`, a whole number from 0 to its last age, or None, the default, for ripe, its last age: `minecraft:nether_wart`, ages 0 to 3, standing on soul sand (the game's `supports_nether_wart`), and, for tranche C's fields, `minecraft:wheat`, `minecraft:carrots` and `minecraft:potatoes`, 0 to 7, and `minecraft:beetroots`, 0 to 3, on farmland (`supports_crops`). `CROPS` maps each id to its `ripe` age and its `soil`. `plant` is the id, whole or bare, so a ripe plant named either way is one part; its state is complete (`minecraft:nether_wart[age=3]`), its intent the plant by its whole id and the age, and its words `ripe nether wart at (0, 1, 0)` or `nether wart at (0, 1, 0), age 1 of 3`. Refused: a plant that is no crop of the table -- the torchflower crop and the pitcher crop among them -- or one given with its properties, whose age is `age=`, and an age that is no whole number in its range (`NBTError`); any other keyword, `facing=` among them (`TypeError`). A part knows one cell, so the rule lays the crop's `soil` under it and the writer's footing audit judges it. A farmland crop is cut by nothing that stands over its farmland: an arm or a block left in its cell is solid and no block `maintains_farmland` names, so the game turns the farmland to dirt (read off the tag, not run), which neither the motion check nor a footing audit of the rest sees; nether wart on soul sand asks nothing of what stands in its cell. It meets the game in `PistonHarvester`, no rig of its own |

`on=` is the block a part stands or hangs on. `handle=` is which way a lever
or button on a floor or ceiling lies, north when left out (its block's own
default): there its `facing` decides no signal and no footing, only its
shape, yet it turns with a frame, so without it such a part could not be
turned and stay a part; on a wall the facing follows from `on=` and
`handle=` is refused. `powered`, `locked`, `lit`, `enabled`, `triggered`,
a comparator's `output` and a detector's `power` are the part's **rest values**, which the
circuit keeps as declared and the writer's rest check judges -- a twin may
declare one the game will not keep. A button and a plate are written
unpressed, always: one pressed with no scheduled tick never releases. A
barrel is written closed, a furnace unlit and a chest single and dry,
always: no argument names a barrel's `open`, a furnace's `lit` or a chest's
`type`. A lone dust is a cross unless `dot=True`, because the game's default
dust is a dot, which powers nothing beside it.

**What a block holds, and what stands in a cell.** `items` is a list of
`craft.contents.Stack` values, slot k the k-th and None an empty slot, or a
mapping `{slot: Stack}`, as `Contents.container` takes them. A block part
whose block keeps a block entity holds its contents, `part.contents`, a
`Contents` -- a container's items, a hopper's at `TransferCooldown` 0
(`HopperBlockEntity.pushItemsTick` sets 0 wherever the hopper is not
counting down, so a written machine holds still at rest), a comparator's
output -- and None for any other part. An entity part writes no block: its
`cells` are empty, `part.occupant` is an `Occupant` (an item frame or a
painting hanging there, or a minecart standing there; None for a block part), and `at` is
the cell it stands or hangs in, which a circuit keeps clear. `Part.cart`
takes no facing: under the rules a world's carts follow unless it enables
`minecart_improvements` (`OldMinecartBehavior`), a cart's yaw decides only
whether it and another cart within reach push each other, and where a
rider gets off.

**What `Part.block` takes** is a plain block. The first of these that applies
is why it refuses one: any of the game's airs (a cell kept empty is volume);
`minecraft:structure_void`; a block that keeps a block entity -- a moving
piston, a travel in progress; a block a contents part writes, sent
to that part by the block's own class (a hopper to `Part.hopper`, a smoker
to `Part.furnace`); a trapped chest, whose part comes with M4; or any other,
a block no part writes yet; a state that holds fluid, a waterlogged one
included -- still water, a source, sent to `Part.water`, and lava, flowing
water (which runs, and is play) and every other wet state, a waterlogged
block or a bubble column, refused, each naming `Part.water`, the one fluid a
circuit holds; a block a part here writes, named by the part to use -- a piston
or a sticky piston to `Part.piston`, one with its arm out told first that a
part writes a piston retracted, slime and honey to their parts, and an observer and a daylight detector
to `Part.observer` and `Part.detector`, and a trapdoor to `Part.trapdoor`,
a copper one that is not waxed told by its own class why no part writes it,
and a lectern and a waxed copper bulb to `Part.lectern` and `Part.bulb`, a
copper bulb that is not waxed told by its own class as the trapdoor is; any
other block that reads a signal -- a door, TNT, a rail --
named with the part and phase that bring it where one is planned, a
note block to `Part.note`, and a crop of `parts.CROPS`, by its block id,
to `Part.crop`; a signal
source the game aims (a lightning rod, a tripwire hook); a
target holding the power a hit leaves it, which only a scheduled tick takes
away again, so a target is written at power 0; a sticky block no part
writes (26.4, like 26.3, has none but slime and honey); a piston's arm, which stands
only while its piston is out; and a state naming a property a block update
derives -- a fence's sides, a stair's shape -- which the circuit settles from
its neighbors. A block of redstone or a target at power 0 is plain, and so is
a block that falls or takes random ticks: whether it stands is the writer's
audit. A `Mix`, a `Material` or `FROM_PALETTE` is a `TypeError`: a part is one
block, named at the call. A block the game lacks, or a property or value its
block does not take, is an `IllegalBlock`; a word, a delay or a flag a part
does not take, an `NBTError`.

A part read off a world or a schematic is the part its state is; a legal
state no constructor names -- a pressed button, a door, a hit target -- is
kept **as found** (`kind == "found"`), a part no session types,
which never holds a block entity; a block that keeps one is read with its
contents, and an entity read back is the entity part it is. A retracted
piston reads back as its part, and slime and honey as theirs; a piston base
with its arm out, an arm and a moving piston are refused, never kept as
found, since a circuit is read at rest. A shut, unpowered, dry trapdoor
whose own class is `TrapDoorBlock` reads back as its part; an open, a
powered or a waterlogged one is kept as found, and so is a copper trapdoor
that is not waxed, turned away by its own class before a part is looked up.
A crop of `parts.CROPS` reads back as `Part.crop` at the age it stands at,
known **by its block id**, never its class: `CropBlock` is also the class
of the torchflower crop, which is no crop of the table, and it and the
pitcher crop stay what they were.
`PART_KINDS` is `("block", "dust", "repeater", "torch", "lever", "button",
"plate", "lamp", "found", "hopper", "dropper", "dispenser", "chest",
"barrel", "furnace", "comparator", "frame", "cart", "piston", "slime",
"honey", "observer", "detector", "trapdoor", "water", "lectern", "bulb",
"painting", "note", "crop")`, append-only. A part has `.kind`, `.at`, `.cells` (`{at: state}`,
empty for an entity part), `.casing`, `.role` (the casing role named, None
for `casing=True`, for no casing and for every other kind), `.intent` (as
given and defaulted, a role kept as `intent["role"]` only where one is
named), `.contents`, `.occupant` and `.describe()` (`"sticky piston at (0,
-3, 0) pushing up"`; `"... casing, line"` for a role cell); parts are
immutable and hashable, equal when kind, cells,
casing, intent and what they hold are, and pickle through their
constructors. Each mapping is
held three ways: to the generated facts (what each state gives off, which
way, what it stands on, what dust joins), to every frame a circuit is placed
by, and to the game itself by a rig per heading and its twin
(`machines.rigs`, run by `tools/probe_machines.py --family parts`, and the
piston, slime and honey by `--family motion`) -- but for the observer and
the daylight detector, which no rig holds: each meets the game in the
catalog slices built on it, the observer in `ObserverTap` and the detector
in `NightLights` and `DaylightClock` ("Lighting and clocks", below) --
and for the trapdoor, which no rig holds either and which meets the game in
`HatchEntrance`, the catalog's "trapdoor and lever", whose `entrances`
family the game ran on 2026-11-30, every trapdoor opening in the tick of
the pull in every copy ("Doors and lock", below). What holds it there is
its geometry, held to the generated block facts by test, and those runs:
an iron and an oak trapdoor opened by a lever, nothing else. `Part.water`
writes one state and aims nothing, so no rig holds it either: what holds
its water where it is written is the writer's water check. Nor does a rig hold the
three parts the later track's fifth group added: the bulb meets the game in
`JebDoor`, the lectern in `BookKey`'s lamp and door, and the painting in
`PaintingDoor`, each family run on 2026-12-09 ("The rest of the doors",
below), the waxed copper bulb's `lit` and `powered` and the stone button's
`powered` joining `proven.PLAYED` by them.

### `Circuit`

`Circuit(parts, *, name, ports=(), nets=(), volume=None, strokes=(),
grows=None, tiles=None, flights=())` gathers parts into a
machine in its own coordinates: local `(across, up, out)` as a `Frame`'s
identity takes them, across +x, up +y and out +z, `up=0` the cell its feet
stand in and `up=-1` its floor course. Beside its cells it declares its
**ports** -- `Port(name, cell, face, kind, stand=None, walked=True)`, where a player or
another machine meets it: a cell of it, the face of that cell the outside
meets, one of `PORT_KINDS` (`power_in`, `power_out`, `item_in`, `item_out`,
`entity_in`, `entity_out`, `hand`), and for a port worked by hand (`HAND`)
the floor block a player stands on to work it, or, with `walked=False` and
no stand, word that nobody walks to it -- a lever hanging in the air, as a
flying machine's top lever does, which the writer's walk leaves out and
names (check 14); a hand port with no stand that does not say so, a
`walked` that is no bool, and `walked=False` on a port that is no hand
port or names a stand are each an `NBTError`, and `describe()` says "not
walked to" -- its **nets** -- `Net(name,
sources, sinks, level=None, kind="signal")`, cells only, `kind` one of
`NET_KINDS` (`"signal"`, `"items"`): for a signal net where its signal
starts (a signal source, or the cell of an in port), the cells it must reach
while a source is on, and the least strength they must reach; for an items
net the containers its items start from -- a hopper, a chest, a barrel, a
dispenser or a dropper, the containers a hopper's route runs through
(`redstone.ROUTED_CONTAINERS`) -- or the cell of an `item_in` port, the
containers they must come to, and no level -- and its **volume**, `{local
cell: kind}`, the cells it keeps clear, each for one of `VOLUMES` (`sweep`,
`drop`, `flight`, `flow`, `access`, `spawn`, `clear`) -- and its
**strokes** and **flights**, below.

**Strokes: what a piston of it moves.** `Stroke(name, piston, moves=(),
returns=True)` declares one piston's work: `piston` a local cell of the
circuit holding a piston, `moves` the cells whose blocks its extension
pushes one cell on, and `returns` whether its retraction brings every one of
them back. A stroke is one travel of the piston, or two: out and, where it
returns, back (`craft.motion.Travel` is one of them). **A stroke is
intent**: no layout, placed or class text reads one, so no digest moves for
it, and a circuit holding a piston and nothing that keeps a block entity is
written in format 1. As the circuit is made it refuses, an `NBTError`
naming the circuit: a name that is no non-empty line of text, or used
twice; a `piston` that is no cell of it holding a piston; two strokes of
one piston; a move that is no block cell of it, named twice or the piston
itself; more than `block_facts.MAX_PUSH_DEPTH` moves; `returns` not a bool;
and the **closure** rule -- with `f` the step of the piston's facing, the
cell `piston + f` and each `move + f` must be a move, a volume cell kept
for `sweep` or the cell of a crop (`Part.crop`), which the stroke cuts --
and a crop's cell among the moves, since a stroke cuts a crop and never
moves one, a value that is no `Stroke` being a `TypeError`. Whether the
game would move those blocks is not asked here: that is the writer's motion
check, against the model, so a twin whose stroke cannot happen is still a
circuit. **A piston with no stroke is allowed**, since a circuit read off a
world cannot know its strokes; the writer names each such piston as not
judged. `.strokes` is the strokes in name order, each one's moves sorted;
`.stroke(name)` one of them; `.stroke_cells(name)` the piston, the cell its
arm enters, each move and the cell it lands in, sorted; **`.cuts(name)`**
the cells of crops the stroke enters, sorted -- each its arm or a block it
moves goes into, which its extension cuts and its return leaves empty --
`()` for a stroke that cuts nothing, intent no digest reads; and
**`.pose(*out)`** `{local cell: state}` -- its blocks with the named strokes
out, `pose()` its blocks: for each, the base `extended=true`, the arm
(`piston_head`, facing its way, `short=false`, its `type` the piston's) in
`piston + f`, each move's state in `move + f`, and no block in a moved cell
nothing lands in. That is geometry, never the model; strokes whose cells
meet cannot both be out. Placed, `.world_strokes()`, `.world_stroke_cells(name)`,
`.world_cuts(name)` and `.world_pose(*out)` answer the same in world cells,
turned by the frame and canonical. Composed, `mirrored`, `moved`, `joined`, `tiled` and
`relabeled(*, ports=None, nets=None, strokes=None)` carry strokes as they
carry nets, a tiled copy's named `name[k]` and two strokes of one name
refused by a join. `describe()` says, a stroke, `stroke deck: the sticky
piston at (0, -3, 0) pushes up 1 block -- (0, -2, 0) -- and brings it back`,
a stroke that cuts saying so after, `stroke cut0: the piston at (1, 1, 0)
pushes west nothing, and cuts the nether_wart at (0, 1, 0)`, and, a piston
with none, that it declares no stroke and what it moves is not
judged.

**Flights: a machine that moves itself.** `Flight(name, port, cycle,
step, cycles, carries=(), after=None)` declares one flight of a flying
machine's engine: `port` the hand port whose use starts it; `cycle` the
travels of one cycle in order, `((piston cell, travel), ...)`, each travel
one of `"extend"`, `"drop"` -- the piston's return while its own extension
is still under way, which takes its arm and leaves what it pushed
(`motion.Travel(..., dropping=True)`) -- or `"retract"`, its ordinary
return, each cell where that piston stands when its travel is made in the
flight's first cycle; `step` a unit step, one block along one axis, where
one cycle leaves every block it carries; `cycles`, 1 or more, how many
cycles until its stop holds it; and `carries` the cells of the blocks it
carries, at its start, for a flight from rest, while one started
`after` another declared before it carries what that one carried, from
where it ends. **A flight is intent**, as a stroke is: no layout, placed or
class text reads one, so no digest moves for it. As the circuit is made it
refuses, an `NBTError` naming the circuit: a name that is no non-empty line
of text, one taken, or one of `"rest"`, `"moving"` and `"neither"`, the
words the engine's other poses are named by; a port the circuit lacks, or
no hand port; a step that is no unit step; cycles that are no whole number
of 1 or more; an empty cycle, or a travel that is no pair of a cell and
one of the three; `after` naming no flight before it; a flight from rest
that carries nothing, a single cell for its carries, a carried cell that
is no block of the circuit or named twice, and carries beside `after`;
and the **geometry**: every cell carried, `k` steps on for `k` 1 to its
cycles, a carried cell at rest or a volume cell kept for `flight`; every
travel made by a carried piston, where the cycle has moved it; a `"drop"`
or a `"retract"` after an `"extend"` of the same piston, no piston
extending twice without one between, and none left out when the cycle
ends, since a cycle repeats -- a value that is no `Flight` being a
`TypeError`. Whether the game flies it is not asked here: that is the
writer's check 13, against the motion model, and the game's runs.
`.flights` is the flights in the order their chains run, each one's
carries sorted; `.flight(name)` one of them; **`.flight_pose(name, k)`**
`{local cell: state}`, its blocks with what flight `name` carries `k`
cycles along it, after the flights before it in its chain, `k` 0 to its
cycles -- geometry, never the model; and placed, `.world_flights()` and
`.world_flight_pose(name, k)` the same in world cells, turned by the frame
and canonical, `world_flight_pose(name, 0)` of a flight from rest its
`world_cells()`. **`.destructive`** is true of a circuit that declares a
flight, and the writer writes one only with `allow_destruction=True` from
a worksite's builder (check 2). `turned`, `mirrored`, `moved` and
`relabeled` (a flight's port by its new name) carry flights; `joined` and
`tiled` refuse a circuit that declares one, since its own corridor is its
tiles. `describe()` says, a flight, `flight out: from port 'launch', 4
travels a cycle, 8 cycles of (1, 0, 0), carrying 8 blocks`, and `flight
back: ..., after 'out', carrying what it carried`.

**Growth: what may stand in a cell besides what the rule lays.**
`grows={local cell: (block id, ...)}` names, for a cell the circuit keeps
clear or puts a block in, the blocks the game may set there in play, each
by its id whatever its properties: a volume cell a plant grows into (the
cane over a farm's first cane, the fruit beside a stem), or a part's cell
whose block the game swaps (a stem for its attached stem). **Growth is
intent**, as a stroke is: no layout, placed, class or tiling text reads it
but the tiling's own `grows` lines (below), so no layout digest moves for
it. `.grows` is the mapping read-only, in cell order, each cell's ids
sorted and once each, empty where nothing grows; `.world_grows()` is the
same of the placed circuit, `{world cell: ids}` in world cell order -- an
id turns with no frame -- and an `NBTError` for a circuit not placed. As
the circuit is made it refuses, an `NBTError` naming the circuit and the
cell: a value that is no mapping; a cell that is neither one it puts a
block in nor one it keeps clear -- an entity's cell among them -- or one
named twice; no block named; a block named with its properties, since a
growth is a block whatever they are; any of the game's airs, since a cell
left empty is volume; a block that keeps a block entity, which no growth
brings; **lava**, which grows nowhere and which the writer refuses; and
**`minecraft:structure_void`**, a paste's mark for a cell it leaves alone,
never a block that stands. An id the game lacks is the registry's
`IllegalBlock`, naming the nearest real ones; a growth given as a bare
string, or an id that is no string, a `TypeError`. `describe()` says it,
`grows:` and a line a set of blocks, `sugar_cane at (0, 1, 0), (1, 1, 0)
and (2, 1, 0)`. **A crop's cell grows its own plant without being told**
(`Part.crop`): `.grows` names the crop's block for it, and a caller's
`grows` naming anything else there -- another block, or its plant beside
another -- is refused, an `NBTError` naming the cell and the plant. Since a
tiling's text says its growth, the crop's plant moves a tiling digest as
the crop's part does, and no layout digest.

**Tiles: the copies of one unit a rule is made of.** `tiles=Tiles(count,
step, unit, tail=(), items=())` declares a rule a row of `count` copies of
one unit, 1 or more: `unit` the cells of copy 0 -- each a cell a part of
it writes, an entity of it stands or hangs in, or it keeps clear -- copy
`k` copy 0 moved `k * step`, `step` three whole numbers not all 0; `tail`
the cells that move on with the count, past the last copy; and every other
cell of the circuit the head, which stands once. `items` is a class of
item ids (below). `Tiles` is a `NamedTuple` of cells and ids alone, and
`.tiles` gives it back with its cells sorted and its items whole ids,
sorted, or None where the circuit declares none. **Tiles are intent**, as
growth is: no layout, placed or class text reads them, so a rule declaring
tiles keeps every layout digest it had. **Held as made**: every copy `k`
holds, cell for cell, what copy 0 holds -- each part's kind and its state
as the part was given it, never as settled, since a dust's shape at a
row's end is the end's; what its block entity holds; each entity's kind,
type, side and what it holds; the volume kind; the growth -- so a refusal,
an `NBTError` naming the circuit, names the first copy and cell that
differs and what each holds. Also refused: a count that is no whole number
of 1 or more; a step that moves nothing; no unit cell; a unit or tail cell
named twice or holding nothing of the circuit's; a cell in both the unit
and the tail; copies that overlap one another or the tail; an item the game
lacks (`IllegalItem`); and a value that is no `Tiles`, or items given as a
bare string, a `TypeError`. `describe()` says it, `tiles: 3 units of 3
cells, step (1, 0, 0), a tail of 0 cells; gold_ingot and iron_ingot said as
one class`, and the tiling digest beside the others.

**The item class applies to the unit only.** A stack of an item in
`items`, held by a block entity or an entity of the unit, is said as `~`
and the item's stack size -- `{Items:[{Slot:0b,count:3,id:"~64"}]}` -- so
two units holding different items of the class are one unit, and copy 0
and copy `k` agree though one holds iron and the other gold. The head and
the tail say every stack as itself, since what they hold is the same in
every tiling of a rule: a head or a tail holding another item of the class
is another tiling. A raw value (`Contents.read` or `Occupant.read` reading
what it could not say) is said as it is. Which items of the class each
unit holds is `proof.unit_fillings(circuit)`'s to say -- for copy `k`, the
ids of the class its cells' block entities and entities hold, once each and
sorted, the head's and the tail's in none -- and the tiled proof's to
compare with the fillings that passed, never the tiling text's.

**Casing roles.** `.roles` is `{local cell: role}` for each cell a part
marked with a role (`Part.block(..., casing="line")`), in cell order, a
fresh dict a call. Parts sharing a cell name one role or none, and the
circuit holds each role cell's settled state to `casing.unfit(state,
role)`, refusing a block that cannot play it (`circuit '<name>' holds
<state> at <cell> as <role> casing: <why>`); a cell marked `casing=True`
with no role is held to nothing. Roles are part of a circuit's value and
turn, mirror, move, join and tile as casing marks do, and are in no layout,
placed or class text.

**What its blocks hold, and what stands in it.** `.block_entities` is
`{local cell: Contents}` for each block that keeps a block entity, and
`.occupants` `{local cell: Occupant}` for each cell an entity part puts a
frame, a painting or a cart in, a frame's or a painting's `on` in the circuit's own terms, each in cell
order and read-only; `.layout_format` is 1 with neither and 2 with
either. A circuit holds each entity to what the game asks of its own blocks
round it: its cell clear of the circuit's blocks and volume; a frame hung
on a block of the circuit that is solid (`BlockState.isSolid`, the
generated facts' `solid`) or on the side of a repeater or a comparator,
with no block of the circuit -- a fence, a wall, a shut gate -- rising into
its cell to meet it; a painting held the same two ways, since
`HangingEntity.survives` asks the same of it -- nothing colliding in its
box, and the one cell behind a painting one block square solid or a
repeater or a comparator; a cart on a block of the circuit whose collision ends
at the top of its cell, so it rests where it is written. What the world
stands round it is the writer's to judge, not the circuit's.

**What its neighbors decide, a circuit settles over itself alone**, reading
every cell outside it as air, as the game's test server judges a structure:
a fence's, wall's, pane's and bars' sides, a wall's post, a gate's
`in_wall` and a stair's corner shape by the lower tier's own rule
(`connect_blocks`'s, in its order, again until a pass changes nothing), and
then each dust's four sides as the game's wire rule derives them -- a dot
only where its part was made one and nothing joins it, which a dot something
joins is refused for -- and the one power every dust comes to with every
other cell as declared and each block entity holding what its part
declares -- a comparator gives the output its contents hold, so dust beside
one settles to it (`redstone.wire_sides`, `settle_wires`). So `finish()`
finds nothing of a circuit's own to change, and no circuit is
written with the provisional cross or dot its part carries. Two parts in one
cell merge when they write one state holding the same contents, the cell
casing only if each says so, and two entity parts when they put one entity
there; any others are refused. Every port, net and volume cell is held to
the settled cells: a port names a cell of the circuit -- a block's or an
entity's -- and faces out of it, a hand port names the floor its player
stands on, a net's sources and sinks are block cells of it, a signal net's
sources each a signal source or an in port's cell and an items net's each a
container a hopper's route runs through or an `item_in` port's cell, its
sinks such containers, and no volume cell is one it puts a block in. A
refusal is an `NBTError` naming the circuit, the cell and what to do
instead; a value that is no part, port or net, a `TypeError`.

**Placed**, a circuit is a rule laid in the world, as a piece of furniture
is: `.at(x, y, z)` stands it on the floor block `(x, y, z)` unturned,
`.turned(frame)` lays it by a frame whose origin is the floor block under
local `(0, 0, 0)` -- each cell at `frame.cell(a, u, o)` one row up, each
state turned by `frame.state` and made canonical, each port's face by
`frame.heading` -- and a placed circuit placed again composes the two frames
(`Frame.within`). `.unplaced()` is the rule alone. A placed circuit answers
in world cells: `world_cell(cell)`, `world_face(face)`, `world_cells()`
(`{cell: state}`, complete and canonical), `world_volume()`, `world_ports()`,
`world_nets()`, `claim()` (cells and volume), `box(volume=True)`, `corner()`
(the low corner of its cells, never of its volume: the point a hash class is
taken of) and `footprint()`; any circuit answers `bounds(volume=True)`, its
local box. `world_block_entities()` is `{world cell: Contents}`, each value
`block_entities` holds, since no turn changes what a block entity holds, and
`world_entities()` `{world cell: Occupant}`, a frame hung on the side its
`on` is turned to by the frame's heading (`up` and `down` unchanged) and the
rest of each as `occupants` holds it, each a fresh dict a call.
`world_expects()` is empty yet, and `destructive` (`False`) is a property a
later phase fills. `needs` is what the circuit needs of where it stands:
`(("sky", cell), ...)`, one for each daylight detector, in cell order and
local cells, and `()` for a circuit holding none; `world_needs()` is the
same in world cells, which the writer judges ("Lighting and clocks",
below). A world answer of
an unplaced circuit is an `NBTError`; a state the turn cannot turn is
`Refused`, in any frame that turns.

**Composed**, before it is placed: `.mirrored()` is the other hand -- every
cell `(-a, u, o)`, every part the part its mirrored state is, casing marks
kept -- so that `c.mirrored().turned(F)` places what `c` placed by `F` with
its hand toggled does; `.moved(across, up, out)` the same rule shifted, its
digests unmoved; `.joined(*others, connect=None, name=None)` several circuits
as one, an out port met face to face with an in port of its kind in the next
cell (`connect={out: in}`), the two ports gone and the net ending at the one
and the net starting at the other made one; `.tiled(count, step, *,
chain=None, name=None)` copies of a unit, copy `k` moved by `k * step`, its
ports and nets named `name[k]`, each copy's out port met to the next's in
port; and `.relabeled(*, ports=None, nets=None)` its ports and nets renamed.
Each settles afresh, so dust and shapes at a seam join as the game would
join them; a placed circuit refuses all five. Growth and tiles go with a
circuit as its strokes do: `at`, `turned`, `mirrored` (the tiles stepping
the other way across), `moved` and `relabeled` keep both, so the tiling
text and its digest survive them; `joined` keeps each member's growth, a
cell two members name growing what either names, and drops the tiles,
since a join is no tiling of any one member; and `tiled()` carries each
copy's growth and drops the tiles the unit declares, as a join does. How a
circuit was made is its provenance, never part of its value: `Joined(members, connect)`,
`Tiled(unit, count, step, chain)` -- what a joined or tiled layout is, not
what its members ran -- or `Found(source, taken=())`, where it was read and
what of a schematic's intent came with it.

**In words and as text**, `.describe()` says a circuit one fact a line, no
`minecraft:` namespace -- its size, its parts by kind, each part that is not
a plain block or dust, its ports, nets and volume, what grows in it where
anything does, each casing block a later earthwork takes without being told
(natural ground, vegetation), how it was made, its tiles where it declares
some, and its digests, its tiling's among them where it has one -- and `.text(up=0, *, mode="kind", legend=False)` draws
row `up` of it alone as `machine_text` draws a world (in world cells placed,
in its own unplaced). `len(c)` is its cell count; `repr` counts blocks,
ports and nets. Circuits are immutable and hashable, equal when their names,
settled cells, casing, volume, ports, nets, strokes, block entities,
occupants, frames, growth and tiles are; a copy is the circuit itself, and a pickle rebuilds it through
its constructor. `describe()` says what each block holds and what stands in
each cell, and a count of the block entities it holds.

`casing_class(state)` is the facts class of a state as 64 hex: the sha256 of
every generated per-state and per-block record of its canonical state (facts,
mechanics, analog signal, footing, fluid, heightmaps, block entity, classes,
instrument, registry flags, what a wall reads of it, which sides are full).
Two states share a class exactly when every record agrees -- stone and smooth
stone do; sand, which falls, does not, nor glass -- and a game update moves
the classes, staling every verdict that leans on one. `casing_members(state)`
is every state the game has in that class, a tool's call (it reads the
registry) for choosing the second member a class is run with.

### Digests: what a verdict is pinned to

A layout is a machine's blocks and where they stand relative to one another,
with what its block entities hold and the entities that stand in it, and
nothing else: the game judges those, so a verdict is pinned to them, and one
module, `machines.layout`, writes the text every digest is taken of:

```
heaton-voxel circuit layout 1
size 1 2 1
0 0 0 minecraft:smooth_stone
0 1 0 minecraft:repeater[delay=1,facing=west,locked=false,powered=false]
```

UTF-8, every line ending in one newline and no other whitespace: the header
(`LAYOUT_HEADER`, format `LAYOUT_FORMAT` = 1), the size of the cells'
bounding box, then one line a cell in `(y, z, x)` order, its coordinates
counted from the box's low corner -- so moving a layout never moves its
digest -- and its state as `state_text` writes it, `str(state.canonical())`:
the id, then every property the block has with its defaults filled from the
26.4 table, in name order. The text above digests to `d46e7033...56e89427`,
and with `facing=north` to `f0611b14...91398574`. Not in it: any of the
game's airs and `minecraft:structure_void` (no cell of a machine; the text
refuses them), names, ports, nets, volume and casing marks, and a schematic's
DataVersion, offset, metadata and palette order.

A layout that holds a block entity or an entity is written in **format 2**
(`CONTENTS_FORMAT`): format 1's size and cell lines under the header
`heaton-voxel circuit layout 2`, then a line for each block entity, in the
`(y, z, x)` order of its cell, and a line for each entity, in the `(y, z,
x)` order of its anchor and then by its tail:

```
heaton-voxel circuit layout 2
size 1 2 1
0 0 0 minecraft:smooth_stone
0 1 0 minecraft:chest[facing=north,type=single,waterlogged=false]
block_entity 0 1 0 minecraft:chest {}
```

A block entity's line is `block_entity {x} {y} {z} {kind} {canonical}` at
its block's cell; an entity's, `entity {x} {y} {z} {kind} {on}
{canonical}` at its anchor, the cell it stands or hangs in -- `on` the side
of that cell a frame hangs on, `-` for a cart -- which may lie outside the
cells' box, an offset below 0 or past the size. Everything after the
coordinates is the line's tail, which the caller renders --
`Contents.canonical()` and `Occupant.canonical()`, the intent alone -- and
`layout_text(cells, *, block_entities=None, entities=None)` writes as given,
held to one line of text. So a pin says what a layout is meant to hold,
never the bytes a game version renders from it: a layout's digest reads no
game's template, and a verdict names the game that ran it; what the game
was handed is a digest of its own (`scenario.rendering_digest`, below). The
text above digests to `3b724ae2...c64479ff`. `layout_format(block_entities,
entities)` is the format a layout is written in, 1 where both are None or
empty, and a layout holding neither is format 1's text byte for byte, so no
format-1 digest ever moves.

| digest | of |
| --- | --- |
| `Circuit.layout_digest()` (`layout_text()`) | the rule's own cells, the same placed or unplaced: **the verdict key**, the turn and hand it ran at beside it in the verdict |
| `Circuit.placed_digest()` (`placed_text()`) | the cells as the frame lays them, the layout as built -- what a structure in the game is; the layout digest when unplaced |
| `Circuit.class_digest()` (`class_text()`) | the layout text with each casing cell said as its `casing_class`, so a casing swapped within its class keeps it |
| `Circuit.placed_class_digest()` (`placed_class_text()`) | the class text of the cells as the frame lays them, each casing cell said as the class of its turned state: to `class_digest` what `placed_digest` is to `layout_digest`, and `class_digest()` unplaced. A casing state's class can change as it turns (a stair's sturdy faces follow its facing), so a class is compared as placed |
| `scenario.schematic_digest(schematic)` | the cells of a schematic that are neither air nor void (`scenario.layout_cells`), and each block entity and entity as `Contents.read` and `Occupant.read` read it at the schematic's DataVersion, an entity anchored at the cell it is read to stand in: a case's layout on the schematic path. Refused, every fault named: a block entity or entity that reads raw, one stored at a DataVersion nothing was read from the game at, a block entity in a cell holding no block or of another kind than its block holds, and a block that keeps a block entity with none stored, which the game makes a fresh one as it places the layout -- but a moving piston, which it makes none |
| `scenario.rendering_digest(schematic)` | what the game is handed of a schematic's block entities and entities: the sha256 of a line `{x} {y} {z} {snbt}` a block entity in `(y, z, x)` order, then a line `{snbt}` an entity in the schematic's order, its `UUID` left out; None for a schematic holding neither -- a family fixture's `rendered` |

**A tiling** is the one text a digest is taken of that reads a circuit's
volume and growth: a rule that declares `tiles` is pinned by its tiling as
well as by each count's layout, and the tiling text is written so that it
is one at every count. `Circuit.tiling_text()`, for a row of three chests on stone
with cane growing over each, the iron and gold ingots one class:

```
heaton-voxel circuit tiling 1
step 1 0 0
head
unit
0 0 0 part block minecraft:stone
0 1 0 part chest minecraft:chest[facing=south,type=single,waterlogged=false] minecraft:chest {Items:[{Slot:0b,count:3,id:"~64"}]}
0 2 0 grows minecraft:sugar_cane
0 2 0 volume clear
tail
```

UTF-8, every line ending in one newline: the header (`heaton-voxel circuit
tiling 1`), the line `step a u o`, then `head`, `unit` and `tail`, each
followed by one line a thing each of its cells holds -- `x y z part <kind>
<state as given>` and, where its block keeps one, the kind and canonical
text of what its block entity holds; `x y z entity <kind> <type> <side>
<held>`, `-` for a cart's side; `x y z volume <kind>`; `x y z grows
<ids>`, comma-separated -- in `(y, z, x)` order and then by the line's text.
Every cell is counted from the low corner of the head, the unit and the
tail, and the tail is written less `(count - 1)` steps, so the text does not
move with the count, nor when the circuit is moved. A part's state is the
one it was given, never as settled. A stack of an item of `Tiles.items` is
said as `~` and its stack size in the unit's lines alone, and as itself in
the head's and the tail's (the item class, above). No layout text changes
for any of it: every pin a circuit had stands. The text above digests to
`230d1a0a...62ff2d2c`.

| digest | of |
| --- | --- |
| `Circuit.tiling_digest()` (`tiling_text()`) | the tiling in the rule's own cells: the same at every count, wherever the circuit is moved; what a tiled verdict is pinned to. None for a circuit that declares no tiles |
| `Circuit.placed_tiling_digest()` (`placed_tiling_text()`) | the tiling as placed: every cell and the step where the frame lays them, every state as it turns it and a frame's side by its heading -- to `tiling_digest` what `placed_digest` is to `layout_digest`, and `tiling_digest()` unplaced; None for a circuit that declares no tiles |

A circuit keeps its tiles through `at`, `turned`, `mirrored` and `moved`
(the last moving neither digest), so a placed rule answers both; `joined`
and `tiled()` drop the tiles, and both digests are then None.

`layout.state_text`, `cells_box`, `layout_text` and `layout_digest` are the
module's functions over any `{(x, y, z): BlockState}`, with its block
entities' and entities' tails beside it. A schematic a circuit writes
digests as the circuit does: `schematic_digest(c.to_schematic(dv))`
is `c.layout_digest()` unplaced and `c.placed_digest()` placed.

### Schematics and reading a machine that stands

`.to_schematic(data_version, *, void=False, within=None)` is the circuit as a
`Schematic` stamped `data_version`: the box of its cells, its volume and the
cells its entities stand or hang in (`bounds()` unplaced, `box()` placed),
each cell its state, each volume cell and each entity's cell
`minecraft:air` (a `structure_void` with `void=True`), and every other cell
of the box a `structure_void`, which a paste and the game's structure
placement both leave as the world has it. Cells are set in `(y, z, x)`
order, so the palette is the layout's alone and two equal circuits give the
same file. Its `offset` is the box's low corner less the floor block under
local `(0, 0, 0)`, so `Builder.stamp(s, at)` and `import_schem(s, at,
anchor="origin")` lay what `self.at(*at)` places. Its metadata, under
`HeatonVoxel`, is the circuit's intent -- kind `circuit`, the layout format,
its name, the digest of the layout the schematic holds, the schematic's size
and offset, and the casing, volume, ports and nets in the schematic's own
terms, each net's kind where it is no signal net; `Roles` beside `Casing`
(`{Pos, Role}` a cell) only where a cell names a role, `Strokes` (`{Name,
Piston, Moves, Returns}` a stroke) only where the circuit declares one,
`Flights` (`{Name, Port, Cycle, Step, Cycles, Carries}` a flight, each
travel of its cycle `{Piston, Travel}`, `After` only where it starts after
another, its step a direction laid with no origin) only where it declares
one, and a port's `Walked` (`0b`) only where nobody walks to it, so the
schematic of a circuit with none of them is the NBT it always was --
payload digests in `tests/test_circuit.py` hold it so, each a sha256 of
the uncompressed NBT, since the gzip around it moves with the Python
version that wrote it. **A flying machine keeps its flights through a
file**, and with them `destructive` and check 13: left out, a flyer sent
through `to_schematic` and `from_schematic` would keep its layout digest,
and so its `run` verdict, and be written by any Builder with no flag. What
a file cannot keep is said under `FlyingMachine`, below. **What it holds**: each
block that keeps a block entity carries its contents as the game stores
them at `data_version` (`Contents.nbt`), and each entity is its occupant as
the game stores it there (`Occupant.nbt`), positioned in the schematic's
own terms -- a placed circuit's frame hung on the side its frame turns the
frame's `on` to -- in the `(y, z, x)` order of its cell, its `UUID` the placeholder `[1752592248,
1701604705, 1667760128, k]` (the words `hvox`, `elma` and `ch`, and `k` the
entity's place among the circuit's, counted from 1), which a paste replaces
with a fresh one. A block entity or an entity that cannot be stored at
`data_version` -- one nothing was read from the game at, or one holding an
item that version's game lacks -- is `Refused`, naming each, before a cell
is set. `within=`, two corners of a world box, keeps only what of a placed
circuit stands inside it -- its cells and their block entities, its volume,
and each entity whose cell is inside -- tight, with no metadata: a paste of
one chunk's share. A structure `.nbt` holds no offset and no metadata, so a
circuit written as one reads back its cells and what they hold alone.

`Circuit.from_schematic(schematic, *, name=None, intent=True)` is the circuit
a schematic holds, unplaced, in the schematic's own frame -- a schematic cell
`(x, y, z)` is local `(offset_x + x, offset_y + y - 1, offset_z + z)` -- each
air a volume cell kept `"clear"` but where an entity stands or hangs, every
other state the part it is, read with what it holds as the game reads it at
the schematic's DataVersion: each block entity, under a block that keeps
one of its type, by `Contents.read`, the block over it read as the part
that writes it holding that, and each entity by `Occupant.read`, as the
entity part it is, anchored in the cell it is read to stand or hang in -- a
frame's `block_pos`, otherwise the floor of its `Pos`. **A schematic's
metadata does not turn with it**, so with `intent` the metadata
is taken -- name, casing, roles, volume kinds, ports, nets, strokes, flights -- only once the cells,
size and offset are checked to be the ones written: a schematic turned or
edited since is refused naming both layouts, and metadata that is malformed
or says what its cells do not hold is refused, each ending "pass
intent=False to read its cells alone", which reads a schematic another tool
wrote, or a structure file, the same way. (A layout symmetric under a turn
about its own origin keeps its digest and offset, and then its ports' faces
are the ones before the turn.) `Found.taken` lists what of the intent came
(`"roles"` after `"casing"`, `"strokes"` and `"flights"`), and `describe` says it; a
role cell that is no casing cell and a role outside `casing.ROLES` are
refused.

`Circuit.read(save, corner1, corner2, *, frame=None, name=None,
dimension=None)` takes the machine standing in a world box (inclusive, any
order) as its circuit: every cell that is not air as the part it is, read as
the game loads it -- a property a chunk older than 26.3 leaves unsaid filled
at its default -- before `frame` turns it, settled over the box alone, and
placed by `frame` (by default `Frame((x0, y0 - 1, z0))`, so local `(0, 0, 0)`
is the box's low corner). Nothing is written. What it holds is read as the
game reads it: each block entity at the DataVersion of the chunk that stores
it, and each entity whose position falls in the box at the DataVersion of
the entity chunk that stores it, an item frame's side read back through
`frame` into the circuit's own terms -- a box over chunks of two versions
reads each block entity at its own, never at the newest of them. **The replay**: every dust must stand
as the wire rule derives it over the box, so a box cutting through a
machine, a moved cell beside a dust, or dust written with no block update is
refused, naming each; power is play and is not compared, nor are the shapes
a block update derives. Both readers refuse in one `Refused`, every fault
named by its cell: a block entity under a block that keeps none of its
type; a block that keeps one standing with none stored, which the game
makes it the first time something asks for it (a moving piston, never), or
holding one no part writes as it stands -- a block no part writes, a value
read raw, a double chest, a hopper counting down; an entity that names no
type, one no part puts in a circuit -- naming the part and the phase that
bring one, as for a villager -- one read raw, or one no part
writes as it stands; two entities in one cell; a block entity stored at a
DataVersion no block entity was read from the game at, or an entity at one
no entity was read at in its test server, each named; a structure void
standing in a world; and every dust the replay finds. A chunk the box
reaches that is not generated, not readable or not finished is an
`NBTError`, and so is entity storage that exists and cannot be read --
never a box with no entities in it -- and an entity stored there whose
`Pos` is not three finite numbers, naming its entity chunk, since where it
stands cannot be read and it may be standing in the box (the game loads a
`Pos` it cannot read at the origin and throws on one that is not finite:
`Entity.load`, javap, 26.3); a block the game lacks, a renamed one
included, an `IllegalBlock`. An entity is found by the cell its `Pos` falls
in, and one that reads typed whose own cell is another -- a frame whose
`block_pos` the game takes to hang it elsewhere, which it moves there as it
loads it -- is a fault of the replay, since a circuit reads an entity where
it is stored. **Its stated limit**: a frame stored with its `Pos` outside
the box and its `block_pos` inside it is not found; no writer here and no
save of the game's makes one. A retracted piston reads as its part and
slime and honey as theirs, a base with its arm out, an arm and a moving
piston are refused, and `read` gives no strokes and no roles: a circuit
read off a world cannot know what its pistons were meant to move.

### The catalog

`machines.catalog` is data, and importing it imports no rule: it imports
`stock`'s three sorted kinds, which its sorter samples name, and `stock` is
data too, naming no rule and importing nothing. `CATALOG` is
the plan's catalog of requested machines, row for row: the fifty requests in
six `CATEGORIES`, each a `CatalogRow(category, requested, rules, phases,
depth, status)` -- its rule expressions in the plan's own words
(`'PistonDoor(3,3)'`, `'HiddenDoor("bookshelf")'`), the phases (`PHASES`)
that build them, the depth the game runs them to (`DEPTHS`: `F` game-run
functional, `Y` game-run yield, `S` static only; `"(tiled)"` run at counts 1
to 3) and the plan's status. `row(rule)` is the row naming a rule expression
or its leading name (a name starting expressions in several rows, or none, is
an `NBTError`); `rows(*, category=None, phase=None)` filters them.
`READ_RULES` are the rules the plan gives a `read`, and `OPTIONAL_BLOCKS` the
building blocks dropped if their first rig fails.

`RULES` registers each rule written so far as a `RuleEntry(rule, module,
family, samples, depth, requested)`: the module under this package holding
it, the verdict fixture its family's runs go to
(`fixtures/machines/<family>.json`), the sample instances the probe builds,
as keyword arguments, and the requests it answers (none for a slice). It
holds two slices, `RuleEntry("LampSwitch", "amenities", "amenities",
((("casing", "minecraft:stone"),),), "F", ())` and `RuleEntry("HopperRun",
"itemways", "itemways", ((("casing", "minecraft:stone"),),), "F", ())`, and
the first entry that answers a row of the catalog,
`RuleEntry("RetractableBridge", "pistons", "pistons", ((("span", 1),
("casing", "minecraft:stone"), ("deck", "minecraft:smooth_stone")),), "F",
("retractable bridges",))`, built at span 1 and widened by M2's piston
doors; then `RuleEntry("ItemSorter", "itemways", "sorters", ((("items",
(SORTED_FIRST,)), ("casing", "minecraft:stone")), (("items",
(SORTED_FIRST, SORTED_SECOND)), ("casing", "minecraft:stone")), (("items",
(SORTED_FIRST, SORTED_SECOND, SORTED_THIRD)), ("casing",
"minecraft:stone"))), "F (tiled)", ("item sorter, overflow, chained",))`,
the sorter at one, two and three kinds of `stock`'s three in that order
-- the plan's "(tiled)" counts -- and `RuleEntry("PistonDoor", "pistons",
"doors", ((("width", 2), ("height", 2), ("casing", "minecraft:stone"),
("leaf", "minecraft:smooth_stone")),), "F", ("piston door 2×2",))`, the
first of M2's piston doors at its one size. Each of the two has a family
of its own, `sorters` and `doors`, so that vendoring it leaves
`itemways.json` and `pistons.json` byte for byte. The core set's first
group adds six, all on `minecraft:stone` but the night lights, which have
no casing, all at depth `F`, in three families of their own:
`RuleEntry("ObserverTap", "sensors", "sensors", ...)`, a slice watching
`north`, `up` and `down`; `RuleEntry("NightLights", "amenities", "lights",
((("lamps", 1),), (("lamps", 5),)), "F", ("automatic lighting",))`;
`RuleEntry("SwitchedLights", "amenities", "lights", ...)` at 4 lamps,
`("concealed lighting with observers",)`; `RuleEntry("RepeaterClock",
"timing", "clocks", ...)` at delays `(1, 1)` and `(4, 4)`, `("repeater-loop
clock",)`; `RuleEntry("HopperClock", "itemways", "clocks", ...)` at 1 and 5
items, `("hopper clock",)`; and `RuleEntry("DaylightClock", "timing",
"clocks", ...)`, `("daylight clock, dusk and dawn",)` ("Lighting and
clocks", below). The core set's second group adds four, on
`minecraft:stone`, at depth `F`, in three families of their own:
`RuleEntry("HatchEntrance", "hatches",
"entrances", ...)` at width 1 in `minecraft:iron_trapdoor` and in
`minecraft:oak_trapdoor` and at width 2 in iron, `("trapdoor and
lever",)`; `RuleEntry("HiddenDoor", "hidden", "entrances", ...)`, face
and leaf `minecraft:bookshelf`, `("bookshelf door",)`;
`RuleEntry("PistonDoor3", "door3", "doors3", (("casing",
"minecraft:stone"), ("leaf", "minecraft:smooth_stone")),), "F",
("piston door 3×3",))`; and `RuleEntry("CombinationLock", "locks",
"locks", ((("casing", "minecraft:stone"),),), "F", ("item-frame keys",
"combination locks"))`, whose `cases()` are seventeen (dial, key) pairs and
its twin ("Doors and lock", below). The core set's third group adds three,
on `minecraft:stone`, at depth `F (tiled)`, in three families of their
own, each sampled at counts 1, 2 and 3: `RuleEntry("SmelterArray",
"smelters", "smelters", ...)`, `("auto-smelters",)`;
`RuleEntry("CaneFarm", "canes", "canes", ...)`, `("sugar cane,
bamboo",)`; and `RuleEntry("GourdFarm", "gourds", "gourds", ...)`, its
samples a pumpkin and a melon farm at each count, `("melon, pumpkin",)`
("Smelter and farms", below). Each row names its class, so `ANSWERS`
gains nothing; the plan's row writes `GourdFarm` at depth `F`, and the
entry, which builds it tiled, says `F (tiled)`. The core set's fourth
group adds two, in two families of their own: `RuleEntry("FlyingMachine",
"flying", "flyers", ...)`, its samples every `heading` (`"level"`, `"up"`,
`"down"`) by both `sticky` blocks (`"slime"`, `"honey"`) by `distance` 1, 2
and 3, eighteen layouts, at depth `F (tiled)`, `("slime and honey flying
machines",)`; and `RuleEntry("SevenSegment", "displays", "displays",
((("casing", "minecraft:stone"),),), "F", ("7-segment displays",))`, one
digit, where the plan's row writes `F (tiled)` ("Flying machine and
display", below). Both rows name their classes, so `ANSWERS` gains
nothing, and `SevenSegment` gets no `read`, though `READ_RULES`, the
plan's text, lists one. The later track's fifth group adds four, each in a
family of its own, each sample on `minecraft:stone`, all at depth `F`:
`RuleEntry("JebDoor", "flush", "jebs", ((("casing", "minecraft:stone"),
("leaf", "minecraft:smooth_stone")),), "F", ("vault and Jeb doors, repeater
cascade",))`; `RuleEntry("VaultDoor", "staged", "vaults", ...)` at two
layers, the same request; `RuleEntry("PaintingDoor", "gallery",
"paintings", ((("casing", "minecraft:stone"),),), "F", ("painting
door",))`; and `RuleEntry("BookKey", "bookkey", "bookkeys", ...)`, face and
leaf `minecraft:bookshelf`, `("bookshelf door", "combination locks")`
("The rest of the doors", below). Every row names its class, so `ANSWERS`
gains nothing. The later track's sixth group adds four, each in a family
of its own, every sample on `minecraft:stone`:
`RuleEntry("TFlipFlop", "flipflops", "flipflops", ...)`, its samples the
flip-flop with its lamp and without it, at depth `F`, `("T
flip-flops",)`, whose "(bulb; dropper)" the bulb alone answers;
`RuleEntry("MemoryArray", "memory", "memories", ...)`, its samples toggle
rows of 2 and 3 and latch rows of 1, 2 and 3, at depth `F (tiled)`,
`("memory cells, T flip-flop arrays, RAM",)` -- no toggle row of one,
whose layout is `TFlipFlop`'s with its lamp; `RuleEntry("Ram", "ram",
"rams", ((("casing", "minecraft:stone"),),), "F", ...)` under the same
request; and `RuleEntry("Calculator", "adders", "adders", ((("bits", 4),
("casing", "minecraft:stone")),), "F", ("calculators",))` ("Memory and
arithmetic", below). Every row names its class, so `ANSWERS` gains
nothing. The later track's seventh group adds three, each in a family of
its own: `RuleEntry("PistonElevator", "lifts", "lifts", ...)`, its samples
rises 1, 2 and 3 on `minecraft:stone` with a deck of
`minecraft:smooth_stone`, at depth `F (tiled)`, `("piston elevators",)`;
`RuleEntry("PistonDoor4", "door4", "doors4", ((("casing",
"minecraft:stone"), ("leaf", "minecraft:smooth_stone")),), "F", ("piston
door 4×4",))`, whose row writes it `PistonDoor(4,4)`; and
`RuleEntry("PistonBolt", "bolts", "bolts", ...)`, its samples lengths 8,
12 and 16 on `minecraft:stone`, at depth `F (tiled)`, `("piston
bolts",)` ("Elevators, bolts and the big door", below). The later track's
eighth group adds three, each in a family of its own, every sample on
`minecraft:stone`: `RuleEntry("NoteSequencer", "music", "notes",
((("tune", Own("SAMPLE")), ("casing", "minecraft:stone")),), "F for
timing; sound is unobservable", ("note block music",))`;
`RuleEntry("FireworkShow", "fireworks", "shows", ((("volleys",
Own("SAMPLE")), ("casing", "minecraft:stone")),), "F", ("fireworks
displays",))`; and `RuleEntry("BambooFarm", "bamboo", "bamboos", ...)`,
its samples counts 1, 2, 3 and 7, at depth `F (tiled)`, `("sugar cane,
bamboo",)`, the row `CaneFarm` answers for sugar cane ("Music, fireworks
and bamboo", below). The later track's ninth group adds two, each in a
family of its own, every sample on `minecraft:stone`:
`RuleEntry("DropperElevator", "droppers", "droppers", ...)`, its samples
counts 1, 2 and 3, at depth `F (tiled)`, `("water streams, item
elevators",)`, a row it answers for the item elevator alone, its
`ItemStream` and `BubbleLift` tranche C's; and
`RuleEntry("PistonHarvester", "harvester", "harvesters", ...)`, its samples
counts 1, 2, 3 and 14, at depth `F (tiled)`, `("piston over a row",)`
("Up, and across a row", below). Both rows name their class, so `ANSWERS`
gains nothing. `RULES` holds thirty-six entries. `rule_class(entry)` and
`samples(entry)` reach a rule's module only when asked. A value among a
sample's keyword arguments may be an `Own(name)`, a value its rule holds
as a class attribute -- `("tune", Own("SAMPLE"))` builds the sample with
`tune=NoteSequencer.SAMPLE` -- which `samples(entry)` reads off the class
as it builds the sample: a value such as a stack of firework rockets is
made of the judged tier's contents, which the catalog does not import,
and a value spelled twice could drift from the one the rule's tests hold.
So a raw `RuleEntry.samples` may hold an `Own` where a value goes, and a
caller reads the samples through `samples(entry)`, never off the entry;
an `Own` naming no public data attribute of the class -- one it does not
hold, a private name, or a method, a class or a descriptor -- is an
`NBTError` naming the entry. `UNPROVEN` is a
requested rule the game has not passed, refused by name with its last trace
(`Unproven(rule, decided, reason, trace)`): a row goes there only by the
owner's decision, and none has.

**`ANSWERS`** is where a written rule answers a row that writes it under
another name: `{"PistonDoor3": ("PistonDoor(3,3)",), "PistonDoor4":
("PistonDoor(4,4)",), "CombinationLock": ("FrameLock",), "BambooFarm":
("CaneFarm",)}`, a read-only
mapping of a class name to the row's rule
expressions it is. `CATALOG` is the plan's text and does not move, so the
3×3 row still writes `PistonDoor(3,3)`, the 4×4 row `PistonDoor(4,4)` and
the "item-frame keys" row
`FrameLock`; an entry's request is a row that names its class or one of its
`ANSWERS` expressions, and `row(name)` finds a class no row names by its
first `ANSWERS` expression -- `row("PistonDoor3")` is the 3×3 row. Every
key is an entry of `RULES`, every expression a rule expression of a row,
and every pair is needed by a request of its entry, or the suite calls it
stale. No `FrameLock` of its own is built. The lock row's `BookKey` is
built by the later track's fifth group, a lectern for a dial, and both
rows it answers name it, so `ANSWERS` gains nothing for it. The "sugar
cane, bamboo" row writes `CaneFarm` alone, and the eighth group's
`BambooFarm` answers its bamboo, so `ANSWERS` gives `BambooFarm` the row's
`CaneFarm`.

`machines.rigs.cases()` gives the 146 rig cases the game runs for the parts,
each a `RigCase(id, part, intent, circuit, steps, outcome)`: the smallest
circuit in which the part's intent decides what the game does -- a lever on
smooth stone powering a lamp beyond it, a repeater fed from behind lighting a
lamp ahead, a hopper sending what is put in it into the chest it faces -- and
its **twin**, the same rig with the intent turned the other way (the lever
hung on glass, which conducts nothing; the repeater facing back; the hopper
facing away from its chest), which must fail in every copy: a rig that holds
both ways proves nothing, and a twin fails by what it does, never by a
container or a lever left out of it. The first 54 carry a signal: levers 12,
buttons 12, torches 10, repeaters 8 and delays 2 to 4, two plates and their
twins, the lamp, the dust and their twins, and the block's twin. The other
92 hold or carry items: a hopper into a chest on each of its five sides, one
pulling from a chest above it and one a lever locks; a dropper into a chest
on each of its six sides and two spilling over an open floor; a dispenser
placing a shulker box on each side; a chest and a barrel a comparator reads;
a furnace and a blast furnace smelting raw iron into a chest, each twin a
smoker, and two furnaces at rest holding fuel or raw iron alone; a
comparator toward each side, comparing and subtracting, and reading a chest
at three fills; an item frame read by a comparator at each of its eight
turns, hung on each other side, and empty; and a hopper and a chest
minecart on a hopper, with a plain minecart there that fails with no rig
beside it. No two of the 146, rigs and twins together, share a layout
digest. Their steps are neutral tuples in `STEP_VERBS`, fourteen verbs --
`wake`, `use`, `press`, `drop`, `delay`, `expect`, `put`, `holds`, `block`
(a cell holds a block within a window), `lies` (the items loose in a box),
`wait`, `snapshot`, `unchanged` and `still` (a `Still`) -- which
`scenario.compile_rig_steps` turns into a `Scenario`; each runs in the
identity frame only.

`machines.rigs.motion_cases()` gives the 50 piston rigs, family `motion`
(`fixtures/machines/motion.json`), each beside its twin and none sharing a
layout with another: a piston and a sticky piston pushing out of each of
its six sides (24), a line of twelve pushed and one of thirteen held
(2), a piston held by obsidian and by a chest at its face (4), slime and
honey carrying what sticks to them and slime leaving honey behind (6), a
piston fed past its own cell (quasi power, 2), a jammed piston (2), and
the pull's four outcomes for a sticky piston's return, in five rigs -- a
block left behind (glazed terracotta left out, obsidian left ahead), a
piston pulled, a pull whose structure does not resolve, and nothing to
pull (10). Each is written on `Still` and
`Snapshot`, so its poses are what gate 8 replays (`tools/README.md`), and
no motion rig declares a stroke. Three hand tables stand beside them,
literals with no import, held by the probe before anything is vendored and
by the suite after: `MOTION_TRAVELS`, every pose of each of the 50 and the
travels the game must show at it (79 travels, and 7 poses with none);
`MOTION_HELD`, the travels the game refuses, asked of the layout as placed
(the thirteenth block, the obsidian, the chest, the jam), each with the
reason and cell the model must give and a partner that resolves; and
`MOTION_TWIN_FAILS`, the step, cell and finding every copy of each twin
must first fail at, so a twin fails by what it was built to show and never
by a lever that popped. `cases()` stays the 146 of family `parts`.

### What a comparator reads: `analog`, and the items rules carry: `stock`

`machines.analog` is the container arithmetic as a machine is built on it,
working nothing out itself: `slots_of(block, *, double=False)` is the slots
of the container a block holds by the generated facts (5 for a hopper, 9 for
a dropper or a dispenser, 27 for a chest or a barrel, 54 with `double=True`
for a double chest, which only a chest takes); `strength(stacks, *, slots)`
is `redstone.container_strength` over `(count, size)` pairs in slot order;
`items_for(level, *, slots, stack=64)` is `redstone.least_count`, the
fewest items of one kind, filled slot by slot, that read a level;
`level_of(count, *, slots, stack=64)` its inverse, what a count reads; and
`reach(level, *, length)` how many cells of a line of dust a comparator's
output lights, `min(level, 15, length)` -- an output past 15 lights what 15
lights, since the wire takes its power through `getBestNeighborSignal`. So
a comparator reading a hopper of 64-stacks lights the third cell of its
dust once the hopper holds `items_for(3, slots=slots_of("minecraft:hopper"))`
items, 46, and not at 45. A machine and the static model can never read one
container two ways. Each refuses, as an `NBTError` naming why, a block that
holds no container, a level no count reads, a count past what the container
holds.

`machines.stock` names every item id a hand-written machine file or example
names, each by what it is for, so one file holds the allowance to name
items (`tests/test_block_ids.py` holds each to the item registry): `CARGO`,
what HopperRun carries (`minecraft:iron_ingot`, which stacks to 64 and no
block shares the id of); `FRAMED`, what a rig's item frame holds; `FUEL`,
`SMELTABLE` and `SMELTED`, a furnace rig's coal, raw iron and iron ingot,
by the jar's smelting and blasting recipes for raw iron, with no smoking
recipe for it, which is how a smoker fails a furnace rig's twin; `DISPENSED`, the shulker box a dispenser rig places;
`HELD`, the one item a container rig holds; `SORTED_FIRST`,
`SORTED_SECOND` and `SORTED_THIRD`, the three kinds ItemSorter's catalog
samples sort, in stream order (`minecraft:iron_ingot`,
`minecraft:gold_ingot`, `minecraft:redstone`); `STRAY` and `STRAY_ELSE`,
what its scenario feeds it that it does not sort (`minecraft:coal`, and
`minecraft:flint` where the items hold coal); and `FILTER`, the item a
sorter's filter holds four of, one a slot and custom-named
(`minecraft:stick`); and `SMELTS`, what SmelterArray is fed and what
comes out, `((ore, ingot), ...)` -- raw iron, raw gold and raw copper,
each with its ingot, in that order, read off the jar's smelting recipes,
each a furnace's with a `cookingtime` of 200 -- its first ore `SMELTABLE`
and its first ingot `SMELTED`. The sorted kinds and the strays are five different
items, none of them `FILTER`, each stacking to 64 in 26.2, 26.3 and 26.4
and none sharing its id with a block, so a count of one in a chest is an item
moved (`tests/test_machine_parts.py`'s `StockTests`). `WART` is what
PistonHarvester's chest gathers, `minecraft:nether_wart`: the item a cut
plant drops, which is also the plant's own block id, the crop `Part.crop`
lays. The module holds item ids alone, one a name: the trio as a tuple is `ItemSorter.SAMPLE`, and the
filter's custom name `ItemSorter.FILTER_NAME`.

### Scenarios: what the game is asked

`machines.scenario` is the loop's vocabulary, with no game and no world in
it. A **step** is an immutable value, its cells `(x, y, z)` tuples of whole
numbers (before `Scenario.resolved(ports)`, a port's name may stand for
one); `to_json()` writes `[op, params]`, leaving out a parameter at its
default, and `from_json` reads one back. **Format 2** is format 1's steps
and three more, `Put`, `Holds` and `Lying`, and every item a step names is
held by the item checks (`iteminfo.check_item`) and kept as the whole id
they give back, a bare name being minecraft's; **format 3** adds `Still`,
the step a moving machine is asked by; **format 4**
adds `Grow`, the step a farm is asked by, which hands a box the random
ticks the bench otherwise holds at none ("Growth in the bench", below).
**Format 5** (`SCENARIO_FORMAT`, the harness change H1) adds the steps
and keywords of entities, a player, the world and the clock, and a
scenario's `Plan` ("Format 5: entities, players, the world and the
clock", below); nothing is reserved any more (`_RESERVED` is empty, where
`spawn` and `player` were refused naming their phase), and every step's
bound in ticks is 240000 (`_MAX_TICKS`), where it was 72000.

| step | op | what the game is asked |
| --- | --- | --- |
| `Use(at)` | `use` | pull the lever at `at`; anything else there is the case's failure, never the harness's. A stimulus |
| `Press(at)` | `press` | press the button at `at`, released by its own tick. A stimulus |
| `Drop(at, item, count=1)` | `drop` | `count` of `item` (1 to as many as one stack of it holds, `iteminfo.stack_size`) at rest at the cell's center; a stimulus, and the case is then judged on its expectations alone |
| `Put(at, item, count=1, *, slot=0)` | `put` | a player's put: `count` of `item` (1 to one stack of it) into slot `slot` (0 to 26) of the container at `at`, made as `Slot.set` makes one -- the container's `setItem`, then its `setChanged`, which tells a comparator beside it. The slot must be empty or hold the same item with room; a put the game cannot make -- no container there, a slot past its size, another item in it, more than it takes -- changes nothing and is the case's failure, never the harness's. A stimulus |
| `Pulse(at, ticks)` | `pulse` | a redstone block at `at` for `ticks`, then what stood there put back, each with a full update. A stimulus |
| `SetTime(time)` | `time` | the overworld clock set. A stimulus; outside the bench, a case's first step only ("Setting the clock in a scenario", below) |
| `Wait(ticks)` | `wait` | hold the steps |
| `Wake(settle=20, changes=0)` | `wake` | one update for every cell of the box, then `settle` ticks watched; holds when exactly `changes` cells changed and no tick is pending (`changes=None`, the bench's alone, records without judging). A cell counts when its state changed, or when its block entity's saved data changed and that block entity is neither a container nor ticked by its block, as the driver decides in the game: a comparator stored with another output than its inputs give counts, while a container's contents moving at rest -- a hopper's into a chest -- do not, since a hopper's block entity moves items on its own and what it moves is not judged |
| `Snapshot(name)` | `snapshot` | every state and block entity of the box |
| `Expect(at, props=None, *, block=None, within=0, name=None)` | `expect` | the cell holds `block` and `props` now, or by `within` ticks after the last stimulus; named, its count of ticks is a measure |
| `Unchanged(since, *, block_entities=False, name=None)` | `expect` | every state of the box (and block entity, asked) as snapshot `since` held it |
| `WaitUntil(at, props, *, timeout, name, block=None)` | `wait_until` | hold until the cell holds them, or `timeout` ticks after the last stimulus: a measure, never an assertion |
| `Delay(first, then, ticks, *, timeout, name=None)` | `delay` | after the last stimulus, `then` first holds exactly `ticks` after `first` first holds; each half a `(cell, props)` |
| `Sample(cells, *, every, ticks, name)` | `sample` | those cells recorded every `every` ticks, in the background |
| `Holds(at, item, count, *, within=0, name=None)` | `holds` | the container at `at` holds exactly `count` (0 to 100000) of `item` -- of every item together where `item` is None -- summed over its slots by id, components aside, now or by `within` ticks after the last stimulus; no container there is the case's failure; named, a measure |
| `Lying(corner1, corner2, item, count, *, within=0, name=None)` | `lying` | the live item entities whose boxes meet the box of cells between the two corners hold exactly `count` of `item` together, as `Holds` asks of a container; the corners kept low and high, written as `from` and `to`; named, a measure |
| `Still(*, timeout, name=None)` | `still` | hold the steps until the box is still -- no cell of it, its margin included, holds a moving piston and no block or fluid tick is pending in it, on two readings running -- or until `timeout` ticks (0 to 240000, 72000 before format 5) after the last stimulus; the box not still by then is the case's failure. It names no cell, and is no stimulus. Named, a measure: the ticks from the last stimulus to the first of the two still readings |
| `Grow(low, high, ticks, *, until=None)` | `random_tick` | from the game tick after the step's, once a game tick, every cell of the box between the two corners whose state the game says ticks at random (`isRandomlyTicking`) handed its own `randomTick` with the level's random, in `y, z, x` order -- a crop's, a stem's, a cane's growth, never a fluid's -- for `ticks` (2 to 240000, 72000 before format 5; the driver takes 1, which ticks nothing), or until `until`, `(cell, block id)` or, from format 5, `(cell, block id, props)`: the first tick that cell holds that block, and each property `props` names at the value named (the property's own name for it, `"3"` and never `"03"`), read after the box was ticked, the block one the game has (`blockinfo.check_state`). The box takes `ticks - 1` random ticks and ends where a `Wait(ticks)` ends; each copy grows on its own, its `until` ending that copy's ticking alone. A stimulus, held by nothing: the steps go on beside it, and the execution does not end while it runs. The corners kept low and high, as `Lying` keeps them; written `["random_tick", {"from", "to", "ticks", "until": {"at", "block"}}]`, `until` left out where there is none |

`STIMULI` are `Use`, `Press`, `Pulse`, `Drop`, `SetTime`, `Put` and `Grow`;
outside the bench a `Grow`, like any stimulus, comes after a `Wake` that
changed nothing (`scenario._at_rest_rule`). A timed
observation counts from the last stimulus before it, and one whose step
began after that stimulus's tick and found its condition already holding
shows only that it arose by then: its measure is unknown, an `Expect` read
past its window fails, and so does a `Delay`. **`Scenario(name, steps)`** is
a name (`[a-z][a-z0-9_]*`) and a non-empty tuple of steps, refusing two
snapshots of one name, an `Unchanged` naming no earlier snapshot and two
measures of one name; it has `resolved(ports)`, `mapped(cell, props=None)`
(every cell through `cell`, every props mapping -- an `Expect`'s, a
`WaitUntil`'s and both halves of a `Delay`'s -- through `props`), `cells()`,
`length()`, `to_json()`, `from_json(data)` and `digest()`: the hex sha256 of
`b"heaton-voxel scenario 1\n"` and the canonical JSON of the object
`{"steps": [...]}`, each step as `to_json()` writes it (keys sorted, no
spaces, ASCII), so renaming a scenario reruns nothing while a step's name,
which names an observation, is in it. Formats 2, 3 and 4 only add steps,
and the header stays `heaton-voxel scenario 1`, so no scenario written in
earlier steps digests otherwise. Format 5 adds `Scenario(name, steps,
plan=None)`; where the plan is not the default, `\nplan ` and the canonical
JSON of its fields that are not their defaults are appended before the
digest is taken, so a scenario with the default plan digests as it always
did, and a keyword added with a default, left out of a step's JSON, moves
nothing.

#### Format 5: entities, players, the world and the clock

**`Plan(environment="bench", dimension="minecraft:overworld", reach=0,
explosive=False, leaves=(), trips=())`** is what a scenario needs of the
bench beside its steps, an immutable value with no cell in it, so a turn
or a mirror carries it untouched, equal and hashable by its fields;
`to_json()` writes the fields that are not their defaults. `environment`
is one of `ENVIRONMENT_NAMES` (`bench`, `night_spawn`, `noon_spawn`,
`turning`, `ticking`, `no_conversion`: `tools/game_harness.py`'s
`ENVIRONMENTS`, each run in batches of its own); `dimension` one of
`DIMENSIONS` (the overworld, `minecraft:the_nether`, `minecraft:the_end`);
`reach` (0 to 192) how far past the layout's box, each way and up and
`min(reach, 4)` down, a format-5 step's cells may lie -- the copy's
*claim*, which the driver forces and sweeps; `explosive` whether the
scenario or its layout may hold an explosive (`EXPLOSIVES`: the driver's
lists of entity types, blocks and items); `leaves` the entity types (an
id, a `#tag` or `category:<name>`) the end sweep may find arrived without
a finding; and `trips` the containment findings the case is built to meet
(`escaped`, `fuse_guard`, `biome: <error>`, `raid: <error>`, `left:
<type>`): for a case that plans entities, each copy's trips must be
exactly `plan.trips`, while a case with none that trips fails by the trip
itself (the probe's gate 9, `tools/README.md`). Three things are derived and never stated:
`Scenario.entities`, true where any step compiles to an op or keyword of
`ENTITY_OPS` (the driver's own list of what needs `entities: true`) or
the plan is explosive; `Scenario.clock`, an `AwaitClock` or the
environment `turning`; and `Scenario.players`, 0 or 1, a `Stand`. A
`Case` gains no slot (`case.plan` reads `case.scenario.plan`), so no case
id moves.

The steps format 5 adds, each refusing a `Mix` and a port left unresolved
as the older ones do:

| step | op | what the game is asked |
| --- | --- | --- |
| `Spawn(name, at, nbt, count=1, free_will=True, finalize=False, rebase=None)` | `spawn` | `count` (1 to 64) entities from the SNBT `nbt` at the floor center of `at`, keyed `spawned:<name>` (`:<i>` from 1 where `count` is over one); the tag is parsed and its id, and every rider's at any depth, written whole and held to the types the game saves (`iteminfo.check_entity`), and nothing more of it is vouched for. `NoAI` in the tag is the game's: the mob hangs where it is made, not even falling (the spike's X6). `free_will=False` is `Mob.removeFreeWill`: it keeps its body (falls, is pushed and carried) and loses its goals. `finalize=True` hands it `finalizeSpawn`, as a natural spawn is handed. `rebase` adds the game time and the copy's position at the paths it names. A monster spawned without `PersistenceRequired` is taken away by the game's own rule once a player stands anywhere in the level more than 128 off (below). A stimulus |
| `Present(what, low, high, where=None, *, count= or at_least=, at_most=, within=0, name=None)` | `count`, or `wait_until` with a window | the live entities of type `what` (an id, a `#tag`, `category:<name>` of `MOB_CATEGORIES`, or `*`) whose boxes meet the box number exactly `count` or lie in the range -- a range is how a scenario says a count is chance -- at once, or by `within` ticks after **this step**; `where` narrows them by `key`, `resting`, `baby` and `nbt` paths (to a value, `{"present": bool}` or a range). Never a player. Named, a measure |
| `Entities(name, what, low, high, nbt=(), brain=())` | `count` | the same entities recorded, with the NBT paths and live brain memories named, and not judged |
| `Follow(name, key, every, ticks, moved=None, brain=(), flags=(), *, expect=None)` | `sample` | one keyed entity recorded every `every` ticks (1 to 1200) for `ticks`, in the background: its cell and motion, and one bit a row for each memory of `brain` and flag of `flags` (`panic`, `sleeping`). Holds where every row found the key and, with `moved`, where its rows hold more than one cell exactly when `moved` is True; `expect` maps a memory or flag to True (some row reads it on) or False (none may) |
| `Discard(what, low, high)` | `discard` | the entities matched discarded, each with its riders. A stimulus |
| `Stand(at)` | `player` | the copy's one player, the test framework's mock player, stood at the floor center of `at` and taken away as the execution ends. Setup, before the wake; at most one a scenario |
| `Hurt(what, low, high, amount, by="player")` | `hurt` | each match hurt by `amount`, by the player's attack, `fall` or `generic`. A stimulus |
| `UseItem(at, item, face=None)` | `use_item` | the item in the player's main hand, used at `at` as a player uses it (the clicked cell `at` stepped by `face`). A stimulus |
| `Ride(key)` | `ride` | the player rides the keyed entity. A stimulus |
| `Effect(id, ticks, amplifier=0)` | `effect` | a mob effect on the player; needs a `Stand`. A stimulus |
| `Raid(at)` | `raid` | `Raids.createOrExtendRaid` of the copy's player at `at`, which needs a `Stand`; the event records the raid or none, and whether the level calls `at` a village. A stimulus |
| `Place(at, state)` | `place` | the state set with a full update. A stimulus |
| `Biome(biome, low=None, high=None, *, expect=None)` | `biome` | the biome filled over the box (the layout's where none is named), as `/fillbiome` fills it. Setup, before the wake |
| `Structure(id, low, high)` | `structure` | a structure start added over the box, so the game's spawn rules find it (a nether fortress's wither skeletons, the spike's X9). Setup, before the wake |
| `AwaitClock(at_least, within, name=None)` | `wait_until {clock}` | hold until the overworld clock, absolute and never wrapped at 24,000, reaches `at_least`, within `within` ticks of this step |
| `Read(name, at=None, *, fluid=False, biome=False, raid=False, player=False, mobs=None, expect=None)` | `record` | **exactly one** read, recorded under `name`: `fluid` at `at` (id, amount, whether a source), `biome` at `at`, `raid` at `at` (or none), `player` (the stood player, with its effects; no cell, and a `Stand` before it), or `mobs`, a name of `MOB_CATEGORIES` (`monster`, `creature`, `ambient`, `axolotls`, `underground_water_creature`, `water_creature`, `water_ambient`, `misc`: the spawn list the generator gives at `at`). `expect` maps a dotted path of the read to a value, a range or `{"present": bool}`; without it the read is recorded and not judged |

And keywords on the older steps, each left out of the step's JSON at its
default: `Holds(..., at_least=, at_most=, entity=)` (a count or a range,
never both; `entity`, a key in place of `at`, a container entity such as a
chest minecart, its items totaled as a block container's are);
`Lying(..., at_least=, at_most=)`; `Still(..., entities=())` (the types
that must also rest: each resting and within 1/1024 of a block of where
the reading before found it); `Snapshot(name, entities=False, nbt=(),
brain=())`; `Unchanged(..., entities=False)`; `Grow(..., until=(cell,
block, props))`; and `since="stimulus"` or `"step"` on `Expect`,
`WaitUntil`, `Holds` and `Lying`, the window counted from the last
stimulus as before or from the step itself.

**Rules.** The at-rest rule (`_at_rest_rule`), held for every case
outside the bench family, keeps the setup steps `Stand`, `Biome` and
`Structure` (`_SETUP`) before the `Wake(changes=0)`, the new stimuli after
it as the old, and `SetTime` at step 0 or nowhere; a bench case may set
the stage anywhere. Of every family, `Scenario` holds that a scenario
that reads the clock -- an `AwaitClock`, or the `turning`
environment -- must set it as step 0, since the clock runs through a
case's chunk wait and one that does not set it starts at no known hour.
The driver sets the overworld's clock alone, so a `SetTime`, or a
scenario that reads the clock, is refused in any other dimension. A plan
that names `leaves` or `trips` with no entity step is refused, since
nothing would sweep it. A cell or
box of a format-5 step may lie within `plan.reach` of the layout, an older
step's within the box as before; an entity step whose box the reach
leaves outside, and a `Discard` or `Biome` past it, are refused by name.
A `Spawn`, `Place` or `UseItem` naming an explosive needs
`plan.explosive`, as does a layout holding one (`layout_explosives`),
which the probe also refuses unless the box is walled in obsidian on all
six faces. A step that acts through the player (`Effect`, `Hurt`
by the player, `UseItem`, `Ride`, `Raid`, `Read(player=True)`) is refused with no
`Stand` before it.

**Despawning, which a scenario must be planned round.** `Mob.checkDespawn`
(javap 26.4) runs for every mob every tick, `NoAI` or not. With no player
in the level it does nothing; with one anywhere, a mob that is not
persistent and whose type is removed when far away (every monster; no
animal, villager or golem) is discarded at once where the nearest player
is more than its category's despawn distance off (128 for a monster), and
by a chance of 1 in 800 a tick once it has idled 600 ticks more than 32
off. The probe therefore never batches a case that stands a player with
one that does not, and refuses a playerless case whose layout stores a
monster without `PersistenceRequired`; a case that stands its own player
keeps its monsters within 32 of it, spawns them persistent, or counts
them by a range.

**Judged on assertions.** A scenario holding a `Spawn`, a `Stand`, a
`Raid`, a `Structure` or a range, or run in an environment that spawns,
turns or ticks, draws on the level's random, so the probe judges it on
its assertions alone and a rerun holds its verdict and not its trace
(`deterministic_required`, `trace_by_chance`).

`STIMULI` gains `Spawn`, `Discard`, `Hurt`, `UseItem`, `Ride`, `Effect`,
`Raid` and `Place`, and the driver counts each of their ops a stimulus,
`effect` among them (its handler sets the copy's last stimulus), and
`biome` and `structure` besides, but not `player` or `count`. The probe's
judgment does not yet agree on `Effect`: it counts no stimulus there,
pinned so in `tests/test_probe_judge_h1.py`, an open fault between the
probe and the driver that no case meets, none having a window right
after an `Effect`.

**Growth in the bench.** The bench's rules hold the game's own random ticks
at none (`random_tick_speed` 0, `game_harness.BENCH_RULES`), so a case's
only random ticks are its `Grow`s. The driver gives them in its own call,
after the level's whole tick, while the game's own fall inside it, after
its scheduled ticks and before its block events and block entities
(`ServerLevel.tick`; `MinecraftServer.tickChildren` runs the test
framework's tick last; javap, 26.3): a growth and a piston's stroke inside
one game tick are never shown in the game's own order, so a scenario waits
ticks between a growth and what it reads. **A windowed step after a `Grow`
is the execution's, not the copy's**: each copy grows at its own pace, a
stem fruiting on the level's random, while a step with a window ends only
when every copy of the execution has met it or run out its window, and the
next step begins for all of them together -- so a count on its way up
cannot be asked of copies running at their own pace (a melon's slices in
its chest, tried on 2026-12-01, held in about a fifth of the copies). A
case whose scenario holds a `Grow` draws on the level's random, so it is
judged on its assertions alone (`probe_machines.deterministic_required`),
and gate 5 holds its verdict and not its trace (`trace_by_chance`, under
"Setting the clock in a scenario", below). The bench holds the step itself
by two self-tests, which make the `bench` family 33 cases, the 31 vendored
before the core set's third group and these: `bench.random_tick`, facing south, a sugar
cane on sand beside water grown 40 ticks -- its column still air in its
third cell 30 ticks after the step and a cane there at 31, never before and
never after, so a driver that ticked twice a tick, late or seldom fails at
`grown` -- and then a pumpkin stem grown `until` it has attached, after
which nothing in the box changes for 40 ticks, which shows the growth
stopped in the tick the stem attached; and `bench.random_tick_twin`, the
cane alone with the box grown beside it, which must fail at `grown`.
Format 5 added 71 more self-tests (`tools/bench_cases.py`, listed in
`tools/README.md`), among them `bench.grow_until_state`, a nether wart
grown until its `age` is 3, which makes the family 104 cases; in the
harness pilot's P-bench (2026-12-13), a development run, all 104 gave
their expected verdict, and again in P-refreeze and P-final (2026-12-14),
the second on the driver to be frozen, and `fixtures/machines/bench.json` holds them
once the cascade has vendored them.

**Why `Still` reads twice.** A block event the driver's stimulus queues --
a piston's, which `checkIfExtend` queues at the neighbor update a lever
sends -- runs at the next level tick, and the queue is a private field no
reading sees; what it starts shows at the next reading as a moving piston
or a pending tick, so a still reading followed by another is a box nothing
is about to move (`ServerLevel.tick`, javap, 26.3). A lever beside a
piston, pulled at tick 20, reads still at 20, moving at 21 and 22, and
still at 23 and 24: satisfied at 23, a measure of 3. The measure is exact
wherever the step's first reading was taken at or before the stimulus or
showed the box moving; where that first reading came after the stimulus and
was itself the first still one, the box may have gone still unseen, and the
measure is unknown (None) while the step holds. It does not see what a
container holds or a hopper's cooldown, an entity in flight (a pushed block
of sand falling as one among them), or a `Pulse` still standing: a scenario
waits for those by their own steps. **A pose** is a `Snapshot` taken in the
tick a `Still` ends -- the nearest earlier step that is neither a snapshot
nor an observation read at once (an `Expect`, `Holds` or `Lying` with
`within=0`, or an `Unchanged`) is a `Still` -- and `Scenario.poses()` lists
them, `((still_index, snapshot_index, name), ...)` in step order: what the
probe's gate 8 holds the motion model to.

`map_order(cells)` is the order a piston's `moveBlocks` walks the cells a
travel vacates: a 16-bucket `HashMap` filled with them in the order given,
buckets ascending (`bucket`) and each chain in the order added, as
`wire_set_order` is of a wire's seven cells. It refuses a cell given twice,
a set (whose order is nobody's), more than `MAX_PUSH_DEPTH` cells, and nine
or more in one bucket, either of which would grow the table past the 16
buckets a hash class speaks for.

A **case** is one layout at one turn and hand, asked one scenario: `Case`
holds its `rule`, `family`, `facing`, `mirrored`, `pin` (the digest of the
**unturned** layout, the verdict's key), `layout` (the **turned** layout that
runs, a fresh copy at every read), `placed` (that layout's digest), `local`
(the scenario as written) and `scenario` (compiled into the layout's cells),
and `expect` (`pass`, `fail`, or for the bench alone `varies`).
`compile_cases(rule, family, layout, scenarios, *, origin=(0, 0, 0),
expect="pass", frames=FRAMES, pin=None)` compiles a layout that is no circuit,
turning the schematic -- flipped along x when mirrored, then a quarter turn
clockwise per quarter of the facing, the lower tier's flip-then-rotate, its
block entities and entities turning with it -- and every cell and props
mapping of its scenarios with it (`mapped`); a circuit is turned through its
own `turned` by the probe, which maps the scenarios the same way. A put or a
count is made of a container of the layout, so a case refuses one at any
other cell. `FACINGS` is `("south", "west", "north", "east")`,
south the identity, and `FRAMES` their eight `(facing, mirrored)` pairs.
`layout_cells(schematic)`, `layout_block_entities(schematic)` (`{cell:
TagCompound}`, copies, in `(y, z, x)` order), `layout_entities(schematic)`
(copies, in the schematic's order), `schematic_digest(schematic)` and
`rendering_digest(schematic)` are the schematic path's cells, what they
hold and its digests; `compile_rig_steps(steps, *, name="rig")`
turns a rig's tuples into steps -- the fourteen verbs of `rigs.STEP_VERBS`,
`still` a `Still` (its timeout, then its name where one is given):
`wake` a `Wake(changes=n)`, `use`, `press`, `drop` and `put` their steps,
`delay` a `Delay` named `delay_<i>` so it is a measure, `expect` an
`Expect`, `holds` a `Holds`, `block` an `Expect` of a block, `lies` a
`Lying`, each of those four naming its measure where a name is given last,
`wait` a `Wait`, `snapshot` a `Snapshot`, and `unchanged` an `Unchanged`
comparing every block entity's whole text as well as every state, a
hopper's `TransferCooldown` among it. The six verbs the rigs first spoke
compile to the steps they always did, so no verdict pinned to a rig's
scenario moves. Outside the bench a case refuses a stimulus before a
`Wake(changes=0)` -- but a `SetTime` as its first step, which sets the
stage and works no part of the machine -- a `SetTime` anywhere else, an
`expect` other than pass or fail, and a `Wake(changes=None)`: a machine is
written at rest, and a case says so first.

### Hash classes, and what a verdict covers

The game's default wire evaluator meets the seven cells a dust updates in a
`HashSet<BlockPos>`'s order, and a piston clears the cells it vacates in a
`HashMap`'s, so where a layout stands decides the order its neighbors hear of
a change. `Vec3i.hashCode` is `(y + 31z) * 31 + x` and a 16-bucket table
takes bits 0-3 xor bits 16-19, so every order a layout can meet is a function
of its reference's hash mod 2^20 -- its **residue** -- the reference being
the world cell of the low corner of its cells (`placed.corner()`), never of
its volume. Where no cell of its footprint (the cells' box grown by one)
carries across a multiple of 2^16 in the low sixteen bits, the site is
**interior** and its orders a function of the 256 **classes** `low + 16 *
high` (bits 0-3 and 16-19 of the hash); a site whose footprint crosses the
carry is **seamed**, in no class, `(W + 31H + 961D + 993) / 65536` of all
sites (`seamed_fraction`): 6.0% for a 3 x 2 x 3 layout, about one LampSwitch
site in five, every site of a narrow layout 68 or more deep. Only a layout
holding dust or a piston (`POSITIONAL_BLOCKS`) meets such a collection at
all, so only its verdicts depend on the site. **A verdict of a layout
holding a piston covers the classes and residues it ran at, as dust's
does.** A piston's map holds cells only where a sticky block carries a
branch or a sticky piston pulls -- a straight push vacates nothing that is
not filled again -- and it is a 16-bucket `HashMap` at every site a phase-3
machine stands on: it grows at its thirteenth entry, past `MAX_PUSH_DEPTH`,
or at a ninth in one bucket, and at an interior site cells of one bucket
share `x - y + z` mod 16, so no two touch by a face and no push set can put
nine in one; at a seamed site every phase-3 push set, a line of at most 12
cells or a carrier with one or two blocks, puts at most two in a bucket. So
its order is a function of the site's class or residue (`map_order`), and a
case's footprint, its blocks' box grown by one, holds every cell a travel
of it reaches: the probe's gate 8 holds that of every pose the game left
rather than assuming it.

| call | answers |
| --- | --- |
| `hash_class(reference, size)` | a `HashClass(low, high, residue, interior)` with `.index`, `low + 16 * high` where interior and None otherwise; `size` the cells' box |
| `site_class(reference, size)` | `.index` alone: the interior class, or None at a seamed site |
| `covers(verdict, reference, size)` | whether the verdict speaks for the site: one that is not `positional` covers every site, another an interior site whose class it ran at and any site whose residue it ran at |
| `nearest_interior(reference, size)` | the shifts `(dx, dy, dz)` onto an interior site, the nearest along each of +x, -x, +y, -y, +z and -z, nearest first; `((0, 0, 0),)` for a site interior already, `()` where none exists |
| `position_hash(x, y, z)`, `bucket(x, y, z)`, `wire_set_order(x, y, z)` | the game's hash as a Java int, its bucket, and the evaluator's set at a cell as the game iterates it |

`INTERIOR_CLASSES` is 256 and `FOOTPRINT_LOW` -993, the footprint's lowest
offset from the reference.

**Ticker order is no hash class.** A hopper acts when the game ticks its
block entity (`HopperBlockEntity.pushItemsTick`), and the order a level
ticks block entities in is set as they are made: a structure the bench
places ticks them in `(y, x, z)` order of its turned layout, wherever every
block that keeps one carries it (`StructureTemplate.buildInfoList` places
those blocks after all the others, each run sorted so), while a world ticks
a chunk's in the order its own map of them gives as it loads
(`LevelChunk.registerAllBlockEntitiesAfterLevelLoad`), which no site's hash
fixes and no sweep covers. `scenario.ticker_ordered(layout)` is why a layout
behaves as that order decides, or None: the first container, in `(y, z, x)`
order, that two or more hoppers act on, pushing into it or pulling from it,
or a hopper whose own push races another hopper pulling from it -- a double
chest's two halves being one container. A line of hoppers handing on is
None: a hopper that receives sets its cooldown to `8 - k`, `k` one where it
has ticked already that tick, so its next push lands on one tick in either
order. `tools/probe_machines.py` refuses a ticker-ordered layout before any
launch outside the bench, so no verdict covers one. The bench's
`bench.ticker_race`, two locked hoppers unlocked in one tick racing to push
into a third's one free slot, holds every copy's winner to the one
`predict_ticker` names from the `(y, x, z)` order; but its two racers stand
apart along one axis alone, so its copies tell that order apart along that
axis only. `bench.ticker_race_2` stands its two racers apart along both
axes -- one west of the hopper they race into, one north of it -- so in
four of its eight turns and hands `(y, x, z)` and `(y, z, x)` name
different winners, and every copy's winner must be the one `(y, x, z)`
names. It did: on 2026-11-29 (`python tools/probe_machines.py --version
26.3 --all`, `fixtures/machines/bench.json`) it passed in all eight, ten
copies each, every copy's winner the hopper first in `(y, x, z)` order,
four of them where `(y, z, x)` would have named the other -- so x sorting
before z is the game's as run, while y before x rests on the bytecode
alone, since no run has raced two hoppers at two heights. A hopper
cart and a block a hopper reaches with no block entity (a composter) are a
later phase's to classify.

A hopper's own **pickup** of item entities -- a hopper with no container
over it takes what lies in the box over its cell
(`HopperBlockEntity.suckInItems`) -- moves the tick an item enters a line
of hoppers and never where it goes, wherever every hopper that can reach
the item is in one line to one container: whichever takes it, the line
hands it on to the same place. Both farms of the core set's third group
rest on that, each item falling onto the line under it. Any other shape of
pickup -- two lines that can reach one item, or a line and a hopper of
another -- stays unclassified, since nothing here reads where an item will
lie. A pickup was never a refusal, and `ticker_ordered` answers no layout
otherwise for it.

**A furnace is no race.** A container whose block entity is a furnace's, a
smoker's or a blast furnace's gives each face its own slots
(`AbstractFurnaceBlockEntity`, javap, 26.3): a hopper over it pushing down
reaches slot 0 alone, what it smelts (`SLOTS_FOR_UP`); a hopper beside it
pushing in reaches slot 1 alone, the fuel, which takes fuel or an empty
bucket while it holds none (`SLOTS_FOR_SIDES`, `canPlaceItem`); and a
hopper under it pulls from slots 2 and 1 (`SLOTS_FOR_DOWN`), taking
through the bottom what came out of slot 2 and, of slot 1, only an empty
or a water bucket (`canTakeItemThroughFace`, the item tag
`furnace_fuel_bottom_takeable`). So where the hoppers acting on it are at
most one over it pushing down, at most one beside it pushing in and at
most one under it pulling, each reaches slots no other reaches, and for
what it smelts and burns the order of their tickers and the furnace's own
moves the tick an item moves on, by one, and never where it goes or how
many are made; `ticker_ordered` passes over such a furnace. A bucket is
the exception: a wet sponge finished while slot 1 holds an empty bucket
fills it with water, so whether a water bucket is made can turn on that
order, and the probe refuses, outside the bench, a case that puts, drops
or stores a wet sponge where a hopper reaches a furnace's slot 1. A development run on 2026-12-01, in scratch, bore it
out over the smelter array at one, two and three units fed so: the first
ingot in its chest 210 ticks after the puts in every frame and count, all
of them by 617 or 618 at two units by frame, and one trace in all 8 copies
of every frame at `--launches 2 --repeats 4`. Two hoppers on one face --
two beside it, each pushing fuel into one slot -- or any other shape keeps
its sentence.

**A tap is two hoppers on one that the order cannot divert.** A hopper S
that two hoppers act on is no ticker-ordered container, and
`ticker_ordered` passes over it, where the order decides only when an item
moves and never where it goes. It is read from what a `Schematic` stores
beside its states, its block entities through `Contents.read` at the
schematic's DataVersion, so a mapping of states, which shows no contents,
holds no tap. S is a tap where all five hold:

1. the hoppers acting on S are exactly two: one, P, pushing into it, and
   one, F, the hopper under it, pulling from it; and no hopper pushes into
   F;
2. S's own push finds a container;
3. no container stands over S, so S draws from nothing itself;
4. F's own push finds no container, and S and F are each `enabled=true`
   as the game loads their states;
5. S's stored block entity reads as a hopper holding nothing, and F's as a
   hopper, each at a `TransferCooldown` of 0 or less. What F holds is its
   own -- a filter holds its stock -- but where a hopper pulls from F, F's
   stored stacks must leave it room, short of the game's `inventoryFull`:
   a slot empty, or a stack short of its size.

Wherever one fails or cannot be read -- no block entity stored, one that
does not read, a mapping of bare states -- the sentence stands as before.
The argument is the bytecode's (`HopperBlockEntity`, javap, 26.3): an item
pushed into an empty S sets S's cooldown to `8 - k`, so S pushes it on 7
ticks later in either order; F, idle, pulls it in the tick it arrives or
the next, then waits 8, so it is off its cooldown at most 9 ticks after an
arrival, while the next item comes at least 7 behind and S holds it 7
more. So which hopper takes each item is the same in every order, and only
the tick of F's pull moves, by one. Each condition is one the argument
leans on. A second pusher or a container over S fills S on a schedule of
its own, and a model of the three hopper methods (a model, not the game)
gives a chest of 20 over S the filter 21 and the line 19 in three tick
orders and 20 and 20 in the other three. A hopper pushing into F, or F
pushing into a container, can bring F off its cooldown in the very tick S
pushes on. And a full F with a hopper under it takes nothing until that
hopper makes room, on that hopper's schedule, which a layout at rest does
not say: an F full at 64 with five more of its item coming and the hopper
under it at a cooldown of 7 gives the line none of them in 20 of the 24
orders of the four hoppers and one in 4, by the same model widened. So a
full F with a hopper under it is no tap, and an F with room is one, since
what the hopper under it takes then never stops F taking an item from S.

What stays dynamic, which no reading of a layout at rest classifies and
the tap does not cover: S or F locked in play, a full line (S not empty
when an item arrives), a stack put into S by hand, a dropper, a hopper
cart or item entities feeding S, a hopper cart draining F, and a filter
whose room for an item changes in play while something drains it -- one
that fills, or one emptied of a whole stack. A rule built on a tap says
which of these it rules out, and how. A placed structure ticks F before P
in every frame -- F is a block lower, and `(y, x, z)` sorts y first -- so a
vendored run shows one order. The other was shown by a development run on
2026-11-29: the item sorters of three kinds and of one, their empty
hoppers stored with no tile so that the game made those block entities,
and their tickers, before every stored one, held in 32 of 32 copies in all
eight frames, each slice's measures one tick early (31, 550 and 749; 727,
670 and 869), and with the lead alone made first, slice 0 alone moved (31,
727). No vendored case can hold that order: `scenario._keepers_without`
refuses a block that keeps a block entity stored with none, and that run
lifted the refusal in scratch.

### What a verdict says

A verdict is the game's answer for one rule's scenarios at one turn and hand,
keyed by the unturned layout's digest: `proven.Verdict(facing, mirrored,
outcome, classes, seams, positional, scenarios, scenario_digests, failed,
rule, family, placed, deterministic, launches, repeats, game,
data_version)`. Its `outcome` is `pass` only where every scenario's case
passed in every copy of every run -- a case whose traces split where they
must be one makes it `fail`, its `failed` saying how -- and `failed` names
the scenario and the first observation that did not hold, in the scenario's
own cells. `classes` and `seams` are the interior classes and seamed residues
every scenario ran at -- a positional layout runs at all 256
(`proven.ALL_CLASSES`) and the 16 seamed residues a vendoring run samples (a
run of fewer vendors nothing); any other holds at every site, its verdict
every class and no seam. `placed` is the digest of the turned
layout the game placed, `scenarios` and `scenario_digests` its scenarios in
name order (the one order a fixture keeps), and `game` and `data_version` the
game that ran it. A seamed site at a residue no verdict ran at was never
run, whatever the classes say.

| call | answers |
| --- | --- |
| `scenario.verdicts(pin)` | every vendored verdict pinned to `pin`, one a frame in `FRAMES` order |
| `scenario.verdict_for(pin, facing, mirrored, *, verdicts=None)` | the one at that turn and hand, or None; `verdicts` a table of `proven.VERDICTS`'s shape |
| `scenario.read_verdicts(path)` | a family fixture aggregated as `proven.py` aggregates it: what a test reading a fixture uses |
| `scenario.read_cases(path)` | the same fixture, one `CaseRecord(rule, facing, mirrored, scenario_name, pin, placed, scenario, verdict, deterministic, held, copies, wake_changes, measures, game, rendered, seam_refs, travels, klass, placed_class)` a case: what an aggregate drops -- how many copies held, what the wake changed, what each measure counted, the digest of what the game was handed of a layout's block entities and entities (`rendered`, `scenario.rendering_digest`), the reference cell of each seamed copy of a positional case, one for each residue it names (`seam_refs`), so a residue is held to the cell it was taken at, the travels the game showed at each pose (`travels`, `((pose, (((x, y, z), word), ...)), ...)`, each word of `scenario.TRAVELS`, `"extend"` or `"retract"`), and, where its circuit marks a casing cell, the circuit's class digest and the placed layout's (record keys `class` and `placed_class`), each None where the record has none |
| `scenario.read_local_verdicts(path)` | `{pin: (Verdict, ...)}` of a bench file, below |
| `scenario.pin_message(case)` | why no verdict pins a case at its frame, and the command that would vendor one: `python tools/probe_machines.py --version 26.4 --rule <rule>` |
| `scenario.NEVER_PLAY` | the properties that are the build and never play -- `facing`, `axis`, `rotation`, `half`, `hinge`, `face`, `attachment`, `type`, `mode`, `delay`, `inverted`, `note`, `instrument`, `orientation`, `part`, `shape`, the six sides and `waterlogged` |

Both loaders refuse, naming the file and the case, a fixture out of format 1
and a case its own counts contradict, since a verdict read from it would say
what no run said: `runs.copies` below 1 or `held` outside 0 to it, a pass or a
split that did not hold in every copy or that names a failure, a failure that
held in every copy, a case expected to fail that held in any, and a case that
names no class and no seam. `read_cases` refuses besides a negative
`wake_changes`, and a measure that is neither a whole number of ticks, 0 or
more, nor null.

**Local verdict files.** A bench file is a family fixture whose family is
`scenario.LOCAL_FAMILY`, `"local"`: the verdicts `tools/bench_machine.py
--record` recorded for a session's own layout. `read_local_verdicts(path)`
reads one with every check the loaders make and then holds it to the
shipped table, beside whose verdicts a Builder handed the file reads them,
refusing, as an `NBTError` naming the file: another family; no `source`
header naming the command that recorded it; a game, DataVersion, feature
flags or `Bench.java` digest other than `proven`'s (the digests' first
twelve hex named, and the file's own command to run again); a case whose
`expect` or `verdict` is not `"pass"`, naming its first failure -- a bench
file holds passes alone, since a failure taken beside the shipped table
would stand as the game's verdict for a layout the table lacks; and a case
that does not show its machine put to work: it must vendor a trace, and
each must hold an observation (`record`, `wait_until`, `watch`, `loose`)
after a stimulus (`use`, `press`, `pulse`, `drop`, `time`, `put`), since a
pass of rest alone -- the bench's default `idle` -- says nothing a machine
does. A Builder takes one through `Builder(verdicts=)` (above), and what
`proof_of` grants from it is what its eight steps grant from a shipped
verdict, and on the class path what a member's pass counts for there: it
can widen where an open class's casings are `equivalent`, and never opens a
class (`proven.CLASSES` is the shipped table's).

**`proven.py`** is generated by `tools/probe_machines.py` from the family
fixtures under `fixtures/machines/` and never edited -- a run's `--heap
SIZE` gives every launch's server that heap (`SERVER_HEAP`, 16G, by
default) and moves no verdict, so any value vendors: `GAME_VERSION` (`"26.4"`),
`DATA_VERSION` (5136), `FORMAT`, `BENCH` (the sha256 of
`tools/gametest/Bench.java` as it ran), `FEATURES` and `DISABLED` (the test
server's feature flags, which hold `trade_rebalance` on and
`minecart_improvements` and `redstone_experiments` off), `ALL_CLASSES`,
`VERDICTS` (`{pin: (Verdict, ...)}`, at most one a frame, fails included),
`PLAYED` (`{block: frozenset(properties)}`): every property the game
changed after the wake of a passing case, less `NEVER_PLAY`, and nothing
from a case whose wake records without judging -- and `CLASSES`
(`{class digest: CasingClass(members, placed)}`): each casing class two or
more pins carry, `members` the pins of the layouts of that class the game
ran, sorted, and `placed` its turned class digest at each frame, in
`FRAMES` order ("Proof", below). The probe refuses to write it where two
members of a class disagree on a frame's turned class digest, or where two
that both passed at a frame differ there in their scenario digest or any
measure (`class <digest>: <pin> and <pin> both passed facing <frame> and
did not do the same thing: <what>`) -- and `TILINGS` (`{tiling digest:
Tiling(counts, placed, fillings)}`, "The tiled path", below), written
wherever a record carries a tiling. As it ships -- written on 2026-12-10
by `python tools/probe_machines.py --version 26.4 --all --heap 24G`, which
ran all twenty-seven families at 26.4, 941,206 bytes, and recomposed that
night by the later track's seventh group's runs, `--family lifts`,
`--family doors4` and `--family bolts`, to 1,003,046 bytes, and on
2026-12-11 by the eighth group's, `--family notes`, `--family shows` and
`--family bamboos`, to 1,053,964 bytes, and on 2026-12-14 by harness
H1's `--all --heap 24G`, every family run again under the frozen driver,
to 1,102,833 bytes and 1,564 verdicts over 437 layouts, every one of the
1,573 committed records keeping its verdict, measures and digests, and the
same day by the ninth group's, `--family droppers` and `--family
harvesters`, to 1,128,483 and then 1,159,486 bytes -- it names 26.4 at
DataVersion 5136 and holds 1,636 verdicts over 446 layouts. Of
them, the `--all`'s 1,341 over 347 hold each verdict, held count, measure,
class set, pin and placed digest as the families' runs at 26.3 left it:
only the game, the seamed residues, which each run plans anew, and what is
chance (spreads, and five NightLights twins' fields at `midnight`) moved.
The seventh group's are `lifts`' 32 over 4, `doors4`' 16 over 2 and
`bolts`' 32 over 4, each run at 26.4, and none of the 1,341 moved under
them; the eighth group's are `notes`' 16 over 2, `shows`' 16 over 2 and
`bamboos`' 40 over 5, and none of the 1,421 moved under them; H1's are
the bench's 71 new self-tests, 71 over 71; and the ninth group's are
`droppers`' 32 over 4 and `harvesters`' 40 over 5, and none of the 1,564
moved under them. `PLAYED` holds twenty-one entries, a note block's
`powered` and a dispenser's `triggered` the eighth group's and nether
wart's `age` H1's, from `bench.grow_until_state`, `CLASSES` two classes and
`TILINGS` eighteen tilings, the elevator's, the bolt's, the bamboo farm's,
the lift's and the row's the last. The runs of the fourth, fifth and sixth groups, at 26.3,
are recorded under each rule below. As the core
set's third group shipped it -- written on 2026-12-01 by `python
tools/probe_machines.py --version 26.3 --all`, which ran the fourteen
committed families again under the driver its growth step changed, then
recomposed by `--family smelters`,
`--family canes`, `--family gourds`, `--family sorters` and `--family
canes` again, in that order -- the last once the planner stood a second
scenario's seamed copies at the first's residues, so that a cane farm's
`harvest` and `staggered` share sixteen -- each run composing the family
it ran with every committed fixture as it stood, 620,355 bytes -- it held 869 verdicts over 288 layouts: the 747
over 271 below, each as it was, and the bench's two growth self-tests, 2
over 2; SmelterArray's 32 over 4, CaneFarm's 32 over 4 and GourdFarm's 56
over 7, each rule's counts 1, 2 and 3 and its twin in all eight turns, the
gourd farm's as a pumpkin and a melon farm. `PLAYED` held seventeen
entries, one of them new -- sugar cane's `age`, which `bench.random_tick`
and the canes family's runs showed the game changing; `CLASSES` was as
phase 3 left it, no rule of the group having a cross; and `TILINGS` held
five tilings, each at counts 1, 2 and 3 in all eight turns: the smelter
array's, the cane farm's, the pumpkin and the melon farm's, and
ItemSorter's, which `--family sorters` recorded without moving a verdict,
a trace or a measure of its family, its three fillings the iron, gold and
redstone slices. As the core set's second group shipped it -- recomposed on
2026-11-30 by `python tools/probe_machines.py --version 26.3 --family
entrances`, then `--family doors3` and then `--family locks`, each run
composing the family it ran with every committed fixture as it stood,
528,751 bytes -- it held 747 verdicts over 271 layouts: the 523
over 243 below, each as it was; the entrances' 64 over 8, HatchEntrance's
three samples (an iron trapdoor one and two wide, an oak one one wide) and
HiddenDoor, each with its twin, in all eight turns; PistonDoor3's 16 over
2, the door and its twin; and CombinationLock's 144 over 18, the lock at
its seventeen (dial, key) pairs and its twin. `PLAYED` held sixteen
entries, two of them new -- the iron and the oak trapdoor's `open` and
`powered` -- and `CLASSES` was as phase 3 left it: no rule of the group has
a cross. As the core set's first group shipped it -- recomposed on
2026-11-30 by `python tools/probe_machines.py --version 26.3 --family
sensors`, then `--family lights` and then `--family clocks`, each run
composing the family it ran with every committed fixture as it stood,
387,520 bytes -- it held 523 verdicts over 243 layouts: the 339 over 220
below, each as it was; ObserverTap's 48 over 6, watching north, up and down
and each twin in all eight turns; NightLights' and SwitchedLights' 48 over
6, the night lights of one and five lamps, the switched lights of four and
each twin; and the clocks' 88 over 11, RepeaterClock at (1, 1) and (4, 4),
HopperClock of one and five items, each twin, and DaylightClock, its night
stand and its twin. `PLAYED` gained five entries, an observer's `powered`,
a daylight detector's `power`, a standing and a wall torch's `lit` and a
comparator's `powered`, and `CLASSES` was as phase 3 left it: no rule of
that group has a cross. As the first two machines shipped it --
recomposed on 2026-11-29 by `python tools/probe_machines.py --version 26.3
--family doors` and then `--family sorters`, each run composing the family
it ran with every committed fixture as it stood, 256,899 bytes -- it held
339 verdicts over 220 layouts: phase 3's 291 over 214, each as it was;
PistonDoor's 16 over 2, the door and its twin in all eight turns; and
ItemSorter's 32 over 4, its sorters of one, two and three kinds in all
eight turns and the one-kind twin in all eight. `PLAYED` and `CLASSES` were
as phase 3 left them: neither rule has a cross, and neither run showed the
game changing a property no earlier run had. As phase 3 shipped it --
written by `python tools/probe_machines.py --version 26.3 --all` on
2026-11-29, 221,053 bytes -- it held 291 verdicts
over 214 layouts: the bench's 31 over 10, `bench.clear_order` and
`bench.ticker_race_2` among them; the 146 part rigs and the 50 motion
rigs, one a layout; LampSwitch's and HopperRun's 24 over 3 each, the rule,
its twin and its cross in all eight turns; and RetractableBridge's 16 over
2, the bridge and its twin. `CLASSES` held two classes, as it still does,
each of two members -- LampSwitch on stone and its cross on andesite,
HopperRun and its cross -- with a turned class digest at each of the eight
frames. `PLAYED` held nine entries: phase 2's seven and a piston's and a sticky
piston's `extended`, which the motion rigs' traces showed the game
changing. As phase 2
shipped it -- written by `python tools/probe_machines.py --version 26.3
--all` on 2026-11-28 -- it held 200 verdicts over 158 layouts: the bench's
22 over 8, its lamp line and ticker race in all eight turns; the 146 rigs,
one a layout; and LampSwitch's and HopperRun's 16 over 2 each, the rule and
its twin in all eight turns. `PLAYED` held seven entries: a dropper's `triggered`, a
hopper's `enabled`, a lever's `powered`, a lamp's `lit`, a dust's `power`,
a repeater's `powered` and a stone button's `powered`, the last learned
from the one snapshot of `part_dropper_spills` taken while its pressed
button was still down. Phase 1's, shipped on 2026-11-23, held 82 verdicts
over 61 layouts, and `PLAYED` a lever's `powered`, a lamp's `lit`, a dust's
`power` and a repeater's `powered`. Every reader --
`proof_of`, `played`, `verdict_for` -- reads the tables when called, so a
test may patch them. **`standing.played(block)`** is that block's `PLAYED`
entry with the named choices of `standing._PLAY_CHOICES` -- properties the
game changes in play that no vendored trace has observed yet, each failing as
stale once one does: five, a repeater's `locked`, a furnace's, a
smoker's and a blast furnace's `lit`, and a barrel's `open`. A
dispenser's `triggered` was a sixth until FireworkShow's runs (family
`shows`, 2026-12-11) showed the game arming it, and `PLAYED` holds it
since.
Five more were choices until the runs of the core set's first group,
vendored on 2026-11-30, showed the game changing each after its wake, and
`PLAYED` holds them since: an observer's `powered` (ObserverTap's `pulse`,
family `sensors`), a daylight detector's `power` (NightLights' `midnight`
and `night`, family `lights`, and DaylightClock's `dusk` and `dawn`, family
`clocks`), a standing and a wall torch's `lit` (SwitchedLights' `on_off`,
family `lights`) and a comparator's `powered` (HopperClock's `run`, family
`clocks`). The observer's and the daylight detector's were named for that
group's machines, so that one found as play left it verified before the
runs taught `PLAYED`. A
piston's and a sticky piston's `extended` -- a base says extended while its
arm is out (`PistonBaseBlock.triggerEvent`) -- were choices until the
motion runs' traces showed the game changing them: `PLAYED` holds both
since 2026-11-29, and `_PLAY_CHOICES` no longer names them. A
hopper's `enabled` and a dropper's `triggered` were choices until the
traces vendored on 2026-11-28 showed the game changing each after its wake
-- a hopper's in `part_hopper_locked` and `bench.ticker_race`, a dropper's
in `part_dropper_spills` -- and `PLAYED` holds them now. The rest stay
choices because no trace watches them change: the smelting rigs see the
furnace only before it lights, and no trace sees a repeater locked or a barrel opened
after its wake.

### Proof: what the game was asked

Every machine result names a proof level and the game whose verdicts were
read for it, and a result is its weakest part. `PROOF_LEVELS`, strongest
first:

| level | says |
| --- | --- |
| `run` | this exact layout ran in the game's test server at this turn and hand, over this site's hash class or residue, and did what its rule says |
| `equivalent` | layouts equal to it ran: casing swapped between blocks the generated facts cannot tell apart (phase 3, below), or an item for another of its class (phase M3, with its item sorter) |
| `tiled` | every unit and unit pair of a tiled rule ran, at counts 1, 2 and 3; this count did not (the core set's third group, "The tiled path", below) |
| `model` | a world-routed line the planner agrees with the game on, over a sampled corpus of routes (phase M1) |
| `static` | nothing ran: the static checks alone |

Phases 1 and 2 made only `run` and `static`; phase 3 makes `equivalent`
for casing, by the class path below, so a rule laid in another casing than
the one the game ran is `equivalent` where its casing class is open, and
`static` otherwise unless one bench run records its own verdict
(`tools/bench_machine.py --record`, `Builder(verdicts=)`); and the core
set's third group makes `tiled`, by the tiled path below. `proof_of(digest,
*, facing, mirrored, placed, reference, size, world_version,
chunk_versions=None, verdicts=None, class_digest=None, placed_class=None,
classes=None, tiling=None, placed_tiling=None, tiles=None, tilings=None)`
is world-free: `digest` is the unturned layout's
(`layout_digest()`), `placed` the turned layout's about to be written
(`placed_digest()`), `reference` and `size` its site (`corner()` and the
cells' box), `world_version` the DataVersion `level.dat` names and
`chunk_versions` `{(cx, cz): DataVersion}` of the chunks it stands in,
`verdicts` a table of `proven.VERDICTS`'s shape -- a Builder's, the shipped
table with its verdict files merged in -- or None for the shipped table,
read when called, `class_digest` and `placed_class` the layout's
`class_digest()` and `placed_class_digest()`, and `classes` a table of
`proven.CLASSES`' shape, or None for the shipped one, read when called (a
table written before phase 3 has none, and then no class is open);
`tiling`, `placed_tiling` and `tiles`, given together or not at all, a
tiled layout's tiling digests, unturned and as placed
(`tiling_digest()`, `placed_tiling_digest()`), and `(count, fillings)`,
its count of units and what each unit holds of its item class
(`(placed.tiles.count, proof.unit_fillings(placed))`); and `tilings` a
table of `proven.TILINGS`' shape, or None for the shipped one, read when
called (a table written before the tiled rules has none, and tiles
nothing). The
exact answer is the first of these that applies, each naming its
`Proof.reason`, one of `REASONS`:

1. no verdict pins the digest: `static`, `unknown`;
2. none at this turn and hand: `static`, `frame`, naming the turns it ran at;
3. the verdict at this turn and hand placed another turned layout than the
   one about to stand -- craft's turn of a state has moved since -- so it
   says nothing of this one, pass or fail: `static`, `turned`, naming both
   digests and the command that runs it again -- `tools/probe_machines.py`
   for a shipped verdict, `tools/bench_machine.py` for one a bench file
   holds;
4. the game failed it: `static`, `failed`, with `failed` set, which the
   writer refuses whatever `proof=` says;
5. the verdict does not cover the site (`scenario.covers`): `static`,
   `site`, naming the classes it ran at and this site's, or at a seamed
   site the shifts `nearest_interior` gives;
6. `level.dat` is at another DataVersion than the game that ran it:
   `static`, `newer_world` where a newer game saved it, `older_world` where
   an older one did -- since the shipped verdicts name 26.4 (2026-12-10), a
   world 26.3 saved among them -- `unversioned_world` where it names none;
7. a chunk the machine stands in is at another DataVersion: `static`,
   `chunk`, naming the first such chunk and how many, since nothing here
   has shown the game's own fixer turns that chunk into the case that ran;
8. otherwise `run`, its reason `""`.

**The class path, and `equivalent`.** Where the exact answer is `static`
for `unknown`, `frame` or `site`, and the layout's class digest is a class
the class table holds, the layouts of that class the game ran are asked:
its members' verdicts at this turn and hand, in member order. The first of
these answers: a member's verdict that is no pass, `static`, `class` --
the class is **closed**, since the generated facts do not tell its casings
apart and the game did (`failed` stays None: the game did not fail this
layout); fewer than two passes, `static`, `class` -- **a class opens only
once a second member has passed** at this turn and hand; the class as
placed here (`placed_class`) not the one the game ran at this turn and
hand, `static`, `turned`; no pass covering the site, `static`, `site`, over
the union of the passes' classes; steps 6 and 7, their reasons; and
otherwise `equivalent`, over the union of the passes' hash classes and
seamed residues, with the first pass's scenarios: `equivalent, 26.4: the
game ran 2 layouts equal to this one in every generated record but their
casing (...) facing west, ..., and on_off came out as each rule says; this
casing itself was not run`. The words name the passes whose verdict covers
the site, and where only some do, which, and how many of the passes they
are (`of these, only <rule> ran at this seamed site's residue (0x...), 1
of the 2 passes`), never the union's count as if one run had stood at all
of it; and they end with whether this casing itself ran: not at all, not
at this turn and hand, or at it but not at this site. The class path's answer stands where it is
`equivalent` or where the exact answer's reason is `unknown`; otherwise the
exact answer does, and an exact pin wins over its class.

**The tiled path, and `tiled`.** A rule made of copies of one unit
(`Circuit.tiles`) is run by the game at counts 1, 2 and 3, and its tiling
-- head, unit and tail, one text at every count (`Circuit.tiling_text`) --
is pinned by its tiling digest in the generated tiling table,
`proven.TILINGS`: `{tiling digest: Tiling(counts, placed, fillings)}`,
`counts` each count's layout pin, `((count, layout digest), ...)`;
`placed` `(facing, mirrored, placed tiling digest)` at each turn and hand
the tiling stood in; and `fillings` the distinct unit fillings
(`unit_fillings`) of the passes. The probe composes it wherever a family
fixture's record carries a tiling (`tiling`, `placed_tiling`, `tiles` and
`items`), as it composes `CLASSES` where one carries a class digest, so a
composition of fixtures with none writes no `TILINGS`. It holds thirteen
tilings, each at counts 1, 2 and 3: `SmelterArray`'s, `CaneFarm`'s,
`GourdFarm`'s pumpkin and melon farms, `ItemSorter`'s, whose three
fillings are its iron, gold and redstone slices, `FlyingMachine`'s six,
each heading in each sticky block, and `MemoryArray`'s toggle and latch
rows, the toggle row's count 1 `TFlipFlop`'s layout. A twin declares no tiles:
it is a rule's fault, not a tiling of another unit. Where the answer so
far -- the exact one and the class path's -- is not `equivalent`, the exact
answer is `static` for `unknown`, `frame` or `site`, and the layout's
tiling is one the table holds, the counts the game ran of it are asked at
this turn and hand, and the first of these answers:

- t1. a count's verdict is no pass: `static`, `tiling`, `failed` left
  None, since the game did not fail this layout;
- t2. counts 1, 2 and 3 have not each passed: `static`, `tiling`, naming
  the counts that have;
- t3. the tiling as placed here is not the one the game ran at this turn
  and hand: `static`, `turned`;
- t4. the passes are positional and one of the three did not stand at all
  256 hash classes, or this site is seamed: `static`, `site`, the second
  naming the shifts onto an interior site -- a longer row is seamed more
  often, `(W + 31H + 961D + 993) / 65536` of sites;
- t5. steps 6 and 7, their sentences and reasons;
- t6. its units hold items of the tiling's item class (`Tiles.items`)
  that no passing unit held, and fewer than two distinct fillings holding
  any of the class passed: `static`, `class` -- the item class opens on its
  second filling, as a casing class opens on its second member;
- t7. its count ran and passed here, at this site, so only which items of
  the class its units hold differs: `equivalent`;
- t8. otherwise `tiled`; for a cane farm of four columns facing south,
  `tiled, 26.4: the game ran this tiling facing south at 1, 2 and 3
  units, at all 256 hash classes (this site's is 3), and its scenarios
  harvest and staggered came out as the rule says at each; this count, 4,
  did not run`, and for a sorter of a fourth kind the item class said too
  (`no unit that passed held minecraft:copper_ingot, which its units hold,
  and 3 fillings of the item class passed`).

The answer is the tiled path's where it is `tiled` or `equivalent`, or
where the answer so far is the exact one and its reason `unknown`; the
answer so far otherwise. A layout that declares no tiles is never asked
it, so no answer of a layout before the tiled rules moved. `REASONS`
gains `tiling` (a count of the tiling failed, or counts 1, 2 and 3 have
not each passed, at this turn and hand), and `refuse_proof` its words; a
tiling's item class not yet open is `class`, in words that name the item
class and never a casing's. What `tiled` shows is that the game ran the
unit alone, beside one other and between two, in every turn and hand,
and that each did what its rule says; it does not show the fourth unit,
and a rule's own limits stand -- `SmelterArray` lays 25 furnaces at most,
since past that its line carries less than its furnaces make. A verdict
file never grants `tiled`: `TILINGS` is the shipped table's alone.

**What an open class shows, and what it does not.** A class's members are
layouts that differ only in casing of one facts class (`casing_class`:
every generated per-state and per-block record the same), and in phase 3
each rule's cross-run is a second member (`LampSwitch.cross()`,
`HopperRun.cross()`, below). An open class shows that the game ran two of
them -- blocks of the same class of code and the same facts -- at this turn
and hand, and that they did the same thing at every hash class and residue
the run stood them at: the probe refuses to write a class whose passing
members differ at a frame in their scenario or any measure. The two need
share no seamed residue -- LampSwitch's and its cross's are disjoint in
every frame -- so at a seamed site `equivalent` rests on the member or
members that stood at that residue, the class being open because both
agreed at the 256 classes and at their own residues. It does not
show that the facts are complete: a behavior no generated record carries,
which the two members happen to share, would split another member of the
class, and nothing run here could see it. A `Mix` is picked at the world
cell, so a Mix-cased layout pins nothing: `equivalent` is the most it
earns, where every pick is of one class the table holds open, and a Mix of
blocks of two classes is `static`.

**The refusal** is `refuse_proof(found, level, what, table=None)`, the one
home of its words, which the writer's checks 3 and 7 call: a layout the
game failed, whatever `proof=` says, and one below `proof=`, saying what to
do by its reason -- for `unknown`, `frame`, `turned` and `site`, the tool
that runs the layout (`tools/bench_machine.py --record` where the verdict
at its turn and hand is a bench file's, otherwise `tools/probe_machines.py`,
the bench beside it for a layout the probe does not know); for `class`,
that a class is open at a turn and hand only while the game has passed
at least two layouts of it there and failed none, and the bench to run
this one; for
`older_world`, `unversioned_world` and `chunk`, `proof='static'` (or, for
a chunk, standing the machine in chunks of the verdicts' DataVersion); and
for `newer_world` both remedies there are -- `proof='static'`, whose static
checks are the verdicts' game's too, or, in a checkout with that game
installed, the game runs redone by the steps after a game update in
`CLAUDE.md`'s "Verifying", after which the bench records a layout of one's
own. It never suggests opening a world in a newer game, which converts the
player's chunks one way.

A `Proof(level, game, facing, mirrored, digest, site_class, classes,
scenarios, failed, why, reason="")` names its game at every level (`proven.GAME_VERSION`),
the site's interior class (None at a seamed site), how many classes the
verdict found covers and its scenarios; `at_least(level)` compares levels,
and `str(proof)` is `"<level>, <game>: <why>"` -- `run, 26.4: the game ran
this exact layout facing west, at all 256 hash classes (this site's is 21),
and its scenario on_off came out as the rule says`; `static, 26.4: nothing
here has run this layout in the game (layout a3f9c0e1d2b4...)`; or, for
LampSwitch's twin, `static, 26.4: the game ran this layout facing west, and
it failed on_off: lit_after at (10, 0, 11) asked {lit: true}, found
minecraft:redstone_lamp[lit=false] at tick 24`. The verdicts ran with the
test server's feature flags, `trade_rebalance` among them, which a vanilla
world does not enable; it changes villager trades alone and no block a
machine of phases 1 and 2 holds, so the lookup compares no flag (the
writer's check 4 refuses a world with `redstone_experiments`, and one with
`minecart_improvements` for a machine standing a cart), and the first rule a flag
changes -- a villager rule, phase M4 -- names its flags, and the lookup then
gives `static` where the world and `FEATURES` disagree. Only `proof.py`'s
words may say that a layout ran: they quote the verdict read.

### `Circuit.verify`

`placed.verify(save, *, overlay=None, block_entities=None, entities=None,
dimension=None, at_rest=False, signals=False, motion=False)` is every reason a placed
circuit does not stand as its rule says, as readable complaints, against a save or a plan laid over it, as
`Railway.verify` answers. Each cell of `world_cells()` must hold the block
planned there -- with `at_rest=True` the same state but for what a block
update derives and a door's play, and with `at_rest=False` but also for
play (`played`) -- and a cell with nothing to read is a complaint of its own,
naming why. A cell whose block holds a block entity must hold one of its
type, and with `at_rest=True` one holding what the rule's holds, typed
equal (`Contents.read` at the DataVersion of the chunk it is stored in,
equal to the rule's value, a hopper's `TransferCooldown` among what is
compared). Each cell an entity of the rule stands or hangs in must hold no
block and exactly one entity of its id -- an item frame facing its way and
hung there by its `block_pos` -- holding, with `at_rest=True`, what the
rule's holds (`Occupant.read`, what the game rewrites read as it reads it);
and with `at_rest=True` an entity standing in the claim that the rule does
not hold is a complaint. Play moves items, so with `at_rest=False` what a
block entity or an entity holds is not compared ("What a machine holds",
above, has the table). `block_entities` (`{cell: TagCompound}`) and
`entities` (entity compounds) are what an `overlay` puts beside its blocks.
Every volume cell must be empty and every expected cell hold what it
expects; with `signals=True` every fault of the signal check over the world
(and overlay) is one, and every aspect it did not judge is one too, as
`"not judged: ..."`; and with `motion=True` every fault of the motion check
(`standing.motion_check`, check 13) over the same is one, and each entry it
did not judge is one, as `"not judged: ..."`.

**A machine holding a piston is read by pose.** Each declared stroke's
cells are read first (`standing.stroke_poses(placed, view)`, `{stroke name:
(pose, cell or None)}`): `moving` where a cell holds a moving piston, with
that cell; else `rest` where every cell holds what the rule lays there, as
it may stand in play, and every other cell of it is empty -- a crop's cell
at rest empty, the row after a harvest, or holding its plant at any age;
else `out` where
every cell holds what the stroke's pose (`world_pose(name)`) has there;
else `neither`, with the first cell that holds neither. Geometry against
the rule, never the game. A stroke at `rest` or `neither` is compared cell
by cell against the rest, as every cell is. One `out` is no complaint with
`at_rest=False`, and with `at_rest=True` one: `stroke 'deck': not at rest
-- the sticky piston at (x, y, z) stands with its arm out`. One `moving` is
held to its **blocks conserved**: over the stroke's cells, the blocks
standing and the blocks the moving pistons there carry -- each read from
its block entity's `blockState`, by that state alone (a base, an arm or a
moved block), never by `source`, which marks the arm going out as it marks
the base coming back -- must be exactly one base, standing or carried, at
most one arm, standing or carried, and the stroke's moved blocks, each
once, every other cell empty: conserved, no complaint with
`at_rest=False` and with `at_rest=True` `stroke 'deck': not at rest --
mid-stroke, a moving piston at (x, y, z)`; not conserved, or a moving
piston whose block entity cannot say what it carries, a complaint in either
mode. A volume cell of a stroke found `out` or `moving` is not held empty.
(For whoever reads a stored moving piston: its `facing` is a byte id,
`progress` the previous tick's, 0.0 at the first moving reading, and a
default state is stored as a bare string, which `BlockState.from_nbt`
reads.)

**A flying machine is read by its engine's whole pose**
(`standing.flight_poses(placed, view)`, `(pose, at)`): `("moving", cell)`
where a cell of its claim holds a moving piston; else `("rest", 0)` where
every cell holds what the rule lays there, as it may stand in play, and
every other cell is empty; else `(name, k)` for the first flight, in the
order its chains run, and the least `k` whose `world_flight_pose(name, k)`
every cell holds the same way; else `("neither", cell)`, the first cell
that does not hold the rest. Which of the four it is is read off `at` --
a cell, 0, or `k` of 1 or more -- never off the name, since a flight may be
named as a pose is. In a pose of a flight its cells and volume are not
compared with the rest: no complaint with `at_rest=False`, and with
`at_rest=True` one, `flight 'out': not at rest -- the engine stands 2
blocks out along 'out'`. Moving, or in no pose, one line says so before
every other complaint -- `its flights: mid-flight, a moving piston at (x,
y, z); its cells against its rest follow`, or `its flights: in no pose --
(x, y, z) holds ..., which is neither its rest nor any pose of its
flights; ...` -- and its cells are compared with the rest as every cell
is. `motion=True` asks check 13 of its flights.

**A machine that grows is read by what grows.** A cell of
`world_grows()` -- read off the circuit as it is given, since no growth
travels in a schematic -- holding one of the blocks its rule lets grow
there, where it would otherwise be a complaint (a volume cell a plant has
grown into, a part's cell holding another block its rule lets stand
there), is no complaint: with `at_rest=True` it is one line, `"grown:
(x, y, z) holds minecraft:sugar_cane[age=0], which its rule lets grow
there"`, as a stroke found out is one line, and with `at_rest=False`
nothing. A cane's `age` is play (`proven.PLAYED`), so a first cane read at
any age is the rule's. **A crop's cell found empty**, the row after a
harvest, is no complaint either: with `at_rest=True` it is one line, `"cut:
(x, y, z) is empty, where its rule plants minecraft:nether_wart"`, and with
`at_rest=False` nothing; its plant at another age is a growth, the line
above.

A piston with no stroke is compared cell by cell, its `extended` a property
play moves. Complaints come in a total order: cells sorted, then each
stroke found out or moving, by name, volume, expects, the blocks in the
entities' cells, the entities standing in them, the entities the rule does
not hold, signals and motion, a flying machine's line where it is moving
or in no pose coming first and its line in a pose of a flight after the
strokes. Entity storage it
must read and cannot raises its `NBTError`, never reads as nobody there. An empty list says the cells stand as the rule
says, and nothing of what the machine does when a control is used: that is
the game's to answer, in the proof. An unplaced circuit is an `NBTError`.

### Casing roles

A rule's casing is a plain block it may swap for another the generated
facts cannot tell from it. What a casing must be depends on what it does in
the rule, so `machines.casing` is the one home of a casing's fitness: each
casing cell names a **role** from a closed vocabulary, `ROLES`, and each
role is an ordered list of rows, one test a key shared by every role, said
in the role's own words.

| role | casing for | asks |
| --- | --- | --- |
| `line` | a floor course carrying dust, a repeater and a floor lever (`LampSwitch`, `RetractableBridge`'s five casing cells, `ItemSorter`'s `8 n + 2` and `PistonDoor`'s fifteen) | something to stand dust on, a sturdy rigid full top, and nothing that gives, reads or changes by itself -- among it, no block whose sides or distance its neighbors set (a huge mushroom block, scaffolding), no snowy one, no live coral, frosted ice or sponge |
| `course` | a floor course that only has to stand as written (`HopperRun`) | no top, but it must stand by itself whatever stands round it |
| `leaf` | a block a piston carries (`RetractableBridge`'s deck, `PistonDoor`'s four leaves) | `course`'s rows, then what a block must be to be moved at all: pushed and pulled, not sticky, not unbreakable, and not a block whose `onPlace` changes it as a piston sets it down (`ARRIVAL`: a sniffer egg, a composter at level 7, a wet sponge). Whether a stroke moves it where it stands is the motion model's to say |

`rows(role)` is a role's row keys in the order they are asked;
`unfit(state, role)` why a complete canonical state cannot play the role,
the first row that applies, or None; `keep(casing, role, *, rule, stands,
probe=(0, -1, 0), argument="casing")` what a rule's constructor calls: the
casing as the rule keeps it -- a block named at the call (an id, a
`BlockState` or `(name, properties)`) that the game has, fits the role and
is a plain block (`Part.block` at `probe`), kept as its canonical state less
what a block update derives; a `Material`, kept as its block form; or a
`Mix`, every entry held as a block is and the Mix itself kept -- or the
refusal `{rule} refuses {argument}={written}: {why}`, a Mix's naming the
entry (`FROM_PALETTE` and `None` are `TypeError`s, since a machine has no
material default). A rule adds a row of its own, in its own words, only for
what its layout needs beyond the role. `at_cell(kept, cell)` is one casing
cell's block at a world cell -- the kept block, or a Mix's pick there, in
the rule's own terms, which the frame then turns -- and `cross_of(kept,
role)` the second member of the casing's class a rule's cross-run stands
on: the first state of `casing_members` in its sorted order that is not the
kept one, fits the role and `Part.block` takes; None for a Mix, which has
no one class, and for a class with no such member. On stone it is
andesite. Every row is read off the generated facts but four --
`SET_BY_NEIGHBORS`, the snowy row, `CHANGED` and `ARRIVAL` -- which are
name lists read off the game's bytecode (javap, 26.3): no run asks the
game which blocks change on their own in a course, nor which change as a
piston sets them down, so a game update that adds one is caught by no
probe, though the tests hold every name in them to the registry.

### `LampSwitch`

```python
from heaton_voxel.craft.build.machines import LampSwitch

switch = LampSwitch(casing="minecraft:stone")
switch.circuit()      # the switch, unplaced: 44 cells in an 11 x 2 x 12 box
switch.twin()         # its repeater turned round, which must fail
switch.scenarios()    # (on_off,): what the game is asked
placed = switch.at(x, y, z)     # the lever over the floor block (x, y, z)
```

A floor lever lighting a redstone lamp twenty cells of wire away, round a
corner -- the phase-1 slice of the machine program, small enough to run in
every turn at every hash class and long enough that the line needs its
repeater. Its layout, local `(across, up, out)` designed facing south: the
casing course, 22 cells marked `casing="line"`, at `(0, -1, 0..11)` and
`(1..10, -1, 11)`; the lever at `LEVER = (0, 0, 0)`; dust along
`(0, 0, 1..11)`, the last the corner, and `(1..4, 0, 11)` and `(6..9, 0,
11)`; the repeater toward east, delay 1, at `REPEATER = (5, 0, 11)`; and the
lamp at `LAMP = (10, 0, 11)`. One port, `switch`, the lever worked by hand
from the world's floor block in front of it (`STAND = (0, -1, -1)`), and one
net, from the lever to the lamp; `ROUTE` is the 20 cells of wire between
them. A lever thrown gives the first dust 15 and each after one less, and the
repeater restores 15 past the fifteenth, which is why it stands where it
does. The line is an L, not straight, because a straight line along `out`
mirrors onto itself, which would make its eight turns four layouts; the L's
eight are eight structures in the game.

`casing` names the block the line stands on, every cell of its floor
course, always, since a machine has no material default: an id, a
`BlockState` or `(name, properties)`, kept as its canonical state less what
a block update derives; a `Material`, kept as its block form; or a `Mix` of
blocks. Every cell of the course is marked `casing="line"`, and
`casing.keep` holds the casing to that role as the rule is made. Refused as
it is made, with nothing read: `FROM_PALETTE`, `None` or anything that is no
block, Mix or Material (a `TypeError`); text that does not parse; a block
the game lacks (`IllegalBlock`), a Material's family with no block among
its forms included; and, as an `NBTError` naming why -- a Mix's naming the
entry -- a casing the line cannot stand on (the role `line`: nothing to
stand dust on, a fluid, no top dust or a repeater or a floor lever stands
on, a signal source, a signal reader, a block entity, a block that falls,
one that changes by itself) or one that is no plain block (slime, a
piston's arm, a stair naming its shape). **Twelve blocks a line once took
it no longer takes**, 219 states: the three huge mushroom blocks
(`brown_mushroom_block`, `red_mushroom_block`, `mushroom_stem`), whose
sides their neighbors set; `podzol[snowy=true]`; the five live coral
blocks, which the game turns dead with no water beside them;
`frosted_ice`; `sponge`; and `scaffolding`, whose `distance` its tick
rewrites. Stone, smooth stone, stone bricks, glass and dirt all carry it.

**On a Mix** each casing cell is the Mix's pick at the world cell it
stands in (`casing.at_cell`), in the rule's own terms, and the frame turns
it as it turns every state: so a Mix-cased switch has no unplaced circuit,
and `circuit()`, `twin()` and `cases()` refuse it, while `at()` and
`turned()` lay it, the world cells found by the same switch placed on the
Mix's first entry. A circuit placed again keeps the first site's picks at
its new cells, where they are no longer the Mix's: place it once, by the
frame it is to stand in. Its layout differs from site to site, so no
verdict pins it: the most it earns is `equivalent`, where every pick is of
one casing class the table holds open, and a Mix of blocks of two classes
is `static`, which the default `proof=` refuses.

**The cross-run.** `cross()` is the second member of its casing's class
(`casing.cross_of(casing, "line")`), or None -- andesite on stone; none for
glass, a class of one, or for a Mix. `cases()` is the switch, which must
pass, the twin, which must fail, and, where `cross()` names a block,
`lamp_switch_cross`, the same switch on that block, which must pass as the
switch does. In the game it did what the switch on stone did in every frame
-- the same scenario, `lit_after` and `dark_after` alike -- and so it is the
second member that opens the class to `equivalent` (`proof_of`'s class
path). It does not show that the class's facts are complete (what an open
class shows, above).

`scenarios()` is one scenario, `on_off`, in the unturned circuit's cells: a
snapshot of the switch at rest and a `Wake()` that must change nothing; the
lamp dark; the lever pulled, and the lamp lit within 4 ticks, the ticks
measured as `lit_after`; twenty ticks on still lit, and `Snapshot("on")`
recording every cell of the line at work, which is how `PLAYED` learns a
dust's `power` and a repeater's `powered`; the lever pushed back, the lamp
still lit a tick later and dark within 10 ticks of the push, measured as
`dark_after`; and four ticks on every cell as it stood at rest. `cases()` is
what `tools/probe_machines.py --rule LampSwitch` runs: the switch and its
cross, which must pass, and the twin, which must fail, each in all eight
turns: 24 cases, all three on 2026-11-29 (below), the cross passing in
all eight turns at all 256 hash classes and 16 seamed residues, 2,720
copies each, with the switch's measures in every copy, `lit_after` 2 and
`dark_after` 6, so the probe wrote the class open. The game answered on 2026-11-23 (`fixtures/machines/amenities.json`), and again on
2026-11-28 and on 2026-11-29, when `python tools/probe_machines.py --version 26.3 --all`
vendored the family anew, each time with every verdict and trace as before
(and on 2026-11-29 every measure as well), and at 26.4 on 2026-12-10
(`--version 26.4 --all --heap 24G`), every verdict and measure as at 26.3:
the switch held
in all eight turns at all 256 hash classes and 16 seamed residues, 2,720
copies each, its wake changing nothing, `lit_after` 2 (the repeater's two
ticks) and `dark_after` 6 (the repeater's two and the lamp's four) in every
copy; and the twin failed in all eight, none of its 2,720 copies holding,
which the writer refuses as failed in the game (check 3), whatever `proof=`
says; its static check would refuse it too (check 12), its lamp a declared
sink no lever reaches. So
`b.machine(LampSwitch(casing="minecraft:stone").at(x, y, z), doorstep=(x, y, z - 3))`
at an interior site of a 26.4 world is `run, 26.4`, as is one at any of the
sixteen seamed residues it ran at; in a world 26.3 saved it is `static`,
`older_world`, which the default `proof=` refuses. Those sixteen are the
2026-12-10 run's: a
run stands its seamed copies relative to where each case stands in the
launch, and each later run held more cases than the one before it, so every
turn's sixteen moved each time. A site at a residue only an earlier run
named is no longer `run`: it is `equivalent` where the cross ran at that
residue in that turn, since the stone switch and its cross are one open
casing class (below), and `static` otherwise. Another casing is another layout, which the game
has not run as such: `equivalent` where its casing class is open -- stone's
is once the switch and its cross have both passed at the frame -- and
otherwise `static` until one bench run of it is recorded and handed to
`Builder(verdicts=)`. Equal and hashable by casing, a Mix by its own
equality; a copy is the value itself, and a pickle rebuilds it through its
constructor.

### `HopperRun`

```python
from heaton_voxel.craft.build.machines import HopperRun

run = HopperRun(casing="minecraft:stone")
run.circuit()      # the run, unplaced: 12 cells in a 3 x 2 x 4 box
run.twin()         # its corner hopper turned away, which must fail
run.scenarios()    # (carry,): what the game is asked
placed = run.at(x, y, z)       # the intake over the floor block (x, y, z)
```

Five hoppers carrying what is put in the first round a corner into a chest:
the phase-2 slice, the first rule whose work is items, small enough to run
in every turn and long enough that each item takes four hops to arrive. Its
layout, local `(across, up, out)` designed facing south: the casing course,
6 cells marked `casing="course"`, at `(0, -1, 0..3)` and `(1..2, -1, 3)`; a
hopper into south at `INTAKE = (0, 0, 0)` and at `(0, 0, 1)` and `(0, 0,
2)`; a hopper into east at `CORNER = (0, 0, 3)` and at `(1, 0, 3)`; and a
chest, its front north, at `CHEST = (2, 0, 3)`, every one empty and each
hopper's block entity at `TransferCooldown` 0, so the run stands at rest as
it is written. `HOPPERS` are the five in the order items pass them. One
port, `in`, at the intake, met from above (`item_in`), and one net,
`items`, of kind `items`, from the intake to the chest, which the writer's
static check follows hopper by hopper (`redstone.unreached_items`); no
signal source, so no signal net. Its arms are four and three cells long, so
no turn of it is its mirror image and its eight turns are eight layouts in
the game; it holds no dust and no piston, so a verdict of it covers every
site.

**Timing**, by the bytecode: a hopper acts on a tick its cooldown has run
out, moves one item, and waits `HopperBlockEntity.MOVE_ITEM_SPEED`, 8 ticks
(`PERIOD`), before it acts again, and one that was empty when an item
arrived acts 7 ticks after it. So the intake passes on its k-th item `1 +
8 (k - 1)` ticks after the put, and each item takes four hops of 7 ticks:
the first in the chest at 29 and the 64th at 533, 63 items of 8 ticks, 504,
apart. `scenarios()` is one scenario, `carry`, in the unturned circuit's
cells: a snapshot and a `Wake()` that must change nothing; 64 of
`stock.CARGO` put into the intake's first slot, as a player puts them; the
chest holding exactly one within 60 ticks, measured as `first_in_chest`,
and all 64 within 640, measured as `all_in_chest`; then every hopper
empty, and every state of the box as it stood at rest. `cases()` is what
`tools/probe_machines.py --rule HopperRun` runs: the run and its cross,
which must pass, and the twin, the corner hopper sending its items west,
out of the run, where it finds no container, so nothing reaches the chest
and the first arm's hoppers are stranded -- which must fail, each in all
eight turns: 24 cases. On 2026-11-29 the cross, on andesite, passed in
all eight turns, ten copies each, with the run's measures in every copy,
`first_in_chest` 29 and `all_in_chest` 533, so the probe wrote the class
open.
The game answered on 2026-11-28 (`fixtures/machines/itemways.json`, written
by `python tools/probe_machines.py --version 26.3 --all`), and again on
2026-11-29, when the same command vendored the family anew with every
verdict, trace and measure as before: the run held in
all eight turns, in every one of its 10 copies a turn (two launches of five
repeats, a copy an execution, since every site is alike), its wake
changing nothing, `first_in_chest` 29 and `all_in_chest` 533 in every copy,
the bytecode's numbers to the tick; and the twin failed in all eight, none
of its copies holding, the chest still empty 60 ticks after the put. The
writer refuses the twin as failed in the game (check 3), whatever `proof=`
says.

`casing` names the block the run stands on, always: an id, a `BlockState`
or `(name, properties)`, kept as its canonical state less what a block
update derives, a `Material`, kept as its block form, or a `Mix` of blocks,
picked at each world cell as LampSwitch's is. Every cell of the course is
marked `casing="course"`. Refused as it is made, with nothing read:
`FROM_PALETTE`, `None` or anything that is no block, Mix or Material (a
`TypeError`); text that does not parse; a block the game lacks
(`IllegalBlock`); and, as an `NBTError` naming why, a casing the run cannot
stand on as it is written (the role `course`), or one that is no plain
block: nothing, a fluid, a signal source or reader, a block entity, a block
that falls or changes by itself, one that does not stand anywhere -- a
torch, a carpet, a ladder, a dirt path -- one whose sides or distance its
neighbors set, a snowy one, a bed's half, live coral, frosted ice and a
sponge. Stone, smooth stone, stone bricks, glass, dirt, podzol, planks, a
log, a slab, a stair, a fence, a pane, a wall and bars -- iron, or copper
that weathers no further, waxed or oxidized -- all carry it. `cross()` is
its casing's second member (`casing.cross_of(casing, "course")`, andesite
on stone), and `cases()` holds `hopper_run_cross` after the twin, as
LampSwitch's holds its own; another casing is another layout, `equivalent`
where its class is open and `static` otherwise, as LampSwitch's is. Equal
and hashable by casing; a copy is the value itself, and a pickle rebuilds
it through its constructor.

**The example** is `python examples/hopper_run.py <world> --at X Z [--y Y]
[--facing F] [--mirrored] [--casing ID] [--name N] [--write]`: a HopperRun
laid the guarded way by `examples/lamp_switch.py`'s `lay`, its intake at
column `X Z` on the floor block `--y` (the ground there by default), on
`--casing` (`minecraft:stone`), under the worksite and machine name
`--name` (`hopper-run`), a dry run unless `--write`. Once the run stands,
the ground at that column -- the top of what stops a fall -- is the intake
itself, so a dry run over a run laid before names its floor with `--y`.
Without it, it plans the run a block higher, its casing course where the
five hoppers and the chest stand, and the writer refuses that, exit 2, as
`6 cells are taken`, advising `overwrite=True`, which the example does
not offer; given its floor, it finds all 12 cells standing and writes
none. Nothing of it is worked by hand, so there is no doorstep
to walk from, and the first line says its site's hash class and that a
verdict of it covers every site. After the result it says how it is used:
`put items in the hopper at (x, y, z) from above: they come out in the
chest at (x, y, z), one each 8 game ticks`. Its worksite, protected ring,
name guards and take-out are `lay`'s, and its exit status `exit_status`'s,
as the lamp switch's are; `python -m heaton_voxel worksite rollback <world>
hopper-run` undoes it from a later session.

On a scratch copy of FlatWorld on 2026-11-28, taken while
`nbt.world_is_open` said the world was closed, `--at 120 -120` printed
`hash class 237` and that a verdict of the run covers every site, planned
12 cells, six grass blocks taken out of its way, and 6 block entities, at
`proof: run, 26.3`; the dry run saved nothing, and `--write` saved and
accepted, `finish()` checking the machine again with no fault. It changed
one region file of the copy and added its worksite's snapshot, every other
file left byte for byte, and the original's 80 files were as they had
been; the run read back from disk gave `placed.verify(...) == []` at rest
and in play.

### `ItemSorter`

```python
from heaton_voxel.craft.build.machines import ItemSorter

sorter = ItemSorter(ItemSorter.SAMPLE, casing="minecraft:stone")
sorter.circuit()      # the sorter of three kinds, unplaced: 58 cells in a 5 x 5 x 6 box
sorter.twin()         # every repeater turned round, which must fail
sorter.scenarios()    # (sort,): what the game is asked
sorter.measures()     # {name: ticks after the put}, by the bytecode's arithmetic
placed = sorter.at(x, y, z)       # the first slice's plinth over the floor block (x, y, z)
```

A line of filter slices under a stream of hoppers, each slice sorting one
item kind into its own chest and everything else passing on to an overflow
chest at the end: the catalog's "item sorter, overflow, chained", the first
rule that answers a request of items whole. `items` is one or more item
ids in stream order, the first slice sorting the first -- any number of
kinds builds, while `KINDS`, `(1, 2, 3)`, is the counts the catalog
samples and the game ran; `casing` the one block every casing cell is, role
`line`. `SAMPLE` is the three kinds the catalog's samples sort,
`(stock.SORTED_FIRST, stock.SORTED_SECOND, stock.SORTED_THIRD)`, and
`FILTER_NAME`, `"filter"`, the custom name its filter's sticks carry. Its
layout, local `(across, up, out)` designed facing south, slice `i` at
across `i` of `n`, a player standing north of the chests:

| cells | part |
| --- | --- |
| `(-1, 3, 0)` (`LEAD`) | a hopper into east, empty: the intake |
| `(i, 3, 0)` (`streams`) | a hopper into east, empty |
| `(n, 3, 0)` (`overflow`) | a chest, its front north, empty |
| `(-1, 2, 0)`, `(n, 2, 0)` | casing under the lead and the overflow chest |
| `(i, 2, 0)` (`filters`) | a hopper into south, holding `FILTER_COUNT` (41) of its kind, then four `stock.FILTER` named `FILTER_NAME`, one a slot |
| `(i, 2, 1)` | a comparator toward south, powered, output 2 |
| `(i, 2, 2)`, `(i, 2, 3)`; `(i, 1, 4)` | dust d1 and d2; dust d3, a step down |
| `(i, 1, -1)` (`chests`) | the kind's chest, its front north, empty |
| `(i, 1, 0)` (`gates`) | a hopper into north, locked (`enabled=false`), holding one of its kind |
| `(i, 1, 1)` K, `(i, 1, 2)`, `(i, 1, 3)` | casing: over the torch, under d1, under d2 |
| `(i, 0, -1)`, `(i, 0, 0)` | casing: the plinth under the chest and the gate |
| `(i, 0, 1)` | a wall torch on the block south of it, lit |
| `(i, 0, 2)` B; `(i, 0, 3)`; `(i, 0, 4)` X | casing holding the torch; a repeater toward north, delay 1; casing that d3 stands on and the repeater reads |
| `(i, -1, 3)` | casing under the repeater |

`18 n + 4` cells in an `(n + 2) x 5 x 6` box, its `8 n + 2` casing cells
marked `casing="line"`, built by a loop of parts: the ends are no unit, so
it is no `Circuit.tiled`, but it declares its tiles (`Tiles`, above): the
unit slice 0, its 18 parts' cells and the two its volume keeps, `(0, 2,
-1)` and `(0, 2, 4)`, 20 cells; the step `STEP`, `(1, 0, 0)`; the head the
lead, the casing under it and the cell over it; the tail three cells, the
overflow chest, the casing under it and the cell over it; and `items` its
kinds, so slices sorting different kinds are one unit and a sorter of any
number of kinds has one tiling. The twin declares none. Its volume keeps
`(i, 2, -1)`, `(n, 4, 0)` and `(-1, 4, 0)` for `access` -- a chest opens
only under no conductor, and the lead is put into from above -- and `(i, 2, 4)` `clear`, since a conductor
there cuts d2 from d3. One port, `in`, at the lead, met from above
(`item_in`); one net, `items`, of kind `items`, from the lead to every
chest and the overflow chest; no lever, so no signal net. Every hopper is
written at `TransferCooldown` 0, the stream hoppers and the lead holding
nothing, so each stream hopper is a **tap** (`scenario.ticker_ordered`,
above): the order the game ticks block entities in moves only the tick an
item is pulled, never which hopper takes it, and the probe runs the sorter
outside the bench.

**How it sorts**, each step the game's code (javap 26.3) or a vendored
fixture. A comparator reading a hopper is
`AbstractContainerMenu.getRedstoneSignalFromContainer`: 41 of a kind and
four ones read 2, one more reads 3, and 64 and four ones still read 3, so
`FILTER_COUNT` is `analog.items_for(3, slots=5) - 1 - 4`, never a literal,
and the sticks, being named, join no stream item and keep the reading from
passing 3. At 2 the comparator's dust leaves X unpowered; at 3, d3 powers
X, the repeater reading X powers B, and the torch on B goes out, so K over
it loses the torch's signal and the gate beside K unlocks (`HopperBlock`: `ENABLED` is
`!hasNeighborSignal`). Unlocked, the gate pushes the one item it holds into
its chest and pulls one from the filter in the same act; the filter is back
at 41, and the lock is back 6 ticks after the pull (comparator 2, repeater
2, torch 2), before the gate acts again at 8. So at rest every filter holds
41 and every gate 1, and **what goes in is what the chest gains**: the
sorter keeps 42 of each kind, and is written holding them. A neighbor
slice's dust beside a slice at 3 gives it 2, its own rest reading, and a run
of one kind does not flicker the torch out, the repeater's tick
(`TickPriority.HIGH`) running before the torch's.

**Timing**, in the order a placed structure ticks it, the filter, a block
lower, before the hopper feeding its stream hopper: the lead pushes its
k-th item `1 + 8 (k - 1)` ticks after the put, an item reaches the next
stream hopper 7 ticks a hop later, the filter pulls it the tick after, and
the chest gains it 6 ticks on, so a kind-`i` item lands `7 i + 7` ticks
after the lead pushes it and a stray `7 n`. `measures()` works out the
scenario's:

| n | measures, in tick order |
| --- | --- |
| 1 | `first_0` 32, `all_0` 728, `overflow` 856 |
| 2 | `first_0` 32, `first_1` 551, `all_1` 671, `all_0` 728, `overflow` 863 |
| 3 | `first_0` 32, `overflow` 38, `first_1` 551, `all_1` 671, `all_0` 728, `first_2` 750, `all_2` 870 |

In the other ticker order every `first_<i>` and `all_<i>` is one tick less
and `overflow` the same, which a development run showed and no fixture
holds (the tap, above). `scenarios()` is one scenario, `sort`, in the
unturned circuit's cells: a snapshot and a `Wake()` that must change
nothing; five puts into the lead -- three of the `stray` (the first of
`stock.STRAY`, `stock.STRAY_ELSE`, `stock.SORTED_FIRST` and
`stock.SORTED_SECOND` not among the items, four candidates, so one is
always left for up to three kinds; for a sorter of four or more kinds that
sorts all four, the first item the game has, in id order, that stacks to 64
and is neither among its items nor `stock.FILTER`, and a sorter of every
such item is refused, an `NBTError`, since nothing is left to feed it), 64
of the first kind, 16 of the second, 8 of the first again and 16 of the
third, a stray standing in for a kind the sorter lacks, so that from two
kinds two neighbors' filters read 3 at once. The lead's five slots hold no
more puts, so the scenario feeds the first three kinds only, and
`measures()` has none for a kind past the third: a run of a sorter of four
or more kinds would show its later slices passing strays and nothing more,
and what shows them sorting is the tiling run at one, two and three kinds.
Then a `Holds` for each measure in its tick order; then each chest its feed
alone, each filter 41 of its kind and 45 in all, each gate 1, the
stream hoppers and the lead empty, the overflow chest the strays alone,
and every state as at rest. **The twin** is the same parts with every
repeater turned round: every cell of it stands at rest, nothing ever
powers B, no gate opens, and a kind piles up in its filter and then
overflows, so no static check can refuse it and the game fails it.
`cases()` is `item_sorter_<n>`, which must pass, and for one kind only
`item_sorter_1_twin`, which must fail, each in all eight turns: with the
catalog's three samples, 32 cases, all positional. No cross: no casing
class opens for the sorter.

The game answered on 2026-11-29 (`fixtures/machines/sorters.json`, written
by `python tools/probe_machines.py --version 26.3 --family sorters`): each
sorter held in all eight turns at all 256 hash classes and 16 seamed
residues, 2,720 copies a turn, its wake changing nothing, one trace a turn
and every measure the table's in every copy; and the twin failed in all eight, none of its
copies holding, its chest still empty when its first ingot was due.
`fixtures/machines/seeded/machines.json` is the game's read-back of a
sorter of three kinds that `Builder.machine` wrote into a copy of
`fixtures/v26_4/`, the sort feed put into its lead in place: every chest,
filter, gate and stream hopper held the count asked
(`tools/bench_machine.py --make-machines`; made again from that copy on
2026-12-10, byte for byte what the copy of `fixtures/modern/` had given).
So a sorter of one, two or three of `SAMPLE`, in that order, on stone, at
an interior site of a 26.4 world or a seamed residue the run stood it at,
is `run, 26.4`. Its tiles name its kinds as their item class, and the game
has run its tiling at those counts (`proven.TILINGS`), so a sorter of four
or more kinds is `tiled` and one of up to three other kinds that stack to
64, or the same kinds in another order, `equivalent` (`proof_of`'s tiled
path). Another casing is `static`, refused at the default `proof=` until
`tools/bench_machine.py --record` runs it. The writer takes it only at
`run`, `equivalent` or `tiled`: `finish()` says in `machines_unjudged`, in
the static model's words, what it does not judge of the items net -- one line for each chest and one
for each gate, whether that gate is locked at rest cannot be said, since
what a comparator reads there changes with time -- and a `static` proof
with an unjudged entry is refused.

**What it is honest about.** It sorts while the line runs free. With a
full sort chest the gate beside it fills first, since a hopper pulls
whether or not its push landed: each item of that kind goes into the gate
until it holds 320, five stacks; only then does the filter fill from 41 to
64, and only then does that kind pass to the overflow chest, the first of
it the 343rd to arrive after the chest filled. Once the chest has room the
gate keeps what it took, so the chest gains less than went in, by up to
319, until the gate is emptied by hand back to its one. With a full
overflow chest the stream backs up and a kind can slip past its filter.
Items go in at the lead only: a stack put straight into a stream hopper
over a filter is half pushed on, and which half the order the game ticks
block entities in decides. A stick named "filter" sent down the line joins
the first slice's sticks, and that slice's gate sends one item of its kind
into the chest for good, so the filter rests one lower; after 41 of them
its kind is gone and that slice sorts everything into its chest. Both are
read off the bytecode, not run. Single chests, 27 stacks a kind; a
double chest is M4's part. It is run for stacks of 64 only, at one, two
and three kinds: a sorter of more rests on its tiling, and no run has fed
a slice past the third its own kind. Two
neighboring filters reading 3 at once is asked only at the scenario's one
boundary, and the vendored runs show one ticker order.

Refused as it is made, with nothing read: `items` that are no list or tuple
of ids -- a bare string, a set, a mapping or a generator (a `TypeError`);
no items (`NBTError`); an item named twice; anything `iteminfo.check_item`
refuses; an item whose stack is not 64; and `stock.FILTER`. Any number of
kinds past three builds: no count is refused, and what proves a longer
line is the tiled proof (above). For `casing`,
what the bridge refuses of its casing: `FROM_PALETTE`, `None`, a Mix, a
Material or anything that is no block (a `TypeError`); text that does not
parse; a block the game lacks (`IllegalBlock`); and, as an `NBTError`
naming why, a casing that cannot play `line`, that is no plain block, that
does not conduct -- glass -- or on whose north side a wall torch does not
hang. Stone, smooth stone, stone bricks and planks carry it. Immutable and
hashable by items and casing; a copy is the value itself, and a pickle
rebuilds it through its constructor.

**The item sorter's example** is `python examples/item_sorter.py <world>
--at X Z [--y Y] [--facing F] [--mirrored] [--kinds K] [--casing ID]
[--name N] [--write]`: an `ItemSorter` laid the guarded way by
`examples/lamp_switch.py`'s `lay`, `--at X Z` the column of the first
kind's filter hopper, over the locked hopper that drops into its chest a
block north, `--y` the floor block there (the ground by default), on
`--casing` (`minecraft:stone`), under the worksite and machine name
`--name` (`item-sorter`), a dry run unless `--write`. `--kinds` is 1, 2 or
3, 3 by default, and sorts the first that many of `ItemSorter.SAMPLE` in
stream order -- `ItemSorter(ItemSorter.SAMPLE[:kinds], casing=casing)`,
made once the world and the name are checked; any other count is
argparse's `invalid choice`, exit 2. Designed facing south, its stream runs
east from the intake over each kind's filter to the overflow chest, its
chests on the north side, where a player stands, and its torches and
repeaters on the south. Nothing of it is worked by hand -- items are put
into the intake from above -- so it has **no doorstep**, as the hopper
run's example has none, and `Builder.machine` reads a doorstep only for a
hand port. Right after the result it says how it is used, in one line:
`put items in the hopper at (x, y, z) from above:` each kind `into the
chest at (x, y, z)`, `and everything else into the overflow chest at (x,
y, z)`; that it keeps 42 of each kind it sorts, 41 in its filter hopper and
1 in the locked hopper under it, and 4 `minecraft:stick` named `'filter'`
in each filter, all written with it, to be left there -- read off what the
rule writes into the first filter and the hopper under it, never restated;
and the first two things it is honest about: it sorts while the line runs
free (with a full sort chest the locked hopper beside it takes that kind,
up to five stacks, and keeps them once the chest has room, and a full
overflow chest backs the stream up, so a kind can slip past its filter),
and items go in at the intake only (a stack put straight into a
stream hopper over a filter is half pushed on, and which half the order
the game ticks block entities in decides). A casing the sorter cannot be
made of is refused in the rule's words, `ItemSorter refuses
casing=minecraft:glass: ...`, exit 2 with nothing written. Its worksite,
protected ring, name guards, take-out and exit status are `lay`'s, and
`python -m heaton_voxel worksite rollback <world> item-sorter` undoes it
from a later session. On a scratch copy of the suite's stone scene
(`tests/machine_scene.py`, its `level.dat` 26.4's), `--at 8 8` names
`item sorter at ((7, 63, 7), (11, 68, 12)), facing south, on
minecraft:stone: hash class 15`, puts items in at (7, 67, 8) and the
overflow out at (11, 67, 8), and changes 55 blocks; a dry run leaves the
world as it was, and `--write` prints `proof: run, 26.4`, saves and
accepts, and reads back from disk with `placed.verify(..., at_rest=True)
== []`, every hopper holding what the rule wrote
(`tests/test_first_machines_examples.py`, run 2026-11-29 on the scene's
26.3 `level.dat`, and on 26.4's on 2026-12-10).

### Motion: pistons, strokes and `RetractableBridge`

```python
from heaton_voxel.craft.build.machines import RetractableBridge

bridge = RetractableBridge(casing="minecraft:stone", deck="minecraft:smooth_stone")
bridge.circuit()      # the bridge, unplaced: 9 blocks in a 2 x 4 x 4 box
bridge.twin()         # its piston not sticky, which must fail
bridge.scenarios()    # (toggle,): what the game is asked
placed = bridge.at(x, y, z)       # its deck cell at the floor block (x, y, z); the lever a block east and up
placed.world_pose("deck")         # the cells with the deck out
bridge.crossing(placed, save)     # [] where the walk it is laid for holds
```

A sticky piston lifting one block into the gap of a walkway, and pulling
it back: the catalog's "retractable bridges" at span 1, the phase-3 slice
of the machine program and the first rule that moves a block, small enough
to run in every turn at every hash class. `machines.pistons` holds it; the
piston doors of M2 widen it and join it there. `span` is the deck's length
in blocks, 1, the one built so far (`SPANS`); a longer deck is a bank of
pistons, M2's. Its layout, local `(across, up, out)` designed facing south,
the walkway running along `out`:

| cells | part |
| --- | --- |
| `(0, -3, 0)` (`PISTON`) | a sticky piston pushing up, retracted |
| `(0, -2, 0)` (`HOME`) | the deck block, marked `casing="leaf"` |
| `(1, -3, 0)` (`FEED`) | casing: the block beside the piston that carries its power |
| `(1, -2, 0)` (`DUST`) | dust, a dot |
| `(1, -1, 0)` | casing: the lever's block, in the floor course beside the deck |
| `(1, 0, 0)` (`LEVER`) | a floor lever, off |
| `(0, -1, -2)`, `(0, -1, -1)` (`STAND`) | casing: the near bank |
| `(0, -1, 1)` (`FAR`) | casing: the far bank |

Nine blocks in a 2 x 4 x 4 box, the five casing cells marked
`casing="line"`. Volume: `DECK`, `(0, -1, 0)`, kept clear for `sweep`,
where the deck rises to; `(0, 0, 0)` and `(0, 1, 0)` for `access`, the room
a walker crosses in. One port, `switch`, the lever worked by hand from the
near bank, `STAND`; one net, `switch`, from the lever to the piston, a
signal net whose sink a piston is; and one stroke, `Stroke("deck", PISTON,
(HOME,))`: the piston's extension pushes the deck block from `HOME` to
`DECK`, and its retraction brings it back.

**The feed is direct, and nothing else is powered.** The lever gives its 15
to the block it stands on; the dust under that block takes it; a dust gives
its power to the block it stands on whatever its sides are, so `FEED`
carries it to the piston beside it, at the piston's own level. The dust is
a dot, so it gives nothing sideways: of the cells the piston's
quasi-connectivity reads -- the four beside `HOME` and the one over it --
none shows a signal with the lever on, so the piston answers one input, at
its own cell, both ways (`redstone.quasi_powered`). Its banks are two cells
and one, so a mirror image is no turn of it and its eight turns are eight
layouts; it holds dust and a piston, so its verdicts cover the hash classes
and seamed residues they ran at.

`casing` and `deck` are each named, an id, a `BlockState` or `(name,
properties)`, kept as its canonical state less what a block update
derives; a `Mix` and a `Material` are refused for both, since a bridge
picked cell by cell would be another layout at every site. The casing goes
through `casing.keep(casing, "line", ...)` and then the bridge's own row --
it must conduct, since the lever's power passes through it to the dust and
from the dust to the piston, so glass is refused -- and the deck through
`casing.keep(deck, "leaf", ..., argument="deck")` and then its own row --
its top must be full, since it is walked on. Refused as it is made, with
nothing read: a span other than 1 (`NBTError`); for either, `FROM_PALETTE`,
`None`, a Mix, a Material or anything that is no block (a `TypeError`);
text that does not parse; a block the game lacks (`IllegalBlock`); and, as
an `NBTError` naming why, a block its role or its row refuses, or one that
is no plain block. Stone, smooth stone, stone bricks and planks carry it;
glass is a deck. Redstone ore is taken as either, and a walker that does
not sneak lights it (`RedStoneOreBlock.stepOn`), a cell of the machine
changed by crossing it until its random tick puts it out.

**Timing**, by the bytecode: a lever used at tick t queues the piston's
block event, run at t + 1; the moving piston adds half a travel a tick
(`PistonMovingBlockEntity.TICKS_TO_EXTEND` 2) and sets its block down on
the tick after it reaches the end, t + 3. `scenarios()` is one scenario,
`toggle`, in the unturned circuit's cells: a snapshot `rest` and a `Wake()`
that must change nothing; the lever pulled, and a tick on `Snapshot("mid")`
with the deck's cell a moving piston, which the next step asserts, so the
game is asked that the bridge moves; the box still within 20 ticks of the
pull, measured as `extended`, the deck block in `DECK` and the piston
`extended=true`, and `Snapshot("out")`, a pose; the lever pushed back, the
box still within 20 ticks, measured as `retracted`, `DECK` air, the deck
block home and every state as at rest, and `Snapshot("back")`, a pose. By
the arithmetic both measures are 3, and so the game measured them in
every copy of all eight frames on 2026-11-29. **The twin** is the same nine parts with a piston that is not
sticky, and the same stroke, declared to return: every cell of it stands at
rest, its signal reaches the piston and its extension is the rule's, but
its retraction takes the arm away and leaves the deck block out
(`PistonBaseBlock.triggerEvent`: only a sticky piston pulls), so `toggle`
fails in every turn, and the writer's motion check refuses it whatever the
verdict table holds: its stroke does not come back as declared. `cases()`
is the bridge, which must pass, and the twin, which must fail, each in all
eight turns; there is no cross case, so a bridge in another casing is
`static` until a bench run of it is recorded. The game answered on
2026-11-29 (`fixtures/machines/pistons.json`, written by `python
tools/probe_machines.py --version 26.3 --all`): the bridge held in all
eight turns at all 256 hash classes and 16 seamed residues, 2,720 copies
each, its wake changing nothing, one trace a turn, `extended` 3 and
`retracted` 3 in every copy, the deck's moving piston in place at `mid`
and gate 8 replaying its out and its return over the poses the game left;
and the twin failed in all eight, none of its copies holding, its arm gone
and the deck block left out 4 ticks after the lever was pushed back. The
26.4 rerun of 2026-12-10 gave every verdict and measure the same. So a
bridge on stone at an interior site of a 26.4 world, or at a seamed
residue the run stood it at, is `run, 26.4`.

**`crossing(placed, save, *, dimension=None)`** is every reason the walk the
rule is laid for does not hold over `save`, `[]` where it does: `placed`, a
placed circuit of the bridge or its twin, laid over the world -- its cells,
its volume as air -- so it reads the same before the machine is written and
after. Two walks by `survey.reachable` with no jump, from the near bank's
world cell, in the box of the claim grown by two on x and z and `HEAD_ROOM`
up: with the deck out (`world_pose("deck")` laid too) the far bank must be
reached and the walk come back, else `with the deck out nobody walks from
<near> to <far> and back`; and at rest the far bank must not be reached
without a jump, else `at rest a walk crosses from <near> to <far> with no
jump: the gap is bridged by what stands round it`. At rest the gap is one
block deep: it stops a walk and not a jump, which is what the bridge
claims, and a pit worth the name is M2's. A box reaching a chunk never
generated, or not finished, is an `NBTError` naming each, since a walk over
blocks that are not there would read them as air. Immutable and hashable
by span, casing and deck; a copy is the value itself, and a pickle rebuilds
it through its constructor.

**The example** is `python examples/retractable_bridge.py <world> --at X Z
[--y Y] [--facing F] [--mirrored] [--casing ID] [--deck ID] [--name N]
[--write]`: a bridge laid the guarded way by `examples/lamp_switch.py`'s
`lay`, `--at X Z` the column of the deck, `--y` the walkway's floor block
there (the ground by default, which once the bridge stands is the deck
block resting a block down), on `--casing` (`minecraft:stone`) with
`--deck` (`minecraft:smooth_stone`), under the worksite and machine name
`--name` (`retractable-bridge`), a dry run unless `--write`; the doorstep is
the floor block before the near bank. After the result it says where the
lever is and what it does, and walks the crossing over a fresh read of the
world with the plan laid over it; a crossing that does not hold is refused
as the writer refuses, exit 2, nothing saved. Its worksite, protected ring,
name guards, take-out and exit status are `lay`'s, and `python -m
heaton_voxel worksite rollback <world> retractable-bridge` undoes it from a
later session. On 2026-11-29 it was run, a dry run and then `--write`, into
a scratch copy of the suite's stone scene (`tests/machine_scene.py`, its
`level.dat` 26.3's) with `--at 8 8`, the scene's crossing first cut by
`tests/test_retractable_bridge.py`'s `dig_trench`, since on flat ground it
is refused as bridged already: each printed `proof: run, 26.3` and `1
machines checked again: 0 faults`, and the write `saved and accepted`.

### `PistonDoor`

```python
from heaton_voxel.craft.build.machines import PistonDoor

door = PistonDoor(2, 2, casing="minecraft:stone", leaf="minecraft:smooth_stone")
door.circuit()      # the door, unplaced: 31 blocks in a 7 x 5 x 2 box
door.twin()         # its lower west piston not sticky, which must fail
door.scenarios()    # (toggle,): what the game is asked
placed = door.at(x, y, z)            # the doorway's low west cell over the floor block (x, y, z)
placed.world_pose(*PistonDoor.PISTONS)   # the cells with the door shut
door.passage(placed, save)           # [] where the walk through its doorway holds
```

A doorway two wide and two high, shut by four sticky pistons at the pull of
a lever and opened by its push back: the catalog's "piston door 2×2", the
first of M2's piston doors, built at that one size (`SIZES`, `((2, 2),)`;
any other is refused naming M2, but 3 by 3, which is refused naming
`PistonDoor3`, a rule of its own: "Doors and lock", below) on the parts
phase 3 left. **Open at rest,
the lever shuts it, the lever back opens it**, since a piston is written
retracted; a door shut at rest waits for an extended rest pose. Its layout,
local `(across, up, out)` designed facing south, the wall running along
`across` and a walker passing along `out`, the doorway `DOORWAY`, `(0..1,
0..1, 0)`:

| cells | part |
| --- | --- |
| `(-3..3, -1, 0)` | casing: the sill |
| `(-3, 0, 0)`, `(-3, 1, 0)` | casing: the post |
| `(-3, 1, 1)` (`LEVER`) | a lever on the post's out side, off |
| `(-3, 2, 0)` (`POST_DUST`) | dust on the post |
| `(-2, 0, 0)`, `(-2, 1, 0)` | sticky pistons pushing east, retracted |
| `(3, 0, 0)`, `(3, 1, 0)` | sticky pistons pushing west, retracted |
| `(-1, 0, 0)`, `(-1, 1, 0)`, `(2, 0, 0)`, `(2, 1, 0)` (`HOMES`) | the leaves, marked `casing="leaf"` |
| `(-2..3, 2, 0)` | casing: the lintel |
| `(-2..3, 3, 0)` | dust on the lintel |

Thirty-one blocks in a 7 x 5 x 2 box, the fifteen casing cells marked
`casing="line"`. Volume: the doorway, kept clear for `sweep`; the four
cells before it and the four behind it for `access`; and `(-3, 3, 0)`
`clear`, since a conductor over the post's dust cuts its climb to the
lintel line (the rest check refuses one there too). One port, `switch`,
the lever worked by hand from `STAND`, `(-3, -1, 2)`; one net, `switch`,
from the lever to the four pistons; four strokes, `low_left`,
`high_left`, `low_right` and `high_right` (`PISTONS`, each with its piston),
each pushing its one leaf from its home into the doorway and, declared to
return, pulling it back. The post stands on one side, so its eight turns
are eight layouts; it holds dust and pistons, so its verdicts cover the
hash classes and seamed residues they ran at.

**The feed: one top line, and the lower piston by quasi-connectivity.**
The lever gives its 15 to the post block it hangs on; the dust on the post
takes it and climbs to the lintel line, 14 at the post's end down to 9 at
the far one, and every lintel block under powered dust is powered. Each
upper piston has a powered block over it, a direct input. Each lower piston
is powered by quasi-connectivity alone: `PistonBaseBlock.getNeighborSignal`
asks the cells round `pos.above()` as well (javap 26.3), and the lintel
block over the upper piston is one of them, as `redstone.quasi_powered`
reads it; the lower piston hears of it when the piston over it changes.
The stacked sticky pair with a quasi-powered lower piston is the common
2x2 door feed; the layout, the top line and the single post are this
rule's.

`casing` and `leaf` are each named, an id, a `BlockState` or `(name,
properties)`, kept as its canonical state less what a block update
derives; a `Mix` and a `Material` are refused for both. The casing goes
through `casing.keep(casing, "line", ...)` and must conduct, so glass is
refused; the leaf through `casing.keep(leaf, "leaf", ..., argument="leaf")`
-- obsidian, a sticky block, a block entity, a block that falls and one
that does not stand by itself are among what that refuses -- and, nobody
walking on it, needs no full top, so glass and a bottom slab are leaves.
The role asks nothing of a leaf's collision or its sides: powder snow, which
a walker passes through, shuts nothing, which `passage` says of its shut
pose; and a pane, bars, a fence or a wall is carried into the doorway with
the sides it had at rest. Neither is game-run, so either is `static` and
refused at the default `proof=`. A width or height that is no whole number
of 1 or more is refused as well.

**Timing**, by the bytecode: a lever used at tick t queues each piston's
block event, run at t + 1, and each moving piston sets its leaf down at t +
3, as the bridge's does. `scenarios()` is one scenario, `toggle`, the
bridge's step for step over four strokes: a snapshot `rest` and a `Wake()`
that must change nothing; the lever pulled, and a tick on `Snapshot("mid")`
with the upper west doorway cell a moving piston, which the next step
asserts; the box still within 20 ticks of the pull, measured as `closed`,
each doorway cell the leaf block and each piston extended, and
`Snapshot("shut")`, a pose; the lever pushed back, the box still within 20
ticks, measured as `opened`, each doorway cell air, each leaf home and every
state as at rest, and `Snapshot("back")`, a pose. **The twin** is the same
parts with `low_left`'s piston not sticky and the same four strokes, all
declared to return: it shuts as the door does and, opened, leaves that leaf
in the doorway, so `toggle` fails in every turn, and the writer's motion
check refuses it whatever the table holds -- `stroke 'low_left' does not
come back as its rule declares`. `cases()` is `piston_door`, which must
pass, and `piston_door_twin`, which must fail, each in all eight turns: 16
cases, all positional, gate 8 replaying eight travels a case.

The game answered on 2026-11-29 (`fixtures/machines/doors.json`, written by
`python tools/probe_machines.py --version 26.3 --family doors`): the door
held in all eight turns at all 256 hash classes and 16 seamed residues,
2,720 copies a turn, its wake changing nothing, one trace a turn, `closed` 3
and `opened` 3 in every copy -- the lower pistons did not lag -- and the
moving piston in place at `mid`; the twin failed in all eight, none of its
copies holding, its lower west leaf still in the doorway when that cell was
asked air; and the run ended `gate 8: 128 travels of 16 cases replayed, 0
still poses with none`. `fixtures/machines/seeded/machines.json` holds the
game's read-back of a door `Builder.machine` wrote beside the sorter, its
lever used in place: shut at `closed`, open at `opened`, and its box back
as it was. The 26.4 rerun of 2026-12-10 gave every verdict and measure the
same. So a door on stone with smooth stone leaves, at an interior site
of a 26.4 world or a seamed residue the run stood it at, is `run, 26.4`. The
writer takes it only at `run`: `finish()` says in `machines_unjudged`, one
line a piston, that whether the net reaches it is not judged, since another
piston of the machine's may travel as the circuit settles and the signal
model follows no stroke -- and a `static` proof with an unjudged entry is
refused.

**`passage(placed, save, *, dimension=None)`** is every reason the walk the
rule is laid for does not hold over `save`, `[]` where it does: `placed`, a
placed circuit of the door or its twin, laid over the world -- its cells,
its volume as air -- so it reads the same before the machine is written and
after. Two walks by `survey.reachable` from `NEAR`, `(0, -1, -2)`, toward
`FAR`, `(0, -1, 2)`, in the box of the doorway's two columns alone,
`across` 0 and 1, `out` -2 to 2, `up` -1 to `HEAD_ROOM`: at rest, with no
jump, `FAR` must be reached and the walk come back, else `with the door
open nobody walks through from <near> to <far> and back`; and with all four
strokes out (`world_pose(*PISTONS)` laid too), even with a jump, `FAR` must
not be reached, else `with the door shut a walk passes from <near> to
<far>`. The box is the doorway's because the rule answers for its doorway:
on open ground a walk goes round the frame, and the wall it stands in is
the builder's. A box reaching a chunk never generated, or not finished, is
an `NBTError` naming each, as `crossing` refuses them. **What it is honest
about**: open at rest; one lever, on one side, so nobody on the far side
can work it; another casing or leaf `static`; and the frame seals its own
doorway and nothing round it. Immutable and hashable by size, casing and
leaf; a copy is the value itself, and a pickle rebuilds it through its
constructor.

**The piston door's example** is `python examples/piston_door.py <world>
--at X Z [--y Y] [--facing F] [--mirrored] [--casing ID] [--leaf ID]
[--name N] [--write]`: a `PistonDoor(2, 2, casing=casing, leaf=leaf)`
laid the guarded way by `examples/lamp_switch.py`'s `lay`, `--at X Z` the
column of the doorway's low west cell, `--y` the floor block there (the
ground by default, which once the door stands is its sill, so a dry run
over a door laid before names its floor), on `--casing`
(`minecraft:stone`: the sill, the post and the lintel) with `--leaf`
(`minecraft:smooth_stone`: the four blocks the pistons push into the
doorway), under the worksite and machine name `--name` (`piston-door`), a
dry run unless `--write`. Designed facing south, its wall runs east and
west, a walker passes through it north and south, and the lever hangs on
the south side of the post at the west end. Its doorstep is the module's
`DOORSTEP = (-3, -1, 3)`, local `(across, up, out)`: the floor block one
beyond `PistonDoor.STAND`, where a player stands to pull the lever, which
is what `Builder.machine` walks from to reach that hand port. Right after
the result it walks the passage the door is laid for,
`PistonDoor.passage`, over a fresh read of the world with the plan laid
over it, in the doorway's two columns alone: open, a walk from two blocks
before the doorway must reach two blocks behind it and come back with no
jump, and shut it must not pass even with a jump. Where that does not hold
the session raises `Refused` as the writer does, naming the machine and
every fault -- `machine 'piston-door': the passage it is laid for does not
hold -- with the door open nobody walks through from (x, y, z) to (x, y,
z) and back. Nothing was saved` -- exit 2 with the reason on stderr, the
snapshot the write took taken back. Where it holds it says, in one line,
that the door stands open, where the lever is and the block to stand on,
that four sticky pistons push its leaves from their two homes into the
doorway, shutting it, and pull them home again at the next pull, and the
two walks' ends. The door is open at rest and the lever shuts it, since a
piston is written retracted; it has one lever, on one side; and it seals
its own doorway and nothing round it -- the wall it stands in is the
builder's. A leaf or a casing the door cannot be made of is refused in the
rule's words, `PistonDoor refuses leaf=minecraft:obsidian: ...`, exit 2
with nothing written. Its worksite, protected ring, name guards, take-out
and exit status are `lay`'s, and `python -m heaton_voxel worksite rollback
<world> piston-door` undoes it from a later session. On a scratch copy of
the suite's stone scene, `--at 8 8` names `piston door at ((5, 63, 7),
(11, 67, 9)), facing south, on minecraft:stone: hash class 14`, the lever
at (5, 65, 9) stood on from (5, 63, 10), the doorway (8, 64, 8)..(9, 65, 8)
and the walk from (8, 63, 6) to (8, 63, 10), and changes 24 blocks; a dry
run leaves the world as it was, and `--write` prints `proof: run, 26.4`,
saves and accepts, and reads back from disk with `placed.verify(...) ==
[]` at rest and in play, the doorway clear and the passage holding; two
blocks of stone over the walk's start refuse it with that fault and
nothing saved (`tests/test_first_machines_examples.py`, run 2026-11-29 on
the scene's 26.3 `level.dat`, and on 26.4's on 2026-12-10).

### Lighting and clocks: the core set's first group

Six rules, three families, each family vendored by its own run on
2026-11-30, leaving the eight before them byte for byte: a slice,
`ObserverTap` (family `sensors`, `fixtures/machines/sensors.json`), which
proves `Part.observer` in the game; `NightLights` and `SwitchedLights`
(`lights`, `fixtures/machines/lights.json`), the catalog's "automatic
lighting" and "concealed lighting with observers"; and `RepeaterClock`,
`HopperClock` and `DaylightClock` (`clocks`, `fixtures/machines/clocks.json`),
its "repeater-loop clock", "hopper clock" and "daylight clock, dusk and
dawn". The 26.4 rerun of 2026-12-10 vendored all three again, every
verdict and measure as at 26.3; the dated runs below are 26.3's. Each is
a value in `LampSwitch`'s mold -- `circuit()`, `twin()`,
`scenarios()`, `cases()`, `at(x, y, z)`, `turned(frame)` -- immutable and
hashable, a copy the value itself and a pickle rebuilt through its
constructor; each is designed facing south, local `(across, up, out)`,
`up=0` the feet cell and `up=-1` the floor course it may write; each casing
is named, an id, a `BlockState` or `(name, properties)`, kept as its
canonical state less what a block update derives, and a `Mix`, a
`Material`, `FROM_PALETTE` or None for it is a `TypeError`: a rule in
another casing than the one the game ran is `static`. None has a cross-run:
every one is proven on `minecraft:stone`, at the sizes its catalog entry
names, and any other size or casing is `static`, refused by the default
`proof=` until `tools/bench_machine.py --record` runs it.

```python
from heaton_voxel.craft.build.machines import (
    DaylightClock, HopperClock, NightLights, ObserverTap, RepeaterClock,
    SwitchedLights)

ObserverTap("north", casing="minecraft:stone")    # also "up" and "down"
NightLights(5)                                    # or 1; no casing
SwitchedLights(4, casing="minecraft:stone")       # 1 to 14 lamps built
RepeaterClock((4, 4), casing="minecraft:stone")   # each delay 1 to 4
HopperClock(5, casing="minecraft:stone")          # 1 to 64 iron nuggets
DaylightClock(casing="minecraft:stone")
```

**Two parts, held by slices and not rigs.** The observer and the daylight
detector have no rig of their own, on purpose: a rig would have had the
`parts` family, 146 cases, vendored again. Each meets the game in the rules
built on it instead -- `tests/test_motion_rigs.py`'s `SLICE_MET`, the
observer by `ObserverTap` and the detector by `NightLights` and
`DaylightClock` -- and `tests/test_group1_runs.py` holds exactly that to the
vendored records: the rules whose passing records show the game changing an
observer's `powered` after the wake are `ObserverTap`'s alone (a
`DaylightClock`'s observer pulses before any observation after its wake),
and those changing a detector's `power` are `NightLights`' and
`DaylightClock`'s.

**What the static model judges of the two, and what it does not.** The
observer and the daylight detector read no signal, so neither is among the
signal families; they are judged at rest in a table of their own,
`redstone.SENSOR_RESTS` (`craft.redstone`, below). An observer is at rest
whatever its neighbors -- an unpowered one's shape update from the side it
watches schedules its pulse, which only a change of that cell sends, a
stimulus -- but for one stored powered, a fault no update clears. A
detector is at rest by every update, its power the sky's and the clock's,
which the model names as the world's and never judges: so **a detector's
cell is always unjudged**, and a rule holding one is written only where the
game ran its layout, at `run` (or `equivalent`). An observer's pulse is
play, which the model does not follow: whatever an observer feeds whose
watched cell settles otherwise than at rest is unjudged too.

**The sky.** A circuit holding a detector needs the sky over it:
`Circuit.needs` is `(("sky", cell), ...)`, one a detector in cell order,
and `world_needs()` the same in world cells. The writer judges that need at
check 5, with the chunks read ("Machines: a circuit placed", above): the
dimension must be the overworld -- the detector's ticker stands only where
the dimension type has sky light, and no dimension type but the overworld's
is read here -- and every cell over the detector to the world's top must be
empty with the plan laid, the machine's own blocks among them; else one
fault naming the detector and the first block over it. That is **stricter
than the game**, whose sky light passes glass and comes through leaves and
water dimmed, by rules nothing here follows, and the fault says so.
`finish()` asks it again of every machine the session wrote. A machine
holding a detector also names, in `MachineResult.unjudged`, what the sky
and the clock give it -- its power is the sky light over it at the time of
day, read again every 20 game ticks -- and **that rain and thunder read as
dusk**: the game blends the sky light toward night in rain
(`WeatherAttributes`, javap 26.3), so an inverted detector reads about 3 at
noon in rain, the night lights come on in a storm and the daylight clock
blinks as one starts and as it ends. The bench pins the weather clear, so
no run has made rain.

**The chunk-border finding.** The game's test server force-loads every
chunk a case stands in, while a world unloads a chunk nobody is near, so a
clock half in a chunk that has stopped ticking was never run. The writer is
handed a circuit, never a rule, so it knows a clock by structure: the
signal model finds a loop among its cells (`redstone.settle(view,
cells).loops`, "a clock or a latch" in the model's own words), read over
the world with the plan laid, or it holds a daylight detector. For such a
machine each chunk border the box of its written cells crosses adds one
entry to `MachineResult.unjudged`, `it crosses the chunk border x=<16k>: the
game's test server force-loads chunks, so a clock half in a chunk that has
stopped ticking is not run` (`z=` alike); a machine in one chunk, or no
clock, gets none. A latch is named as much as a clock. On 2026-11-30 the
model found no loop in any of the fourteen layouts committed before this
group, so no earlier machine's result moved. The examples print each such
entry after their `use()` line (`examples/lamp_switch.py`'s `crossings`,
above).

**Setting the clock in a scenario.** A case's executions run staggered in
one level with one clock: the runner starts them in one batch and each then
waits on its own chunks. So a case outside the bench may set the clock
only as its first step, before its wake (`SetTime` as step 0 sets the
stage and works no part of the machine; every execution sets the same time
at its own tick 0, the tick it is placed), and a `SetTime` anywhere else is
refused, saying why. Every committed rule proves a time-reading machine by
scenarios that each live at one time. And a case whose layout holds a
detector is not required to leave one trace in every copy
(`probe_machines.deterministic_required`): the detector reads the sky only
on a game tick that is a multiple of 20, so where that beat falls against a
case's ticks is the launch's game time, and a measure from the clock's
change is a spread. Such a case holds its arithmetic exactly by a `Delay`
counted from the detector's own change -- **one a scenario**, since a
second `Delay` starts only when the first is over, by when what it counts
from has passed -- and its record says `deterministic: false`. **Gate 5
holds its verdict and not its trace.** Rerun at the game that committed it,
a case is held to its committed record by `probe_machines.same_case_faults`:
its verdict always, and its trace unless `probe_machines.trace_by_chance`
is true of the case -- its layout holds a daylight detector, or its
scenario holds a `Grow` -- since such a case records one trace where its
copies happened to agree and none where they did not, so its trace moving
is chance by the probe's own account: the NightLights twins' `midnight`
records were committed 4 with a trace and 12 without, as the beat fell.
That is narrower than every case `deterministic_required` judges on its
assertions alone. Of the 316 committed records so judged (counted
2026-12-01), the 120 of a detector -- 80 in `lights` and 40 in `clocks`, 84
of them with a trace before `--all` ran them again that day and 81 after
-- have their trace free; the other 196, all of
`locks` (144) and `parts`' frame and plate rigs (52), each recorded one
trace, never moved, and are held as before, so a move there is news, which
`--replace` vendors where it is meant. Every farm case of the third group
grows its box, and joins the 120.

#### `ObserverTap`

A floor lever in the cell an observer watches and a redstone lamp behind
it: thrown either way, the lever's change is a shape update to the
observer, which pulses, and the lamp blinks. `ObserverTap(watching, *,
casing)`, `watching` one of `WATCHING`, `("north", "up", "down")` -- one
layout for each axis an observer is read along; eight frames of `north`
are the four horizontal headings and their mirrors:

| `watching` | lever | observer | lamp | casing, role `line` |
| --- | --- | --- | --- | --- |
| `north` | floor lever `(0, 0, 0)` | `(0, 0, 1)` | `(0, 0, 2)` | `(0, -1, 0..2)` |
| `up` | floor lever `(0, 1, 0)`, standing on the observer | `(0, 0, 0)` | `(0, -1, 0)` | none |
| `down` | floor lever `(0, 0, 0)` | `(0, 1, 0)` | `(0, 2, 0)` | `(0, -1, 0)` |

Six, three and four blocks. One port, `switch`, the lever worked by hand
from the north, the player on `STAND`, `(0, -1, -1)`, as
`LampSwitch.STAND` is; one net, `switch`, lever to lamp, which the static
model leaves unjudged (the observer's pulse is play), so it is written only
at `run`. **Timing** (javap 26.3): the lever's change reaches the observer
as a shape update from the side it watches, which schedules its tick 2 on;
that tick powers it and schedules one more 2 on, which clears it, each
updating the block behind it; the lamp lights the moment it is powered and
goes dark 4 ticks after its power goes. So from either throw the lamp is
dark at 1, lit at 2, the observer powered at 3, the lamp lit at 7 and dark
at 8: a pulse of 2 ticks the lamp holds for 6. `scenarios()` is `pulse`:
`Snapshot("rest")` and a `Wake()`; the lever thrown and a `Sample` named
`on` of the lamp and the observer every tick for 12; those readings;
`Snapshot("fired")` at 3, which is how the play table learned an
observer's `powered`; the lever thrown back at 12 and the same again; and
four ticks on, every cell as at rest. **The twin** is the observer turned
round, watching its lamp: nothing it watches changes, and `pulse` fails.
`cases()` is `observer_tap_<watching>` and `observer_tap_<watching>_twin`.
No dust: one copy an execution, and a verdict covers every site.

The game answered on 2026-11-30 (`python tools/probe_machines.py --version
26.3 --family sensors`, `fixtures/machines/sensors.json`): all 24 rule
cases passed, 10 copies of 10 each, wake 0, one trace; all 24 twin cases
failed, none of their copies holding. **What it is honest about**: it
answers no request -- it is the observer's rig, as a catalog slice so the
`--family` path runs it -- and its net is not judged statically.

#### `NightLights`

Redstone lamps that light themselves whenever the sky is darker than full
day: an inverted daylight detector and lamps set against it. No dust, no
repeater, no lever: the detector gives every block beside it its power
(`DaylightDetectorBlock.ownSignal`, weak, to all six sides; it conducts
nothing). `NightLights(lamps)`, `lamps` one of `SIZES`, `(1, 5)`: `LAMP`,
`(0, 0, 0)`, a lamp, unlit; `DETECTOR`, `(0, 1, 0)`, the detector, inverted,
power 0, holding the game's empty block entity; and for 5, lamps at
`BESIDE`, `(1, 1, 0)`, `(-1, 1, 0)`, `(0, 1, 1)` and `(0, 1, -1)`, round the
detector. It has **no casing** -- every lamp stands on what the world puts
under it -- so `casing` is None and it takes no `casing=`; and **no port**:
what works it is the sky, its need `("sky", (0, 1, 0))`, which the writer
holds to open sky. One net, `night`, the detector to every
lamp, which the static check tries with the detector at power 1, the
weakest night (`redstone.other_reading`): reached. The detector's cell is
unjudged, so it is written only at `run`.

**The game's arithmetic** (javap 26.3, and the jar's
`data/minecraft/timeline/day.json`): the detector re-reads the sky once
every 20 game ticks (`tickEntity`: `getGameTime() % 20 == 0`), and only
where the dimension type has sky light (`getTicker`); inverted, it writes
`15 - max(0, skyLight - skyDarken)` where that differs, so a lamp beside it
lights the moment it is above 0 and goes dark 4 ticks after it is 0 again.
Under open sky an inverted detector reads 0 at the bench's 6000, 6 at 13000
(`NIGHT`, `(13000, 6)`) and 11 at 18000 (`MIDNIGHT`, `(18000, 11)`), and
above 0 from about 12040 to 23960. `scenarios()`, each setting the clock at
most once, as step 0: `noon`, under the bench's 6000, `Snapshot("rest")`, a
`Wake()`, 22 ticks -- at least one beat -- every lamp dark, and every cell
as at rest; `midnight`, the clock set to 18000, 21 ticks, every lamp lit
and the detector at 11, `Snapshot("night")`, a `Wake()`, 22 ticks, and
every cell as at night; and `night`, the same at 13000, the detector at 6.
**The twin** is the detector not inverted, written at its own noon rest --
power 15, every lamp lit -- so it wakes still and fails by what it does:
lit by day. It is asked `noon` and `midnight` (`twin_scenarios()`).
`cases()` is `night_lights_<lamps>` and `night_lights_<lamps>_twin`.

The game answered on 2026-11-30 (`python tools/probe_machines.py --version
26.3 --family lights`, `fixtures/machines/lights.json`): every scenario of
both sizes passed in all eight frames, 10 copies of 10, wake 0, each case
one trace, the detector at 11 at `midnight` and at 6 at `night` when it was
read, 21 ticks after the clock was set; every twin case failed, none of its
copies holding. **What it is honest about**: night is the sky, not the
clock, so the lamps light in rain and thunder too; the lamps change within
20 ticks of the sky, never at a tick said beforehand; and it works only in
the overworld, the one dimension whose detector the writer judges to tick.

#### `SwitchedLights`

A row of ceiling lamps a lever on a wall lights, with no dust in the room:
from under the lamps a player sees a lever, a wall and the lamps.
`SwitchedLights(lamps, *, casing)`, `lamps` 1 to 14 (`MOST`: the dust over
them runs from the block the second torch powers, so the fourteenth lamp's
dust is the weakest that still lights one); the casing must play the role
`line` and conduct (`facts().conductor`), since the lever powers it and a
torch reads it, so glass is refused. **The mechanism**: power through
blocks. The lever hung on the wall powers its block strongly; the wall
torch on that block's far side goes out, so the block over the torch is no
longer powered (a wall torch gives 15 to every side but its own block,
strongly only upward); the torch standing on that block lights and powers
the block over itself strongly, which feeds the dust lying on top of the
ceiling; and each dust lights the lamp under it.

| cells | part |
| --- | --- |
| `(0, 0..3, 0)` (`WALL`) | the casing, the wall column, role `line`; `(0, 1, 0)` (`LEVER_BLOCK`) is the lever's block |
| `(0, 1, 1)` (`LEVER`) | a wall lever on the block north of it, off |
| `(0, 1, -1)` (`WALL_TORCH`) | a wall torch on the block south of it, lit |
| `(0, 2, -1)` (`TORCH_BLOCK`) | the casing |
| `(0, 3, -1)` (`TORCH`) | a redstone torch standing on it, unlit |
| `(0, 4, -1)` (`TOP`) | the casing |
| `(0, 4, k)`, k 0..`lamps` | dust, on top of the ceiling |
| `(0, 3, k)`, k 1..`lamps` | the lamps, unlit, set in the ceiling |

Eighteen blocks at four lamps, in a 1 x 5 x 6 box. One port, `switch`, the
lever worked by hand from the south, the player on `STAND`, `(0, -1, 2)`,
the floor under the row; one net, `lights`, the lever to every lamp, which
the static check judges: reached. Ceiling only -- a floor or a wall
setting is another layout and another run. **Why no observer**, though the
catalog's row names one: an observer's output is a pulse of 2 ticks
(`ObserverBlock.tick`), never a level, so it cannot hold lamps lit; the
lever's level is carried through blocks and two torches instead, and the
observer's rules are `ObserverTap` and `DaylightClock`. **Timing**: a torch
answers 2 ticks after its input moves and a lamp lights at once and goes
dark 4 ticks after its power goes, so the lamps are dark 3 ticks after the
pull and lit at 4, and lit 7 ticks after the push back and dark at 8.
`scenarios()` is `on_off`: `Snapshot("rest")` and a `Wake()`, every lamp
dark; the pull, those two readings; `Snapshot("on")` 20 ticks on, which is
how the play table learned the torches' `lit`; the push back, those two
readings; and four ticks on, every cell as at rest. **The twin** is the
lever's block glass, which carries nothing: the lamps never light, and the
static check refuses it too. `cases()` is `switched_lights_<lamps>` and its
`_twin`.

The game answered on 2026-11-30 (`--family lights`): the rule passed in
all eight frames at all 256 hash classes and 16 seamed residues, 2,720
copies of 2,720 a frame, wake 0, one trace a frame, dark at 3 and lit at 4
after the pull, lit at 7 and dark at 8 after the push back; its twin failed
in every copy.

#### `RepeaterClock`

A torch on a block and two repeaters in a ring of dust, beating while a
lever is on and lighting a lamp once a beat; pushed back, the lever stops
it at rest from any phase. `RepeaterClock(delays, *, casing)`, `delays`
`(d1, d2)`, each 1 to 4 repeater steps (`DELAYS`); the casing must play the
role `line` and conduct, and a wall torch must hang on its east and south
sides and a lever on its north. **The mechanism**: the loop's torch, on the
loop block, lights; its signal goes through the first repeater, round the
ring and through the second, `2 (d1 + d2)` ticks, into the loop block,
which puts the torch out 2 ticks later; the dark goes round the same way.
**The hold** is a second torch, on the lever's block, lit while the lever
is off, which powers the loop block through one dust: the loop's torch
stays out and the ring is dark, which is the rest state, and pushing the
lever back relights it whatever the ring holds.

| cells | part |
| --- | --- |
| `(0, 0, 0)` (`LOOP`) | the casing block, the loop block |
| `(1, 0, 0)` (`TORCH`) | a wall torch on the block west of it, unlit |
| `(2, 0, 0)` (`FIRST`) | a repeater toward east, delay `d1` |
| `(3, 0, 0)`, `(3, 0, 1)`, `(3, 0, 2)`, `(2, 0, 2)`, `(1, 0, 2)`, `(0, 0, 2)` (`RING`) | dust, the ring |
| `(0, 0, 1)` (`SECOND`) | a repeater toward north, delay `d2`, into the loop block |
| `(4, 0, 0)` (`LAMP_DUST`); `(5, 0, 0)` (`LAMP`) | dust; the lamp it points into |
| `(0, 0, -1)` (`HOLD_DUST`) | dust, pointing into the loop block |
| `(0, 0, -2)` (`HOLD`) | a wall torch on the block north of it, lit: the hold |
| `(0, 0, -3)` (`LEVER_BLOCK`) | the casing block, the lever's |
| `(0, 0, -4)` (`LEVER`) | a wall lever on the block south of it, off |
| under every dust, repeater and the lamp, `up=-1` | the casing, role `line`: 11 cells |

27 blocks in a 6 x 2 x 7 box. Ports: `enable`, the lever worked from the
north, the player on `STAND`, `(0, -1, -5)`; and `out`, power out of the
lamp's east side -- a lamp is no signal source, so `out` is the lamp read
as a block that conducts, by a repeater or a comparator facing away from
it. One net, `clock`, lever to lamp: the static check finds a loop through
the loop block and the ring, so the net is unjudged and the rule written
only at `run`.

**The arithmetic** (javap 26.3), ticks from the enabling pull, with `h =
2 (d1 + d2) + 2`, each a method: the lamp lights at `first_lit()`, `4 + 2
d1`, and every `period()`, `2 h = 4 (1 + d1 + d2)`, 12 to 36, after; it is
lit `lit()`, `h + 4` (the lamp's 4-tick hold), and dark `dark()`, `h - 4`.
Stopped in any phase it comes to rest within `settle()`, `period + 12`. The loop's torch goes out
once a period: at the fastest, `(1, 1)`, the game counts 6 of its
goings-out in its 60-tick window (ages 0 to 60, both counted), under the 8
at which a redstone torch burns out (`RedstoneTorchBlock`,
`isToggledTooFrequently`). `edges()` is every tick `scenarios()` reads the
lamp at. `scenarios()` is `run`: rest and a `Wake()`; the pull, and a
`Sample` named `wave` of the lamp, the loop's torch and both repeaters
every tick for `3 period + 30` ticks; the lamp read on both sides of every
edge of two periods and the third rise; the lever pushed back **mid phase**,
`stop_after()`, `d1 + d2 + 3` ticks after that rise; `settle()` ticks; the lamp
dark and every cell as at rest; and twenty ticks later, still. **The twin**
is the first repeater turned round: the torch lights and nothing goes
round. `cases()` is `repeater_clock_<d1><d2>` and its `_twin`.

The game answered on 2026-11-30 (`python tools/probe_machines.py --version
26.3 --family clocks`, `fixtures/machines/clocks.json`): at both `(1, 1)`
and `(4, 4)`, in all eight frames, at all 256 hash classes and 16 seamed
residues, 2,720 copies of 2,720 a frame, wake 0, one trace a frame. Its
`wave` put the edges at 6, 16, 18, 28 and 30 at `(1, 1)` -- lit 10, dark
2, a period of 12 -- and at 12, 34, 48, 70 and 84 at `(4, 4)` -- lit 22,
dark 14, a period of 36 -- each the arithmetic's; the lever went back at 35
and 95, the lamp fell once more, at 40 and 106, and nothing changed after.
Every twin case failed in every copy. **What it is honest about**: its net
is not judged statically; it is run at `(1, 1)` and `(4, 4)` on stone, and
any other delays or casing are `static`; and it stands on dust, so its
verdicts list the hash classes and residues they cover.

#### `HopperClock`

Two hoppers passing items back and forth, one locked at a time, a lamp lit
while the items cross one way and dark while they come back; a lever
enables it, and pushed back it stops at rest with every item home.
`HopperClock(items, *, casing, item=stock.COUNTER)`, `items` 1 to 64
(`MOST`), `item` one that stacks to 64 -- `stock.COUNTER`, an iron nugget,
unless said -- so that all of them are one slot and a hopper holding them
reads at most 3, under the 10 its tap dust reads. The casing must play the
role `line` and conduct, and a wall torch must hang on its north side and
a lever on its south. **The mechanism**: hopper A sends the items east into
hopper B, and B sends them west into A. Each has a comparator in
**subtract** mode reading it from behind, whose side input is its own
hopper's lock line, the line the other comparator drives: so comparator A
gives "A holds items and A is not locked", which, through a repeater, is
the line that locks B and sits at comparator B's side, and the same the
other way. **The two comparators are the latch**: no torch and no piston
keep its direction. When A runs empty its comparator drops, B's lock lifts,
comparator B rises and locks A, and the items come back. **The hold** is a
wall torch, lit while the lever is off, powering A's lock line: A is
locked, comparator A's side is high, so B's lock is off and whatever B
holds drains home -- the rest state exactly. The well-known hopper clock
keeps its direction in a redstone block between two sticky pistons, which
cannot be written at rest, since one piston stands out; so this latch is
ours.

| cells | part |
| --- | --- |
| `(0, 0, 0)` (`A`) | a hopper into east, holding the items in slot 0, `enabled=false` |
| `(1, 0, 0)` (`B`) | a hopper into west, empty |
| `(-1, 0, 0)` (`COMPARATOR_A`); `(2, 0, 0)` (`COMPARATOR_B`) | a comparator toward west, subtract; a comparator toward east, subtract |
| `(-2, 0, 0)`, `(3, 0, 0)` | dust at each comparator's output |
| `(-2, 0, -1)` (`TURNED`); `(3, 0, 1)` | a repeater toward north, delay 1; a repeater toward south, delay 1 |
| `(-3..2, 0, -2)`, `(2, 0, -1)` | dust: B's lock line, its last cell the tap at comparator B's north side |
| `(1, 0, -1)` (`LOCK_B`) | a repeater toward south into B, delay 3 (`LOCK_DELAY`) |
| `(-1..3, 0, 2)`, `(-1, 0, 1)` | dust: A's lock line, its last cell the tap at comparator A's south side |
| `(0, 0, 1)` (`LOCK_A`) | a repeater toward north into A, delay 3, powered |
| `(-4, 0, -2)` (`LAMP`) | the lamp, on B's lock line |
| `(1, 0, 3)` (`TORCH`) | a wall torch on the block south of it, lit: the hold |
| `(1, 0, 4)`; `(1, 0, 5)` (`LEVER`) | the casing block, the lever's; a wall lever on the block north of it, off |
| under every part above but the lever, `up=-1` | the casing, role `line`: 26 cells |

53 blocks in an 8 x 2 x 8 box, its block entities A's items at
`TransferCooldown` 0, B empty at 0, and both comparators at output 0.
Ports: `enable`, the lever worked from the south, the player on `(1, -1,
6)`; and `out`, power out of the lamp's west side, read through the lamp by
a repeater or a comparator facing away from it -- dust beside the lamp
reads nothing -- so it follows B's lock line, rising with the lamp and
falling 4 ticks before the lamp goes dark. One net, `clock`, lever to lamp:
the static check finds the loop through both comparators, so the net is
unjudged and the rule written only at `run`. `scenario.ticker_ordered`
gives None for it -- one hopper acts on each container -- and the rule
does not widen that test.

**Why the lock repeaters are at delay 3** (javap 26.3): each side tap is 2
ticks past its comparator's output, and each lock repeater takes 6 more.
When A has pushed its last item at `e`, comparator A's output falls at `e +
2`, B's lock line and comparator B's side at `e + 4`, comparator B rises at
`e + 6`, A's lock line and comparator A's side at `e + 8`, and B is
unlocked only at `e + 10`: so B's first item reaches A two ticks after
comparator A's side is high, comparator A stays at 0, and the latch holds.
At delay 2 the item would land in the tick the side rises, and the order of
the two within that tick would decide whether comparator A pulses; that is
the arithmetic, and no run has tried delay 2. Enabling keeps the same
order: the torch goes out at 2, comparator A rises at 4, B's lock line is
up at 6, and A is released only at 8.

**The arithmetic**, ticks from the enabling pull, each a property here: the
lamp lights at `FIRST_LIT`, 6, and every `period`, `16 items + 4`, 20 to
1,028, after; it is lit `lit`, `8 items + 2`, and dark `dark` as long
(`edges()` the ticks its scenario reads the lamp at). **At a lamp rise every item
is home in A.** Stopped in any phase it comes to rest within `settle`, `70
+ 16 items`. **The tick order**: in any tick at most one hopper holds an
item it may move, the other being locked or on its cooldown; the only
quantity the order touches is `k` in an empty receiver's cooldown `8 - k`,
which gives one action tick either way, and that receiver is locked before
it comes. The two hoppers stand level, so a placed structure ticks them in
both orders across the eight frames. `scenarios()` is `run`: rest, a
`Wake()`, A holding every item and the lamp dark; the pull, and a `Sample`
named `wave` of the lamp, both lock repeaters, both comparators and both
hoppers every tick for `3 period + 40`; the lamp read on both sides of every
edge of two periods and the third rise, at which A holds every item and B
none; the lever pushed back **mid phase**, `stop_after` ticks after that
rise -- 12 from two items, with A two fewer and B two just before; 3 for
one item, with no claim of where it is -- then `settle` ticks; A holding
every item, B none, and every state and block entity as at rest. **The
twin** is the repeater at `TURNED` turned round: B's lock line never rises,
the items bounce, and the lamp never lights. `cases()` is
`hopper_clock_<items>` and its `_twin`.

The game answered on 2026-11-30 (`--family clocks`): at 1 and 5 items, in
all eight frames, at all 256 hash classes and 16 seamed residues, 2,720
copies of 2,720 a frame, wake 0, one trace a frame -- the hoppers ticked in
both orders across the frames, and the measures did not move. Its `wave`
put the edges at 6, 16, 26, 36 and 46 at one item, and at 6, 48, 90, 132
and 174 at five -- lit and dark 10 and 42, periods of 20 and 84; the lever
went back at 49 and 186, the lamp fell once more, at 56 and 196, and every
item was home. Every twin case failed in every copy. **What it is honest
about**: its net is not judged statically; it is run at 1 and 5 iron
nuggets on stone, and any other count, item or casing is `static`; it
keeps its items in the world, so a clock emptied by hand keeps a shorter
period or never lights; and a lever thrown again within `settle` of being
pushed back is not run, and nothing is claimed of it.

#### `DaylightClock`

A lamp that blinks once at dusk and once at dawn: an inverted daylight
detector reads the night, a repeater makes any power of it a full signal --
the night as one bit -- and an observer watching that repeater, an edge
detector, gives the lamp behind it one pulse each time the repeater turns.
`DaylightClock(*, casing)`: the casing at `(0..3, -1, 0)`, role `line`;
`DETECTOR`, `(0, 0, 0)`, inverted, power 0; `REPEATER`, `(1, 0, 0)`,
toward east, delay 1; `OBSERVER`, `(2, 0, 0)`, watching west, the repeater;
`LAMP`, `(3, 0, 0)`, unlit. 8 blocks in a 4 x 2 x 1 box. Its need is the
sky over the detector; one port, `pulse`, power out of the lamp's east
side; **no enable input**, since the day holds it and its stimulus is the
sky. One net, `night`, the detector to the repeater, which the static check
judges at power 1; the pulse is no net. `night()` is the same circuit as it
stands at night: the detector at power 11 (`NIGHT_POWER`, what it reads
under open sky at `NIGHT_TIME`, 18000) and the repeater powered -- two
properties, both play.

**The arithmetic** (javap 26.3): the detector turns at a tick `g` within 20
ticks (`BEAT`) of the clock's change, which the launch's game time decides.
From `g` the repeater turns at `g + 2` (`REPEATER_AFTER_BEAT`), the
observer fires two ticks after its shape update, so the lamp lights at `g +
4` (`LIT_AFTER_BEAT`), and the observer's pulse of 2 and the lamp's hold of
4 put it out at `g + 10` (`DARK_AFTER_BEAT`). `scenarios()`: `noon`, rest,
a `Wake()`, 25 ticks, the lamp dark and every state as at rest; and `dusk`,
the clock set to 18000 as step 0, then a `Delay` named
`repeater_after_beat` from the detector reaching 11 to the repeater
powered, exactly 2; the lamp lit within 24 ticks of the clock's change
(`pulse`) and dark within 34 (`over`); 12 ticks on, the repeater powered,
the detector at 11 and the lamp dark; `Snapshot("night")`, a `Wake()` and
the box as that snapshot holds it. `night_scenarios()`, of `night()`:
`midnight`, the clock set to 18000, rest, a `Wake()`, 25 ticks, the lamp
dark and the box as at rest; and `dawn`, under the bench's noon, a `Delay`
named `lit_after_beat` from the detector falling to 0 to the lamp lit,
exactly 4; 20 ticks on, the repeater unpowered, the detector at 0 and the
lamp dark; `Snapshot("day")`, a `Wake()` and the box as that snapshot holds
it. **`dawn` is the one case shape that starts away from rest**: none of
its steps is a stimulus, the sky is, and the catalog's test holds that no
other committed scenario does. **The twin** is the observer watching
north, a quarter turn off: the repeater turns at dusk and no lamp lights;
it is asked `dusk` alone. `cases()` is `daylight_clock`, `circuit()` with
`noon` and `dusk`; `daylight_clock_night`, `night()` with `midnight` and
`dawn`; and `daylight_clock_twin`.

The game answered on 2026-11-30 (`--family clocks`): `noon` and `midnight`
passed in all eight frames, 10 copies of 10, one trace; `dusk` and `dawn`
passed in all eight, 10 of 10, their traces differing as the beat fell, and
`repeater_after_beat` was 2 and `lit_after_beat` 4 in every copy; `pulse`
came between 5 and 24 ticks after the clock's change and `over` between 11
and 30, by frame. The twin failed in every copy, no pulse seen.
The probe keeps no trace of a pass whose copies differ by chance, so
neither record holds a snapshot. `tests/test_group1_runs.py` holds, from
each record's play, its empty `build_changes` and the scenario's own
`Expect` steps, that `dusk` leaves the clock as `night()` lays it and
`dawn` as `circuit()` does: the two layouts are one machine. The game's own
read of the night stand is the seeded run's, which `SeededClocksTests`
holds to `night()` cell for cell. **What it is honest about**: night is the sky, so
it blinks as a storm starts and ends; one pulse port marks both dusk and
dawn, which one a pulse was being read off the repeater; the detector's
cell is unjudged, so it is written only at `run`, on stone; and the way
back at dawn was run from its night stand, `night()`, since a case sets the
clock once -- the seeded run is what shows the round trip in one world.

**The seeded run.** `python tools/bench_machine.py --make-clocks DIR`
writes the switched lights of four lamps, the repeater clock at `(4, 4)`,
the hopper clock of five items, the night lights of five lamps and the
daylight clock by `Builder.machine` at the default `proof=` into a copy of
`fixtures/v26_4/`, and prints the `--seeded` command that works the five in
place, each levered machine by its own catalog scenario's ticks, and then
the sky's two by `--then time 18000` and `--then time 6000`, each read two
of the detector's beats later (`tools/README.md`). On 2026-11-30 that run
(one launch, the server 5.2 s, 72 steps) found every lamp lit and dark at
its read, the hopper clock's five nuggets home in A, the night lights lit
and their detector at 11 at `night`, the daylight clock standing as
`night()` holds it at `night`, and every box as at `first` at `day`;
`fixtures/machines/seeded/clocks.json` (235,380 bytes) is the game's
read-back, which `tests/test_bench_machine.py`'s `SeededClocksTests` judges.
That run was over a copy of `fixtures/modern/`; made again over a copy of
`fixtures/v26_4/` on 2026-12-10, the file came out byte for byte.

**The examples**, each `examples/lamp_switch.py`'s `lay` with a `use()`
line and `crossings` (above), a dry run unless `--write`, `--at X Z` the
column named below and `--y` the floor block under it, `--facing` and
`--mirrored` as a `Frame`, `--name` the label hyphenated:
`examples/night_lights.py <world> --at X Z [--lamps 1|5]` (5 by default;
the column of the lamp under the detector; no casing and no doorstep);
`examples/switched_lights.py <world> --at X Z [--lamps N] [--casing ID]`
(4; the wall's column; doorstep `(0, -1, 3)`);
`examples/repeater_clock.py <world> --at X Z [--delays D1 D2] [--casing
ID]` (4 4; the loop block's column; doorstep `(0, -1, -6)`);
`examples/hopper_clock.py <world> --at X Z [--items N] [--casing ID]` (5;
hopper A's column; doorstep `(1, -1, 7)`); and `examples/daylight_clock.py
<world> --at X Z [--casing ID]` (the detector's column; no doorstep). Each
`use()` line says where the controls and outputs stand in world cells, what
to expect in game ticks by the rule's own arithmetic, what it keeps -- the
hopper clock its nuggets, read off hopper A -- and what it is honest
about; `tests/test_group1_examples.py` holds each on the suite's scene: a
dry run, a write read back from disk, a refusal in the rule's words, the
`use()` line, and for the clocks the chunk-border entry at a site astride a
border and none inside one chunk.

### Doors and lock: the core set's second group

Four rules, three families, each family vendored by its own run on
2026-11-30, leaving the eleven before them byte for byte: `HatchEntrance`
(`machines/hatches.py`) and `HiddenDoor` (`machines/hidden.py`), family
`entrances` (`fixtures/machines/entrances.json`), the catalog's "trapdoor
and lever" and "bookshelf door"; `PistonDoor3` (`machines/door3.py`, family
`doors3`, `fixtures/machines/doors3.json`), its "piston door 3×3"; and
`CombinationLock` (`machines/locks.py`, family `locks`,
`fixtures/machines/locks.json`), its "item-frame keys" and "combination
locks". The 26.4 rerun of 2026-12-10 vendored all three again, every
verdict and measure as at 26.3; the dated runs below are 26.3's. Each is
a value in `PistonDoor`'s mold -- `circuit()`, `twin()`,
`scenarios()`, `cases()`, `at(x, y, z)`, `turned(frame)`, and for the three
doors `passage(placed, save, *, dimension=None)` -- immutable and hashable,
a copy the value itself and a pickle rebuilt through its constructor; each
is designed facing south, local `(across, up, out)`, `up=0` the feet cell
and `up=-1` the floor course it may write. Every material is named, an id,
a `BlockState` or `(name, properties)`, kept as its canonical state less
what a block update derives, and a `Mix`, a `Material`, `FROM_PALETTE` or
None for one is a `TypeError`: a rule of other blocks than the game ran is
`static`. None has a cross-run: each is proven at the samples its catalog
entry names, on `minecraft:stone`, and any other width, trapdoor, face,
leaf, casing or (dial, key) pair is `static`, refused by the default
`proof=` until `tools/bench_machine.py --record` runs it.

```python
from heaton_voxel.craft.build.machines import (
    CombinationLock, HatchEntrance, HiddenDoor, PistonDoor3)

HatchEntrance(1, trapdoor="minecraft:iron_trapdoor", casing="minecraft:stone")
HatchEntrance(1, trapdoor="minecraft:oak_trapdoor", casing="minecraft:stone")
HatchEntrance(2, trapdoor="minecraft:iron_trapdoor", casing="minecraft:stone")
HiddenDoor(face="minecraft:bookshelf", leaf="minecraft:bookshelf",
           casing="minecraft:stone")
PistonDoor3(casing="minecraft:stone", leaf="minecraft:smooth_stone")
CombinationLock(0, 0, casing="minecraft:stone")   # dial and key, 0 to 7
```

**The trapdoor, a part and a family.** `Part.trapdoor` ("Parts, named by
what they do", above) writes a trapdoor shut, unpowered and dry, named by
the side its panel stands against once open, which is where a ladder under
it hangs; `craft.redstone` judges it as the eleventh family (below). It has
no rig of its own, for the observer's reason: a rig would have had the
`parts` family vendored again. It meets the game in the rule built on it
instead -- `tests/test_motion_rigs.py`'s `SLICE_MET` names `HatchEntrance`
for it -- and `tests/test_group2_runs.py` holds exactly that to the
vendored records: of every passing record of every family, those that
played a trapdoor's `open` are the hatch's, in all eight frames of each of
its three samples. Those records are also what taught `proven.PLAYED` a
trapdoor's `open` and `powered`, and it learns by block id: the iron and
the oak trapdoor, the two that ran.

**What the static checks judge, and what they do not.** The hatch is the
one rule of the group whose net the writer judges: no piston stands in it,
and nothing stands on, hangs on or joins a trapdoor it moves, so the
settle opens the trapdoors, finds no cell that reads otherwise, and
reaches every one -- the hatch writes at `proof="static"` with its net
reached. The two piston doors declare their nets as the 2x2 door does, and
the writer does not judge them: each piston's reach is named not judged,
since another piston of the machine's may travel as the circuit settles,
so each is written only at `run`, and `proof="static"` refuses it naming
the net. The 3x3 door also declares no stroke (below), so the motion check
names its nine pistons, and a pair of them through one cell, not judged.
The lock's two readers read an item frame, which the model leaves
`Unknown`, so they are not judged either; a layout the game has not run
counts every cell it leaves unjudged as a fault, so the lock is written only
where its layout ran, and refused at every `proof=`, `"static"` among them,
anywhere else.

**Every positional one needs an interior site.** The width-2 hatch, the
hidden door and the 3x3 door hold dust or pistons, so their verdicts cover
the 256 hash classes and 16 seamed residues they ran at, and a site at any
other residue is `static`, the refusal naming the shifts onto an interior
one (`scenario.nearest_interior`). The 3x3's box is 13 by 9 by 5, so 9.3%
of all sites facing south or north, and 21.0% facing east or west, are
seamed; the width-1 hatch and the lock hold neither, one copy an execution,
and a verdict covers every site.

**The examples**, each `examples/lamp_switch.py`'s `lay` with a `use()`
line (above), a dry run unless `--write`, `--at X Z` the column named
below and `--y` the floor block there (the ground by default), `--facing`
and `--mirrored` as a `Frame`, `--name` the label hyphenated, and each
designed facing south with its `DOORSTEP` local `(across, up, out)`, the
floor block one beyond where a player stands to work it:
`examples/hatch_entrance.py <world> --at X Z [--width 1|2] [--trapdoor ID]
[--casing ID]` (width 1, `minecraft:iron_trapdoor` and `minecraft:stone`
by default; the column of its column-0 trapdoor, at width 2 the east one
of the two; doorstep `(0, -1, 2)`); `examples/hidden_door.py <world> --at
X Z [--face ID] [--leaf ID] [--casing ID]` (`minecraft:bookshelf`,
`minecraft:bookshelf` and `minecraft:stone`; the opening's column;
doorstep `(-2, -1, -3)`); `examples/piston_door_3x3.py <world> --at X Z
[--casing ID] [--leaf ID]` (`minecraft:stone` and
`minecraft:smooth_stone`; the column of the doorway's low west cell;
doorstep `(-9, -1, 2)`); and `examples/combination_lock.py <world> --at X
Z [--dial N] [--key N] [--casing ID]` (0, 0 and `minecraft:stone`, a turn
being a whole eighth from 0 to 7; the column of the lock's middle, under
its lamp; doorstep `(0, -1, -7)`). None takes a proof: the hatch's net is
the one the static checks judge, and the hidden door, the 3x3 and the lock
are written only at `run`. The three doors' `use()` lines first walk the
passage each is laid for over a fresh read of the world with the plan
laid over it -- open, a walk with no jump both ways; shut, nothing passes,
jump or not -- and a passage that does not hold is refused as the writer
refuses one, nothing saved; then each says where its lever stands and what
it does, and what the rule is honest about. The lock's says where its
lamp, dial and key stand, how to set the code, and what it is honest
about; a lock has no passage. `tests/test_group2_examples.py` holds each
on the suite's scene: its session `lay`'s, its site there interior, a dry
run, a write read back from disk, a refusal in the writer's words, the
`use()` line, and for each door a passage that does not hold saving
nothing.

#### `HatchEntrance`

A trapdoor in a floor over a ladder shaft, flush with the floor and shut
at rest, opened at the pull of a floor lever beside it and shut by its push
back. `HatchEntrance(width=1, *, trapdoor, casing)`: `width` 1 or 2
(`WIDTHS`); `trapdoor` any whose own class is `TrapDoorBlock` -- iron, the
woods, the four waxed coppers -- named with no property, since the rule
sets each (`Part.trapdoor`); `casing` every casing cell, a conductor that
holds a ladder on its sides, glass refused. With `w` the width, the hatch
columns are `across` `1 - w` to 0:

| cells | part |
| --- | --- |
| `(x, -1, 0)` each column | the trapdoor, `Part.trapdoor(..., against="north", top=True)` |
| `(x, -2, 0)`, `(x, -3, 0)` | `minecraft:ladder[facing=south]`, hung on the wall north of it |
| `(x, -2, -1)`, `(x, -3, -1)`; `(x, -4, 0)`; `(x, -1, 1)` | casing, role `course`: the wall the ladder hangs on; the shaft's foot; the near rim |
| width 1: `(0, -1, -1)`; `(1, -1, 0)`; `(1, 0, 0)` | the far rim (`course`); the lever's block (`line`); a floor lever, off |
| width 2: `(x, -1, -1)`; `(x, 0, -1)`; `(1, -1, -1)`; `(1, 0, -1)` | the far rim (`line`); dust on it; the lever's block (`line`); a floor lever, off |

Ten blocks at width 1 and twenty at width 2. Volume: `(x, 0, 0)` and
`(x, 1, 0)`, `access`. One port, `switch`, the lever worked by hand from
`STAND`, the near rim, `(0, -1, 1)`; one net, `switch`, lever to every
trapdoor; no strokes, no block entities. At width 1 the lever powers the
block it stands on strongly, which powers the trapdoor beside it; at width
2 the lever powers the dust, and each dust the rim block under it. Its
scenario, `toggle`: `Snapshot("rest")`, a `Wake()`, `Unchanged("rest")`;
the lever used and each trapdoor expected `open=true, powered=true` in that
tick; four ticks on, `Snapshot("open")`; the lever used again and each
`open=false, powered=false` in that tick; four ticks on, every cell as at
rest. **The twin** carries the lever's power on glass -- the lever's block
at width 1, the rim at width 2 -- so the trapdoors never open: the static
check refuses it (`unreached`) and the game fails it. Width 1 is not
positional; width 2 is; both are chiral. `cases()` is
`hatch_entrance_<iron|oak>_<width>` and its `_twin`.

**`passage(placed, save)`** walks from `NEAR`, the near rim, `(0, -1, 1)`,
to `FOOT`, the shaft's foot, `(0, -4, 0)`, in the box of the hatch columns
and the near rim, `up` -4 to `HEAD_ROOM`, over the world with the plan laid:
shut, the rest cells, `FOOT` must not be reached, jump or not; open, the
rest cells with **a ladder standing in each trapdoor's cell**, it must be
reached and the walk come back, with no jump. `survey.step_kind` reads an
open trapdoor as a wall, the safe reading anywhere else, and is not
changed; the substitution is the game's own rule for climbing one -- a body
in an open trapdoor's cell climbs where the block below is a ladder facing
as it does (`LivingEntity.trapdoorUsableAsLadder`, javap 26.3), and the
open panel's shape is that ladder's -- held by the test to the facings the
rule lays and by the premise digests the probe records. A shut hatch stops
a walk and not a dig: its walls are the casing a builder sets into the
ground, and `passage` answers for the shaft's own columns.

The game answered on 2026-11-30 (`python tools/probe_machines.py --version
26.3 --family entrances`): every trapdoor open in the tick of the pull and
shut in the tick of the push back, 10 copies of 10 at width 1 in iron and
oak and 2,720 of 2,720 at width 2, in all eight turns, wake 0, one trace a
turn; every twin failing in every copy. **What it is honest about**: the
bench pulls levers and presses buttons and nothing else, so a wooden
trapdoor opened **by hand** is not game-run -- it is the bytecode's (a hand
toggles `open` whatever the lever says, and the lever's next change sets it
again) and the owner's hand test; an iron one opens by no hand, and nobody
below can work the lever. **A trapdoor is heard and the writer does not
count it**: opening or shutting sends `BLOCK_OPEN` or `BLOCK_CLOSE`, which
a sculk sensor hears, and the writer's sensor rule (`standing._HEARD`)
counts the lever, buttons, plates and pistons and no trapdoor; the lever
stands beside the hatch, so a sensor within 8 of a trapdoor is nearly
always within 8 of the lever and refused for that, but one past 8 of the
lever is not refused. **Play is taught by block id**: a hatch laid with
another trapdoor than iron or oak is `static`, and once opened it reads as
off its rule to `verify` and to `finish()`'s second look, by name, until a
run records it.

#### `HiddenDoor`

An opening one wide and two high in a wall face, shut from behind by two
stacked sticky pistons pushing two leaves across its back at the pull of a
lever, and opened by its push back. `HiddenDoor(*, face, leaf, casing)`:
the ten face cells, role `course`, a conductor (the lever hangs on one);
the two leaves, role `leaf`; the eight sill cells, role `course`. The face
and the leaf may be one block, and in the sample both are
`minecraft:bookshelf`.

| cells | part |
| --- | --- |
| `(-2..1, -1, 0..1)` | the sill, casing |
| `(-2..1, 0..2, 0)` less `OPENING`, `(0, 0..1, 0)` | the face |
| `(-2, 1, -1)` (`LEVER`) | a lever on the face block south of it, off |
| `(-2, 0, 1)`, `(-2, 1, 1)` (`PISTONS`) | sticky pistons pushing east |
| `(-1, 0, 1)`, `(-1, 1, 1)` (`HOMES`) | the leaves |

Twenty-three blocks in a 4 x 4 x 3 box. Volume: `SWEEP`, `(0, 0..1, 1)`,
`sweep`; the opening and the cells before it and behind the sweep,
`access`. One port, `switch`, worked from `STAND`, `(-2, -1, -2)`, on the
room side; one net, `switch`, lever to both pistons, not judged by the
writer; two strokes, `low` and `high`, each one leaf, returning. The lever
powers the face block it hangs on strongly, which powers the upper piston
behind it; the lower piston is powered by quasi-connectivity alone, the
powered face block standing beside the cell above it
(`redstone.quasi_powered`). Its scenario is the 2x2 door's `toggle` over two
strokes: rest, a wake, the lever pulled, `mid` a tick on with a moving
piston in the upper sweep cell, still and `shut` within 20 ticks
(`closed`), the lever pushed back, still and `back` within 20 (`opened`),
every cell as at rest. **The twin** is the lower piston not sticky, which
leaves its leaf behind the opening: the motion check refuses it (its `low`
stroke does not come back) and the game fails it. Positional and chiral.
`passage` walks the opening's one column from `NEAR`, `(0, -1, -2)`, to
`FAR`, `(0, -1, 3)`: open, there and back with no jump; shut, by the
writer's pose of both strokes out, not at all.

The game answered on 2026-11-30, the same run: `closed` 3 and `opened` 3,
2,720 copies of 2,720 in all eight turns, wake 0, the twin failing in every
copy, gate 8 replaying the door's travels and its twin's, `64 travels of 16
cases replayed, 0 still poses with none`. **What it is honest about**: it
is **open at rest and the lever hides it**, as the 2x2 door is, since a
piston is written retracted and no piston pushes a block out of a cell
without leaving its arm there; it is **recessed one block**, a niche, not
flush; **one lever, on the room side, in sight**, and no book key and no
concealed switch (the catalog's "bookshelf door" row's `BookKey` is the
later track's fifth group's, this door shut by a lectern's page, "The rest
of the doors", below); it seals its own opening and nothing round it, so its walk is the
opening's column alone, and the wall it stands in is the builder's; a leaf
a walker passes through shuts nothing, and a sill nobody can stand on -- a
light block, a cobweb, powder snow -- is taken by the role `course`, which
`passage` reports of the open walk.

#### `PistonDoor3`

A doorway three wide and three high, shut by nine sticky pistons at the
pull of a lever and opened by its push back: the catalog's "piston door
3×3", which `PistonDoor(3, 3, ...)` refuses naming, as `PistonDoor(4, 4,
...)` names `PistonDoor4` since the later track's seventh group, every
other size of `PistonDoor` refused in the words it always was. `PistonDoor3(*, casing,
leaf)`: the fifty casing cells, role `line`, a conductor; the eight leaves,
role `leaf`, with a full top, since a walker crosses the bottom row's. The
honey (`HONEY`), the four obsidian anchors (`ANCHOR`) and one glass floor
tile (`COVER`) are the mechanism's, not materials.

**The scheme.** Eight of the nine doorway cells touch the frame and are
each filled by one stroke: three sticky pistons over the lintel push three
leaves down, three under the sill push three up (the bottom row's leaves
are the doorway's floor at rest), and one on the east pushes one west. The
center is two cells from every edge, so its leaf travels twice along the
middle row and passes the west middle cell, which the same line must fill
behind it, while a sticky piston pulls one block. So the west middle cell
is a **honey block**: it rides the line with the center leaf ahead of it
and drags the leaf home, two sticky pistons in line -- `back` at `(-4, 1,
0)`, `front` at `(-3, 1, 0)` -- moving the pair two cells, a double
extender; over and under the honey's two resting cells stand the four
anchors, which honey cannot drag. The doorway is `DOORWAY`, `(0..2, 0..2,
0)`; the lever, `LEVER`, hangs on the west face of `SWITCH`, `(-6, 1, 2)`,
and a ground bus of dust feeds every line from it: the top line up a climb
of dust and a repeater of delay 1, the bottom pistons through a cellar bus
and repeaters of delay 1, the east piston down a step of dust, the back
piston through a repeater of delay 4, and the anchor under the cell the
front piston is pushed to through a repeater of delay 2; an observer at
`(-4, 1, 1)` watching the back piston feeds the block behind the front
piston's home, `PULSE`, through one dust. 113 blocks -- 50 casing, 32 dust,
9 sticky pistons, 8 leaves, 6 repeaters, 4 anchors, a lever, an observer,
the honey and the glass tile -- 13 across by 9 up by 5 out.

**The arithmetic** (`PistonDoor3.arithmetic()`, ticks; held only for
repeater delays `0 < rows < front < back`, and run only at the rule's own
1, 2 and 4):

| shutting, from the pull | opening, from the push back |
| --- | --- |
| 2: the top and bottom rows and the east piston go out | 2: the rows go back, so the cells beside the honey are air |
| 4: the anchor under the front piston's forward cell is powered | 4: the front piston goes back, pulling the honey and the center leaf one cell |
| 8: the back piston goes out, pushing the front piston, the honey and the leaf | 8: the back piston goes back, pulling the front piston home |
| 10: the front piston lands beside its powered anchor; 11: it goes out | 10: the observer's pulse reaches `PULSE` as the front piston lands; 11: it goes out into the empty cell |
| 13: the honey in the west middle doorway cell, the leaf in the center | 12: the pulse ends and it goes back; 14: the honey and the leaf home |

A piston's block event runs in the tick it is powered after a scheduled
tick or another block event (`ServerLevel.runBlockEvents` runs its queue
until it is empty), and the next tick after a lever or a moving piston
setting its block down, a block entity's tick, which runs after the tick's
block events; a stroke sets its block down 2 ticks after it starts.

**Volume.** The doorway, `sweep`; the nine cells before it and the nine
behind it, `access`; and twelve cells `clear` (`CLEAR`): before and behind
the honey's line, where honey would drag a block from, and the eight where
a conductor would cut a dust's climb or step, found by standing stone in
every empty cell of the box grown by one and reading each dust's shape
again. One port, `switch`, worked from `STAND`, `(-8, -1, 2)`; one net,
`switch`, lever to all nine pistons (`PISTONS`), not judged by the writer:
another piston of the machine's may travel as the circuit settles, and the
front piston's second feed is an observer's pulse. **No strokes**: a
`Stroke` is one piston's extension from the rule's rest and its return, and
the front piston's second travel starts where its first ended, so none is
declared, the scenario takes no snapshot after a `Still`, gate 8 compares
nothing of it, check 13 names its pistons not judged, and `verify` reads
the door as its rule only open -- found shut, it is off its rule, by name.
Its scenario, `toggle`: rest, a wake; the lever pulled; still within 80
ticks (`closed`), the honey in `(0, 1, 0)`, the leaf block in the other
eight doorway cells, every row piston and the back one extended and a
sticky piston extended at `(-2, 1, 0)`; the lever pushed back; still within
100 (`opened`), the nine cells air and every leaf and the honey home; every
cell as at rest. **The twin** is the front piston not sticky: shut, it is
the door; opened, the honey and the center leaf stay in the doorway. No
stroke is declared, so no static check refuses it; the game fails it.
`passage` walks the doorway's three columns from `NEAR`, `(1, -1, -2)`, to
`FAR`, `(1, -1, 2)`: at rest, there and back with no jump; shut -- laid by
`shut()`, the nine doorway cells full -- not at all. Positional and chiral.

The game answered on 2026-11-30 (`python tools/probe_machines.py --version
26.3 --family doors3`): `closed` 13 and `opened` 14, 2,720 copies of 2,720
in all eight turns, wake 0, one trace a turn; the twin failing in every
copy; no gate-8 line, since nothing is declared to replay. **What it is
honest about**: open at rest, and the lever shuts it; a honey block is one
of the nine; it stands in a frame of its own, with a cellar under the far
side of the doorway and a mechanism eight blocks wide on its west; its walk
answers for the doorway's three columns alone; it ran standing free and,
in the design's development run, set into flat stone, unlined, and a
hillside against its upper works has not been run.

#### `CombinationLock`

One tumbler: a dial frame on the front, a key frame on the back, and a
lamp lit where the two stand at the same turn. `CombinationLock(dial=0,
key=0, *, casing)`: each frame's eighth turns, 0 to 7 (`TURNS`), its own
`ItemRotation`, each frame holding one `stock.FRAMED`; the twenty-one
casing cells, role `line`, a plain conductor that no comparator reads an
analog signal of -- a respawn anchor is refused, since a comparator reads
that ahead of a frame behind it. A comparator reads each frame through a
block, `a = dial + 1` and `b = key + 1`; two comparators in subtract mode
face one block `X`, `(0, 1, 0)`, from either side, at `max(a - b, 0)` and
`max(b - a, 0)`, each fed the other frame's signal at its side by
comparators relaying it halfway round `X`, so `X` is powered unless the two
are equal, and a torch on it, `TORCH`, lights the lamp over it, `LAMP`,
only then. Every comparator stands on casing at `up=0`, at eye level `up=1`:

| cells | part |
| --- | --- |
| `(0, 1, 0)` `X`; `(0, 2, 0)`; `(0, 3, 0)` | casing; a torch on it; the lamp |
| `(0, 1, -5)` `DIAL`; `(0, 1, -4)`; `(0, 1, -3)`; `(0, 1, -2)` | the dial, hung on the block south of it; casing; a comparator toward south, at `a`; casing |
| `(0, 1, 5)` `KEY`; `(0, 1, 4)`; `(0, 1, 3)`; `(0, 1, 2)` | the key, hung on the block north of it; casing; a comparator toward north, at `b`; casing |
| `(0, 1, -1)`; `(0, 1, 1)` | a comparator toward south, subtract; a comparator toward north, subtract |
| `(-1, 1, -2)`, `(-2, 1, -2)`, `(-2, 1, -1)`, `(-2, 1, 0)`, `(-2, 1, 1)`, `(-1, 1, 1)` | `a`'s way round the west: relays, a casing corner each end |
| `(1, 1, 2)`, `(2, 1, 2)`, `(2, 1, 1)`, `(2, 1, 0)`, `(2, 1, -1)`, `(1, 1, -1)` | `b`'s way round the east, the same |

Thirty-five blocks and two frames in a 5 x 4 x 11 box: twelve comparators,
twenty-one casing cells, a torch and a lamp. Ports: `dial` and `key`
(hand), at each frame's cell, worked from `DIAL_STAND`, `(0, -1, -6)`, and
`KEY_STAND`, `(0, -1, 6)`; and `out` (`power_out`), the lamp's cell. No net
and no volume. The rule computes the rest -- the two readers and the eight
relays powered at `a` or `b`, the subtracting two at their differences,
torch and lamp lit where `dial == key` -- and writes every comparator's
`OutputSignal` with it (`outputs`). **No dust**: no hash order reaches it,
one copy an execution, and a verdict covers every site.

**Proven as a truth table.** No bench step turns an item frame, so each
(dial, key) pair is a layout of its own, and `cases()` gives `PAIRS`,
seventeen: the equal pairs at 0, 3 and 7, scenario `opens`, and the
fourteen adjacent pairs both ways, scenario `refuses`; each is
`Snapshot("rest")`, a `Wake()`, `Wait(30)`, the lamp and the torch expected
lit or dark, and every cell as at rest -- a wake of no change saying that
every stored comparator output is the one the game works out. **The twin**
is the last relay of `a`'s way, `TWIN_RELAY`, `(-1, 1, 1)`, turned round
and written at its own rest, the rest downstream as the game leaves it: it
wakes still, so no static check refuses it, and it fails `opens` at (0, 0).
`cases()` is `combination_lock_d<dial>_k<key>` for each pair and
`combination_lock_twin`.

The game answered on 2026-11-30 (`python tools/probe_machines.py --version
26.3 --family locks`): all 136 rule cases passed, 10 copies of 10 each,
wake 0, the lamp lit at the three equal pairs and dark at the fourteen
others in all eight turns; the twin failed `opens` in every copy of every
turn. **What it is honest about**: one tumbler, eight combinations; a lamp
and a power port, not a door; no try lever, the lamp following the frames,
about 14 ticks behind by the arithmetic -- six comparators and a torch --
which no run shows, since no step turns a frame. Written at (0, 0) it
stands lit: the owner sets the code in play by turning the key, then the
dial, and `verify` then names the turned frames. A pair outside the
seventeen, or another casing, is another layout, `static`, and refused at
every `proof=` until the game runs it.

**Worked in place.** `tools/bench_machine.py --make-doors DIR` writes the
iron hatch of width 1, the hidden door, the 3x3 door and the lock at (0, 0)
by `Builder.machine` into a copy of `fixtures/v26_4/`, the two piston
doors at interior sites, and prints the `--seeded` command that works them
there in the game's test server. Its run on 2026-11-30, over a copy of
`fixtures/modern/` (`fixtures/machines/seeded/doors.json`), read the hatch
open and powered in its lever's tick and shut in the tick of the second
use, the hidden door and the 3x3 door shut at their `closed` and open at
their `opened`, each box as at first, and the lock's lamp and torch lit;
made again over a copy of `fixtures/v26_4/` on 2026-12-10, the file
differs only in the entity UUIDs a paste mints fresh. The lock stands there
as written: no seeded step makes a comparator read a frame again, so a
wrong key would read lit as well, and that the lock reads its key is
`locks.json`'s alone.

### Smelter and farms: the core set's third group

Three rules, three families, each vendored by its own run on 2026-12-01,
after `--all` had run the fourteen committed families again under the
driver the group's growth step changed: `SmelterArray`
(`machines/smelters.py`, family `smelters`,
`fixtures/machines/smelters.json`), the catalog's "auto-smelters";
`CaneFarm` (`machines/canes.py`, family `canes`,
`fixtures/machines/canes.json`), its "sugar cane, bamboo", for sugar cane;
and `GourdFarm` (`machines/gourds.py`, family `gourds`,
`fixtures/machines/gourds.json`), its "melon, pumpkin". The 26.4 rerun of
2026-12-10 vendored all three again, every verdict and measure as at 26.3;
the dated runs below are 26.3's. Each is a value in
`ItemSorter`'s mold -- `circuit()`, `twin()`, `scenarios()`, `cases()`,
`at(x, y, z)`, `turned(frame)`, `describe()` and `measures()` -- the
array's and the gourd farm's `describe(frame=None)` naming the compass
side the chest stands at only when given the frame they are placed by, and
the array's `measures(frame=None)` taking one too, since its hop is the
frame's -- immutable and hashable, a copy the value
itself and a pickle rebuilt through its constructor. Each is **built as a
tiling**, a row of `count` copies of one unit between a head and a tail
(`Tiles`, above): `UNITS`, `(1, 2, 3)`, are the counts the catalog samples
and the game ran, any other count is accepted (the array's up to
`SmelterArray.MOST`, 25), and a count the game did not run is `tiled` by
the tiled path. Each is designed facing south, local `(across, up, out)`,
`up=0` the feet cell, and **stands on the ground as it is**: none writes
at `up=-1`, and each chest stands at feet level. The casing is always
named -- an id, a `BlockState` or `(name, properties)`, kept as its
canonical state less what a block update derives -- and a `Mix`, a
`Material`, `FROM_PALETTE` or None for it is a `TypeError`; every sample
is on `minecraft:stone`, and another casing is `static`, refused by the
default `proof=` until `tools/bench_machine.py --record` runs it. The mud,
the farmland, the water and the lamps are the mechanism's, class
constants and never materials; a farm's `wall` is `minecraft:glass`
unless named. None has a cross-run.

```python
from heaton_voxel.craft.build.machines import CaneFarm, GourdFarm, SmelterArray

SmelterArray(3, casing="minecraft:stone")            # ore="minecraft:raw_iron"
CaneFarm(3, casing="minecraft:stone")                # wall="minecraft:glass"
GourdFarm(3, gourd="pumpkin", casing="minecraft:stone")
GourdFarm(3, gourd="melon", casing="minecraft:stone")
```

**What the static checks judge, and what they do not.** None declares a
net: the array's path from a hopper to its chest runs through a container
whose slots go by face, where the static model's item routes stop, and
each farm's signal is an observer's pulse, which the model does not
follow. None declares a stroke: a farm's piston is given a 2-tick pulse,
goes out and comes back, and leaves no still pose with its arm out, so
check 13 names each farm piston not judged, as it does the 3x3 door's.
So the two farms are written at `run`, `equivalent` or `tiled` only, and
`proof="static"` refuses each, saying that with no declared net what
reaches what is not judged. The array is otherwise: it holds no signal
source and no `power_in` port, so it has no net to declare, and the
static checks refuse nothing of it for that. In a casing the game did not
run, it is refused by the default `proof=`, and written at
`proof="static"`, its result naming among what it did not judge where
items go outside its declared item nets -- the route from each furnace to
the chest. The two farms hold dust and
pistons, so their verdicts cover the 256 hash classes and 16 seamed
residues they ran at, and a site at any other residue is `static`, the
refusal naming the shifts onto an interior one; a longer row is seamed
more often. The array holds neither: one copy an execution, and a verdict
covers every site.

**A farm draws on the level's random.** Each farm scenario grows its
plants by `Grow`, so each farm case is judged on its assertions alone
(`probe_machines.deterministic_required`), its copies' traces differing
where the plants grew at their own pace: each passing record keeps a
spread of when each step held, and no trace, and gate 5 holds its verdict and never
its trace ("Setting the clock in a scenario", above). The gourd farm's
twin is the one failing case so far whose copies left more traces than
`probe_machines.CHANCE_GROUPS`, ten -- 721 to 821 a frame of 2,720 in
the committed run (673 to 809 in the family's first),
every one failing at `cut0_0` -- so its record keeps only the traces its
listed failures were met in; kept whole, they made the first `gourds.json`
72.6 MB, 65.2 MB of it traces that said only when a stem happened to
fruit, and the family was run again (`tools/README.md`).

**Growth, and a second write.** Each farm names what may grow in it
(`Circuit.grows`): a cane over each column's first, a fruit in each stem's
sweep, the attached stem in each stem's cell. The writer leaves each such
cell holding what grows there as it stands, before `dig=` is asked, so a
farm written again over itself -- `dig=True`, as every example passes --
keeps its harvest; `verify` and `finish()` read the farm as in play, and
check 13 lets its pistons cut what grows ("The checks", above). What a
later earthwork does is another matter: mud is natural ground, and cane,
a pumpkin and a melon are vegetation, so a later session's `grade` or
`clear_vegetation` over a farm takes them without `overwrite=`, which
each farm's `describe()` says -- and the casing too, wherever it is
natural ground, as stone is, which the circuit's own `describe()` names.

**The examples** are `examples/smelter_array.py`, `examples/cane_farm.py`
and `examples/gourd_farm.py` ("The example", under the writer, above),
each `lamp_switch.lay`'s with a `use()` line. Each `use()` says what is by
hand and what is not: nothing is planted by hand, the harvest is taken
from the chest, and the array is fed and fueled at each furnace's own two
hoppers. `tests/test_group3_examples.py` holds each on the suite's scene:
a dry run, a write read back from disk, a refusal in the writer's words,
the `use()` line, each at four units ending `proof: tiled, 26.4`, and each
farm written a second time over itself with a cane and a fruit grown in
it first, both left standing.

#### `SmelterArray`

A row of furnaces, each fed at its own two hoppers, whose output one line
of hoppers carries to a chest. `SmelterArray(count, *, casing,
ore="minecraft:raw_iron")`: `count` 1 to 25; `casing` the block under each
fuel hopper, role `course`; `ore` what the owner is told to feed it, one of
`stock.SMELTS` -- raw iron, raw gold or raw copper, each smelted into its
ingot by a recipe of the jar's with a `cookingtime` of 200 -- and anything
else refused naming the three, since **a furnace takes any item into what
it smelts, and one it cannot smelt stays there and stops it**, and the
library holds no recipe table. `ore` is the value's and `describe()`'s,
never the layout's: the array is the same blocks whatever it is fed. Unit
`k` stands at across `k`, `n` the count:

| cells | part |
| --- | --- |
| `(k, 0, 0)` | a hopper into east: the collecting line, pulling from the furnace over it |
| `(k, 1, 0)` | a furnace, its front south, unlit and empty |
| `(k, 2, 0)` | a hopper into down: what it smelts |
| `(k, 1, -1)` | a hopper into south: its fuel, into the furnace's back |
| `(k, 0, -1)` | casing under the fuel hopper (`course`) |
| tail `(n, 0, 0)` | a chest, its front south, empty |

`5n + 1` blocks, nothing held in any block entity. Volume, `access`, over
the two hoppers each unit is fed at, before its furnace and collecting
hopper, and over and before the chest; ports `ore[k]` and `fuel[k]`
(`item_in`) and `out`, the chest, from `(n, -1, 1)`. Tiles: step `(1, 0,
0)`, the tail the chest and the two cells it keeps clear. **A furnace is
no race** (`scenario.ticker_ordered`, above): each of its three hoppers
reaches slots no other does, so for the ore and the coal it is fed the
order of their tickers moves the tick an item moves on, by one, and never
where it goes. Its scenario, `smelt`:
`Snapshot("rest")`, a `Wake()`, `Unchanged("rest")`; for each unit one
`stock.FUEL` into its fuel hopper and three of the `k mod 3`-th ore of
`stock.SMELTS` into its ore hopper, so three units hold all three recipes
to the game; the chest holding one item (`first`) and then all `3n`
(`all`); 1,700 ticks for the coal to burn out; then three of each ingot in
the chest and nothing else, every hopper and furnace empty, and every
state as at rest. **The twin** turns unit 0's ore hopper west, into
nothing: no static check refuses it, and the game fails it. `cases()` is
`smelter_array_<n>` and `smelter_array_1_twin`.

`measures(frame)` is the bytecode's arithmetic: `first` 210 at every count
and in every frame, and `all` `610 + h (n - 1)`, the hop `h` 7 where the
turned line's next collecting hopper comes first in `(y, x, z)` order, the
order a placed structure ticks its block entities in, and 8 where it comes
last. The game answered on 2026-12-01 (`python tools/probe_machines.py
--version 26.3 --family smelters`): every rule case 10 copies of 10, wake
0, one trace a frame; `first` 210 in every frame and count, with raw iron,
raw gold and raw copper smelted; `all` 610 at one unit, 617 or 618 at two
and 624 or 626 at three, 618 and 626 facing south or west unmirrored and
north or east mirrored, 617 and 624 in the other four, each as the
arithmetic says; the twin failed in every copy. **What it is honest
about**: each furnace is fed by hand at its own two hoppers, since hoppers
do not split a stream and the usual splitter, a hopper cart on rails, is
no part; one coal smelts eight, and a furnace left lit with nothing to
smelt burns its fuel for nothing; the chest is single, 27 stacks, and
once full the line backs up and the furnaces stop; the line carries one
item every 8 ticks, 25 in the 200 a furnace takes, and every ingot crosses
its last hopper, so the rule lays 25 furnaces at most -- past that a tick
model of the line (a model, not a run) puts `all` later than the
arithmetic from 26 units in the four frames of 8 and 28 in the four of 7.

#### `CaneFarm`

A row of sugar cane columns, each cut by its own piston as it grows three
high, the harvest carried by hoppers to a chest. `CaneFarm(count, *,
casing, wall="minecraft:glass")`: `count` 1 or more; `casing` every casing
cell, a conductor whose collision closes every face, which plays `line`
and `course` and raises no bubble column in the water over it (magma and
soul sand refused, by the game's two bubble-column tags); `wall` the
glass the columns are closed and capped with, which must not conduct.
Each column's first cane stands on mud with a still water source beside
the mud (`Part.water`), and the writer lays it: **nothing is planted by
hand**. An observer watches the column's third cell; when a cane grows
into it, its pulse runs through one dust into the block beside the
piston at the second cell, which pushes its arm through the cane: the
second breaks, the third follows a tick later, the first stays and grows
again. The canes fall onto the mud, and the hopper under it, which picks
up what lies over mud (14/16 high, no full collision), hands them along
the row to the chest. Columns stand at out `k` for `k` in `-1 .. n`, the
units `0 .. n-1` and two **buffers**, `-1` and `n`, empty columns of mud
over a hopper with no cane and no piston, between end walls at `-2` and
`n + 1`: `16n + 37` blocks, four across, six high. A cane popped in the
arm's path is squeezed against the wall beyond it, and with an open cell
beside it along the row it slips there and falls to the mud; with a wall
on both sides its box can overlap that wall, it has no side to leave by,
and it rises through the cap. The buffers give every cane cell an open
cell on both sides. **A lamp**, glowstone, stands over each column's
water and under its piston, giving each first cane cell block light 14:
mud is a spawn floor, and with no light a monster spawns in any column by
night and all day under a roof; `spawnable` lists no cell of the farm's
claim with the lamps. Tiles: step `(0, 0, 1)`, the unit column 0, the
tail the far buffer, the end wall and the chest. Positional.

Two scenarios: `harvest`, at every count -- `Grow` over every unit's three
cane cells for 40 ticks, column 0's third cell holding cane within 36
(`grown`, read on column 0 alone, since a windowed step is one step a
tick and a fourth column's reading would come after the cut), the chest
holding `2n` (`first_harvest`), every second cell air and every first
cell cane, then the same again to `4n` (`second_harvest`) with nothing
replanted, nothing loose in the box grown by one at the end, and the chest
holding `4n` and nothing else; and `staggered`, at two columns and three --
column 0 grown 8 ticks ahead, so its harvest fires the row while the
others stand two high, as random growth does nearly every time in play,
and the chest holding `n + 1`. **The twin** turns every observer to watch
west, away from its cane: nothing is cut. `cases()` is `cane_farm_<n>`
and `cane_farm_1_twin`. The game answered on 2026-12-01 (`python
tools/probe_machines.py --version 26.3 --family canes`): every rule case,
`harvest` at 1, 2 and 3 and `staggered` at 2 and 3, 2,720 copies of 2,720
in all eight turns, at every class and residue, wake 0, `grown` 31 in
`harvest` and 24 in `staggered` in every copy, the first harvest in the
chest 61 to 84 ticks after its `Grow` at one column, 76 to 103 at two and
91 to 119 at three; the twin failed in every copy. **What it is honest
about**: one cane a column; the dust behind the observers is one line, so
a cane grown in one column fires every piston within 15 dust of it,
cutting its neighbors at two high, and they yield one each; a row longer
than three is `tiled`; bamboo is `BambooFarm`'s ("Music, fireworks and
bamboo", below); the farm is six high and the
cane shows through its wall; break a column's first cane or its mud and
that column grows nothing until a cane is planted there by hand.

#### `GourdFarm`

A row of stems, each on moist farmland with one side open to its fruit,
an observer on each stem and a piston beyond each fruit, over a line of
hoppers into a chest. `GourdFarm(count, *, gourd, casing,
wall="minecraft:glass")`: `count` 1 or more; `gourd` `"pumpkin"` or
`"melon"`; `casing` every casing cell, a conductor whose collision is a
whole block, which plays `line` and `course`; `wall` the glass beside each
fruit and over the chest, which must not conduct or stop light. Unit `k`
stands at across `3k`: a stem at `age` 7 on `farmland[moisture=7]` beside
a still water source (`Part.water`), its one open side east over **mud**,
a piston beyond the fruit cell pushing west, an observer over the stem
watching down, a block over it powering two dust to the block over the
piston, and three hoppers under the farmland, the mud and the piston's
block, east into a chest at `3n`: `27n + 6` blocks, five high. On a random
tick the stem sets its fruit on the mud and becomes the attached stem
facing it; the observer sees that change, the piston breaks the fruit, and
what it drops is pushed toward the stem's cell, the only side of the
fruit cell that is no whole block, onto the mud or the farmland, a hopper
under each (farmland is 15/16 high). The stem, its fruit gone, is the stem
at `age` 7 again at its next update from that side, and grows again. **The
observer watches the stem**, not the fruit: the arm passes through the
fruit cell, and an observer there would see it come and go and fire
without end (`ObserverBlock.updateShape`, read and not run); the stem's
cell changes twice a fruit and never for the arm. **The fruit grows over
mud, never farmland**: farmland under a solid block that the game's
`maintains_farmland` does not name turns to dirt a tick later, and a
pumpkin or a melon is no such block, while mud is in the fruit tag and no
farmland. **The wiring stops at the next unit**: the block over the
observer powers the dust east of it, and the second dust points into the
next unit's block, which takes weak power and passes none on, so a fruit
fires its own piston and its west neighbor's and no further. **Light**: a
stem grows at raw brightness 9 or more (`getRawBrightness(pos, 0)`, the
sky counting at night), which reaches it through the two glass cells
beside its fruit, open above; **a lamp**, glowstone beside each stem,
gives it 14 and its fruit cell 13 under a roof and keeps the farm free of
spawns, mud being a spawn floor. One shell: no casing over the glass,
which would shut the sky out. Tiles: step `(3, 0, 0)`, the tail the chest,
the two blocks over it and the two cells before it that it keeps clear.
Positional.

Its scenario, `harvest`, two rounds; in each, for each unit in turn, a
`Grow` over its farmland and stem for up to 600 ticks, **until** the stem
holds its attached stem (`fruited<k>_<r>`), then the stem at `age` 7
again within 640 (`cut<k>_<r>`); for pumpkin the chest holding `n (r +
1)` (`collected_<r>`), and for melon a wait long enough for seven slices a
fruit to reach the chest; then each fruit cell air and each farmland
farmland at `moisture` 7. At the end every hopper is empty and nothing
lies loose in the box grown by one, and a pumpkin farm's chest holds `2n`
in all. **The growth stops when the stem has fruited**: ticked without a
stop, a stem fruits again within ticks over what the last fruit dropped,
which is then inside a whole block with no side to leave by and rises out
of the farm; in play a stem fruits about once in half an hour and the
hoppers are done in a second. **The twin** turns every observer to watch
up: no fruit is ever cut, and every copy fails at `cut0_0`. `cases()` is
`gourd_farm_<pumpkin|melon>_<n>` and `gourd_farm_pumpkin_1_twin`. The game
answered on 2026-12-01 (`python tools/probe_machines.py --version 26.3
--family gourds`): pumpkin and melon at 1, 2 and 3, 2,720 copies of 2,720
in all eight turns, at every class and residue, wake 0, every stem
fruiting within 401 ticks of its `Grow` and every pumpkin in its chest;
the twin failed in every copy. **What a melon farm's verdict says**: each
fruit grew and was cut, no item lies within a cell of the farm at the end
and every hopper is empty, so what the fruit dropped is in the chest or
left the farm by more than a cell, and in no pumpkin copy, where the count
is exact, did one leave at all. The slices are not counted: a melon drops
3 to 7, and a count on its way up cannot be asked of copies that grow at
their own pace ("Growth in the bench", above). **What it is honest
about**: a melon farm's slices are not counted; one fruit side a stem,
three blocks a unit; a row longer than three is `tiled`; a broken stem is
replanted by hand, and farmland a body lands on is dirt; at a very high
`random_tick_speed` a stem can fruit again over an item not yet collected
and lose it; a later earthwork takes the mud and the fruit. The vendored
runs stood under open sky, so they do not tell a farm with the lamp from
one without; two development runs of a farm shut off from the sky fruited
in every copy with the lamp and in none with stone in its place, and the
lamp is held by `simulate_block_light` over the rule.

**Worked in place.** `tools/bench_machine.py --make-farms DIR` writes the
array of three units, the cane farm of three columns and the pumpkin farm
of one unit by `Builder.machine` into a copy of `fixtures/v26_4/`, the
two farms at interior sites, and prints the `--seeded` command that feeds
and grows them there in the game's test server. Its run on 2026-12-01,
over a copy of `fixtures/modern/` (`fixtures/machines/seeded/farms.json`,
eight reads of the three boxes, made again over `fixtures/v26_4/` on
2026-12-10 byte for byte),
found the array's chest holding its first ingot at its vendored `first`
and all nine at its `all`, three of each ingot, every hopper and furnace
empty and every furnace unlit; the cane farm three high at its vendored
`grown` and cut, its canes in the chest, twice, nothing replanted; and the
pumpkin farm's stem grown until it attached, the fruit cut and in the
chest, the farmland moist.

---

### Flying machine and display: the core set's fourth group

Two rules, two families, each vendored by its own run: `FlyingMachine`
(`machines/flying.py`, family `flyers`, `fixtures/machines/flyers.json`),
the catalog's "slime and honey flying machines", by `python
tools/probe_machines.py --version 26.3 --family flyers` on 2026-12-01; and
`SevenSegment` (`machines/displays.py`, family `displays`,
`fixtures/machines/displays.json`), its "7-segment displays", by `--family
displays`, which finished on 2026-12-02. No driver step was added, so
neither run wrote any family before them: both left the seventeen
committed families byte for byte. The 26.4 rerun of 2026-12-10 vendored
both again, every verdict and measure as at 26.3, gate 8 replaying the
same 304 flights; the dated runs below are 26.3's. Each is a value in
`ItemSorter`'s mold
-- `circuit()`, `twin()`, `scenarios()`, `cases()`, `at(x, y, z)`,
`turned(frame)` and `describe()` -- immutable and hashable, a copy the
value itself and a pickle rebuilt through its constructor; the flying
machine's `describe(frame=None)` names the compass heading only when given
the frame it is placed by, and its `measures()` is `{"trip":
arithmetic()}`.

```python
from heaton_voxel.craft.build.machines import FlyingMachine, SevenSegment

FlyingMachine(8)                                   # heading="level", sticky="slime"
FlyingMachine(6, heading="up", sticky="honey")     # rests low, flies up
FlyingMachine(6, heading="down")                   # the same layout resting high
SevenSegment(casing="minecraft:stone")
```

**The flying machine moves itself, so it is destructive.** It declares
flights (`Circuit.flights`, above), and a circuit that declares a flight
is `destructive`: `Builder.machine` refuses it without
`allow_destruction=True` and refuses it from a Builder no worksite made
(check 2). `examples/flying_machine.py` passes the flag through
`lamp_switch.lay`, whose session is a worksite's. Nothing rides it and
nothing is hung on it: it carries its own eight blocks.

**What the static checks judge, and what they do not.** The flying
machine declares no net: what carries its signal is an observer's pulse as
each half lands, which the static model does not follow. So it is written
at `run` or `tiled` only, and `proof="static"` refuses it -- besides its
net, what starts each travel is always named not judged (check 13), a
fault below `run`, `equivalent` or `tiled`. Its motion the writer judges
whatever the proof: each flight replayed by `motion.flight` out and back
from rest over the plan laid on the world (check 13, above). The display
holds nothing the static model does not judge -- levers, dust, torches,
repeaters at delay 1, lamps and casing -- so its truth table is held with
no game, and in a casing the game did not run it is `static` and written
at `proof="static"`, since the static checks judge every cell of it; on
stone it is written at `run`. Both hold dust or pistons, so their verdicts
cover the 256 hash classes and 16 seamed residues they ran at, and a site
at any other residue is `static`, the refusal naming the shifts onto an
interior one.

**The examples** are `examples/flying_machine.py` and
`examples/seven_segment.py` ("The example", under the writer, above),
each `lamp_switch.lay`'s with a `use()` line. `flying_machine.py <world>
--at X Z [--y Y] [--distance N] [--heading level|up|down] [--sticky
slime|honey] [--facing F] [--mirrored] [--name NAME] [--write]` lays a
flyer of distance 8 by default, name `flying-machine`, its first line
saying the compass heading it flies, its `use()` line which lever starts
it and which sends it back, by their world cells, that an upright
machine's top lever has no stand and is reached from the air or by the
owner's own way up, clear of the cells the machine keeps -- resting high,
that lever is the launch lever -- and to keep its corridor empty, with what
a block left there does; then each chunk border its flight crosses. At
distance 8 it ends `proof: tiled, 26.4`. `seven_segment.py <world> --at
X Z [--y Y] [--casing BLOCK] [--facing F] [--mirrored] [--name NAME]
[--write]`, name `seven-segment`, says where each lever is and the value
it stands for, where the lamps are, that codes 10 to 15 show 2 to 7, and
that a segment may blink for a fraction of a second while a lever changes.
`tests/test_group4_examples.py` holds each on the suite's 26.4 scene: a
dry run, a write read back from disk, a refusal in the writer's words (a
block in the flyer's corridor; a seamed site), the `use()` lines, and the
flying machine at distance 3 (`run`) and 8 (`tiled`), level and up.

**In place.** `fixtures/machines/seeded/flyers.json` is the game's own
read-back of a world `Builder.machine` wrote: a copy of `fixtures/v26_4/`
holding the level flyer of distance 3 in slime, the upright one of
distance 3 in honey and the display on stone, written through a worksite's
`site.builder()` with `allow_destruction=True` for the flyers
(`tools/bench_machine.py --make-flyers`), each flyer sent out and back
twice by its own levers -- the upright one's top lever used where it
hangs -- and read whole at its far dock and at rest at its vendored
measures, and the display set to codes 1, 3, 2, 6, 7, 5, 4, 12, 8 and 0,
its lamps read 20 ticks after each lever, every box at the end as at the
first read (vendored on 2026-12-02 over a copy of `fixtures/modern/`, and
made again over `fixtures/v26_4/` on 2026-12-10 byte for byte;
`tests/test_bench_machine.py`'s `SeededFlyersTests`).

#### `FlyingMachine`

An engine of eight blocks that flies itself `distance` blocks between two
docks of obsidian, a lever at each dock sending it to the other.
`FlyingMachine(distance, *, heading="level", sticky="slime")`:
`distance` the whole blocks flown, 1 or more (`DISTANCES`, `(1, 2, 3)`,
are what the game ran; any other is `tiled`); `heading` one of `HEADINGS`
-- `"level"`, flying out along local east, so its eight frames are the four
compass headings in both hands; `"up"`, resting at the bottom dock and
flying up; `"down"`, the same layout resting at the top dock -- and
`sticky` one of `STICKIES`, `"slime"` or `"honey"`, all four sticky blocks
the same. It has no casing (`casing` is None): the docks are obsidian,
fixed. A `distance` that is no whole number, a bool among them, is a
`TypeError`, one under 1 an `NBTError`; a `heading` or `sticky` that is no
string a `TypeError`, and one not among its choices an `NBTError`.
`upright`, `step` (the local step of its flight `out`), `doorstep`, `rest`
(where the engine rests, `distance` resting high and 0 otherwise) and
`engine(k)` (the local cells of the engine `k` blocks from its bottom or
near dock) say the rest.

**The mechanism** -- the standard two-way engine of observers and sticky
pistons that the Minecraft Wiki's "Tutorial:Flying machines" describes, no
grid of it consulted or copied; ours, from the parts' own code: two
halves, each two sticky blocks in line, a sticky piston beside one and an
observer beside the other, **directly behind that piston**, the halves one
another turned half round so each piston's face lies on the other half's
sticky block. The launch observer sees its lever and pulses into the
trailing half's piston, which pushes the lead half one block and, its
pulse of 2 ticks over before the stroke is, leaves it there. The lead
half's observer lands, pulses into its own piston, which reaches back into
the gap and, its arm having pushed nothing, pulls the trailing half up.
That half's observer lands and the cycle repeats: 10 game ticks a block.
At a stop the lead half's line meets obsidian, the push fails whole, and
the engine stands retracted and whole. The other lever starts the same
cycle the other way; each flip of either lever, on or off, is one leg, and
a lever flipped while the engine stands at the other dock does nothing.
**No sticky block is ever powered**: each observer gives its signal only
to the piston it sits behind.

Level, at rest, local `(across, up, out)` designed facing south, `d` the
distance and `S` the sticky block:

| cell | part |
| --- | --- |
| `(0, 1, 0)` | obsidian, the near stop |
| `(0, 1, 1)` | a lever on the block to its north; port `launch`, stood at `(0, -1, 2)` |
| `(1, 1, 0)`, `(2, 1, 0)` | `S`, `S`: the trailing half |
| `(1, 1, 1)` | an observer watching west |
| `(2, 1, 1)` | a sticky piston pushing east |
| `(3, 1, 0)` | a sticky piston pushing west |
| `(4, 1, 0)` | an observer watching east |
| `(3, 1, 1)`, `(4, 1, 1)` | `S`, `S`: the lead half |
| `(d + 5, 1, 1)` | obsidian, the far stop |
| `(d + 5, 1, 0)` | a lever on the block to its south; port `recall`, stood at `(d + 5, -1, -1)` |

Volume: `flight` at `(x, 1, 0)` and `(x, 1, 1)` for `x` in 5 to `d + 4`,
and `clear` at `(x, 0, 0)`, `(x, 0, 1)`, `(x, 2, 0)`, `(x, 2, 1)`, `(x, 1,
-1)` and `(x, 1, 2)` for `x` in 0 to `d + 5`: every cell a sticky block
passes beside, since a sticky block drags what stands beside it. The
engine flies one clear cell over the floor and writes nothing at `up=0` or
below; its doorstep is `(0, -1, 3)`. Upright, resting low, all at `out=0`:
obsidian at `(0, 0, 0)`, the bottom stop on the floor; a lever on the
block to its west at `(1, 0, 0)`, port `launch`, stood at `(1, -1, 1)`;
`S` at `(0, 1, 0)` and `(0, 2, 0)`, an observer watching down at `(1, 1,
0)`, a sticky piston pushing up at `(1, 2, 0)`, a sticky piston pushing
down at `(0, 3, 0)`, an observer watching up at `(0, 4, 0)`, `S` at `(1,
3, 0)` and `(1, 4, 0)`; obsidian at `(1, d + 5, 0)`, the top stop; **a
redstone lamp at `(0, d + 5, 0)`**, in the cell the top observer watches;
obsidian at `(1, d + 6, 0)`; and a lever on the block to its east, over
the lamp, at `(0, d + 6, 0)`, port `recall`. The volume is the level one
stood on end, the doorstep `(1, -1, 2)`. `heading="down"` is the same
cells with the eight engine blocks `d` higher, its `flight` cells `y` in 1
to `d`, and the ports' names exchanged: `launch` is the top lever.

**The top lever has no stand.** It hangs `d + 6` up with nothing to stand
on, so its port is not walked to (`Port(..., walked=False)`): the writer's
walk leaves it out and its result says so (check 14), and `describe()` and
the example's `use()` line say to reach it from the air or by your own way
up. Resting low it is `recall`; resting high it is `launch`. **Why a
lamp**: a piston reads what would power the cell above it too, so a lever
in the cell the top observer watches would power the piston under that
observer while it is on, and the engine, coming down, would stall: the top
lever lights the lamp, and the observer watches the lamp. A lamp lights at
once and goes dark on a tick scheduled 4 on, so the leg started by pushing
the top lever back is 4 ticks longer.

**Flights**, each cell where its piston stands when its travel is made in
the flight's first cycle: level, `Flight("out", "launch", (((2, 1, 1),
"extend"), ((2, 1, 1), "drop"), ((4, 1, 0), "extend"), ((4, 1, 0),
"retract")), (1, 0, 0), d, carries=<the eight>)` and `Flight("back",
"recall", (((d + 3, 1, 0), "extend"), ((d + 3, 1, 0), "drop"), ((d + 1,
1, 1), "extend"), ((d + 1, 1, 1), "retract")), (-1, 0, 0), d,
after="out")`; upright the same with `(1, 2, 0)` and `(0, 4, 0)`, step
`(0, 1, 0)`, and coming down `(0, d + 3, 0)` and `(1, d + 1, 0)`, step
`(0, -1, 0)`; resting high, `out` is the way down. No strokes and no
nets. **Tiles**: step `(1, 0, 0)` level and `(0, 1, 0)` upright whichever
way it rests, `count` the distance, the unit one slice of corridor -- its
two `flight` cells and six `clear` cells, level at `x = 5`, upright at
`y = 5`, resting high at `y = 1` -- and the tail everything past the last
slice: the far dock, and resting high the engine and the top dock too. No
block entities, at rest or in a pose.

**Its scenario, `trip`**: `Snapshot("rest")`, a `Wake()` and
`Unchanged("rest")`; then two round trips, each out leg a `Use` of the
`launch` lever's cell and a `Still` named `out_1` or `out_2` (within `40 +
12 d` ticks, `60 + 12 d` upright), then eight `Expect`s of the engine's
blocks whole at the far dock and an `Expect` of air in each rest cell the
far pose leaves; each back leg a `Use` of the `recall` lever's cell, a
`Still` named `back_1` or `back_2`, and eight `Expect`s of the engine at
rest; the first round takes `Snapshot("out_1")` and `Snapshot("back_1")`
at once after its `Still`s, the flight poses gate 8 replays the motion
model between (`tools/README.md`); and `Unchanged("rest",
name="restored")`, both levers back off. Each `Still`'s measure is
`arithmetic()`: a leg is still `4 + 10 d` ticks after its lever -- 2 to the
first pulse, 10 a block, 2 for the last pulse against the stop -- and 4
more for the leg the top lever's push back starts, `back_2` resting low
and `out_2` resting high. **The twin** is the same layout with the piston
whose return pulls the trailing half plain -- asked of the level slime
machine at distance 3, the piston at `(3, 1, 0)` -- so the lead half goes
one block and the trailing half is never pulled; `motion.flight` replays
one whole cycle of it and is torn at the first travel of cycle 2, where no
piston stands, so check 13 refuses it. `cases()` is
`flying_machine_<heading>_<sticky>_<distance>` and, for that one sample,
`flying_machine_level_slime_3_twin`.

**The game answered** on 2026-12-01 (`python tools/probe_machines.py
--version 26.3 --family flyers`): the catalog's eighteen samples -- every
heading in both sticky blocks at distances 1, 2 and 3 -- and the twin, in
all eight turns and hands, 152 cases at all 256 hash classes and 16 seamed
residues, 2,720 copies a case. Every rule case held in every copy, wake 0,
one trace a case, each `Still` at its arithmetic's tick in every copy (14,
24 and 34 ticks a leg, and 18, 28 and 38 for the leg the top lever's push
back starts); the twin held in none, every copy failing at `out_1`, the
lead half's piston standing where a sticky block should, at tick 31. Gate
8 replayed both flights of every case at its flight poses, `gate 8: 0
travels of 152 cases replayed, 304 flights, 0 still poses with none`.
Every case left one trace across its classes and residues: so far the
engine's behavior does not depend on its site at all.

**What it is honest about.** *Its corridor is kept empty.* A block left in
it is not simply pushed along: in a development run of the design's review
on 2026-12-01 (`--quick`, nothing written), a cobblestone left ahead of the
sticky row, the row the far stop stands in, was pushed to the stop and
stranded the engine one block short of the dock, where neither lever
reaches it, and one left ahead of the observer row was pushed into the far
lever's cell and popped the lever off, 32 of 32 copies in all eight frames
each; the motion model gives the same two answers (`tests/test_motion.py`).
A block beside the corridor, against the slime, is dragged along or stops
it. With a block in its corridor the circuit cannot declare its flight, so
no such case was vendored, and the writer refuses one at check 9. The way
back is the mechanism's answer and was never run: break the block; if the
engine is stranded, place any block in the cell its leading observer
faces, and it goes home; if the lever was popped, breaking the block where
it hung sends the engine home, and the lever goes back on the obsidian.
*Not shown by any run*: an immovable block met short of the dock (the
model says the engine stops there), a movable block pushed further than
one cell or more than one of them, a flight across a chunk the game has
not loaded -- the test server keeps every chunk loaded, so the writer names
each chunk border its flight crosses as not judged -- anything riding it,
and any distance past 3, which is `tiled`. *A long flight along z cannot
always be written*: its class is taken of its whole layout, dock to dock,
so a level flight heading north or south is seamed at a share of sites
that grows with its distance, and from 62 blocks at every site; `proof=
"static"` does not write a flyer, so no shipped verdict serves one ("A
flight at a seamed site", under "Verdict files", above, says the way past
it, which no run has taken). *What a file cannot keep*: its flights travel in
its schematic, and with them `destructive` and check 13, but a circuit of
a flyer's cells that declares no flight -- read off a world by
`Circuit.read`, or built from parts -- is found `run` by its cells and
written with no flag, its pistons named not judged, as any piston machine
read off a world is (read from the code, not run). `describe(frame=None)`
says the rest in words.

#### `SevenSegment`

One digit: four floor levers, `d`, `c`, `b` and `a`, standing for 8, 4, 2
and 1, and seven redstone lamps flat on the floor in the 3 by 5 pattern,
decoded by a fixed network of twenty redstone torches -- four inverters,
nine terms and seven outputs, each torch a NOR of the block it stands or
hangs on. `SevenSegment(*, casing="minecraft:stone")`: `casing` every
casing cell, role `line` -- what the dust lies on, the torches stand and
hang on, and the term and output blocks the torches read -- which must
conduct, a plain block; `FROM_PALETTE`, None, a `Mix`, a `Material` or
anything that is no block a `TypeError`, a block the game lacks
`check_state`'s `IllegalBlock`, and one that cannot play `line`, is no
plain block or does not conduct -- glass -- an `NBTError`. Stone, smooth
stone, stone bricks and planks carry it.

**The netlist** (`displays.TERMS`, `OUTPUTS`): eight rails -- each lever's
line, and its inverse through one torch -- nine terms, each a block read by
two to four rails with a torch on it, and seven outputs, each a block read
by one to three terms (and, for `e`, the rail `A`) with a torch on it,
whose line lights the segment's lamp. `displays.signals(code)` is every
signal of it at a code, worked as boolean logic. **`TABLE`**, the lit
segments by code: 0 `abcdef`, 1 `bc`, 2 `abdeg`, 3 `abcdg`, 4 `bcfg`, 5
`acdfg`, 6 `acdefg`, 7 `abc`, 8 `abcdefg`, 9 `abcdfg`, and **10 to 15 as 2
to 7**, since the decoder does not test the 8 lever where the 4 or the 2
is set. At rest every lever is off and it shows 0.

**The layout** is a literal table in the module (`_DECKS`), which the
rule builds its circuit from: the term field a three-by-three grid of term
blocks found by a search, the nets from the terms to the output blocks by
a negotiated-congestion router over two decks, both scratch tools of the
build; what is committed is the layout they found. The levers stand at
`(0, 0, 0)`, `(2, 0, 0)`, `(4, 0, 0)` and `(6, 0, 0)` (`LEVERS`), each
pulled from the floor block south of it (`STANDS`), the doorstep
`DOORSTEP`, `(3, -1, 2)`; the lamps lie west of them (`LAMPS`), the top
lamp away from the player; the logic stands north. In all 1,165 blocks --
591 casing, 518 dust, 25 repeaters at delay 1, 20 torches, 4 levers and 7
lamps -- in a box 29 across, 8 up and 22 out: past the design's soft
limits of 700 blocks and 24 by 8 by 24, since the term field alone is 13
by 13. Ports `d`, `c`, `b` and `a`, hand; nets `a`, `b`, `c` and `d`, each
a lever and the lamps it alone changes from 0 (`NETS`: `a` the lamps `a`,
`d`, `e` and `f`; `b` `c`, `f` and `g`; `c` `a`, `d`, `e` and `g`; `d`
`g`). No volume, no block entities, no needs. No cross-run and no tiling:
a second digit is the same circuit laid again with its own levers, and
nothing joins them. It gets no `read`.

**What holds the layout before any game** (`tests/test_seven_segment.py`):
for each of the sixteen codes, `redstone.settle` over the circuit alone
with those levers thrown gives the seven lamps as `TABLE` says, nothing
`Unknown` and nothing unjudged; `rest_state` over the circuit as written
is a fixed point, for the rule and its twin; `unreached` over the four nets
is empty; the walk reaches every lever's stand from the doorstep and back;
and it is written at `proof="static"` in all eight frames.

**It may blink.** Segment `f` is dark before and after the flips 1 to 3,
3 to 7 and 11 to 15, and can show lit for a fraction of a second between
them: a term that goes off is 2 ticks ahead of one that comes on through
an inverted rail, and which of two torch ticks due in one game tick runs
first is the order they were scheduled in, the layout's and the site's.
That was found by a timing model of the netlist, every order tried, never
by a run. It is no fault, and no read falls inside it: its scenario,
`count`, waits **`SETTLE`** ticks after each lever -- the layout's longest
path from a lever to a lamp (`LONGEST`, 14 ticks: three torches and four
repeaters), 2 more for a glitch pulse and 4 for a lamp going dark, and
never under 20, so 20 -- and reads all seven lamps at that tick, not
within a window, so a lamp that only passes through its state does not
pass. `count`: `Snapshot("rest")`, a `Wake()`, `Unchanged("rest")`, seven
`Expect`s of code 0; then the sixteen flips of the cyclic Gray path
(`GRAY`), 0, 1, 3, 2, 6, 7, 5, 4, 12, 13, 15, 14, 10, 11, 9, 8, 0, each a
`Use` of the one lever that changes, `Wait(SETTLE)` and seven `Expect`s of
the new code; then `Unchanged("rest", name="restored")`: seventeen reads.
A torch thrown off 8 times in 60 game ticks burns out for 160, and one
flip every 20 ticks turns no torch off more than once a flip, far under
it. **The twin** (`TWIN_BLOCK`) makes segment `g`'s output block glass: its
torch never goes out and `g` is lit at rest, so `unreached` names `g` on
nets `b`, `c` and `d` and check 12 refuses it. `cases()` is
`seven_segment` and `seven_segment_twin`.

**The game answered** in the run of `--family displays` that finished on
2026-12-02 (`python tools/probe_machines.py --version 26.3 --family
displays`): the display on stone and its twin in all eight turns and
hands, 16 cases at all 256 hash classes and 16 seamed residues, 2,720
copies a case. The display held in every copy, wake 0, code 0 at rest and
all sixteen flips read as `TABLE` says, one trace a case; the twin held in
none, failing in every copy at the read at rest, code 0, lamp `g` found lit
at tick 20. **What it is honest about**: codes 10 to 15 show 2 to 7; a
segment may blink while a lever changes; and `describe()` asks a player to
throw one lever at a time and wait a second between throws.

### The rest of the doors: the later track's fifth group

Four rules, four families, each vendored by its own run on 2026-12-09:
`JebDoor` (`machines/flush.py`, family `jebs`,
`fixtures/machines/jebs.json`) and `VaultDoor` (`machines/staged.py`,
family `vaults`, `fixtures/machines/vaults.json`), the catalog's "vault and
Jeb doors, repeater cascade", which names them both; `PaintingDoor`
(`machines/gallery.py`, family `paintings`,
`fixtures/machines/paintings.json`), its "painting door"; and `BookKey`
(`machines/bookkey.py`, family `bookkeys`,
`fixtures/machines/bookkeys.json`), the book half of its "bookshelf door"
and a lectern for the dial of its "combination locks", both rows naming it.
Each by `python tools/probe_machines.py --version 26.3 --family <family>`,
in the order `jebs`, `vaults`, `paintings`, `bookkeys`. No driver step was
added -- a button is pressed, a lever pulled and a painting counted lying
by steps the bench had -- so no run wrote any family before them: each left
the nineteen committed families byte for byte. The 26.4 rerun of
2026-12-10 vendored all four again, every verdict and measure as at 26.3;
the dated runs below are 26.3's. Each is a value in
`ItemSorter`'s mold -- `circuit()`, `twin()`, `scenarios()`, `cases()`,
`at(x, y, z)`, `turned(frame)`, `passage(...)` and `describe()` -- immutable
and hashable, a copy the value itself and a pickle rebuilt through its
constructor. None is exported from `machines`; each is imported from its
module.

```python
from heaton_voxel.craft.build.machines.flush import JebDoor
from heaton_voxel.craft.build.machines.staged import VaultDoor
from heaton_voxel.craft.build.machines.gallery import PaintingDoor
from heaton_voxel.craft.build.machines.bookkey import BookKey

JebDoor(casing="minecraft:stone", leaf="minecraft:smooth_stone")
VaultDoor(2, casing="minecraft:stone", leaf="minecraft:smooth_stone")
PaintingDoor(casing="minecraft:stone")                 # kebab under aztec
PaintingDoor(casing="minecraft:stone", low="bomb", high="plant")
BookKey(casing="minecraft:stone", face="minecraft:bookshelf",
        leaf="minecraft:bookshelf")                    # 15 pages, key page 7
BookKey("lamp", pages=15, key=7, page=6, casing="minecraft:stone",
        face="minecraft:bookshelf")                    # the lock alone, dark
```

**Three new parts carry them** ("Parts, named by what they do", above):
`Part.bulb`, the waxed copper bulb the Jeb door's buttons toggle;
`Part.lectern`, the dial and the key of the book key, each holding a
`Contents.lectern` (`craft.contents`, below); and `Part.painting`, the
painting door's four. The signal model judges the lectern and the waxed
bulb at rest and follows them through a settle (`craft.redstone`, below):
a lectern's reading is the game's float32 arithmetic of its page, and a
bulb's flip, which a rising signal makes, is play, an `Unknown` the settle
carries to all it feeds.

**What the static checks judge, and what they do not.** The Jeb door's net
runs through the bulb's flip, which the model names and does not follow;
the vault door's and the book key door's through pistons that may travel as
the circuit settles. So the three doors are written at `run` only, and
`proof="static"` refuses each as not judged. Each holds dust or pistons, so
its verdicts cover the 256 hash classes and 16 seamed residues it ran at,
and a site at any other residue is `static`, the refusal naming the shifts
onto an interior one. The book key's lamp holds neither: its net the static
checks judge, its seventeen pairs ran one copy an execution, and a verdict
of it covers every site. The painting door holds no redstone at all: what
keeps a painting hung is a static check over the plan laid on the world, so
the sample is `run` and another casing, fan or pair of variants is written
at `proof="static"`.

**The examples** are `examples/jeb_door.py`, `vault_door.py`,
`painting_door.py` and `book_key.py`, each `lamp_switch.lay`'s with a
`use()` line ("The example", under the writer, above), and each door
walking its rule's `passage` over a fresh read of the world with the plan
laid, in the doorway's own column, before it says anything else -- the
book key's lamp has no passage, and walks nothing but the writer's walk to
its dial: open, the walk must
reach the far side and come back with no jump, and shut it must not, jump
or not. `jeb_door.py <world> --at X Z [--y Y] [--facing F] [--mirrored]
[--casing BLOCK] [--leaf BLOCK] [--name NAME] [--write]`, name `jeb-door`,
`--at` the doorway's low west cell; `vault_door.py` the same, name
`vault-door`, `--at` the outer doorway's low west cell; `painting_door.py`
the same less `--leaf`, with `--fan`, `--low` and `--high`, name
`painting-door`, its first line saying `proof="static"` for any layout but
the sample's; and `book_key.py` the same with `--face` and `--lamp`, name
`book-key`, which lays the lock alone, a torch and a lamp on its output, in
the door's frame. It has no `--key` and no `--pages`: the door the game ran
is 15 pages and key page 7, the eighth on the book's own screen, written
open at its key, and the `use()` line says so. Each `use()` line says where
the buttons, the lever or the dial are, what they do and when by the rule's
arithmetic, and what the door is honest about. `tests/test_group5_examples.py`
holds each on the suite's 26.4 scene: a dry run, a write read back from
disk, a refusal in the writer's words, the `use()` lines and the passage.

**In place.** `fixtures/machines/seeded/passages.json` is the game's own
read-back of a world `Builder.machine` wrote: a copy of `fixtures/v26_4/`
holding the Jeb door, the vault door, the painting door, the book key's
door and a book key lamp whose dial stands at a wrong page, each at the
default `proof=` -- the three with dust or pistons at interior sites,
classes 7, 6 and 9 -- then `finish()` and the save (`tools/bench_machine.py
--make-passages`, `passages_world`). The `--seeded` command it prints
(`passages_command`, `passages_steps`) presses the Jeb door's near button
(`--then press`) and reads it shut, presses the far one and reads it open
and its box as at `first`; uses the vault door's lever and reads it at its
vendored `inner_shut`, `outer_shut` and `closed`, uses it again and reads
it at `outer_open` and `inner_open`; leaves the painting door 300 ticks and
reads its box, its four paintings among it, as at `first`; reads the book
key's door open and the lamp dark, each box as at `first`; and every box at
`last` as at `first`. It was vendored on 2026-12-09, over a copy of
`fixtures/modern/`: one launch, the server 4.7 s, 5 boxes over 2 region
files, 22 steps after no puts, every count, block and sameness asked
holding, 243,634 bytes; made again over `fixtures/v26_4/` on 2026-12-10,
it differs only in the entity UUIDs a paste mints fresh, 243,658 bytes
(`tests/test_bench_machine.py`'s `PassagesWorldTests` and
`SeededPassagesTests`). The book key's two reads ask only that the game
keeps what was stored: no seeded step makes a comparator read a lectern
again, so the lamp would read dark at the right page too, and that it
refuses a wrong page rests on `bookkeys.json`. `--then press X Y Z` is new
with it: protocol 1 presses no button at an absolute cell, so a lever, off,
is stood in the button's place, pulled on, pulled off after the button's
hold -- 20 ticks for a stone button, 30 for a wooden one
(`ButtonBlock.ticksToStayPressed`, javap 26.3) -- and the button put back,
which gives the cells round it what a press and its release give them; a
press whose cell an observer watches is refused, since the cell changes
four times where a press changes it twice.

#### `JebDoor`

A flush door two wide and two high across a passage two high, its four
leaves drawn into the floor and the ceiling. `JebDoor(*, casing, leaf)`:
`casing` the passage's floor, ceiling and walls and the blocks the signal
stands on, role `line`, which must conduct; `leaf` the four leaves, role
`leaf`, which the pistons carry. Four sticky pistons, two buried under the
doorway pushing up and two over it pushing down, so neither face shows a
piston, open or shut; a stone button on each side of the door, `near` and
`far`, hand ports, each stood from the floor block two out; and between
them one waxed copper bulb that both buttons' lines reach, read by two
comparators that power the high pistons at once and, through a repeater
each, the low ones. In all 85 blocks -- 52 casing, 4 leaves, 18 dust, 4
sticky pistons, 2 stone buttons, 2 comparators, 2 repeaters and the bulb --
in a box 7 across, 8 up and 5 out; the bulb, the comparators and their dust
stand four blocks west of the passage, from three under its floor to four
over it. One net, `switch`, from both buttons to the four pistons; four
strokes, `high_east`, `high_west`, `low_east` and `low_west`, each a
piston's extension and return.

It withdraws its leaves into the floor and the ceiling, not sideways into a
full-height wall as the community's twelve-piston door does: the door the
catalog names is a mechanism, and this one hides its pistons in a floor and a
ceiling at least two thick. **The bulb is the toggle.** A
button's press raises its line for 20 ticks, and a rising signal flips the
bulb (`CopperBulbBlock.checkAndFlip`, javap 26.3); the button's release, a
falling signal, does nothing to it. So either button shuts the door
from open and opens it from shut, and a press while it moves changes
nothing, since the line is held the whole 20 ticks. **The arithmetic**
(`arithmetic()`): shutting, the bulb lights at the press, the comparators
rise at 2 and the high pistons go out, the high leaves are set down in the
doorway's upper cells at 4 and the low pistons go out, and the low leaves
are set down at 6; opening, the same edges, the doorway's upper cells air
at 2 and its lower cells at 4, the high leaves home at 4 and the low at 6:
`measures` `shut` 6, `opened` 4 and `home` 6. Its scenario, `toggle`,
presses `near` and reads it shut, its leaves in the doorway and its pistons
out, then presses `far` and reads it opened and home, its box at the end as
at the first read.
**The twin** (`twin()`): the low west piston not sticky, which leaves its
leaf in the doorway, and which the motion check refuses.

**The game answered** in `--family jebs` on 2026-12-09: the door and its
twin in all eight turns and hands, 16 cases at all 256 hash classes and 16
seamed residues, 2,720 copies a case. The door held in every copy, wake 0,
`shut` 6, `opened` 4 and `home` 6, one trace a case; the twin in none,
failing in every copy at `opened`, smooth stone found where air was asked;
gate 8 replaying every stroke, `128 travels of 16 cases replayed, 0 still
poses with none`. **What it is honest about**: it is open at rest, since
a piston is written retracted, and the bulb is written unlit; it wants a
passage two high with floor and ceiling at least two thick, and its
mechanism runs four blocks west of the passage, from three under the floor
to four over it; a walk answers for the doorway's west column alone, and
the wall round it is the builder's; and another casing or leaf is `static`
and refused at the default proof.

#### `VaultDoor`

A doorway two leaves deep in a wall three thick, shut and opened in stages
by one lever. `VaultDoor(layers=2, *, casing, leaf)`, two layers the one
count run: `casing` the sill, the vestibule, the posts, the lintels and the
blocks the signal stands on, role `line`; `leaf` the eight leaves, role
`leaf`. Each layer is `PistonDoor`'s geometry: four sticky pistons, two a
side, pushing two leaves each side into a doorway two wide and two high,
open at rest since a piston is written retracted. The outer layer stands
in the wall's north face and the inner in its south face, two blocks
behind, a vestibule between them. One lever, `switch`, a hand port six
blocks west of the doorway, drives both through a cascade of repeaters: a
short way, repeater RA at delay 4, to the inner layer, and a long way,
RB1 at delay 1 and RB2 and RB3 at delay 4, round to the outer layer and on
to the inner one. In all 109 blocks -- 66 casing, 8 leaves, 22 dust, 8
sticky pistons, 4 repeaters and the lever -- in a box 10 across, 5 up and
7 out. One net, `switch`, from the lever to the eight pistons; eight
strokes, `inner_high_left` to `outer_low_right`.

**The stages** (`arithmetic()`): shutting, the inner line rises through the
short way at 2 and the inner leaves are set down at 4; the outer line
rises at 8 and the outer leaves at 10; the long way reaches the inner
line, already up, at 16. Opening, the short way falls at 2 while the long
way holds the inner line up; the outer line falls at 8, the outer doorway
air then and the outer leaves home at 10; the long way falls at 16, the
inner doorway air then and the inner leaves home at 18. So shutting, the
inner layer moves first and the outer after it, and opening, the outer
first and the inner last. Its scenario, `stages`, reads all of it:
`inner_shut` 4, `outer_waits` 4 (the outer layer still open then),
`outer_shut` 10 and `closed` 16; and after the lever is pushed back
`outer_clear` 8, `outer_open` 10, `inner_held` 10 (the inner layer still
shut then), `inner_clear` 16 and `inner_open` 18. **The twin**: RB2, a
repeater of the inner layer's long way, turned round, so the long way
never holds the inner line and the inner layer opens before the outer one,
which no static check refuses and the game fails.

**The game answered** in `--family vaults` on 2026-12-09: the door and its
twin in all eight turns and hands, 16 cases at every class and residue,
2,720 copies a case. The door held in every copy, wake 0, at every
measure above, one trace a case; the twin in none, failing in every copy
at `inner_held`, air found where a leaf was asked, its `closed` and
`inner_open` never met; gate 8 replaying every stroke, `256 travels of 16
cases replayed, 0 still poses with none`. **What it is honest about**: it
is open at rest and the lever shuts it; one lever, on the near side, so
nobody behind the door can work it; its walk answers for the doorway's west
column alone, from two before the door to two behind it, and the wall it
stands in is the builder's; and another casing or leaf is `static` and
refused at the default proof.

#### `PaintingDoor`

A doorway one wide and two high in a wall one thick, hidden by two
paintings one block square on each face, which a walker passes through.
`PaintingDoor(*, casing, fan="minecraft:dead_tube_coral_wall_fan",
low="kebab", high="aztec")`: `casing` the floor, the jambs and the lintel,
role `course`; `fan` one of `gallery.FANS`, the five dead coral wall fans,
by id, the rule setting its `facing` and `waterlogged`; `low` and `high`
the variants of the lower and the upper painting on each face, each one of
`contents.PAINTING_VARIANTS`, the eight one block square -- alban, aztec,
aztec2, bomb, kebab, meditative, plant and wasteland -- by id or bare name,
and in the layout's digest, so another pair is another layout. The two
doorway cells hold the fan, facing east, hung on the west jamb; each face
hangs `low` under `high` on it. In all 34 blocks and 4 paintings in a box
5 across, 4 up and 5 out, the floor reaching two cells round the doorway so
that a painting that leaves its wall drops its item on the rule's own
floor, where the scenario counts it. No ports, no nets, no volume, no
strokes, no block entities: what the door does is its walk.

**What keeps a painting hung** (`HangingEntity.survives`, javap 26.3):
nothing colliding in its own box; every block of its support box -- its
box moved half a block toward the side it hangs on, drawn in by 1e-7, for a
painting one block square the one cell behind it -- `isSolid` or a diode;
and no other hanging entity meeting it, each asked every 100 of its own
ticks. A dead coral wall fan is solid and has no collision, so each
painting hangs on a fan and a body passes through both. The circuit holds
each painting to its fan as it is made, and the writer holds it to the
world it is laid over (`_unhung`, and the frame checks a painting now
shares), so the door is **judged statically**. **Why one block square**: a
structure places a painting with an even side a block off the cell it was
saved at (`StructureTemplate.placeEntities`, `Painting.snapTo`), and the
bench places by structure, so only the variants one block square can have
been run. **Neither positional nor chiral**: no dust and no piston, so one
copy an execution covers every site, and a mirrored frame hangs the fans on
the east jamb, which is the layout the opposite turn lays, so its eight
frames are four layouts. Its scenario, `hung`: a `Wake`, `Wait(210)` --
two of a painting's survival checks and ten ticks to spare -- then
`Lying` of none in the box: `hung` 230.

**The twin** is the same parts with the upper fan a repeater, sending
east, which stands on the lower fan: a diode bears a painting on its side
but stands only on a rigid top (`DiodeBlock.canSurvive`), which a fan has
not, so the game takes the repeater away at its first neighbor update and
the two upper paintings drop at their next check. The writer refuses it at
`proof="static"` by its footing audit. The design's twin, the fans taken
out, is no circuit: a circuit refuses a painting hung on air as it is made.
A fan turned away from its jamb would hang the paintings on nothing too,
once the game took it away, but no static check reads a fan's footing --
`survey.unsupported` judges none -- so the writer would write that one;
the repeater is the one block behind a painting that the circuit takes,
the game drops and the writer refuses.

**The game answered** in `--family paintings` on 2026-12-09: the door and
its twin in all eight turns and hands, 16 cases, 10 copies each, one an
execution, at classes 11, 14, 48, 51, 85, 88, 122, 159, 196 and 233. The
door held in every copy, wake 0, `hung` 230; the twin in none, its wake
taking the repeater away (wake 1) and two paintings lying loose at `hung`
in every copy. Each case holds four paintings, so it is judged on its
assertions alone (`probe_machines.deterministic_required`), and gate 5
holds its trace on a rerun as it holds any other's: a dropped painting's
item is made moving at random, but over the door's floor of five by five
every one comes to rest inside the box its `Lying` step counts -- four
development runs of the family at five repeats that day left one trace a
case, the same in every run, every twin counting both its paintings --
so `probe_machines.trace_by_chance` names no painting. Over the door's
first floor, three by three, two runs of the twin had counted one of the
two in 26 of 80 copies, their traces differing, which is why the floor
grew (`probe_machines._ENTITY_PHASE`). **What it is honest about**: the walk reads blocks
alone, and a painting is an entity and a fan air to it, so that a body
passes through a painting is the community's door and the owner's hand
test; a painting comes down to a hand, an arrow or an explosion, and
nothing puts it back; and the doorway shows from the side.

#### `BookKey`

A hidden door that stands open only while a lectern's book is open at its
key page: `HiddenDoor`'s door shut by `CombinationLock`'s comparator core,
a lectern standing where each of the lock's frames hung. `BookKey(opens=
"door", *, pages=15, key=7, page=None, casing, face, leaf=None)`: `opens`
`"door"` or `"lamp"`; `pages`, the book's, 2 to 15 -- two pages to have a
wrong one, and from 16 on two pages read alike; `key`, the key lectern's
page, counted from 0; `page`, the dial's, the key's unless named; `casing`
the lock, its floor and the sill, role `line`; `face` the wall face the
dial is read through, a conductor, role `course`; `leaf` the door's two
leaves, role `leaf`, and None for a lamp. The **door** is refused at any
book and key other than 15 pages and key 7 (`RUN_DOOR`), and at any dial
page but its key: that door, open at rest, is the one door the game has
run, and no bench step turns a page. The **lamp** takes any pages, key and
page, and adds a torch and a lamp on the lock's output, lit where the dial
and the key read alike.

**The layout.** Both lecterns hold `Book(pages, title="Key")`; the dial,
port `dial`, stands in the room five blocks west of the opening, read by a
comparator through the face block in front of it, which
`ComparatorBlock.getInputSignal` reads past only where it conducts; the
key, port `key`, a hand port nobody walks to (`walked=False`), stands
behind the face at the far end of the lock. Twelve comparators and no dust
make the core, as the lock's: each lectern read and relayed, and compared
by two cross-fed subtracting comparators round one block, X, powered
wherever the two read apart. The door carries X through a repeater of delay
1, which gives any power on X the run's 15, and a run of five dust to the
block beside `HiddenDoor`'s high piston (`MOUNT`), whose two sticky pistons
push two leaves across the back of the opening, the lower by
quasi-connectivity. The door: 90 blocks -- 66 casing and face, 2 leaves, 2
lecterns, 12 comparators, 2 sticky pistons, 5 dust and the repeater -- in a
box 9 across, 4 up and 11 out; net `dial`, from the dial to the two
pistons; no stroke declared. The lamp: 47 blocks, 5 by 4 by 11, its net
`dial` to the lamp.

**What a comparator reads of a lectern** is `floor(14 f) + 1` in float32,
`f` the page over the pages less one (`LecternBlockEntity.getRedstoneSignal`,
javap 26.3): a book of 15 pages reads page `p` as `p + 1`, every page
apart. **The arithmetic** (`arithmetic()`), none of which a run shows,
since no step turns a page: a page turned up past the key powers X 4 ticks
on (`x_up`), through the dial's reader and the subtracting comparator; one
turned down, 12 on (`x_down`), round the four relays of the dial's way;
and the door is shut 4 ticks after X (`door_after_x`), so 8 after a page
turned up (`shut_up`) and 16 after one turned down (`shut_down`). Turned
back to the key, X falls and the door opens as long after.

**Its cases** are the lamp's truth table at seventeen (page, key) pairs of
15 pages -- equal at 0, 7 and 14, and adjacent pairs both ways, among them
0 and 14 -- each a layout of its own with its comparators stored at the
outputs the rule works out, asked `opens`: `Snapshot`, `Wake`, `Wait(30)`,
the lamp and the torch lit or dark, nothing changed; the lamp's twin, at
(7, 7) with the last relay of the dial's way turned round; and the door at
its key, asked `rests`: open at rest, nothing changed. **The game
answered** in `--family bookkeys` on 2026-12-09: 152 cases. Every lamp
pair held in 10 copies of 10 in all eight frames, wake 0; the twin failed
`opens` in every copy, the lamp found dark where it was asked lit; and the
door rested open in 2,720 copies of 2,720 in each of its eight turns, at
every class and residue. **What it is honest about**: that the door shuts
at any other page rests on the static model's settle of it at every page,
on the lamp's table, on `HiddenDoor`'s own verdicts and on the owner's
hand test, since no run turns a page; the key is a second lectern behind
the face holding the same book, so any book that reads the same as the key
opens the door, and taking the dial's book out shuts it; a page turn's
pulse reaches no reader; and while the door stands shut the last dust of
its run powers the face block over the mount, `(-3, 2, 0)`, strongly at
12, so a component somebody later sets against that block, on the room's
side or on top of it, is powered whenever the door is shut. Neither cell
is the rule's, and nothing of the rule reads either.

### Memory and arithmetic: the later track's sixth group

Four rules, four families: `TFlipFlop` (`machines/flipflops.py`, family
`flipflops`, `fixtures/machines/flipflops.json`), `MemoryArray`
(`machines/memory.py`, family `memories`, `fixtures/machines/memories.json`),
`Ram` (`machines/ram.py`, family `rams`, `fixtures/machines/rams.json`) and
`Calculator` (`machines/adders.py`, family `adders`,
`fixtures/machines/adders.json`), each exported from `machines` as well as
its module. Each family by `python tools/probe_machines.py --version 26.3
--family <family>` on 2026-12-09, in the order `flipflops`, `memories`,
`rams`, `adders`, the last two with `--heap 24G`. No driver step was added
-- a button is pressed, a lever used and a lamp read by steps the bench
had -- so each left the twenty-three committed families byte for byte.
The 26.4 rerun of 2026-12-10 vendored all four again, every verdict and
measure as at 26.3; the dated runs below are 26.3's.
Each is a value in `ItemSorter`'s mold -- `circuit()`, `twin()`,
`scenarios()`, `cases()`, `at(x, y, z)` and `turned(frame)` -- immutable
and hashable, a copy the value itself and a pickle rebuilt through its
constructor; `MemoryArray`, `Ram` and `Calculator` have `describe()`,
and `TFlipFlop`, which has none, says the same in its docstring. No new part carries them:
the bulb is group 5's `Part.bulb`, and every other part a repeater, a
comparator, a torch, dust, a lever, a button or a lamp.

```python
from heaton_voxel.craft.build.machines import (
    Calculator, MemoryArray, Ram, TFlipFlop)
from heaton_voxel.craft.build.machines.flipflops import toggle_row

TFlipFlop(casing="minecraft:stone")                # button, bulb, comparator, lamp
TFlipFlop(casing="minecraft:stone", lamp=False)    # the bulb the read-out
MemoryArray(3, casing="minecraft:stone")           # three toggle cells
MemoryArray(3, casing="minecraft:stone", cell="latch")  # three set/reset latches
Ram(casing="minecraft:stone")                      # four words of four bits
Calculator(4, casing="minecraft:stone")            # 0..15 + 0..15 on five lamps
toggle_row(1, "minecraft:stone")                   # TFlipFlop's own layout
```

**What the static checks judge, and what they do not.** A net that
starts at a button is never judged: no rule of the static signal model
says what a hand does to one, and past the button the flip-flop's and the
toggle cells' nets run through a bulb's flip, the latch's through a ring
the settle disturbs, and the RAM's write through a lock that moves -- all
play, which the model names `Unknown`. So `TFlipFlop`, `MemoryArray` and
`Ram` are written only where the game ran their layouts, at `run` (a row
of a count the game did not run at `tiled`), and `proof="static"` refuses
each as not judged; in another casing each is `static`, refused at the
default proof. The calculator is levers, comparators and repeaters with no
loop, every cell of which the model judges, so its nets are judged: on
stone it is written at `run`, and in another casing that plays the line
and conducts at `proof="static"`. The flip-flop and the rows hold no dust
and no piston, so each ran one copy an execution and a verdict of it
covers every site; the RAM and the calculator hold dust, so each ran at
all 256 hash classes and 16 seamed residues, 2,720 copies a case, and a
site at any other residue is `static`, the refusal naming the shifts onto
an interior one.

**The examples** are `examples/t_flip_flop.py`, `memory_array.py`,
`ram.py` and `calculator.py`, each `lamp_switch.lay`'s with a `use()` line
("The example", under the writer, above). None takes a `--proof`: a
machine below what the game has run is the writer's refusal, never an
example's option. `t_flip_flop.py <world> --at X Z [--y Y] [--facing F]
[--mirrored] [--no-lamp] [--casing BLOCK] [--name NAME] [--write]`, name
`t-flip-flop`, `--at` the button's block, `--no-lamp` the bulb alone as the
read-out; `memory_array.py` the same less `--no-lamp`, with `--cell
toggle|latch` (`toggle` by default) and `--count N` (3), name
`memory-array`, `--at` cell 0's local `(0, 0, 0)`, a row of 1, 2 or 3
written at `run` and a longer one at `tiled`; `ram.py <world> --at X Z
[--y Y] [--facing F] [--mirrored] [--casing BLOCK] [--name NAME]
[--write]`, name `ram`, `--at` its local `(0, 0, 0)`, the back end of the
high bit's data bus; and `calculator.py` the same, name `calculator`,
`--at` its local `(0, 0, 0)`, the back west corner of its box. Each `use()`
line says where the buttons, levers and lamps are, by their world cells
and the floor blocks they are worked from, and what the rule is honest
about: the flip-flop that a second press within the button's 20 ticks does
nothing; a latch row not to press a cell's set and reset together, and
that one more press of reset clears a cell that was; the RAM to hold the
address and data levers still for a second and a half after the write
button; the calculator that a lamp may blink while a carry ripples.
`tests/test_group6_examples.py` holds each on the suite's 26.4 scene, the
stone scene of `tests/machine_scene.py`: a dry run, a write read back from
disk, a second session over itself with `--y` naming the first's floor,
which writes no block, the writer's refusals in its own words (a seamed
site of the RAM or the calculator, the calculator in another casing), and
the `use()` lines. The flip-flop and the row hold no dust and no piston,
so their verdicts cover every site: they are laid at `--at 8 8`, class 0,
and at the seamed `--at 8 -1` as at any other, the first line saying the verdict covers it, with a
row of finished air chunks north of the scene so that every chunk the
writer reads round a button is there. The RAM and the calculator hold
dust: the RAM is laid at `--at 12 2`, class 4, and refused at the seamed
`--at 12 -6`; the calculator at `--at -5 8`, class 4, and refused at the
seamed `--at 8 -6`, each refusal naming the shifts onto an interior site.
**The calculator's scene tests need a column of air chunks**: its levers
span 33 blocks along x, and the writer reads the chunks 16 blocks round
each lever, a sculk sensor's hearing, one block past the scene's 64 at
`--at -5 8`; so `tests/test_group6_examples.py` and
`tests/test_calculator.py` lay it in the stone scene with finished air
chunks over blocks x -32..-17, z -16..47 (`save.create_chunks`).
Without them even a dry run there is the writer's refusal, exit 2,
nothing written: chunk (-2, 1) is not generated, so what stands within
reach of the machine is not known.

**In place.** `fixtures/machines/seeded/memories.json` is the game's own
read-back of a world `Builder.machine` wrote: a copy of `fixtures/v26_4/`
padded with finished air chunks, holding the flip-flop with its lamp, a
latch row of three, the RAM and the calculator, each at the default
`proof=` and at `run` -- the RAM at class 8 and the calculator at class 0,
interior sites checked by `scenario.site_class` before anything is written
-- then `finish()`, which left 27 findings not judged, the nets a button
sources and the buttons (3 of the flip-flop's, 18 of the row's, 6 of the
RAM's, none of the calculator's), and the save (`tools/bench_machine.py
--make-memories`, `memories_world`). The `--seeded` command it prints
(`memories_command`, `memories_steps`) presses the flip-flop's button and
reads it on, presses it again and reads it off; sets each latch in turn
and reads every lamp, then resets each and reads them; writes 0101 at the
RAM's address 0 and 1100 at 3, reading each before its write and after,
moves the data to 1001 and reads both back, writes 0 at both and returns
the address; sets the calculator to 7 + 9 and to 15 + 15 and back to
0 + 0, a lever at a time, its five lamps read `SETTLE`, 66 ticks, after
each; and reads every box at `last` as at `first`. The RAM's and the
calculator's whole boxes are read only at `first` and `last`
(`--box-ends`), every read between asking only the row round their lamps.
It was vendored on 2026-12-09, over a copy of `fixtures/modern/`: one
launch, the server 5.0 s, 6 boxes over 1 region file, 119 steps after no
puts, 37 reads, every count, block and sameness asked holding, 314,507
bytes, which a remake over `fixtures/v26_4/` on 2026-12-10 gave byte for
byte (`tests/test_bench_machine.py`'s
`MemoriesWorldTests` and `BoxEndsTests`, `tests/test_group6_runs.py`'s
`SeededTests`). Each read holds what the machine was set to: the
flip-flop's bulb and lamp, the row's three lamps at each of six reads, the
RAM's four lamps the word stored at the address its levers name, and the
calculator's five lamps the sum its levers stand at, 16 for 7 + 9 and 30
for 15 + 15. `--box-ends X0 Y0 Z0 X1 Y1 Z1` is new with it: a box whose
whole is read only at `first` and `last`, which keeps a large machine out
of every read between.

**Memory is play.** What a flip-flop, a toggle cell, a latch or a RAM
word holds is the owner's, kept in the world like a lever's position. Each
rule is written at rest with every lamp dark and every word 0000, and a
machine found holding lamps lit, or words stored, reads as its rule: its
rest is judged with the bulb lit, the ring lit or the words loaded as much
as dark (`tests/test_t_flip_flop.py`, `test_memory_array.py`,
`test_ram.py`). No scenario reads a repeater's `locked`, so the play table
kept its eighteen entries, its repeater `{"powered"}`: what the records of
the four families played is a lamp's `lit`, a bulb's `lit` and `powered`,
a lever's `powered`, and a repeater's and a comparator's `powered`, every
one an entry the table had.

#### `TFlipFlop`

`TFlipFlop(casing, *, lamp=True, bulb="minecraft:waxed_copper_bulb")`: a
stone button hung on the north face of a block of `casing`, a waxed
copper bulb beside the block, a comparator in compare mode reading the
bulb, on casing, and a redstone lamp, six cells in a row, so each press of
the button flips the lamp; with `lamp=False`, the button, its mount and
the bulb, which shines at 15, the read-out. The catalog's "T flip-flops":
its "(bulb; dropper)" is answered by the bulb alone, since a bare pair of
droppers does not toggle (the catalog's docstring says why). One port and
one net, `toggle`, the button to the lamp, or to the bulb without one; the
player stands on the floor block two north of the mount. **How it
moves** (javap 26.3): the press powers the mount directly, and the bulb
beside it sees the rise and flips in that tick, setting `powered` with it
(`CopperBulbBlock.checkAndFlip`); the button lets go 20 ticks on, which
only clears the bulb's `powered`; the comparator follows the bulb 2 ticks
behind; the lamp lights at once and goes dark on a tick 4 after its power
ends: lit 2 ticks after the press that lights the bulb, dark 6 after the
press that puts it out. Its scenario, `toggle`, presses four times, 25
ticks apart, reading the bulb in the press's own tick and the lamp at 1
and 2, or 5 and 6, and its box at the end as at the first read. **The
twin** (`twin()`): the mount of glass, which carries nothing, so the bulb
never lights; no static check refuses it. With its lamp it is
`toggle_row(1, casing)`, and it owns that layout: its circuit declares the
toggle tiling at a count of 1 (`Tiles(1, (5, 0, 0), unit)`), and the
family `memories` runs no toggle row of one, since the probe refuses one
layout pinned at one frame by two families.

**The game answered** in `--family flipflops` on 2026-12-09: 24 cases,
the flip-flop with its lamp, without it and its twin in all eight turns
and hands, 10 copies each at classes 11, 14, 48, 51, 85, 88, 122, 159, 196
and 233, every case one trace. The two samples held in 10 copies of 10 in
every frame, wake 0, the bulb lit and powered in the press's own tick and
the lamp lit at 2 and dark at 6; the twin in none, its bulb unlit at the
first press's read and at every read after that asks it lit, ten failures
a copy. **What it is honest about**: a second press within the button's
20 ticks does nothing; anything else that powers the mount flips it as
well; it is laid with the bulb unlit; and another casing is `static` and
refused at the default proof.

#### `MemoryArray`

`MemoryArray(count, casing, *, cell="toggle")`: a row of `count` one-bit
cells along across, nothing joining one to another, the catalog's
"memory cells, T flip-flop arrays, RAM" for its cells and its arrays. **A
toggle cell** is the flip-flop's unit with its lamp, laid by
`toggle_row` at a step of 5, one empty column between a lamp and the next
mount, since a pressed mount powers what is beside it; port and net
`toggle_<i>`. **A latch cell**, at a step of 7, is a ring of three
repeaters and a subtracting comparator, `R1 -> X1 -> R2 -> X2 -> R3 -> X3
-> C -> X4 -> R1`, each diode reading the block behind it, the lamp beside
`X1`: `set` powers `X4`, the signal is round the ring and back at `X4` 8
ticks on, inside the button's 20, so the ring holds it; `reset` reaches
`C`'s side through a repeater at 2, `C` gives 0 at 4 and the lamp goes
dark at 10, the ring empty before the button lets go. Ports and nets
`set_<i>` and `reset_<i>`, each button pressed from the floor block in
front of it; the cell the ring surrounds is kept clear. Every net starts
at a button, so the array is written at `run`, or at `tiled` at a count
the game did not run: each kind declares `Tiles(count, step, unit)`. Its
scenario, `work`, turns each cell on in order and then off, 25 ticks
apart, every other lamp held as it was, the latch also pressing `set` on
a set cell and `reset` on a clear one to no change; exact ticks are asked
of cell 0 alone. **The twin**: the latch of one with its reset repeater
turned round, so the lamp stays lit; the toggle row's twin is the
flip-flop's, which `flipflops` runs.

**Set and reset pressed together.** Pressed in the same tick, the two do
not end clear: they leave a pulse going round the ring for good, on 4
ticks and off 4, the lamp lit, until one more press of `reset` clears it.
Six ticks apart the later press wins; closer than that is not promised.
That is the price of the ring, which holds no dust and so lets a row of
any length be `tiled` at any site: a pair of torches would need dust, and
every long row would be seamed somewhere. A design review's development
run showed it (`--quick`, 2026-12-09), the pulse still going 1,000 ticks
on; no vendored case presses the two together, since a scenario is held
at rest and this is a state the owner made. `describe()` and the
example's `use()` line say it in these words.

**The game answered** in `--family memories` on 2026-12-09: 48 cases,
toggle rows of 2 and 3, latch rows of 1, 2 and 3 and the latch twin in
all eight turns and hands, 10 copies each. Every rule case held in 10 of
10, wake 0: each toggle row lit its lamps up to the cell pressed, at the
flip-flop's ticks; each latch's cell 0 lit at 2 after its set and still
lit at 40, lit at 9 and dark at 10 after its reset, and a set on a set
cell and a reset on a clear one changed nothing. The twin held in none,
its lamp still lit at the reset's dark read and at 25, and its box not at
rest at the end. `proven.TILINGS` gained the latch's tiling at counts 1, 2
and 3 and the toggle's its counts 2 and 3 beside the flip-flop's 1,
thirteen in all. **What it is honest about**: a second press of a toggle
within 20 ticks does nothing; set and reset together, as above; it is laid
with every lamp dark; and another casing is `static` and refused at the
default proof.

#### `Ram`

`Ram(words=4, bits=4, *, casing)`: four words of four bits, the catalog's
RAM, 4 and 4 the one size built. Two address levers, `a1` and `a0`; four
data levers, `d3` to `d0`; a stone write button; and four lamps, `q3` to
`q0`, showing the word the address levers name. 1,325 blocks -- 705 of
casing, 524 of dust, 61 repeaters, 24 torches, 6 levers, 1 button and 4
lamps -- in a box 32 across, 5 up and 28 out. **Each bit is a locked
repeater**, the latch `L`, whose side a lock repeater `K` faces; `K` is fed
by its word's lock line, which is the word's not-selected line or the
not-writing bus, an OR of two repeaters with no torch in it, so a word is
unlocked only while its address is set **and** the button is held, and an
address lever moved with the button up unlocks nothing. Each latch faces
one dust of its own, pointing into the block under the torch that gates
its bit onto the read bus, never a block with dust on it. The lamp is "no
selected cell of this bit shows a zero": the stored bit of the addressed
word. Ports `a0`, `a1`, `d3` to `d0` and `write`, each worked from the
floor block south of it; one net, `write`, the button to the four lamps,
since no lamp follows a lever alone. **Timing** (`arithmetic()`, walked
over the layout): the longest path from a lever to a lamp 14 ticks, so
every read waits `SETTLE`, 24, after a lever; every word is locked again
30 ticks after a press, and the lamps show what was stored at `WRITE`, 40.
Its scenario, `store` (235 steps, 1,224 ticks of waits), stores 0101,
1010, 0011 and 1100 at addresses 0 to 3, reading the lamps unchanged
with the data set and no write, and the word after it; moves the data to
1001 and reads the four back in another order; stores and reads back their
complements; stores 0 everywhere and returns every lever. Every read is
taken at its tick after a wait, never in a window, so a lamp that blinks
while an address changes is no fault. **The twin**: word 0's lock repeater
in bit `d2` turned round and written unpowered, and its latch written
unlocked -- two parts, so it is at rest as written -- which follows its
data lever; no static check refuses it.

**The game answered** in `--family rams --heap 24G` on 2026-12-09: the RAM
and its twin in all eight turns and hands, 16 cases at all 256 hash
classes and 16 seamed residues, 2,720 copies a case. The RAM held in
every copy, wake 0, one trace a case, every read 24 ticks after a lever or
40 after the button showing the word its address held; the twin in none,
`q2` lit at the first read with data set and nothing written, then dark
where the complement and the recall ask it lit. **What it is honest
about**: hold the address and data levers still from the press until two
seconds after it (every word is relocked a second and a half after);
moving a lever stores nothing, only the button writes; it is laid empty;
a lamp may blink while an address changes, settled 24 ticks after a
lever. **The seamed share.** Its footprint is large: `(W + 31 H + 961 D +
993) / 65536` of all sites cross a hash seam, 28,088 of 65,536, 42.9%,
facing south or north, and 31,928, 48.7%, facing east or west, so nearly
half of all places are refused at the default proof, the refusal naming
the shifts onto an interior site.

#### `Calculator`

`Calculator(bits=4, *, casing="minecraft:stone")`, its casing stone
unless named: a four-bit ripple adder, levers `a3` to
`a0` in the row two from the front and `b3` to `b0` in the front row, each
8, 4, 2 and 1 from the left, and five lamps at the back, `c`, `s3`, `s2`,
`s1` and `s0`, 16 to 1, showing the sum, 0 to 30. 572 blocks in a box 42
across, 3 up and 15 out, four slices ten apart, bit 3 to the west. **The
logic**, one slice a bit, six subtracting comparators and no torch: `P = a
xor b`, two comparators `a - b` and `b - a` facing one block; `G = b - P`,
which is `a and b`; `S = P xor c_in`, the bit's lamp beside its output
block; `K = P - S`, which is `P and c_in`; and `G` and `K` facing one
block, a repeater behind it the carry out, 15 into the next slice. **Every
side input of every comparator arrives through a repeater facing into
it**, so a side is never weaker than its rear and "`x` and not `y`" is
exact. No loop anywhere: a hazard is a blink, never a state. Ports and
nets `a0` to `b3`, each a lever and its own bit's lamp, the only lamp it
lights from rest; an `a` lever is stood from the floor block in front of
it inside the box, over the front row's dust, a `b` lever from the one
outside it. A carry crosses a slice in 10 ticks, the longest path 60, so
every lamp has settled `SETTLE`, 66 ticks, after a lever. Its scenario,
`sums` (1,801 steps, 16,896 ticks of waits), walks the cyclic Gray path
over the eight levers, one lever a step, every sum from 0 + 0 to 15 + 15
read once, 66 ticks after its lever, and 0 + 0 again. **The twin**: bit
1's carry repeater turned round, so its carry never leaves it; no lever's
own net crosses a carry, so no static check refuses it.

**The game answered** in `--family adders --heap 24G` on 2026-12-09: the
calculator and its twin in all eight turns and hands, 16 cases at all 256
hash classes and 16 seamed residues, 2,720 copies a case. The calculator
held in every copy, wake 0, one trace a case, every one of the 256 sums
read as plain addition 66 ticks after its lever; the twin in none, every
read holding until the walk's first sum whose two low bits carry, 11 + 1
at its eighteenth step, whose `s2` was dark where 12 lights it, and 168
reads failing in all. **What it is honest about**: a lamp may blink or
show a wrong bit for up to three seconds while a carry ripples; there is
no carry-in lever and no subtraction; laid mirrored its bits run the other
way, 1 to 8 from the left, so lay it unmirrored, facing any way, for
numbers that read; it holds dust, so a seamed site is refused at the
default proof naming the shifts; and another casing is written at
`proof="static"`, whose checks judge every net of it.

### Elevators, bolts and the big door: the later track's seventh group

Three rules, three families: `PistonElevator` (`machines/lifts.py`, family
`lifts`, `fixtures/machines/lifts.json`), `PistonDoor4`
(`machines/door4.py`, family `doors4`, `fixtures/machines/doors4.json`)
and `PistonBolt` (`machines/bolts.py`, family `bolts`,
`fixtures/machines/bolts.json`), each exported from `machines` as well as
its module. The group's design made the door and the bolt conditional --
the door on drawing its one-lever wiring, the bolt on beating a
powered-rail diagonal -- and both stood, so nothing of the group was
dropped. Each family by `python tools/probe_machines.py --version 26.4
--family <family>` on 2026-12-10, in the order `lifts`, `doors4`, `bolts`,
at the default heap. No driver step was added -- a button is pressed, a
lever used, an item dropped and a hopper read by steps the bench had -- so
each left the twenty-seven committed families byte for byte. Each is a
value in `ItemSorter`'s mold -- `circuit()`, `twin()`, `scenarios()`,
`cases()`, `at(x, y, z)` and `turned(frame)` -- immutable and hashable, a
copy the value itself and a pickle rebuilt through its constructor; the
elevator and the bolt say what they are honest about in `describe()`, the
door in its docstring and its example's `use()` line. No new part carries
them.

```python
from heaton_voxel.craft.build.machines import (
    PistonBolt, PistonDoor4, PistonElevator)

PistonElevator(3, casing="minecraft:stone", deck="minecraft:smooth_stone")
PistonDoor4(casing="minecraft:stone", leaf="minecraft:smooth_stone")
PistonBolt(8, casing="minecraft:stone")            # 8, 12, 16 run; 20 tiled
```

**What the static checks judge, and what they do not.** None of the three
is judged statically. The elevator declares no net, since what starts each
of its travels is an observer's pulse; the door's net, from its lever to
its sixteen pistons, and the bolt's, from its lever to every pusher, are
left unjudged by the writer's net check, since another piston of the
machine's may travel as the circuit settles, and the door's front pistons
and the bolt's east pushers after the first are fired by an observer's
pulse besides. So each is written only where the game ran its layout, at
`run`, the elevator and the bolt at `tiled` too at a size the game did
not run, and `proof="static"` refuses each; in another casing, deck or
leaf each is `static`, refused at the default proof. All three hold dust
and pistons, so each ran at all 256 hash classes and 16 seamed residues,
2,720 copies a case, and a site at any other residue is `static`, the
refusal naming the shifts onto an interior one.

#### `PistonElevator`

`PistonElevator(rise, *, casing, deck)`: a deck carried `rise` blocks
between two floors on `FlyingMachine`'s upright slime engine, sent up and
down by stone buttons, two at each floor -- the catalog's "piston
elevators". `rise` is 1 or more, `RISES` (1, 2 and 3) the ones the game
ran; `casing`, the block under every dust and button and of the two
landings, plays the roles `line` and `course` and is a conductor; `deck`
plays the role `leaf`, has a full top, and is never slime or honey,
refused by name. Slime only. **The mechanism**: the flyer's engine of
eight blocks with a ninth, the deck, stuck to its lowest slime in the
plane behind it, flying between an obsidian dock under it and one over
it, 10 ticks a block. Each dock has a trigger observer the engine's end
observer watches when it rests there. `go_low`, a floor button at the
lower floor, powers dust the low trigger watches, and the engine climbs;
`call_high`, a wall button at the upper floor, sends its pulse down a
wire of observers to the same dust. `go_high`, a ceiling button at the
upper floor, powers dust a relay observer watches, and `call_low`, a wall
button at the lower floor, sends its pulse up a wire of observers to the
same dust; the engine comes down. Every button powers a block of casing,
and the block a dust, so no observer watches a button. A press where the
engine does not stand runs to an empty dock and does nothing. 51 blocks
at rise 3 and 61 at rise 8, each of its two wires an observer longer a
block of rise. The two floor cells beside the resting slime are obsidian plugs, so
the lower floor has no hole, and slime, which drags what stands beside it
only where it can move, leaves them. Four hand ports, the two at the
upper floor not walked to (`walked=False`), and two flights, `up` by
`go_low` and `down` by `go_high`, carrying the engine and the deck, so it
is destructive: written only with `allow_destruction=True` from a
worksite's builder. Its tiling is one slice of shaft staggered by height,
with a tail that moves on with the rise, one tiling digest at every rise.
**Below rise 3** the upper landing stands over the lower one -- in a
body's feet cell at rise 1 and its head cell at rise 2 -- so there the
deck is boarded from the side, which the walk from the doorstep reaches
with no jump; the rule keeps rises 1 and 2, since the rises the game is
asked are the tiling's counts 1, 2 and 3. **The twin** is the same layout
with a deck of white glazed terracotta, which a piston pushes and never
pulls: the engine flies and leaves the deck, and the motion check refuses
it, its flight's pose having the deck carried.

**Its legs** (`arithmetic()`): from rise 2 on `go_up` is `6 + 10 d`
ticks from the press to still, `go_down` `8 + 10 d`, `called_up` `10 + 12
d` and `called_down` `12 + 12 d`; at rise 1, held by the button's own 20
ticks, 24, 26, 30 and 32. Its scenario, `trip`, drops a `stock.CARGO` on
the deck, sends it up and down, calls it from the floor it stands at to no
change, sends it up again, calls it where it stands, calls it down and up
and down again, and ends at rest; each moving leg's pose is taken after
its `Still`, six poses, which gate 8 replays as the flights they are.
**The game answered** in `--family lifts` on 2026-12-10: 32 cases, rises
1, 2 and 3 and the twin at 3, in all eight turns and hands at every class
and residue. Every rule case held in 2,720 copies of 2,720, wake 0, one
trace a case, at these ticks in every frame:

| rise | `go_up` | `go_down` | `called_up` | `called_down` | `idle_low` | `idle_high` |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | 24 | 26 | 30 | 32 | 32 | 30 |
| 2 | 26 | 28 | 34 | 36 | 34 | 32 |
| 3 | 36 | 38 | 46 | 48 | 36 | 34 |

The item was aboard 20 ticks after it was dropped, at the upper floor a
tick after each leg up was still and at the lower floor 11 after each leg
down. The twin held in none, its engine flying at the same ticks and its
deck left at the lower floor; and gate 8 printed `0 travels of 32 cases
replayed, 192 flights, 0 still poses with none`. `proven.TILINGS` gained
the shaft's tiling at counts 1, 2 and 3, so a lift of any other rise is
`tiled` at an interior site. **A press while it moves**: a development
sweep of 2026-12-10 pressed `go_low` at each of the last ten ticks of a
descent at rise 3, 32 copies a frame in all eight, and in every copy the
lift came to rest whole at a floor -- pressed 5 or 6 ticks before it
landed it stayed at the lower floor, and at any other of those ticks it
landed and went back up (`PRESS_WHILE_MOVING`). That is play, and no
verdict holds it. **The seamed share** (`seamed()`, over the built
circuit's `box(volume=False)`, 6 across by `rise + 7` up by 4 out, the
plugs and the landings making it 4 deep): at rise 3, 7.86% of sites
facing south or north and 10.79% facing east or west. **What it is honest
about** (`describe()`): at the upper floor the cell east of the deck,
before it is turned, is open shaft down to the lower floor,
since it is beside the slime's path, and a step that way is a fall of the
rise; the upper
landing floats until a story is built to it; a call from the floor it
stands at does nothing; a rider is an item in the game's runs, and a
player's ride is not judged; a press while it moves, as above; and a
chunk border in its shaft is not judged.

#### `PistonDoor4`

`PistonDoor4(*, casing, leaf)`: a doorway four wide and four high, shut
by sixteen sticky pistons at the pull of a lever and opened by its push
back, open at rest -- the catalog's "piston door 4×4", whose row writes it
`PistonDoor(4,4)`, so `ANSWERS` gains `"PistonDoor4":
("PistonDoor(4,4)",)`, and `PistonDoor(4, 4, ...)` refuses naming it.
`casing` is the block of its fifty-three casing cells, role `line`, a
conductor; `leaf` the block of its twelve leaves, role `leaf`, with a
full top. The two honey and two slime carriers, the twenty-six obsidian
cells and the twenty-eight glass steps are the mechanism's. 220 blocks in
a box 11 across, 15 up and 5 out. **The scheme**: the doorway's west and
east columns are filled by eight side pistons, rows 1 and 3 fed and rows
0 and 2 following by quasi-connectivity; its middle columns, two cells
from each jamb, by four double extenders in `PistonDoor3`'s way, two from
over the doorway and two from under it, each carrying a carrier into the
top or bottom row and a leaf into the row inside it. The carriers
alternate so that no two side by side stick, and beside each carrier's
two cells stands obsidian, which neither drags: eight anchors in the
door's plane, and sixteen before and behind it -- the threshold under the
middle columns and the lintel's face over them -- with the block under
each bottom back piston obsidian too (`BASES`). Each piston is held by
one cell no other powers (the power map, in the docstring), and each
front piston at home is pulled by an observer's pulse. The lever stands
behind the door, and its power climbs both jambs on glass. **Its
timing** (`arithmetic()`): repeaters total 2 before each side block, 3
before each hold anchor and 5 before each back piston, so the door is
shut 15 ticks after the pull and open 16 after the push back. **No
strokes**: each front piston travels twice, so none is declared, its
scenario's `Expect`s are its proof, check 13 names its pistons not
judged, and `verify` reads the door as its rule only open. **The twin**:
the lower east front piston not sticky, which pushes its carrier and leaf
in and leaves them; no static check refuses it.

**The game answered** in `--family doors4` on 2026-12-10: the door and its
twin in all eight turns and hands, 16 cases at all 256 hash classes and
16 seamed residues, 2,720 copies a case. The door held in every copy,
wake 0, one trace a case, shut at 15 and open at 16 in every frame; the
twin in none, the bottom honey and its leaf left in the doorway at
`opened`. Before the vendoring run its layout ran in development runs of
32 copies a frame both standing free and boxed in stone in every empty
cell of its box grown by one that is no volume cell, and passed in every
frame either way. **The seamed share**: its cells' box is 11 by 15 by 5,
so 9.6% of sites facing south or north and 18.4% facing east or west.
**What it is honest about** (its docstring): it is open at rest and the
lever shuts it;
its lever stands behind the door, so set in a wall the door is worked from
its far side; four of the sixteen cells of its shut face are the carriers,
two honey and two slime; the threshold under its middle columns, the face
over them and the blocks under its bottom back pistons are obsidian
whatever the casing, since honey and slime drag any other block there and
a floor replaced with another block is carried off with the door; its
works reach five blocks under the floor course and five over the
doorway's top, a box 15 high; its
walk (`passage()`) answers for the doorway's four columns alone; and a
hillside against its upper works, which leaves some of its box open and
some not, has not been run.

#### `PistonBolt`

`PistonBolt(length, *, casing)`: a chest minecart holding one
`stock.CARGO` pushed `length` blocks down a diagonal staircase of plain
pistons on a floor of casing, a block east and a block south in turn
before it is turned, one pusher a game tick from one floor lever, a hopper
under the last cell taking the item -- the catalog's "piston bolts",
rail-less. `length` is 8 or more and a multiple of 4, `LENGTHS` (8, 12
and 16) the ones the game ran; `casing`, every casing cell, plays the role
`line` and is a conductor. 98 blocks and the cart at length 8 in a box 10
across, 4 up and 9 out, and 186 blocks at 16. **How it moves**: the first
east pusher, fed by the lever's own dust, goes out a tick after the pull;
the south pushers are fed through repeaters on the even ticks, and an
observer watching the first pusher starts the east pushers' chain on the
odd ones; each arm carries the cart a block in 2 ticks, and the next arm
enters the cell it is arriving in a tick behind. So the pushers go out at
1, 2, 3, ... ticks after the pull and the hopper takes the item `length +
1` ticks after it, against the `1.25 length` a powered-rail diagonal's
0.8 block a tick gives. Its tiling is four pushers and their wire, moved
`(2, 0, 2)` a tile, with a head and a tail: lengths 8, 12 and 16 are its
counts 1, 2 and 3. One port and one net, `go`, the lever to every pusher.
Each south pusher declares a stroke that moves nothing, out at the pose
`out` and home at `home`; no east pusher declares one, since the first's
arm enters the cart's own cell and the others go out and back on a pulse
between two poses, so check 13 names each. **The twin**: the second east
pusher turned away from the track, at length 8; the cart is left a block
along and the hopper never takes the item.

**The game answered** in `--family bolts` on 2026-12-10: 32 cases,
lengths 8, 12 and 16 and the twin at 8, in all eight turns and hands at
every class and residue, 2,720 copies a case. Every rule case held in
every copy, wake 0, one trace a case, the item in the hopper at 9, 13 and
17 ticks after the pull and each pusher out at its tick in every frame;
the twin in none, every pusher out at its tick and the hopper empty; and
gate 8 printed `416 travels of 32 cases replayed, 0 still poses with
none`. A layout holding an entity is judged on its assertions alone and
gate 5 holds its trace on every later run, so before the vendoring run its
cases ran twice in development, one launch of five repeats each, and no
case's trace moved. `proven.TILINGS` gained the track's tiling, fifteen in
all, so a bolt of any other length is `tiled` at an interior site.
**The seamed share** over its cells' box, which grows with the track:
14.9% of sites facing south or north and 16.4% facing east or west at
length 8, and 20.8% and 22.3% at 16. **What it is honest about**: it goes
one way, once -- the lever left on holds the first pusher and every south
pusher out, and pushing it back draws them in, fires the east pushers out
and back once more and leaves the cart where it stopped, the hopper
keeping what it took; a minecart is set down only on a rail
(`MinecartItem.useOn`, javap 26.4), and the start cell has none, so it is
sent again by breaking the spent cart and laying the machine again over
itself, which writes a fresh cart holding the item; the track must be
kept empty, since an arm that meets a block there pushes it and a cart
that meets one stops; and a rider is not judged.

**The examples** are `examples/piston_elevator.py`,
`piston_door_4x4.py` and `piston_bolt.py`, each `lamp_switch.lay`'s with a
`use()` line ("The example", under the writer, above) -- the elevator's a
`then_result=` on the writer's result, the door's and the bolt's a
`then=` -- none taking a `--proof`. `piston_elevator.py <world> --at X Z [--y Y] [--rise
R] [--casing BLOCK] [--deck BLOCK] [--facing F] [--mirrored] [--name
NAME] [--write]`, name `piston-elevator`, `--at` the column of the
engine's lowest slime, `--rise` 3 by default, passing
`allow_destruction=True`, its line a `then_result=` on the writer's
result; `piston_door_4x4.py
<world> --at X Z [--y Y] [--facing F] [--mirrored] [--casing BLOCK]
[--leaf BLOCK] [--name NAME] [--write]`, name `piston-door-4x4`, `--at`
the doorway's low west cell, walking its passage open and shut before it
says its line; and `piston_bolt.py <world> --at X Z [--y Y] [--length N]
[--facing F] [--mirrored] [--casing BLOCK] [--name NAME] [--write]`, name
`piston-bolt`, `--at` the cart's start cell, `--length` 8 by default, its
line naming the `--y` to lay it again by. `tests/test_group7_examples.py`
holds each on the suite's 26.4 stone scene at `--at 8 8` -- the elevator
at class 0, the door at class 1 and the bolt at class 9, each `proof: run,
26.4` at its sampled size, the elevator `tiled` at rise 8 and the bolt
`tiled` at length 20 -- a write read back from disk, a second session over
itself that writes no block, and a refusal at the seamed `--at 8 -1`
naming the shifts onto an interior site.

**In place.** `fixtures/machines/seeded/lifts.json` is the game's own
read-back of a world `Builder.machine` wrote: a copy of `fixtures/v26_4/`
padded with finished air chunks, holding the elevator of rise 3, written
at `run`, the same rule at rise 8, written at `tiled` on its tiling's
verdicts, and the 4x4 door at `run`, each at an interior class -- 7, 3 and
6 -- checked by `scenario.site_class` before anything is written, and
written through the worksite `seeded-lifts`, since a lift declares flights
and the writer refuses one from a Builder no worksite made; then
`finish()`, which left 49 findings not judged, each lift's buttons and its
nets (5 a lift) and the door's net and its pistons (39), and the save
(`tools/bench_machine.py --make-lifts`, `lifts_world`). The `--seeded`
command it prints (`lifts_command`, `lifts_steps`) presses each lift's
four buttons in turn by `--then press` -- sent up, sent down, called where
it stands, up again, called where it stands, called down, up and down --
which is exact for them, since each powers the block it hangs on and no
observer watches one, and reads the engine and the deck at the floor each
leg leaves them at: the lift of rise 3 at `lifts.json`'s measures, and the
lift of rise 8, which no record holds, at its rule's `arithmetic()`,
`go_up` 86 and `go_down` 88, so the seeded run is what holds that
arithmetic in the game at rise 8. Then it uses the door's lever and reads
the door shut at its `closed`, 15 ticks, and open at its `opened`, 16, and
reads every box at `last` as at `first`. **The piston bolt is not
seeded**: its cart leaves the cell it stands in and gives up its item, and
a seeded run holds every entity a box stores to its cell and its contents
at `first` and at `last`, so the bolt's run is `bolts.json`'s alone. It
was vendored on 2026-12-10: one launch, the server 5.0 s, 3 boxes over 1
region file and 54 steps after no puts, 20 reads of each box, every block
and sameness asked holding, 317,722 bytes, which a second run over a
second world made the same way gave byte for byte
(`tests/test_bench_machine.py`'s `LiftsWorldTests`,
`tests/test_group7_runs.py`'s `SeededTests`).

### Music, fireworks and bamboo: the later track's eighth group

Three rules, three families: `NoteSequencer` (`machines/music.py`, family
`notes`, `fixtures/machines/notes.json`), `FireworkShow`
(`machines/fireworks.py`, family `shows`, `fixtures/machines/shows.json`)
and `BambooFarm` (`machines/bamboo.py`, family `bamboos`,
`fixtures/machines/bamboos.json`), each exported from `machines` as well
as its module; the first two stand on `machines/sequence.py`, the spine
they share, which is no rule. Each family by `python
tools/probe_machines.py --version 26.4 --family <family>` on 2026-12-11,
in the order `notes`, `shows`, `bamboos`, at the default heap. No driver
step was added -- a lever is used, a box is grown, a dispenser's contents
and the items lying in a box are read by steps the bench had -- so each
left the thirty committed families byte for byte. Each is a value in
`ItemSorter`'s mold -- `circuit()`, `twin()`, `scenarios()`, `cases()`,
`at(x, y, z)` and `turned(frame)` -- immutable and hashable, and each says
what it is honest about in `describe()`. One part is new, `Part.note`
(above), and one contents value, the rocket's `Fireworks` and its `Star`s
(`craft.contents`, below).

```python
from heaton_voxel.craft import Stack
from heaton_voxel.craft.contents import Fireworks, Star
from heaton_voxel.craft.build.machines import (
    BambooFarm, FireworkShow, NoteSequencer)
from heaton_voxel.craft.build.machines.fireworks import Volley
from heaton_voxel.craft.build.machines.music import Beat, Note

NoteSequencer(NoteSequencer.SAMPLE)                 # run; any other tune static
NoteSequencer([Beat(2, (Note(6, "harp"),)), Beat(4, (Note(13, "bell"),))])
rocket = Stack("firework_rocket", 16,
               fireworks=Fireworks(2, (Star("large_ball", ("red", "blue")),)))
FireworkShow(FireworkShow.SAMPLE)                   # run; any other show static
FireworkShow([Volley(2, (rocket,)), Volley(3, (rocket, rocket))])
BambooFarm(3, casing="minecraft:stone")             # 1, 2, 3, 7 run; 4 to 6 tiled
```

**The spine** (`sequence.py`): a floor lever, the port `start`, and one
line of repeaters along across, designed facing south; each beat or
volley `after` redstone ticks behind the one before (behind the lever, for
the first) is `ceil(after / 4)` repeaters whose delays sum to it, then its
**station**, the line's next block, and up to two more beside it. A
repeater facing a block powers it strongly, so the repeater before a
station powers it, the stations beside it read that in the same tick, and
the repeater after it takes it as its input: the line carries through each
station, and station `k` changes `T_k = 2 (after_0 + ... + after_k)` game
ticks after the lever (`ticks`), rising at the pull and falling at the
push back. No dust, no torch and no piston: a layout of the spine is not
positional, so one copy an execution covers every site, and a verdict
every hash class. Its casing plays the roles `line` and `course`, on stone
in every sample.

**What the static checks judge, and what they do not.** The sequencer's
and the show's one net, `start`, the lever to every station, is judged
and reached by the static model, every cell of them a family it knows, so
any tune or show is written at `proof="static"`, the result leaving out
that no tick is counted, nothing hears a note and nothing sees a rocket
fly, and each twin is refused as a net no lever reaches. The farm's net,
from its lever to its pistons, is judged at one unit and left unjudged
from two on, since another piston of the machine's stands in it, so
`proof="static"` writes the farm of one unit alone; the farm holds dust
and pistons, so it ran at all 256 hash classes and 16 seamed residues,
2,720 copies a case, and a site at any other residue is `static`, the
refusal naming the shifts onto an interior one.

#### `NoteSequencer`

`NoteSequencer(tune, *, casing="minecraft:stone")`, "note block music": a
tune of `Beat(after, notes)`, `after` 1 or more redstone ticks and `notes`
one to three `Note(pitch, instrument)`, `pitch` 0 to 24 and `instrument`
one of the twenty a block under a note block gives (`INSTRUMENTS`, the
block the rule lays for each: waxed copper for the trumpets, since copper
that is not waxed weathers into the next trumpet; soul sand, the one
block of them that is no full cube, for the cow bell; sand, which falls,
on a block of casing for the snare). No head's instrument: a head sounds
from over a note block, the cell the rule keeps clear, since a note block
sounds only where the cell over it is air. `SAMPLE` is eight beats of
eleven note blocks, `after` 1, 2, 4, 3, 6, 1, 8 and 5, harp, bass, bass
drum, bell, snare and pling, 47 cells. `ticks` gives each beat's tick,
`notes` each note block's local cell, `measures` what a run reads, and
`twin()` turns the repeater before beat 4 round, so that beat and every
one after it never play (`TWIN_BEAT`). A note block stored with another
instrument than the block under it gives is no rest: the bench's wake
corrects it, the static model calls it a fault, and the writer refuses it.

**The game answered** in `--family notes` on 2026-12-11: 16 cases over 2
layouts, the sample and its twin in eight turns, two launches of five
repeats, 10 copies a case at classes 11, 14, 48, 51, 85, 88, 122, 159, 196
and 233, a verdict covering all 256. The sample held in 10 of 10 in every
frame, its wake changing nothing, one trace a frame: every note block of
beat `k` powered at `beat_<k>` -- 2, 6, 14, 20, 32, 34, 50 and 60 ticks
after the pull -- and unpowered at `off_<k>`, the same ticks after the
push back. The twin failed in every copy at `beat_4`, its beats 4 to 7
never measured. The command took 40.7 s, launches of 19.8 s and 19.3 s,
and wrote `notes.json` (519,509 bytes); `proven.PLAYED` gained a note
block's `powered`. **What it is honest about**: nobody hears a note in a
run -- the scenario reads `powered`; each note's instrument is the block
under it and its pitch is stored in the block, so a block broken or
swapped, or a note block used by hand, plays another tune, which
`verify()` names; anything else that powers a note block or a repeater of
the line plays it too; and a sculk sensor within 8 blocks of a note block
(16 for a calibrated one) hears it and answers with a signal of its own.

#### `FireworkShow`

`FireworkShow(volleys, *, casing="minecraft:stone")`, "fireworks
displays": the spine with a dispenser, firing up, where a note block
would stand, a show of `Volley(after, loads)`, `loads` one to three stacks
of firework rockets, `Stack("firework_rocket", n, fireworks=...)`, one a
dispenser, all fired together. A dispenser arms at its neighbor update and
shoots on a tick scheduled 4 on, drawing its one filled slot, the rocket
shot and its stack one fewer (`DispenserBlock`, javap 26.4). `SAMPLE` is
five volleys, `after` 2, 3, 5, 4 and 7, of 1, 1, 3, 2 and 3 dispensers,
ten in all, each holding 16 rockets of flight 1 to 3, every shape among
them, 36 cells. `CLEAR` is the 3 cells kept clear over each dispenser, the
rocket's way out of the machine; `pulls` the pulls the show holds before a
dispenser is empty, 16 for the sample; `twin()` turns the repeater before
volley 3 round (`TWIN_VOLLEY`). **A volley 1 or 2 redstone ticks behind
the one before** (`unmeasured`) has armed before the scenario asks, since
its step starts once the volley before has fired, at `T_{k-1} + 4`: such a
show is written and its rockets counted, carries no measure of that
volley's arming, and is refused as a sample of the game's (`cases()`).

**The game answered** in `--family shows` on 2026-12-11: 16 cases over 2
layouts, 10 copies a case. The sample held in 10 of 10 in every frame,
wake 0, one trace a frame, on each of two pulls: every dispenser of volley
`k` triggered at `arm_<k>` -- 4, 10, 20, 28 and 42 ticks after the pull
-- holding one rocket fewer at `shot_<k>`, 8, 14, 24, 32 and 46, and
disarmed at `off_<k>`, the arming ticks after the push back
(`arm2_<k>`, `shot2_<k>`, `off2_<k>` the same on the second pull). The
twin failed in every copy at `arm_3`, volleys 3 and 4 never armed. The
command took 41.5 s, launches of 17.7 s and 21.9 s, and wrote
`shows.json` (867,585 bytes); `proven.PLAYED` gained a dispenser's
`triggered`. **What it is honest about**: no run sees a rocket in the air
or its burst -- a scenario counts item entities, and a shot rocket is an
entity of its own -- so what the game was asked is each dispenser
triggered at its tick and holding one rocket fewer 4 ticks later; where a
rocket bursts in the open, about 10 to 16 blocks up at flight 1, 15 to 21
at 2 and 20 to 26 at 3, and that a burst with stars hurts anything living
within 5 blocks in line of sight, are the bytecode's
(`FireworkRocketEntity`, javap 26.4), read and never run; the sky must be
open over every dispenser all the way up, since a rocket with stars
bursts on the first block it meets, which the rule's 3 clear cells do not check past;
each pull fires one rocket a dispenser, so a dispenser is filled again by
hand; and a sculk sensor hears the lever, each rocket as it leaves and
every burst within its reach.

#### `BambooFarm`

`BambooFarm(count, *, casing="minecraft:stone")`, the bamboo half of
"sugar cane, bamboo", beside `CaneFarm` and not inside it (`ANSWERS`):
`count` columns of bamboo, 1 to 7 (`MOST`), each two high under a glass
cap, so one piece a column grows; one floor lever's line of dust on glass
runs over a piston a column, powered by quasi-connectivity, and the arms
pop each upper piece in the tick the stroke starts and push it into a drop
shaft over one serpentine line of hoppers to one chest; a glowstone lamp a
unit (`LAMP`) against spawns. `36 count + 18` cells, 126 at three units.
The lever stands on the farm's roof, five blocks over the ground, its port
`cut` one nobody walks to. Its strokes are `cut<i>`, one a piston, and it
declares a tiling of one unit, step `(0, 0, 2)`, run at counts 1, 2, 3 and
7 (`UNITS`). `twin()` leaves the line's last dust, beside the lever, out,
so column 0's piston never fires; it declares no tiles. Every cell of the
line's bed is glass, the casing never reaching it, and a conductor
horizontally beside a piston's quasi cell is refused naming the cell:
one there leaves its piston out and armed, by hash class, as the line
depowers (the module's docstring).
**Seven units at most**: the dust over column 0's piston has `16 - 2
count`, 0 at eight units, so a count above 7 is refused in words that say
to lay two rows.

**The game answered** in `--family bamboos` on 2026-12-11: 40 cases over
5 layouts, the farm of 1, 2, 3 and 7 units and its twin at 1, in eight
turns, two launches of five repeats at all 256 classes and 16 seamed
residues, 2,720 copies a case, its scenario `harvest` three rounds of a
`Grow` of 120 ticks, a cut and a harvest. Every sample held in 2,720 of
2,720 in every frame, wake 0, each stroke out at `cut_<r>` and back at
`back_<r>`, 3 ticks after each throw, and the chest gaining every piece
inside `60 + 32 count` ticks of each push back -- its tick a spread, 29 to
39 at one unit and 197 to 207 at seven, where a piece lands being the
level's random, so the traces differ -- and nothing lying loose at
`loose_<r>`. The twin failed in every copy, its pistons never out and its
chest empty. Gate 8 printed `624 travels of 32 cases replayed, 0 still
poses with none`. The command took 1,644.6 s, launches of 746.2 s and
764.4 s under bounds of 3,242 s and 3,243 s, 9 batches each, 46,547 and
46,594 chunks, and wrote `bamboos.json` (304,047 bytes);
`proven.TILINGS` gained the farm's tiling, sixteen in all, so a farm of 4,
5 or 6 is `tiled` at an interior site. **What it is honest about**: wait
for every stalk to stand two high before pulling; nothing is planted by
hand, each base written with the farm and growing again, but a base or the
mud under it broken leaves its column bare until bamboo is planted on its
mud by hand; the lever is reached from the farm's glass roof, a walk the
writer names not judged; the observer-fired farm, which lost about one
piece in 1,940 harvests, is not built; and a later earthwork does not take
the bamboo without `overwrite=`, craft reading it as built, while its mud
is natural ground an earthwork takes.

**The examples** are `examples/note_sequencer.py`, `firework_show.py` and
`bamboo_farm.py`, each `lamp_switch.lay`'s with a `use()` line ("The
example", under the writer, above). `note_sequencer.py <world> --at X Z
[--y Y] [--facing F] [--mirrored] [--tune AFTER:INSTRUMENT/PITCH[+...]
...] [--name NAME] [--write]`, name `note-sequencer`, `--at` the lever's
column, the tune the sample by default; `firework_show.py <world> --at X Z
[--y Y] [--facing F] [--mirrored] [--show AFTER:FLIGHT/SHAPE/COLOR[+...]
...] [--name NAME] [--write]`, name `firework-show`, refusing before its
first line a site with anything over a dispenser; each of the two passes
`proof="static"` itself for a tune or a show not the sample's, its first
line saying so. `bamboo_farm.py <world> --at X Z [--y Y] [--facing F]
[--mirrored] [--count N] [--casing BLOCK] [--name NAME] [--write]`, name
`bamboo-farm`, `--at` the column of the first column's east hopper,
`--count` 3 by default, no `--proof`, a casing the game did not run
refused, its line naming the `--y` to lay it again by.
`tests/test_group8_examples.py` holds each on the suite's 26.4 stone scene
at `--at 8 8` -- the sequencer and the show `proof: run, 26.4` with the
sample and `proof: static, 26.4` otherwise, the farm at class 13 `proof:
run, 26.4` at three and seven units and `tiled` at four, eight refused --
a write read back from disk, and for the farm a second session over
itself, a grown piece left standing, that writes nothing.

**In place.** `fixtures/machines/seeded/shows.json` is the game's own
read-back of a world `Builder.machine` wrote: a copy of `fixtures/v26_4/`
padded with finished air chunks, holding the sample sequencer, the sample
show and the farm of three units, each written at `run`, the farm at
interior class 7, checked before anything is written; then `finish()`,
which left 3 findings not judged, the farm's net, and the save
(`tools/bench_machine.py --make-shows`, `shows_world`). The `--seeded`
command it prints (`shows_command`, `shows_steps`) pulls and pushes back
the sequencer's lever and reads every note block powered and unpowered;
pulls the show's lever twice, reading every dispenser triggered and
holding 15 rockets after the first pull and 14 after the second; grows
the farm by `--then grow`, cuts it by its lever and reads each piston out,
each cut cell air and the chest's pieces, 3 after the first harvest and 6
after the second; and reads the sequencer's box at `last` as at `first`.
Its reads of the farm's cuts store the pieces falling to the hoppers,
which no step judges, so the record differs from run to run in four entity
reads alone. It was vendored on 2026-12-11: one launch, the server 5.4 s,
3 boxes over 1 region file and 41 steps after no puts, its 80 `--expect`s
and every count and sameness asked holding, 180,396 bytes
(`tests/test_bench_machine.py`'s `ShowsWorldTests`,
`tests/test_group8_runs.py`'s `SeededTests`).

### Up, and across a row: the later track's ninth group

Two rules, two families: `DropperElevator` (`machines/droppers.py`,
family `droppers`, `fixtures/machines/droppers.json`) and
`PistonHarvester` (`machines/harvester.py`, family `harvesters`,
`fixtures/machines/harvesters.json`), each exported from `machines` as well
as its module, the first of tranche B and the first on the driver H1 froze
(`Bench.java`'s sha256 `65a6f7373fb8...`), used as frozen: no driver step
was added and nothing was queued for the next one, so each family's run
left the thirty-three committed families byte for byte. Each by `python
tools/probe_machines.py --version 26.4 --family <family>` on 2026-12-14,
`droppers` first. Each is a value in `ItemSorter`'s mold -- `circuit()`,
`twin()`, `scenarios()`, `cases()`, `at(x, y, z)` and `turned(frame)` --
immutable and hashable, and each says what it is honest about in
`describe()`. Three pieces of groundwork came with them: `Part.crop` and a
stroke that cuts it (above, under the parts and `Stroke`), nether wart's
footing in `survey.unsupported` (below, under the audit) with the game's
`supports_nether_wart` tag vendored to hold it, and a dropper's pass in
`redstone.item_routes`, an edge never judged (below, under the routes).

```python
from heaton_voxel.craft.build.machines import DropperElevator, PistonHarvester

DropperElevator(2, casing="minecraft:stone")        # 1, 2, 3 run; 4 to 20 tiled
PistonHarvester(6, casing="minecraft:stone")        # 1, 2, 3, 14 run; 4 to 13 tiled
PistonHarvester(3, crop="minecraft:wheat")          # NBTError: the arm turns its farmland to dirt
```

Both hold dust, so both ran at all 256 hash classes and 16 seamed
residues, 2,720 copies a case, and a site at any other residue is
`static`, the refusal naming the shifts onto an interior one.

#### `DropperElevator`

`DropperElevator(count, *, casing="minecraft:stone")`, the item elevator of
"water streams, item elevators" (its `ItemStream` and `BubbleLift` are
tranche C's, and the row stays partly answered): a column of `3 count`
droppers firing up into a chest, `count` units of three levels, 1 to 20
(`MOST`, sixty levels: a choice, since its arithmetic has no limit), fed by
a held `RepeaterClock((1, 1))` moved ten blocks west of the column, its
lamp read by one more repeater into the chain. The clock's square wave, 6
ticks on and 6 off, climbs a chain round the column, 8 ticks a level: at
each level a repeater `R` powers one block of casing beside that level's
dropper, its **tap**, and a second repeater `C` reads the tap and hands the
wave up a level. Three levels, west, north and east, are one turn of the
chain and one tile, and from the east module a return run of dust goes
round the south side three cells out to the next unit's feed. `30 + 48
count` cells (78, 126, 174) in a box 14 by `3 count + 2` by 8, its casing
of role `line` throughout, as the clock's own is; its floor course is
`up=-1`.

**Why it works.** A dropper reads what powers its own cell or the cell over
it, and acts only when something updates it: rising with `triggered` false
it schedules its shot 4 ticks on, falling it clears `triggered`
(`DispenserBlock.neighborChanged`, javap 26.4). Each tap is strongly
powered by its `R`, touches no other dropper, and `R`'s change updates the
tap's neighbors, of which its own dropper is the only one, so **a dropper
hears its own tap and nothing else**. Tap `L` rises `12 + 8 L` ticks after
the pull and every 12 after; it falls 6 after it rose, when tap `L + 1` is
off, its last pulse ended 4 ticks before and its next 2 away, so the
dropper reads nothing, clears `triggered` and fires again next period. A
chain lagging 6 ticks or less would have the tap above still on when a tap
fell, and every dropper would fire once and never again: the lag must be
more than half the period and less than the whole, and 8 of 12 is that
with 2 and 4 ticks to spare. So one item enters the column a period and
each climbs a level every 8 ticks: the first of a stack in the chest `8 H
+ 8` ticks after the pull, `H = 3 count`, the `k`-th `12 (k - 1)` later,
100 items a minute at any height, and the box still `8 H + 6` ticks after
the push back (`arithmetic()`: 32, 212 and 30 at 1 unit; 56, 236 and 54
at 2; 80, 260 and 78 at 3).

**What it refuses** of its own parts, as its circuit is made, each naming
the cell -- the one thing all four keep is that a dropper is powered and
updated by its own tap's repeater and by nothing else that changes: (1) a
repeater or a comparator facing into a dropper; (2) a tap that touches a
second dropper, or a repeater or a comparator other than a dropper's own
tap repeater facing a cell beside one, since a diode that changes updates
the neighbors of the block it faces; (3) a redstone torch within taxicab
distance 2 of a dropper, which updates as far as dust does, or a block of
redstone beside one; (4) any dust within taxicab distance 2 of a dropper,
since dust that changes updates every cell within taxicab distance 2 of it
(`DefaultRedstoneWireEvaluator.updatePowerStrength`, a `HashSet` of the
cell and its six neighbors, each updating its own). The top dropper also
reads the cell over it, which is the chest, so rules 2 to 4 each hold the
chest's cell to what could power it as well. The layout meets them all:
its nearest dust to a dropper is at taxicab 3 and its nearest torch at 9.
The design's first development run had the return run two cells from the
column, its dust in a straight line two from a dropper, and left one
dropper a unit `triggered=true` after the stop in every copy at 2 and 3
units; moved a cell out, the fault went.

**Ports**: `enable`, the clock's lever at `(-10, 0, -4)`, met from the
north, a player standing on `(-10, -1, -5)` (`STAND`); `in`, `item_in`
at the bottom dropper's south face; `out`, `item_out` at the chest's south
face. The cell south of the bottom dropper is a pocket entered only from
the north, between the clock and the column, over the feed dust or the
repeater just west of the column, which walking breaks neither of; the
dropper's other faces cannot be stood at. **Nets**: `wave`, the lever to
every dropper, and `lift`, items, the bottom dropper to the chest, neither
judged by the static checks -- the first runs through the clock's loop
(`a loop through ...: a clock or a latch`, a line a dropper), the second
through droppers, in the routes' words -- so the lift is written at `run`
or `tiled` and `proof="static"` writes none. No stroke; every dropper and
the chest written empty. It declares a tiling of one unit of three levels,
step `(0, 3, 0)`, the chest its tail and the clock its head, run at counts
1, 2 and 3 (`UNITS`), so 4 to 20 units are `tiled` at an interior site.
`twin()` turns unit 0's first `C`, at `(-1, 0, -1)`, round: tap 1 never
rises, the stack sits in dropper 1 and the chest stays empty. Nothing
spills, no static check refuses it, and it declares no tiles.

**Scenarios.** `lift`, at every count: at rest after a wake, 16 iron ingots
(`stock.SORTED_FIRST`) put in the bottom dropper and the lever pulled; the
chest holding 1 within `8 H + 8` (`first`) and 16 within `8 H + 188`
(`all`), both the arithmetic to the tick; every dropper empty and nothing
lying in the box grown by one; the lever pushed back, the box still within
`8 H + 26` (`stopped`), and as at rest. `restart`, at 2 units alone: 8
ingots, the lever pushed back 67 ticks after the pull with items in the
column, still (`halted`) and its states as at rest, pulled again, the chest
holding all 8 within 400 (`all`), stopped and as at rest again. The samples
lift 16, not a whole stack: a case's ticks are what a launch costs, and
the sixteenth item proves what the sixty-fourth does. The twin is asked
`lift` at 1 unit.

**The game answered** in `--family droppers` on 2026-12-14: 40 cases over
4 layouts, the lift of 1, 2 and 3 units asked `lift`, the lift of 2 asked
`restart` beside it, and the twin at 1, in eight turns, two launches of
five repeats at every class and residue. Every rule case held in 2,720 of
2,720 in every frame, wake 0, one trace a frame, `first`, `all` and
`stopped` at 32, 212 and 30, 56, 236 and 54, and 80, 260 and 78, and
`restart`'s `all`, `halted` and `stopped` at 68, 55 and 54 in every copy.
The twin failed in every copy at `first`. The command took 3,826 s,
launches of 1,923.2 s and 1,841.4 s under bounds of 4,576 s and 4,568 s, 32
batches each, 87,172 and 86,922 chunks, and wrote `droppers.json`
(2,262,322 bytes); `proven.TILINGS` gained the lift's tiling at counts 1, 2
and 3. **What it is honest about**: keep dust, torches and diodes away from
the column and the chest, or a dropper may be left triggered after the
stop or the top one held on; items go in at the bottom dropper and nowhere
else; a mixed feed climbs whole, each item drawn from a random slot, so
its order is chance (the design's `liftx1`, 20, 20 and 24 of three kinds,
every kind's count whole in 32 of 32 copies, 25 traces); push the lever
back once the stack is in; and the clock's box is named in `unjudged`
where a chunk border crosses it.

#### `PistonHarvester`

`PistonHarvester(count, *, casing="minecraft:stone",
crop="minecraft:nether_wart")`, "piston over a row": `count` plants of
nether wart on soul sand (`Part.crop`), 1 to 14 (`MOST`), each one column
along out -- the wart under a glowstone roof (`LAMP`), a plain piston east
of it pushing west, and west of it a gutter, kept clear, over one straight
line of hoppers into a chest at the row's end. One floor lever's line of
dust on a bed of glass runs over every piston, each powered by
quasi-connectivity from the glass cell over it, as `BambooFarm`'s are; the
lever stands on a block of casing of role `line` three blocks up at the
row's east end, and every other casing cell plays `course`. Nothing is
written at `up=-1`: it stands on the ground as it is. `11 count + 12`
cells (45 at 3, 166 at 14) in a box 5 by 4 by `count + 2`.

**Why it works.** The lever gives the dust beside it 15 and each dust one
less a cell, so plant 0's has `15 - count`: 1 at 14 plants and 0 at 15,
where its piston never fires, so a count above 14 is refused in
`BambooFarm`'s words: lay two rows. Every bed cell is glass, so no
conductor stands beside a quasi cell -- one there leaves its piston out and
armed by hash class as the line depowers, and the constructor refuses it
naming the cell. The arm's plate crosses the whole plant cell, so the
popped piece is carried into the gutter, falls onto the hopper and is
taken; the neighbors' arms close the cell's sides and the glowstone its
top. One line of hoppers to one chest, each with one pusher and no
container over it but the gutter, so a pickup moves the tick an item enters
the line and never where it goes. Glowstone over every plant gives its
cell 14 and the gutter 13, since soul sand is a spawn floor and wart is
room to spawn in. **The crop is nether wart**: its soil survives the arm
and its survival asks no light, water or dimension. Wheat, carrots,
potatoes and beetroots are refused by name, since `maintains_farmland`
names the moving piston and not the arm, so an arm over farmland turns it
to dirt; anything else is refused as no crop of `parts.CROPS`.

**Ports**: `harvest`, the lever, a hand port nobody walks to (`walked=False`,
reached from the ground beside the chest, the walk to it named not
judged); `out`, `item_out` at the chest's west face. **Net** `harvest`,
the lever to every piston: judged and reached at 1 plant, so
`proof="static"` writes a row of one, and from 2 plants not judged, since
another piston of the machine's stands in it, so a longer row is written at
`run` or `tiled` and in no casing the game did not run. **Strokes**:
`cut<k>`, one a piston, moving nothing, cutting its crop and returning
(`returns=True`); check 13 lets the arm pop the plant, the crop's cell
growing its own plant, and holds the return to the rest with the cut cell
empty, which is the row at rest after a harvest. The hoppers at
`TransferCooldown` 0 and the chest, all empty. It declares a tiling of one
plant, step `(0, 0, 1)`, run at counts 1, 2, 3 and 14 (`UNITS`), so 4 to
13 are `tiled`. `twin()` turns plant 0's piston to push east, away from
the row, at 1 plant: its wart is never cut, and no static check refuses
it.

**Scenario** `harvest`, at every count `n`: at rest after a wake; two
young rounds, each every plant placed at age 0 (`Place`), the lever used,
`Still` (`cut_<r>`), the pose `out_<r>` and every piston extended, the
lever used again, `Still` (`back_<r>`), the pose `home_<r>` and every plant
cell air; a `Wait` of `60 + 32 n` and the chest holding exactly `2 n` wart
(`counted`), every hopper empty and nothing lying loose; then every plant
placed young, grown by a `Grow` of 300 until it is ripe, a `Wait(310)`,
each ripe, cut and returned (`cut_2`, `out_2`, `back_2`, `home_2`), a
`Wait` of `60 + 40 n` and the chest holding `4 n` to `6 n` (`ripe`), every
hopper empty and nothing loose; every plant placed ripe, as written, and
the box as at rest. **A young plant drops one piece, so a young cut is
counted exactly, and a ripe one 2 to 4, so the ripe round is held to a
range**; and since the tick a popped piece is picked up is chance, every
count is read after a wait, never by a window. The `Grow` and the range
make the case judged on its assertions, its trace free on a rerun. The twin
is asked the same steps less the six poses, and fails at the first
`Expect` of plant 0's cell as air, after `back_0`. It names no plan field,
so gate 9's rule-2 clause holds for it.

**The game answered** in `--family harvesters` on 2026-12-14: 40 cases over
5 layouts, the row of 1, 2, 3 and 14 plants and its twin at 1, in eight
turns, two launches of five repeats at every class and residue. Every rule
case held in 2,720 of 2,720 in every frame, wake 0, every stroke out at
`cut_<r>` and back at `back_<r>`, 3 ticks after each throw, three rounds,
the chest holding exactly `2 n` after the young rounds and `4 n` to `6 n`
after the ripe one, every hopper empty and nothing loose, its traces
differing, as a popped piece's motion is the level's random. The twin
failed in every copy, plant 0 still standing where its cell is asked for
air. Gate 8 printed `960 travels of 32 cases replayed, 0 still poses with
none`. The command took 2,608 s, launches of 763.0 s and 568.2 s under
bounds of 3,356 s and 3,353 s, 14 batches each, 49,517 and 49,425 chunks,
and wrote `harvesters.json` (241,362 bytes); `proven.TILINGS` gained the
row's tiling, eighteen in all, so a row of 4 to 13 is `tiled` at an
interior site. **What it is honest about**: the writer plants the row ripe
and a cut leaves each plant's cell empty; every plant is walled in, so it
is replanted by laying the machine again over itself, which plants what
was cut and keeps what is growing, or by hand by breaking the gutter's
glass wall beside a plant, planting on the soul sand through the gutter and
putting the glass back; the lever is three blocks up with nothing to stand
on beside it; leave the line's bed glass; and a farmland crop is no crop
of this rule.

**The examples** are `examples/dropper_elevator.py` and
`piston_harvester.py`, each `lamp_switch.lay`'s with a line after the
result and no `--proof`, a casing the game did not run refused.
`dropper_elevator.py <world> --at X Z [--y Y] [--facing F] [--mirrored]
[--count N] [--casing BLOCK] [--name NAME] [--write]`, name
`dropper-elevator`, `--at` the bottom dropper's column and `--y` its floor
block, `--count` 2 by default, its doorstep the clock's stand; its line
says by world cells, its compass words turned with the lift, how the
bottom dropper is reached, how to fill it, pull the lever and find the
stack in the chest, and the `--y` a second session names, the low y of
the box the first line printed. Its lever stands ten blocks west and four
north of `--at` and the writer reads the chunks sixteen blocks round a
lever, so a lift laid near a world's generated edge is refused for the
ungenerated chunk first. `piston_harvester.py <world> --at X Z [--y Y]
[--facing F] [--mirrored] [--count N] [--crop CROP] [--casing BLOCK]
[--name NAME] [--write]`, name `piston-harvester`, `--at` the first
plant's soul sand's column and `--y` the ground under it, `--count` 6 by
default, a count above 14 and a farmland crop refused in the rule's words;
its line names the plants, the lever, the chest and the gutter's wall by
world cells and the `--y` to lay it again by, one under the low y of the
box the first line printed. `tests/test_group9_examples.py` holds each on
the suite's 26.4 stone scene: the lift at `--at 20 20`, class 11, `proof:
run, 26.4` at two units and `tiled` at five, a second session with `--y`
writing nothing and one without it refused, standing on the first lift's
chest; the row at `--at 8 8`, class 13, `run` at three plants and `tiled`
at six, a second session with `--y` writing a cut plant ripe and leaving a
young one standing; and each refused at a seamed site, the lift's in the
scene widened with finished air chunks so that its refusal is the seam's.

**In place.** `fixtures/machines/seeded/harvests.json` is the game's own
read-back of a world `Builder.machine` wrote: a copy of `fixtures/v26_4/`
padded with finished air chunks, holding the lift of 2 units at `run` and
of 5 at `tiled`, and the row of 3 plants at `run` and of 6 at `tiled`,
each at an interior class, 1, 5, 4 and 3, checked before anything is
written; then `finish()`, which left 34 findings not judged -- each lift's
nets (8 and 17) and each row's net (3 and 6) -- and the save
(`tools/bench_machine.py --make-harvests`, `harvests_world`). The
`--seeded` command it prints (`harvests_command`, `harvests_steps`) feeds
each lift 16 ingots, pulls its lever and reads its chest holding 15 a tick
before the arithmetic's tick and 16 at it, 235 and 236 at 2 units and 307
and 308 at 5 -- which no record holds, so the seeded run is what holds the
arithmetic at a tiled height to the tick -- then stops it and reads every
dropper untriggered and empty and its clock's box as at `first`; and cuts
each row as written, ripe, reading every piston out at 3 ticks and every
plant cell air 3 ticks after the push back, then, after the ripe round's
wait, its chest holding `2 n` to `4 n` wart by `--holds-between` and every
hopper empty. No row is replanted: a seeded run places no block at a cell.
It was vendored on 2026-12-14: one launch, the server 5.2 s, 8 boxes, 2
of them read only first and last, over 1 region file, 2 puts and 32 steps
after them, every count, block and sameness asked holding, 195,226 bytes,
the same bytes as the two development runs before it -- the rows' chests
holding 11 of 3 plants and 14 of 6 in all three, and no entity read in any
(`tests/test_bench_machine.py`'s `HarvestsWorldTests`,
`tests/test_group9_runs.py`'s `SeededHarvestsTests`).

## `heaton_voxel.craft.contents` — items, and what a block or an entity holds

```python
from heaton_voxel.craft import Contents, Occupant, Stack

Stack("iron_ingot", 64)                  # Stack('minecraft:iron_ingot', 64)
Stack("stick").named("Filter")           # one stick, its minecraft:custom_name "Filter"
hopper = Contents.hopper([Stack("iron_ingot", 64)], cooldown=0)
hopper.canonical()   # '{Items:[{Slot:0b,count:64,id:"minecraft:iron_ingot"}],TransferCooldown:0}'
hopper.nbt(5136)     # the hopper as 26.4 stores it, components:{} and all, less its position
hopper.signal()      # 3: what a comparator reads of it
Contents.furnace(input=Stack("raw_iron", 8), fuel=Stack("coal", 2))
Contents.comparator(5)                   # a comparator whose block entity holds 5
Occupant.item_frame(Stack("iron_ingot"), on="north", rotation=3)
Occupant.minecart("hopper", [Stack("iron_ingot", 64)])

from heaton_voxel.craft.contents import Book
Contents.lectern(Book(15, title="Key"), page=7)  # open at the eighth page
Contents.lectern(Book(15), page=7).signal()      # 8: page p of 15 reads p + 1
Occupant.painting("kebab", on="south")           # hung on the block to its south
```

A contents value is written exactly as the game would store it, because each
kind's empty block entity and entity was read from the game -- from 26.2,
26.3 and 26.4 for a block entity, from 26.4's test server for an entity --
and the intent is laid over it; a kind, an item component or a DataVersion nothing
read is refused, not guessed. Three values, each immutable, hashable and
picklable and built by constructors named by what it holds: `Stack`, a
stack of one item; `Contents`, what one block entity holds; and `Occupant`,
an item frame, a painting or a minecart in a cell (with `Placed`, one read
back). All three are on `craft`; the rest, `Book` among it, is imported
from the module. Nothing here
writes a world or imports `craft.build`, so the parts, the writer and the
scenarios all build on it.

**The game keeps what it reads and nothing else, without a word.** Given a
block entity, it drops a key it does not read, a stack of an item it lacks
and a slot past its container, and keeps a stack past its size -- 64 ender
pearls in one hopper slot (the witnesses of `fixtures/contents.json`); and
of a rocket it drops a flight of 256 and every star past the 256th
(`w.flight_past_byte`, `w.stars_past_cap`, read from 26.2, 26.3 and 26.4
on 2026-12-11). So these values refuse first: a kind or a component no
case read from the game, an item the game lacks, a slot past the
container, a stack past its size, a flight past 3 or a star past 256, and
a DataVersion nothing was read at.

### Stacks

`Stack(item, count=1, *, components=None, fireworks=None)`: `item` a whole
id or a bare one, which is minecraft's; `count` 1 to its size, `max_size`
-- the item's default `max_stack_size`, 1, 16 or 64 in 26.4 as in 26.3,
what a comparator divides its count by; `components` None or `{id:
value}`, `minecraft:custom_name` as text and `minecraft:fireworks` as a
`Fireworks`; and `fireworks`, the same component given by name, which a
`minecraft:firework_rocket` carries and no other item. It has `.item`, `.count`, `.components` and `.name`, `named(text)` and
`with_count(count)` for the same stack named or holding another count,
`describe()` (`"64 iron_ingot"`, `"1 stick named 'Filter'"`), `canonical()`
-- `{count:64,id:"minecraft:iron_ingot"}`, the same at every DataVersion --
and `nbt(data_version)`, the stack as that version's game stores it.
`Stack.read(tag)` is the stack a stored compound holds, a `Slot` beside it
set aside, anything else it holds an `NBTError` naming it, which a
container reads as raw. `Stack.for_signal(item, level, *, slots)` is the
fewest stacks of `item` -- an id, or a `Stack` whose components are kept
and whose count is not -- that a comparator reads as `level` of a container
of `slots` slots, full stacks from slot 0 and the rest last:
`Stack.for_signal("iron_ingot", 2, slots=5)` is one stack of 23. A stack
here holds no more than its size, though the game keeps 64 ender pearls in
one slot: no player makes that stack, and a sorter counted for stacks of 16
would misread it.

**A firework rocket** (since the later track's eighth group) carries a
`Fireworks(flight=1, stars=())`, its `minecraft:fireworks` component:
`flight` one of `FIREWORK_FLIGHTS`, `(1, 2, 3)`, how long it climbs before
it bursts, and `stars` none or more `Star(shape, colors, fade=(),
trail=False, twinkle=False)` values in order, at most `ROCKET_STARS`, 256
-- `shape` one of `FIREWORK_SHAPES` (`"small_ball"`, `"large_ball"`,
`"star"`, `"creeper"`, `"burst"`), `colors` one or more dyes' colors and
`fade` none or more, each a dye's name or its RGB int, held as the ints
(`FIREWORK_COLORS`, the sixteen dyes' firework colors, read off each game:
`DyeColor.getFireworkColor` in 26.2 and 26.3, `FireworkExplosion`'s
`DEFAULT_COLOR_TINTS` in 26.4, the same ints). A rocket's `.fireworks` is
always a value, `Fireworks()` where none was given -- flight 1 and no
star, the rocket item's own default -- and a stack writes the component
only where it differs from that, as the game's stack codec writes a stack,
so `Stack("firework_rocket", 16).canonical()` is
`{count:16,id:"minecraft:firework_rocket"}`. The component is written as
`Fireworks.CODEC` writes it, `flight_duration` a byte and `explosions` left
out where there are none, and each star as `FireworkExplosion.CODEC`
writes one, `shape`, `colors` and `fade_colors` lists of ints and
`has_trail` and `has_twinkle` bytes, each key left out at the codec's own
default: `{components:{"minecraft:fireworks":{explosions:[{colors:[11743532,2437522],fade_colors:[15790320],has_trail:1b,shape:"large_ball"}],flight_duration:2b}},count:16,id:"minecraft:firework_rocket"}`.
Both values are immutable and hashable, with `canonical()`, `describe()`
(`"flight 2, 1 star: a star of red"`) and `read(tag)`; a stack of rockets
describes itself whole (`"16 firework_rocket of flight 2, 1 star: a
large_ball of red and blue fading to white, with a trail"`). A rocket is
no item once it is shot: what a dispenser holds is what a machine counts.

### What a block entity holds

`Contents` is what one block entity holds, its `.kind` one of `KINDS` --
the 18 block-entity types a case was read for: the barrel, the beehive, the
bell, the blast furnace, the brewing stand, the chest, the chiseled
bookshelf, the comparator, the crafter, the daylight detector, the
dispenser, the dropper, the furnace, the hopper, the lectern, the skull, the
smoker and the trapped chest -- `CONTAINERS` the ten of them a container
constructor takes. `Contents.empty(name)` is a kind's, or a block's that
holds one (a copper chest's is a chest's, a bee nest's a beehive's), with no
intent; `Contents.container(kind, items=())` any container of a kind or a
block; and one constructor a kind: `hopper(items=(), *, cooldown=None)` --
its `TransferCooldown`, None or -1 for the game's own -1, and 0 for a
machine's hopper, what an idle hopper holds once the game has ticked it --
`chest`, `trapped_chest`, `barrel`, `dropper`, `dispenser` (each
`items=()`), `furnace(*, input=None, fuel=None, output=None,
kind="minecraft:furnace")` for a furnace, a smoker or a blast furnace,
`brewing_stand(*, bottles=(), ingredient=None, fuel=None)`,
`comparator(output=0)`, the signal it gives, 0 to 15, and `lectern(book,
page=0)`, below. `items` is a list of `Stack` values, slot k the k-th and
None an empty slot, or a mapping `{slot: Stack}`.

**A lectern's book.** `Book(pages, *, title="Book", author="Heaton
Voxel")` is a written book of `pages` pages, 1 to `BOOK_PAGES` (100), and
`Book.writable(pages)` a book and quill, with no title and no author. Its
text is fixed -- each page holds its own number as the game's header shows
it, `"1"` to `"15"` -- so a book is said by its pages and, where written,
its title and author. A written book is `minecraft:written_book` holding
`minecraft:written_book_content` written `resolved`, as the game leaves
every book a lectern is given in play (`LecternBlockEntity.resolveBook`,
javap 26.3), at generation 0, which the game's codec leaves out of what it
saves; a writable one `minecraft:writable_book` holding
`minecraft:writable_book_content`. Immutable and hashable, a pickle rebuilt
through its constructor. Refused: pages that are no whole number
(`TypeError`), fewer than 1 or more than 100; a title or author that is no
text (`TypeError`), a title past 32 UTF-16 units, the game codec's own cap,
and either holding a character SNBT writes as it stands that no canonical
text holds. `Contents.lectern(book, page=0)` is a lectern holding `book`
open at `page`, counted from 0, `Book` and `Page` as the game saves them
(`LecternBlockEntity.saveAdditional`); `Contents.empty("minecraft:lectern")`
the lectern with no book. A page below 0 or past the book is refused, since
the game would clamp it as it loads the lectern (`loadAdditional`), and
what stood would not be what was written. `.book` and `.page` are the
book and page, None for any other kind. A writable book of more than 100
pages is read by the game as 100 (`_WRITABLE_PAGES` in `craft.redstone`),
which no value here writes.

| member | answers |
| --- | --- |
| `.items` | `((slot, Stack), ...)` in slot order; `()` for a raw value |
| `.slots` | how many slots its kind has; None for a kind that is no container |
| `.cooldown`, `.output` | a hopper's `TransferCooldown` (None at the game's own -1), a comparator's `OutputSignal`; None for any other kind |
| `.count(item=None)` | how many items it holds, of `item` or of every item; refused for a raw value, whose stacks are not read: an uncounted container is not an empty one |
| `.intent()` | what it writes beyond the game's own empty block entity: each intent key whose value differs from the game's own |
| `.tag()` | `{id: kind}` laid with its intent: the block entity a plan carries before a DataVersion renders it, which the static model reads as the game reads a block entity holding only those keys |
| `.canonical()` | the intent as SNBT, the same at every DataVersion: `{}` for an empty value, `{OutputSignal:5}` for a comparator -- the tail of its layout line |
| `.describe()` | in words: `"64 iron_ingot in slot 0, cooldown 0"`, `"empty"`, `"output 5"` |
| `.missing(data_version)` | the item checks' refusal of each id it names that the game of `data_version` lacks -- its kind, each stack's item, each component -- as text, each once; `()` where none |
| `.nbt(data_version)` | the block entity as the game stores it at `data_version`, less the position a paste supplies (`x`, `y`, `z`, `keepPacked`): the game's own empty block entity of its kind at that version with each intent key laid over it, keys in the order `to_snbt` writes them |
| `.signal()` | what a comparator reads of it by the game's arithmetic: a container's fill; 0 for an empty crafter or chiseled bookshelf; for a lectern holding a book, its page by the game's float32 arithmetic, `floor(14 f) + 1`, `f` the page over one under the pages -- a 15-page book reads page `p` as `p + 1` -- which its block gives only where its state is `has_book=true`; None for a kind no comparator reads that way (a comparator, a lectern with no book, a bell, a daylight detector, a beehive, a head) and for a raw value. A chest's is one block's: a double chest is the world's to pair |
| `Contents.read(tag, data_version)` | the value a stored block entity holds, its position set aside: typed where its kind is one of `KINDS`, the version was read from the game, and the game's own empty block entity overlaid with what it holds is the tag exactly (but for what a furnace, a smoker or a blast furnace keeps of what it has burned -- `lit_total_time`, `cooking_total_time`, `RecipesUsed` and, from 26.3, `speed_multiplier`, which it sets as it works and never sets back at rest -- each held to the type the game's own empty block entity holds there at that version, `RecipesUsed` a compound of ints, and not compared, so a furnace the game has played and left at rest reads as what it holds, while one still burning, or with cooking progress left, reads raw); otherwise **raw** (`.raw`), kept as stored with its DataVersion -- never dropped and never converted, and refused only as the readers' refusals below say, so a world's jukebox inside a box is kept |

The game adds more than a position when it saves a block entity --
`components:{}`, `Items:[]`, `speed_multiplier` -- and 26.2 and 26.3 type a
furnace's times differently (shorts in 26.2), so a block entity written from
`nbt` holds every key the game would store there, each of its type, and a
save by the game changes none of them. `kind_of(block)` is the block-entity
type a block holds by the generated facts (None for none), and
`noun(kind)` a kind in words, `"a hopper"`, `"an item frame"`.

### Item frames, paintings and minecarts

`Occupant.item_frame(item=None, *, on, rotation=0, glow=False, fixed=False,
invisible=False)` is an item frame hung on the block on its cell's `on`
side, any of `FACINGS` (`down`, `up`, `north`, `south`, `west`, `east`),
holding `item`, a `Stack` of one or None, turned `rotation` eighths, 0 to 7;
a glow item frame with `glow`. `Occupant.minecart(kind="plain", items=(),
*, enabled=True)` is a minecart of a kind of `MINECART_KINDS` (`"plain"`,
`"chest"`, `"hopper"`) standing in its cell, a chest or hopper cart holding
`items` as a container does, a hopper cart `enabled` or not.
`Occupant.painting(variant, *, on)` is a painting hung on the block on its
cell's `on` side, one of north, south, west and east -- the game turns a
painting about the vertical alone (`HangingEntity.setDirection`, javap
26.3) -- showing `variant`, one of `PAINTING_VARIANTS`, the eight paintings
one block square (`minecraft:alban`, `aztec`, `aztec2`, `bomb`, `kebab`,
`meditative`, `plant` and `wasteland`), by id or bare name: a structure
places a painting with an even side a block off the cell it was saved at
(`StructureTemplate.placeEntities`, `Painting.snapTo`), and the bench
places by structure, so no other variant has been run, and naming one is
an `NBTError` that says so. Its `block_pos` is its own cell; what keeps it
hung is the circuit's and the writer's to judge. An occupant has `.kind`
(its entity type), `.on` (a frame's or a painting's side, None for a
cart), `.facing` (the side opposite `on`), `.hangs`, `.variant` (a
painting's, as its id; None otherwise), `.item`,
`.rotation`, `.fixed`, `.invisible`, `.items`, `.enabled`, `.slots` and
`.raw`, `with_on(on)` (the same frame hung on another side; a cart takes
only None, and is itself), and `count`, `intent`, `canonical()` (`{}`
for an empty frame or a plain cart), `describe()` (`"item frame hung on the
block to its north, holding 1 iron_ingot, turned 3"`, `"item frame hung on
the block below it, empty"`, `"hopper minecart, empty, disabled"`) and
`missing(data_version)` as `Contents` has them.

`placement(cell, *, uuid=None)` is the keys that place it at `cell`, as the
game computes them: for a frame or a painting `block_pos` the cell, `Pos` 0.46875 from
the cell's center toward the block it hangs on, `Facing` as a byte (down 0,
up 1, north 2, south 3, west 4, east 5) and `Rotation` as the game sets it
from that facing; for a cart its rest off rails, `Pos` at the middle of its
cell's floor and `OnGround` true, over a block whose top reaches the top of
its cell; and `UUID`, four ints, only where `uuid` is given -- a
placeholder a paste replaces with a fresh identity. `nbt(data_version, *,
cell, uuid=None)` is the entity as the game stores it at that DataVersion,
placed at `cell`: the game's own empty entity of its kind with `placement`
and the intent laid over it. `signal()` is what a comparator reads: a frame
through the block it hangs on, 0 empty and otherwise its rotation and one
(`ItemFrame.getAnalogOutput`); a chest or hopper cart its fill; None for a
plain cart and a painting. A painting's `canonical()` is its variant,
`{variant:"minecraft:kebab"}`, and its `nbt` is at 26.4 only, the one
DataVersion its empty entity was read at. `Occupant.read(tag, data_version)` reads a stored entity as a
`Placed(occupant, cell, uuid)`: its cell a frame's `block_pos` and
otherwise the floor of its `Pos`, its `UUID` where it holds four ints. A
frame's yaw and pitch are read from its `Facing` alone, since the game sets
them from it on load (`ItemFrame.readAdditionalSaveData`), and so is its
`Pos` wherever the game takes its `block_pos`: where `block_pos` is three
ints, `Pos` three finite doubles, and the squared distance between
`block_pos` and the cell `Pos` falls in -- each axis clamped first as
`Entity.load` clamps it -- under 256, the game hangs the frame where its
`block_pos` says and sets its `Pos` from that cell and its facing
(`BlockAttachedEntity.readAdditionalSaveData`, `setDirection`; javap,
26.3), so a frame stored anywhere else in its cell reads as the frame it
is, and one whose `block_pos` is 16 or more blocks away reads raw, what the
game makes of it not followed. The game bears it out: on 2026-11-29
`python tools/bench_machine.py --make-seeded DIR --away` stored a frame
facing north at its cell's center, `Pos` `[-466.5, 64.5, 10.5]`, its yaw a
quarter turn off, and `--seeded` over it
(`fixtures/machines/seeded/away.json`) found it at the first read at
`[-466.5, 64.5, 10.96875]`, flat against the block it hangs on, `Rotation` `[180.0f,
0.0f]` from its `Facing`, byte for byte what the writer writes; a cart's motion,
whether it is on the ground, how far it has fallen, where in its cell it
stands, which way it faces and whether the game has turned it round are
play state, held to their types and not compared. Any other difference from
what the value would write reads raw, as `Contents.read` reads one.

### The comparator's arithmetic

What a comparator reads of a container is the static model's arithmetic,
the game's own float32 `getRedstoneSignalFromContainer`
(`redstone.container_strength` and `redstone.least_count`, below), so a
value, a machine and the model never read one container two ways:
`container_signal(items, slots)` is that over `(slot, Stack)` pairs in any
order, `Stack.for_signal` the fewest stacks that read a level, and each
value's `signal()` its reading.

### Versions: what was read from the game

The generated `heaton_voxel.craft.contents_facts`, written by
`tools/probe_contents.py`, holds what was read: `GAMES` and
`PROBED_VERSIONS`, `(4903, 5023, 5136)`, the DataVersions every block
entity kind was read at; `ENTITY_VERSIONS`, `(5136,)`, those the entities
were read at inside the game's test server -- item frames, minecarts and,
since the later track's fifth group, the painting -- so since 2026-12-10,
when they were read from 26.4's, an entity is written only into an entity
chunk at 26.4's DataVersion, and a machine standing an item frame, a cart
or a painting is refused in a world 26.3 saved; `NEWEST`; `KINDS`, `ENTITY_KINDS` and
`COMPONENTS`; each kind's empty block entity and entity at each version,
its slots, and `carried(kind, data_version)`, whether the newest game's own
chunk fixer turns every case of a kind at an older version into the newest
game's own -- 82 block-entity cases at each of the three, 28 of them
dispensers holding rockets since the eighth group (no star at each flight,
one of each shape, a fade, a trail and a twinkle, three stars, a stack of
64 and each of the sixteen colors), every one carried from 26.2 and 26.3
into 26.4's own (`python tools/probe_contents.py --version 26.4 --version
26.3 --version 26.2`, 2026-12-11, 13 s); and `BENCH`, the sha256 of the `tools/gametest/Bench.java` the
entity answers were read through. `version_fault(data_version, what)` and
`entity_version_fault(data_version, what)` are None where something was
read at that version, and otherwise the clause a writer completes -- `what
a hopper holds was read from the game only at DataVersion 4903 (26.2),
5023 (26.3) and 5136 (26.4)`, and for an entity `what an item frame holds
was read from the game only at DataVersion 5136 (26.4), inside its test
server` -- which never suggests loading a chunk in the game, since that
converts it one way. `carried` does not let the writer pass a chunk of
another version than its verdict's: that stays `static`; a machine's
`describe()` names it for each such chunk its block entities stand in.

**Refused**, each before anything is written -- `NBTError` unless named:
an item, entity type or component id is held by the item checks
(`heaton_voxel.craft.iteminfo`), whose `IllegalItem` passes through
unchanged, the empty stack's air among them; a count that is no whole
number (`TypeError`), below 1 or past the stack's size; a component other
than a custom name or a rocket's fireworks, or a custom name that is no
text (`TypeError`); fireworks that are no `Fireworks` (`TypeError`), given
both ways, or given to any item but a firework rocket; a flight that is no
whole number (`TypeError`) or not 1 to 3, stars that are no list or tuple
of `Star` values (`TypeError`) or more than 256; a star's shape that is no
name of the codec's, colors that are no list or tuple (`TypeError`) or
none at all, a color that is no dye's name or RGB int -- the codec takes
any int, and the probe read no other -- and flags that are not `True` or
`False` (`TypeError`); items
that are no `Stack` values or slots that are no whole numbers (`TypeError`),
a slot past the container, more stacks than slots, more than three bottles;
`empty` of a block that holds no block entity, a kind outside `KINDS`
(naming `tools/probe_contents.py` to read one), `container` of a kind that
holds no items; a furnace kind, a comparator output or a hopper cooldown out
of range; a frame holding more than one item or turned past 7, a painting hung on
a floor or a ceiling or showing a variant outside `PAINTING_VARIANTS`, a
lectern's book that is no `Book` (`TypeError`) or its page past the book,
a cart kind
outside `MINECART_KINDS`, items in a plain cart, `enabled` off a hopper
cart, an `on=` that is no side for a frame or any `on=` for a cart, a
`uuid` that is no four 32-bit ints; and as a `Refused` naming the clause, a
`nbt` at a DataVersion nothing was read at, of an item that version's game
lacks, or of a raw value at another DataVersion than its own -- nothing
here converts one. The readers refuse only these: `Contents.read` and
`Occupant.read` a tag that is no compound or names no type in `id`, and a
DataVersion that is no whole number (`TypeError`); `Occupant.read` besides
an entity that stands in no cell -- a frame with no `block_pos` and no
`Pos`, any other entity with no `Pos` of three finite numbers, or a `Pos`
whose floor is past the 32-bit range every cell is in. Anything else is
read, typed or raw.

---

## `heaton_voxel.craft.worksite` — the session's seatbelt

Every building session needs the same three habits: a pristine copy of
the files before the first edit, a content check over things that must
not change, and pictures. `Worksite` is the three as one object:

```python
from heaton_voxel.craft import Worksite

site = Worksite.open(world, (x0, z0), (x1, z1), name="harbor")
site.protect((px0, 60, pz0), (px1, 80, pz1), name="old-road")
site.render("before")

b = site.builder(seed=7)          # refuses what restore() could not undo
...build...
b.finish()

if site.check():                  # violated zones, then uncovered files; [] is clean
    site.restore()                # the build never happened
else:
    print(site.diff((x0, 60, z0), (x1, 90, z1)))   # what it changed, block by block
    site.save.save()
    site.render("after")
    site.accept()
```

The snapshot copies the region, entity and POI files the box (plus a
margin) can touch, byte for byte, into `<world>/worksites/<name>/` — and
records the files that *don't* exist, so a build that creates one is
undone by deleting it. Re-opening the same worksite resumes against the
snapshot and **refuses by file name if the world changed since**, or if
the snapshot's own copies are no longer the bytes its manifest recorded
(`resnapshot=True` rebases deliberately, keeping protected zones but
re-digesting them). `check()` reads through the open save, so it catches
in-memory damage before anything reaches disk. It returns a `CheckResult`,
a list of the violated zone names followed by the **uncovered** files —
every file `save()` would write that the snapshot does not hold, found the
way `save()` finds what to write: a region, entity or POI file of any
dimension, `level.dat`, the player file, a settings file. Those are exactly
what a `restore()` would leave behind, so `.zones` and `.uncovered` are the
two halves apart, and `if site.check():` still means something is wrong.
Reading a file is not a change; and once `save()` has run there is nothing
unsaved left to name. `open()` and `restore()`
both refuse while Minecraft has the world open, and `restore()` also
refuses a snapshot whose own bytes no longer match the manifest — writing
corruption over a world is worse than the build it was undoing. `accept()`
stamps the manifest and keeps the snapshot — disk is cheap, worlds are not.

### A worksite's name, and what is already there

A worksite's name is its directory, `<world>/worksites/<name>/`, and a world
is copied from one system to another, so a name is refused (an `NBTError`,
before anything is read or written) unless it is one plain directory there on
every system. `worksite_directory` is the rule, and returns that directory:

```python
from heaton_voxel.craft import worksite_directory

worksite_directory(world, "harbor")     # <world>/worksites/harbor
worksite_directory(world, "harbor.")    # NBTError: Windows reads it as harbor
```

Refused: an empty name, `.` and `..`; a separator of either kind; a colon,
which on Windows makes `C:x` a path on drive C, wherever the world is, and
`name:x` a stream of a file; the rest of what Windows refuses in a name,
`<>"|?*` and the control characters; a name ending in a space or a period,
which Windows drops, so `harbor.` is another session's `harbor` there; the
names Windows keeps for its devices — CON, PRN, AUX, NUL, CONIN$, CONOUT$,
COM1 to COM9 and LPT1 to LPT9, with ¹²³ beside the digits — in any case and
whatever follows a period (`nul.txt`, `Con .x`); a name beginning
`.retiring-` in any case, which is what a retire cut short leaves; and,
behind those, a name the system's own path module, `ntpath` or `posixpath`
resolves anywhere but directly under the worksites. The device table is the
standard library's and is held to `ntpath.isreserved` where that exists
(Python 3.13 on); `path=ntpath` asks what Windows makes of a name, which is
how the tests read every name as Windows would on every system.

The one rule holds wherever a name becomes a path. `open` holds a name to it
even when `directory=` puts the snapshot elsewhere, since the name is what
lists a worksite and rolls it back, so a dry run into a scratch directory
refuses what a write would. `rollback` holds it where the name is the
directory; given `directory=`, the name is only what its messages call it,
since refusing an undo over a label would cost more than it saves. `retire`
holds a `.retiring-<name>` to the rest of the rule. `render(label)` holds its
label to the rule too, all but the retiring prefix, since `<label>.png` is a
file in the worksite's own directory: `render("../../x")` would write past
it, and `render("files/x")` among the snapshot's copies. `list_worksites`
lists a directory whose name fails it as `misnamed` and never reads inside
it, and `worksite list|rollback|retire` refuse or flag what the library does.

Beside the name, **no write takes its snapshot into, or removes, a directory
that holds no `manifest.json`**. JeffWorld's `worksites/building-swap-backup`
is a backup made by hand: `open` under that name once would have taken its
snapshot into it, and a `retire` of the name would then have removed the
backup along with it. `open` refuses such a directory unless it is empty --
an empty one holds nothing to lose, such as a directory a caller makes in one
step to claim a name, or one straight from `mkdtemp` -- and refuses a file or
a link to nothing in its place. It makes each directory it needs with
`os.mkdir`, which makes one or finds one in a single step, so one somebody
makes meanwhile is judged as one that was there. A first snapshot that stops
short takes out what it made, its directory and a `worksites/` it created
with it, so a failed open leaves nothing behind to refuse the next; the
manifest is written last, so a snapshot that has one had finished, and stays
whole for the next open to resume.

A resume checks the snapshot's own copies too, as `restore()` does, before
anything is built on them: a build on a rotten snapshot would have no way
back, since the restore that should undo it refuses. The world has not
changed since a clean snapshot, so its files are still the bytes the copies
were taken from, and the refusal says `resnapshot=True` takes it again from
them, its zones kept. It costs a hash of the copies, the same bytes the drift
check already hashes in the world (about 35 ms per 100 MB from a warm cache,
measured 2026-11-23), and `diff` hashes none of those copies again.

### Building inside it, and seeing what the build changed

`site.builder(seed=0, allow=(), palette=None)` is a `Builder` over the
site's save and dimension carrying the worksite's guard (`b.guard`), and
**it cannot write where the rollback could not follow it**. Every write it makes is admitted
after every other check and before the first block moves, and a call
refused is refused whole — one `craft.Refused` with a fault per file and
per zone — with nothing written:

* **a region file the snapshot does not hold.** A block write reaches the
  file of its own chunk and of the eight chunks around it, because
  `finish()` relights those and settles connections a block across the
  border; so a write in the last chunk column of a held region is refused
  when the region next door is not held, though its own file is. Coverage
  is the manifest's list of files, region by region, so a write anywhere
  in a held region is restorable — including outside the box `render()`
  draws. A spawn needs its own region's entities file.
* **a protected zone**, read from the manifest at every write, so a zone
  protected after the builder was made holds it too. Strictly: a write of
  the state already there is refused, and a placement is refused when a
  neighbor it may re-derive — a fence, wall, pane, gate or stair beside it
  — stands in a zone, whether or not its state would change. A zone is
  block content; it does not keep entities out.
* **`finish()`** refuses, before heightmaps, POI and light, when its
  connection pass re-derived a fence or stair inside a zone. What connect
  changes cannot be known without running it, so this is the one refusal
  after a write, and it puts every zone cell it rewrote back before it
  raises: the zones are as `finish()` found them, the connections it
  settled outside them stay, and the build is in memory and unsaved.
  Asking again refuses again; `finish(connect=False)`, on the same
  builder, is the finish that leaves zones alone.

As on the write path, a surface drawn from its mix as it is written (a
road's) draws nothing from `rng` when the guard refuses it, and a refused
spawn draws no yaw; `pave` draws while it plans, before the guard is
asked, and puts `rng` back when refused; `ornamental_tree` draws while it
plans too, so a refusal there leaves `rng` past those draws.

`restore()` ends every builder the site handed out — their save is the
world it undid — so from then on anything one does there raises a plain
`NBTError`, never a `Refused`, whatever else would have refused it: a
write, a finish, a read of the ground, `b.save` itself, before a state is
checked or a keep-out consulted. `site.builder()` again makes a live one.
`Builder(save, guard=)` refuses a guard made for another save or a
`dimension=` other than the worksite's. The guard only reads, so a guarded
build that is admitted encodes byte for byte as the same build through
`Builder(save)`.

```python
d = site.diff((x0, 58, z0), (x1, 64, z1))         # {(x, y, z): CellChange}
assert set(d) == planned                          # changed exactly what was planned
assert all(c.before.name == "minecraft:water" for c in d.values())
lost = [cell for cell, c in d.items()             # a named block, gone or turned
        if c.before is not None and c.before.name in GROVE]
site.diff(c1, c2, save=MinecraftSave.load(world)) # after save(): what reached disk
```

`site.diff(corner1, corner2, *, save=None)` is **what the build actually
changed**: a `SiteDiff`, a dict of every cell in the box whose block state
differs from the snapshot's, keyed `(x, y, z)` in sorted order, each a
`CellChange(before, after)` — `before` read from the snapshot's own copies
of the region files, `after` from `save` (the site's own by default,
unsaved edits included; any save of the same world, such as a fresh load
after `save()`, for what reached the disk). `None` on a side is no block
there: no chunk, or outside the world. `SiteDiff.box` is the box compared.
This is the content truth the Builder's journal is not: whoever wrote a
cell, the diff has it, and a cell written with the state it held is not in
it. It is empty after `restore()`, and block states only — light,
heightmaps, biomes and entities are not compared. It refuses (`NBTError`)
a corner without a `y`; a box reaching a region file the snapshot does not
hold, since there is no "before" there; a snapshot whose copies under the
box no longer match the manifest, as `restore()` refuses one; a `save` of
another world; a manifest that cannot be read; and a chunk that differs
from the snapshot's and cannot be read on either side — "could not read"
never reads as "unchanged". A chunk whose bytes are the very bytes the
snapshot holds is unchanged whether or not it decodes (an old chunk the
game never converted, say): the same bytes are the same states. A corner
is floored to the block it is in, as `protect()` reads one — `-330.5` is
block `-331`. It only ever reads the snapshot.

### Undoing a build after the session that made it

The drift refusal has a consequence that looks like a bug the first time it
bites: **once a build is saved, its own bytes are drift.** From the digests
alone there is nothing to tell a build you meant from a week of somebody's
play on the same regions, so a later session cannot reopen the worksite —
and `resnapshot=True`, the documented way past that refusal, would rebase
the baseline onto the very build you wanted undone. `open()` is therefore
never the way back, and should not learn how to be.

```python
Worksite.rollback(world, "harbor", dry_run=True)   # what would move
print(Worksite.rollback(world, "harbor"))          # and move it
# <RollbackResult put back 1 file, 2 already matched,
#  snapshot taken 2026-08-24T23:25:01+00:00, accepted 2026-08-24T23:25:01+00:00>
```

`rollback` reads the manifest, checks every snapshot file still matches the
digest recorded for it, and puts those bytes back without `open()` in the
path at all. A manifest that is missing, cannot be read, is not JSON, or
records no files is refused by name with an `NBTError`, never a parser's
traceback, and one the process may not open is reported as unreadable,
never as missing. It is
deliberately **terminal** — it hands back a `RollbackResult`, never a
worksite, so nothing can go on to build against a baseline it has just
reverted. Open the worksite again afterwards to rebuild: the world matches
the snapshot once more, so the resume comes back clean and against the
*original* baseline, not a rebased one.

It also cannot tell what it is overwriting, and says so rather than
pretending otherwise. `dry_run=True` names every file first, and the result
carries the snapshot's own `taken`/`accepted` dates — an accepted worksite
is the one most likely to have been played in since, and that is where it
shows. `removed` names which of the files go by deletion (recorded absent,
or a sidecar the build made) rather than by having the snapshot written
over them.

### Finding a worksite, and looking before undoing one

```python
from heaton_voxel.craft import list_worksites

for entry in list_worksites(world):        # one per directory, in name order
    print(entry.name, entry.accepted, entry.paths, entry.problem)
```

`list_worksites` reads manifests, and each directory's size by `stat` — no
save is loaded, no world file hashed. Every directory under `<world>/worksites/` is listed,
including one without a manifest (`has_manifest` False: a backup somebody
made by hand) and one whose manifest cannot be read (`problem` says why), so
a damaged record neither hides the others nor reads as no worksite at all; a
directory the process may not look into is the second kind, never the first,
and a `worksites/` it may not list is refused. A path with no `level.dat` is
refused rather than listed as empty. `world` is the path the manifest
recorded, which differs from the save it sits in when the save was copied;
`sidecars_tracked` is False for snapshots older than `.mcc` tracking, which a
restore leaves alone. `size` is the bytes a directory holds, a hand-made
backup's as much as a worksite's, and None if some of it cannot be looked at.
A directory whose name is no worksite's — made by hand, or by a version that
let such names through, on a system that takes them — is listed `misnamed`
and never read, since on Windows a name ending in a period or naming a device
reads some other file: `problem` says why, `size` is None and `has_manifest`
True, since nothing says there is none. Renamed by hand to a plain name, it
reads like any other.

The command line over both only looks, and `worksite list` ends with what
the save's snapshots come to:

```
python -m heaton_voxel worksite list <world>
python -m heaton_voxel worksite rollback <world> <name> [--dry-run]
```

`worksite rollback` runs `Worksite.rollback(..., dry_run=True)` — every
refusal the real undo makes, nothing moved — and prints the plan: `restore`
or `delete` for each file with its last-written time, flagged `written after
the build was accepted` where the mtime says so (a hint: a plain copy resets
it), the other worksites over the same files whose builds there would go
back with it, the sidecar caveat and any note. Snapshots copy whole region
files, so every *later* worksite is named, and so is every earlier one not
accepted before this snapshot was taken — two sessions open over the same
region at once undo each other — while one whose manifest does not read, or
a misnamed directory nothing reads, is named as unchecked rather than left
out. **There is no `--write`.** A
rollback overwrites whatever is in its files now, and in a played world one
region is commonly covered by several worksites and rewritten for months
after each was accepted; the undo stays a deliberate
`Worksite.rollback(world, name)` call, which the output ends by naming.
Exit status is 0 when everything read, 1 when a manifest could not be read
(any, for `list`, which prints a misnamed directory `MISNAMED` and counts it
too; another worksite's, for `rollback`, which then cannot say whether that
build goes back too), and 2 for a refusal — a name that is no worksite's
among them — with the reason on stderr.

| call | does |
| --- | --- |
| `Worksite.builder(*, seed=0, allow=(), palette=None)` | a `Builder` over the site's save and dimension whose every write is admitted by the worksite's guard (`.guard`): refused before it writes in a region file the snapshot does not hold, reaches one through the chunks `finish()` settles, or touches a protected zone; ended by `restore()`. `palette` is the Builder's own |
| `Worksite.check()` | a `CheckResult`: the violated zones, then the files `save()` would write that the snapshot does not hold; `.zones`, `.uncovered` |
| `Worksite.diff(corner1, corner2, *, save=None)` | a `SiteDiff` of every cell whose state differs from the snapshot's, `{(x, y, z): CellChange(before, after)}`, sorted; `.box` |
| `Worksite.rollback(world, name, *, directory=None, dry_run=False)` | reinstate a snapshot from any process; returns a `RollbackResult`. `name` is held to `worksite_directory` unless `directory` is given |
| `Worksite.restore(*, dry_run=False)` | the same, for the session that still has the worksite open; ends the builders `builder()` handed out |
| `Worksite.retire(world, name, *, dry_run=True)` | what removing an accepted worksite's snapshot would free and lose; with `dry_run=False`, remove it. Returns a `RetireResult` |
| `RollbackResult.files` / `.removed` / `.deleted` / `.already` / `.taken` / `.accepted` | what moved, which of those were deletions (and how many), what already matched, and how old a baseline it is |
| `worksite_directory(world, name, *, path=os.path)` | `<world>/worksites/<name>`, or an `NBTError` saying why `name` is no worksite's on some system; `path` is the module that joins the answer, `ntpath` to ask what Windows makes of a name |
| `list_worksites(world)` | every worksite a save holds, as `WorksiteSummary`, in name order; refuses a path with no `level.dat` |
| `WorksiteSummary` | `.name`, `.directory`, `.has_manifest`, `.problem`, `.world`, `.dimension`, `.box`, `.margin`, `.created`, `.accepted`, `.copies` / `.absent` (files snapshotted / recorded absent), `.paths`, `.zones`, `.sidecars_tracked`, `.note`, `.size`, `.misnamed` (a name that is no worksite's: never read) |
| `RetireResult` | `.name`, `.taken`, `.accepted`, `.size`, `.files`, `.zones`, `.note`, `.dry_run`, `.leftover` / `.leftover_size` (an earlier retire's `.retiring-<name>` that goes too, or None) |

### Retiring a snapshot

A snapshot is a whole copy of every region file a build reached, and `accept`
keeps it, so a save's worksites grow with every build until somebody decides
one is settled.

```python
plan = Worksite.retire(world, "old-plaza")            # looks: removes nothing
print(plan.size, plan.files, plan.zones, plan.accepted)
Worksite.retire(world, "old-plaza", dry_run=False)    # removes the snapshot
```

```
python -m heaton_voxel worksite retire <world> <name> [--delete]
```

`retire` removes that worksite's own directory and nothing else, so what the
build made stays built and all that goes is the way back to just before it,
with the protected zones it held. No other worksite leans on it, since each
snapshot is a whole copy; one taken earlier over the same files still goes
back past this build, with everything since. The command says all of that
before it does anything: the size, the dates, the zones and any note, then
the earlier snapshots over these files, how many of them each covers, and the
later ones.

It may have a `--delete` where `worksite rollback` has no `--write` because it
moves no file of the world: what it costs is an undo, never a build. It is a
dry run unless told otherwise, from Python as much as from the command line.

Refused, with nothing removed: a name that is no worksite's
(`worksite_directory`), but for the `.retiring-<name>` a retire cut short,
which is held to the rest of that rule; a path with no `level.dat`; a world
open in Minecraft; a worksite that is not there; a link; a directory with no
manifest, since a
backup somebody made by hand is theirs to judge; a manifest that does not
read, since nothing then says what would be lost; and a worksite never
accepted, since nothing then says its build is settled and the snapshot may be
its only undo. A session that saved without `accept` leaves one of those for
good, because `open` refuses a saved build as drift, and `rollback` does not
stamp one either: such a snapshot stays until a person judges it and removes
its directory by hand.

The directory is renamed before it is deleted, so a delete cut short leaves
`.retiring-<name>` and never part of a snapshot under the name that restores
from it. `list` names that directory for what it is, nothing counts it as a
worksite however much of its manifest is left, and `retire` on that name
finishes the job. A leftover of that kind standing where a later retire of
the same name renames to goes first, and the look says so: `leftover` names
it and `leftover_size` gives its bytes, and `worksite retire` prints it and
counts it in what `--delete` frees. One there that is a link, no directory,
or a directory listed under another spelling — a system that reads names
without their case finds `.Retiring-<name>` at that path, which no retire
made — is refused and left for a person. Exit status is 0 when everything
read, 1 when a look could not read another worksite's manifest (`--delete`
goes on, or one damaged record would stop all cleanup), and 2 for a refusal,
with the reason on stderr.

### A whole session

[`examples/craft_session.py`](examples/craft_session.py) is one, start to
finish, in the order every real one should run, and
[`examples/palettes.py`](examples/palettes.py) holds the two styles it
builds in, `ROMAN` and `LAB`, each role read off the build it is named for:

```python
from palettes import ROMAN

site = Worksite.open(world, (x0, z0), (x1, z1), name="craft-session")
b = site.builder(seed=7, palette=ROMAN)
site.protect(corner1, corner2, name="beside the lot, north")  # and east...
with b.stage("ground"):
    b.level_pad(x0, z0, x1, z1, y, name="lot", over_water="fill")
with b.stage("house"):
    house = b.shell(..., Facade(b.palette["wall"], ...),   # rules take a role
                    roof=Roof(..., block=b.palette["roof"], ...), attic=...)
    b.doorway(*house.walls["south"].door(dx), door="minecraft:iron_door")
    b.flight(StraightStair(...), floor_y=upper)
    b.furnish([...], room=room, doorstep=doorstep)
with b.stage("lane"):
    b.road(points, through=("lot",))                 # the palette's road
    b.line_lamps(points, post=..., lamp=..., light_level=NO_SPAWNS,
                 through=("lot",))
report = b.finish()
# then: report.unsupported against what stood before, site.check(),
# reachable() from the doorstep to the top story and back, spawnable() over
# what was lit, site.diff() -- and only then site.save.save(), site.accept()
```

It protects the land round a 32-block lot -- four strips two blocks out,
past the one block `finish()` settles connections in -- levels the lot and
builds a two-story house under a gabled roof (an iron door with its
buttons in the lab's palette), a lane lit by `line_lamps`, a square
`pave`d to `NO_NEW_SNOW_OR_ICE` with a villager in it, and a solid watch
tower crowned by `battlement` over its shell's `perimeter`, its deck lit
flush by `light_cells`, since nobody climbs to it and monsters would. The
legacy writers read the palette for every material left out; `Facade`,
`Roof` and `battlement` are handed `b.palette[role]`; and what a palette
has no role for -- the lamp post, the door, a flight's stair -- is a small
table in the example, `FITTINGS`, per palette (the furniture is the same
in both). `run(world, x, z, *, palette, y=None, name, write=False)`
returns its `Session` -- what each writer reported, the finish report, the
faults it added (none), the check, the walk, the spawns, the diff, the
journal's cells and its writes by stage, and the rollback's dry run -- and
`main(argv)` is the command line:

```
python examples/craft_session.py <world> --at X Z [--palette roman|lab] [--y Y] [--write]
```

Without `--write` the worksite's snapshot goes in a temporary directory and
nothing is written to the world at all; with it, the snapshot stays in
`<world>/worksites/<name>/`, and the build is saved only once every check
has passed, then read back from disk against the diff, accepted, and the
`worksite rollback` plan printed. A failed check exits 1 having restored
nothing, since nothing of the session's reached the disk: a restore then
could only put the snapshot back over whatever else wrote the world
meanwhile. Once the build is saved nothing raises: a read-back that fails
or differs exits 1, saved and not accepted, and a render or a rollback
report the game's opening the world prevents is a note.
`tests/test_examples.py` runs it on copies of the fixture in both
palettes, and makes each check fail in turn.

---

## `heaton_voxel.craft.light` — block light, derived

Stored light is baked and `reset_lighting` throws it away, so after an edit
nothing on disk says how bright a cell will be. This runs the flood the
game's light engine runs -- every emitter radiating its strength, one level
lost per block crossed, none at all into a solid block -- over a box, with
an `overlay` of blocks the world does not hold yet, so "will this melt, will
this freeze, will this spawn" is answered before anything is written; and
`plan_lights` decides where the lamps go so that it will not.

```python
from heaton_voxel.craft import (MELT_ICE, durable_emission, light_occlusion,
                                plan_lights, simulate_block_light)

field = simulate_block_light(save, (x0, 55, z0), (x1, 66, z1),
                             overlay={(x, 61, z): "minecraft:sea_pickle[pickles=4]"})
field.level(x, 62, z)            # 0..15; 0 anywhere outside the field
field.below(cells, MELT_ICE)     # [(x, y, z, level)] under a threshold
field.emitters                   # [(x, y, z, strength)] the flood started from
simulate_block_light(save, c1, c2, durable=True)    # only the light that lasts
durable_emission("minecraft:copper_bulb[lit=true]")  # 4: it weathers
light_occlusion("minecraft:oak_slab[type=bottom]")   # six face masks, down whole

plan = plan_lights(save, targets, 12,
                   {(x, 63, z): "minecraft:glowstone" for x, _, z in targets},
                   lattice=lambda key: key[0] % 4 == 0 and key[2] % 4 == 0,
                   at_most={lid: 10}, overlay=surface)
plan.lamps          # {key: {cell: BlockState}}: the chosen fixtures, by key
plan.overlay        # all of them as one plan, in cell order: write it, or check it
plan.dark           # [(x, y, z, level)] left under the level
plan.over           # [(x, y, z, level, limit)] lit past an at_most limit
plan.blocked        # targets inside an opaque block that gives off nothing
plan.excluded       # {key: why} for candidates never considered
plan.lit_before, plan.from_lattice, plan.patched, plan.field
plan.require()      # Refused with every dark and over cell as .faults, or the plan
```

The field reaches `margin` (15) blocks beyond the box on every side, because
a lamp fifteen blocks outside the box still lights its edge. Rules are the
game's, verified against the unobfuscated 26.3 jar: `max(1, dampening)` per
step, water and ice cost 1 like air, a full opaque cube 15 -- and a step is
stopped outright where the two blocks' shapes close the face between them
(`LightEngine.getOcclusionShape`, `light_occlusion`): the solid half of a
slab, the back of a stair, the underside of a snow layer, and the seam
between a bottom slab and a top slab side by side, whose two half faces make
one whole one. So a lamp set under lying snow does not light the snow, and a
top-slab ceiling holds the light under it. Emission, dampening and faces are
the game's own numbers for every block state, read from `craft.block_facts`
(generated by `tools/probe_block_shapes.py` from the jar) with omitted
properties taking their defaults: a bare `campfire` is lit and gives 15, a
bare `redstone_lamp` gives 0, a sea pickle gives `3 + 3 * pickles` only while
waterlogged. `tests/test_light.py` holds the flood to the light the game
itself stored in both fixture regions, cell by cell: it is never brighter,
and the game is never brighter except by light from outside the sample. **An
id the game does not have is air**, because air is what the game loads it as,
and one with no namespace is minecraft's (`stone` is `minecraft:stone`); a
cell in a chunk the world never generated stays solid and dark, so light from
where nothing is known is not counted. The game keeps light one section past
the top and the bottom of the world, and reads every block there as air, so
the flood does too: a lamp in the top layer lights the cell a walker on it
stands in, and a floor laid at the build limit is lit like any other. The
thresholds worth keeping beside it are named (see
[light levels](#light-levels-the-rules-a-lamp-is-for)): ice melts at block
light 11 (`MELT_ICE`), and water freezes below 10 (`NO_NEW_SNOW_OR_ICE`), so
10 is a dead band where nothing changes. Judged tier, Python only.

**Not all light lasts.** `durable_emission` is what a state keeps with
nothing powering it and nobody acting on it, never more than
`light_emission`: a lit furnace, blast furnace or smoker goes out on its
first tick with nothing in it, lit redstone ore fades, a lit redstone lamp
goes dark at its next block update unless something powers it, fire burns
out off netherrack, a flow of lava drains, and a trial spawner goes dark
for its cooldown -- all 0 -- while a vault keeps the 6 it gives off with
nobody near and an unwaxed copper bulb the 4 it weathers down to (wax it to
keep 15). It is judged from the state alone, so a lamp held lit by a lever
counts as dark, the direction that adds a lamp rather than leaving a floor
dark. Every other light source is named as lasting, and the test fails by
name when a game update adds one neither table has judged.
`simulate_block_light(..., durable=True)` floods with it; the default
counts every source as it stands, the light to hold a ceiling to. The
Builder's lamps (`pave`, `light_cells`, `hang_lamps`, `shaft`, `basin`)
are credited with the light they keep: `redstone_lamp[lit=true]` is
refused, saying it does not last, and a lit copper bulb is counted at 4.

**`plan_lights` is the guarantee.** `targets` are the cells whose light the
game reads (a walker's feet cell, an ice cell that must thaw) and `at_least`
the level each needs, 1 to 15 or a named one (`NO_SPAWNS` read for
`dimension`), reached by the durable flood over the world as
it is plus `overlay` plus the lamps chosen -- so a wall gets a lamp on each
side, a lamp already in the world is counted and one somebody broke is not.
`candidates` maps a key cell to a block (a lamp there) or to a whole fixture
`{cell: block}`: a lantern with its chain and the block it hangs from. A
candidate with no lasting light is refused by name. `lattice` proposes keys
to try first — a predicate on keys, tried in key order, or a sequence of
keys, tried in the order given — each placed if it lights a target still
dark; the rest are patched in greedily, the one lighting the most dark
targets first, ties to the lowest key, so the plan does not depend on the
order candidates came in. The Builder's floors pass a sequence: their lattice
and the arithmetic's patches, in the order it found them, so on open ground
the plan is the one the arithmetic made. A fixture that changes the shape of
the world (an anchor, glowstone in a path) shades what an earlier lamp lit,
which only a fresh flood sees, so the plan re-floods and patches again, up to
eight times. `at_most` holds cells to a ceiling, 0 to 14 -- an ice lid over a
room that must stay frozen: a candidate that could light one past its limit
by the taxicab bound (every step costs at least one, and a shape only ever
takes light away, so the bound holds whatever stands between), or that makes
any cell more transparent and so could let the world's own light through, is
excluded with its reason, and the final check counts every source as it
stands, transient ones included. Dark is a result, not an exception, as
stranded is for `reachable`; `require()` is the refusal. The world is read
only as far past the targets, the limits and the fixtures as light that could
decide them travels — `15 - at_least` blocks, or `14 -` the lowest limit — so
every target at the level and every limit passed reads exactly, and a dark
target's reported level counts only that light; `plan.field` covers that
much. A candidate's own flood is aimed at the dark targets, which leaves a
lamp hung over a floor flooding the column under it rather than the ball
around it. On a 64 x 64 stone floor, planning glowstone for every cell takes
about 0.08 s at level 12 and 0.35 s at level 1.

### Light levels: the rules a lamp is for

A light level is worth asking for by the rule of the game it meets, so the
ones the game has a rule for are named, each read off the 26.3 jar, and the
Builder's light writers — `pave`, `light_cells`, `hang_lamps`,
`line_lamps`, `shaft` with a light and `basin` with a `lamp=` — take one
of them, or any level 1 to 15, and no default:

```python
from heaton_voxel.craft import (MELT_ICE, MELT_SNOW, NO_NEW_SNOW_OR_ICE,
                                NO_SPAWNS, LightLevel, DimensionLightLevel)

b.pave(x0, z0, x1, z1, 64, light_level=NO_NEW_SNOW_OR_ICE)
b.pave(x0, z0, x1, z1, 64)          # TypeError: pave needs light_level=, ...
NO_SPAWNS.at("minecraft:the_nether")   # 8
MELT_SNOW == 12, str(MELT_SNOW)        # True, "12"; repr is "MELT_SNOW (12)"
```

| name | level | the game's rule | what a floor lit to it does |
| --- | --- | --- | --- |
| `NO_SPAWNS` | 1 in the overworld and the end, 8 in the nether | `Monster.isDarkEnoughToSpawn`: block light over the dimension type's `monster_spawn_block_light_limit` (0) refuses a spawn; where the limit is 15, as in the nether, a light level over its `monster_spawn_light_level` (7) does | nothing on the Monster light rule spawns on it — `survey.spawnable`'s scope |
| `NO_NEW_SNOW_OR_ICE` | 10 | `Biome.shouldSnow` and `Biome.shouldFreeze`: block light under 10 | no snow settles and no water freezes; what lies there already stays |
| `MELT_ICE` | 11 | `IceBlock.randomTick`: block light over 11 less ice's dampening, 1 | ice melts |
| `MELT_SNOW` | 12 | `SnowLayerBlock.randomTick`: block light over 11 | snow lying on it melts |

`NO_SPAWNS` is one past `MONSTER_SPAWN_LIGHT`, which lives here beside it
(`craft.survey` imports the same table), and so comes from the dimension
types the probe vendors out of the jar; a dimension whose rule is not known
is an `NBTError` rather than a guess. It is a `DimensionLightLevel` and,
deliberately, **not an int**: a literal `1` is 1 in every dimension and
`NO_SPAWNS` is 8 in the nether, so `NO_SPAWNS == 1` is false and `int()` of
it is a `TypeError` saying so. The writers and `plan_lights` read it for
their dimension, and report the number they planned to
(`PaveResult.light_level`, `LineLampsResult.light_level`,
`ShaftResult.light_level`, `LightPlan.at_least`).
The other three are `LightLevel`s: ints, equal to their number and printing
as it, with `.name` and `.rule`. `MELT_LIGHT`, the older name `craft.build`
keeps, is `MELT_SNOW` — the same object.

The choice is most of the lamps. A glowstone floor's lattice is laid
`2 * (15 - level - 1)` apart: 4 at `MELT_SNOW`, 8 at `NO_NEW_SNOW_OR_ICE` —
a quarter as dense — and 26 at `NO_SPAWNS` in the overworld, a forty-second
as dense. A real floor's edges add lamps of their own, lit along the edge
from the margin the lattice leaves, and how many depends on where the floor
sits against the lattice, which is laid in world coordinates rather than
from the floor's corner. Over every placement against it, a 208-block
square took 5,460 to 5,461 lamps at `MELT_SNOW`, 1,403 to 1,430 at
`NO_NEW_SNOW_OR_ICE` (still about a quarter) and 144 to 172 at `NO_SPAWNS`
(a thirty-eighth to a thirty-second, a thirty-fourth at the median); a
30-block one took 121, 36 to 41 and 5 to 9, which on a floor that small is
mostly edge.

## `heaton_voxel.craft.audit` — a build already standing, judged

A `Builder` checks what it writes before it writes it. A paste from the app
or a schematic checks none of that, and every picture draws it finished.
`audit` puts the same questions to what stands in a box, whoever built it.

```python
from heaton_voxel.craft import audit

found = audit(save, (x0, y0, z0), (x1, y1, z1), start=(dx, dy, dz))
print(found.report())
found.clean        # nothing found
```

| `Audit` | what it holds |
| --- | --- |
| `.unsupported` | every `Unsupported`: what the game will not keep, and doors nothing opens |
| `.flowing` | every `WaterBody` with moving water in the box, largest first; a settled flood has nowhere left to go, so `contained` passes it and this does not |
| `.leaks` | every `Leak` the box's water runs through at the next block update, by the model `contained` keeps: every side the game's rules allow, so it can name a side the game would not take first, and never misses one |
| `.heightmaps` | `{(chunk_x, chunk_z): {map name: columns wrong}}` |
| `.walk` | the `ReachMap` from `start=`, the block you stand on, or `None` where none was named: only the caller can say where a build is entered. `.stranded` is its one-way cells |
| `.skipped` | `{(chunk_x, chunk_z): why}`: never generated, unfinished, or saved by 1.17 |
| `.clean`, `.report()`, `.box` | nothing found (as far as it read); the findings in words; the box |

Read-only, and nothing here refuses: a one-way door or a fountain may be what
was meant, so a finding is a thing to look at. A chunk that cannot be read
raises a plain `NBTError`, since could-not-read must never pass for clean.
`allow_jump=False` walks without jumping. The command line is `python -m
heaton_voxel audit <world> --box X1 Y1 Z1 X2 Y2 Z2 [--from X Y Z] [--no-jump]
[--dimension D]`, whose coordinates take `~`; it exits 0 when nothing was
found, 1 when something was, and 2 for a refusal.

## `heaton_voxel.craft.render` — pictures, for eyes not pipelines

Read-only, and the other half of the judged tier: the block color table is
best-effort game knowledge — unmatched blocks draw gray and are counted on
the returned `ColorMap` (`colors.unknown`, most frequent first), and a
stair, slab or wall the game has is drawn in the color of the block it is
cut from. The tables themselves live in `craft.colors`, below. `render_area`
draws what a stored map says, so it reads every finished chunk it touches
against its blocks, and `colors.stale_maps` is `{(chunk_x, chunk_z): columns}`
for the map it drew from, which the CLI prints as a warning: a build pasted
without a rebuild draws as the ground under it, and nothing else would say so.

`render_elevation(save, side, corner1, corner2, path, *, dimension=None,
scale=1, shade=True, colors=None)` draws a box as you see it from outside.
`side` is the compass word you stand on, so `"south"` looks north at its south
face, and each pixel is the first thing a look straight in meets inside the
box. That is what `render_slice` cannot show: a slice is one plane, so glass set
back behind its piers and a cornice proud of its wall are in different
pictures. It is as you would see it, west on your left looking north and on your
right looking south, and `shade` darkens what stands behind the plane most of
the picture stands in, so a recess reads as one. Glass stops a look, as a block.

```python
from heaton_voxel.craft import render_area, render_slice

render_area(save, (x0, 0, z0), (x1, 0, z1), "site.png", scale=4)
render_slice(save, "x", 169, (0, 55, z0), (0, 150, z1), "profile.png")
render_plan(save, 66, (x0, 0, z0), (x1, 0, z1), "floor.png", scale=4)
```

`render_area` is a top-down map of a box: each column its surface block (any
of the four heightmaps), shaded by slope, water darkened by its depth as
`walk_surface` reads it (so a lake an edit's `rebuild_heightmaps` stripped of
`OCEAN_FLOOR` keeps its depth, and kelp at the surface is darkened with the
water around it while a waterlogged stair on the seabed is drawn as the bed
it is); black is ungenerated, magenta unreadable — the same vocabulary as
`world_map.py`, which now builds on this module. `render_slice` is a vertical
cutaway along one plane, the picture that answers "did the stairway actually
reach the dungeon": open sky and covered interior are shaded differently, so
caves read as caves. `render_plan` is the third permutation — a horizontal
cut at one `y`, the architect's floor plan. It answers what an area map
cannot, because an area map draws the roof over the whole building: where the
doors are, whether a wall is solid or has a gap, whether a room is enclosed
at head height. Air is shaded on the same reasoning as `render_slice` — open
air draws light, air with something above it draws cave-dark — so a room
reads as a room and a courtyard as a courtyard. `y` is ignored by
`render_area`, honored by `render_slice`, and supplied as its own argument to
`render_plan`; `scale` repeats pixels, nearest-neighbor.

Also here: `PNGWriter`, a streaming stdlib-only PNG encoder (rows in, flat
memory), and `ColorMap`. There is a CLI:

```
python -m heaton_voxel render <world> --area X0 Z0 X1 Z1 -o site.png --scale 4
python -m heaton_voxel render <world> --plan 66 X0 Z0 X1 Z1 -o floor.png
python -m heaton_voxel render <world> --slice x 169 20 164 55 150 -o profile.png
python -m heaton_voxel render <world> --elevation south X0 Y0 Z0 X1 Y1 Z1 -o face.png
```

### Machines as text: `machine_text`

```python
from heaton_voxel.craft import machine_text

print(machine_text(save, 64, (x0, 0, z0), (x1, 0, z1)))               # kind
print(machine_text(save, 64, (x0, 0, z0), (x1, 0, z1), mode="power"))
print(machine_text(view, 64, c1, c2, mode="fault", legend=True))      # a PlanView
```

A machine is drawn as text rather than pixels, since what decides it --
which way a repeater points, which sides a dust joins, the signal a cell
holds -- is not a color. `machine_text(view, y, corner1, corner2, *,
mode="kind", legend=False, overlay=None, dimension=None)` cuts one height of
a box at two characters a cell, north up the page and east to the right,
with `x` rulers above and `z` labels down the side, the corners' own `y`
ignored, as `render_plan` takes them. `view` is a `PlanView`, or a save read
through `PlanView.over(save, overlay=overlay, dimension=dimension)`, so a
plan not yet written is drawn standing in its world. `MACHINE_MODES` are its
three views:

- `"kind"`: each block by the game's own classes, its first character from
  `MACHINE_GLYPHS` and its second the arrow its row draws -- the way a
  repeater's signal leaves, the block a lever or a torch hangs on, the way a
  piston pushes. It reads the blocks alone, every arrow a function of the
  state, so it draws a world that runs the experimental redstone too;
- `"power"`: the one number each cell shows, `redstone.power_level` -- `.`
  for none, a hex digit, `?` where the model cannot say;
- `"fault"`: each block's kind character and a mark from one
  `redstone.rest_state` over every cell of the cut that holds a block or
  could not be read: `!` a cell that would change at its next update with no
  stimulus, `?` one no rule judged, and `#` a piston powered and held back
  (`RestReport.jammed`), which extends at its next update once what holds
  it has gone: neither a cell that would change nor one not judged, and the
  writer refuses it, so drawn unmarked it would read as approved.

A cell that could not be read is `??`, and air two spaces. The power view
ends `"<n> cells read, <u> not judged."` and the fault view `"<n> cells read,
<j> judged, <f> would change, <u> not judged."` (a cell that could not be
read counted among those not judged) -- and, only where the report holds a
jam, `, <h> held back` after the cells not judged -- each then `This says it
sits as written. Nothing here has run it.` `legend=True` adds what each
character or mark means, and in the fault view each cell that would change,
each cell not judged and each piston held back (its cell, its block and
what holds it), with why, in cell order; a report with no jam prints as it
always did. Refused: a `mode` it does not draw
(`ValueError`); a `y` or corner that is not whole numbers, a `legend` that is
not a bool, and `overlay=` or `dimension=` with a `PlanView`, which carries
its own (`NBTError`); and the power and fault views over a world that runs
the experimental redstone (`Refused`), before the model is asked anything.
`Circuit.text(up)` is the same view of a circuit alone, every other cell air:
the lamp line of `heaton_voxel.craft.build.machines` (above) draws as

```
   0 0 0 0 0
   0 1 2 3 4
0 Ld----R>O
y=0, kind
```

a floor lever (`L`, on the block `d`own), two dust joined east and west
(`--`, the second character drawn `-` where a dust joins east so a line
reads unbroken), a repeater whose signal leaves east (`R>`) and a lamp.

`MACHINE_GLYPHS` is a tuple of rows `(class, chars, arrow, words)`, tried in
order: a block is drawn by the first row naming one of its classes
(`block_facts.classes_of`), never by its id; `chars` holds several
characters where the state picks one; `arrow` is a character drawn as it is,
or a rule -- `output` the side its signal leaves by, opposite its `facing`;
`on` the block it hangs on, by its `face` and `facing`; `facing`; `front`
the front of its `orientation`; `east` a dust's `-` where it joins east. The
arrows are `^` north, `v` south, `>` east, `<` west, `u` up and `d` down.
Rows are only ever appended, so a new one changes a picture only where it
draws a block it names.

| chars | block (class) | second character |
| --- | --- | --- |
| `.` `-` `\|` `+` | dust (`RedstoneWireBlock`): a dot, along x, along z, both ways | `-` where it joins east |
| `R` | repeater (`RepeaterBlock`) | its output |
| `C` `S` | comparator (`ComparatorBlock`), `S` subtracting | its output |
| `T` | redstone torch (`RedstoneWallTorchBlock`, `RedstoneTorchBlock`) | the block it is on |
| `L` | lever (`LeverBlock`) | the block it is on |
| `B` | button (`ButtonBlock`) | the block it is on |
| `_` | pressure plate (`BasePressurePlateBlock`) | `d` |
| `O` | redstone lamp (`RedstoneLampBlock`) | |
| `E` | observer (`ObserverBlock`) | its output |
| `P` `Q` | piston (`PistonBaseBlock`), `Q` sticky | the way it pushes |
| `=` | piston arm (`PistonHeadBlock`) | its facing |
| `M` | moving piston (`MovingPistonBlock`) | |
| `H` | hopper (`HopperBlock`) | where it sends items |
| `D` / `X` | dropper (`DropperBlock`) / dispenser (`DispenserBlock`) | the way it fires |
| `F` | crafter (`CrafterBlock`) | its front |
| `N` / `U` / `&` / `Y` / `@` / `*` | note block, copper bulb, TNT, daylight detector, target, block of redstone | |
| `s` / `h` | slime block / honey block | |
| `/` / `t` / `g` | door / trapdoor / fence gate | its facing |
| `r` | rail (`BaseRailBlock`) | |
| `c` / `b` / `f` | chest / barrel / furnace (`AbstractFurnaceBlock`) | its facing |
| `~` | water or lava, or a block that always holds water (no class names it) | `~` |
| `e` | a block entity no row names | |
| `$` | a signal source no row names | |
| `%` | a block that reads a signal and no row names | |
| `#` | a block that conducts | `#` |
| `:` | a block that does not conduct | `:` |

### `heaton_voxel.craft.colors` — the colors, in one public place

Every color the pictures draw, and every color the Unity app bakes: the
app's palette generators read these names and nothing private, so a color
changes here and only here.
The module is a leaf of literals that imports nothing from the package.

| name | is |
| --- | --- |
| `block_palette()` | name → RGB for every block named exactly (352, the dye families expanded); no air, which render draws as the background |
| `block_heuristics()` | the ordered `(needle, rgb)` substring rules; the first needle in a name wins |
| `WOOD_SPECIES` / `WOOD_FALLBACK` | the tree names that catch a wooden thing no rule names, and its color |
| `BLOCK_UNKNOWN` | the gray for everything else |
| `BIOME_COLORS` / `biome_palette()` | the 66 vanilla biomes of 26.2 and 26.4's `ice_caves` — chosen to be told apart, deliberately not the game's own greens. One behind 26.4: `dappled_forest`, new in 26.3, takes the plain forest's color until one is chosen, so the generator's audit against the 26.3 and 26.4 jars refuses |
| `biome_heuristics()` / `biome_color(name)` / `BIOME_UNKNOWN` | the biome fallbacks and the resolver over all three |

`ColorMap` resolves a block in the order the generated C# does — the
table; then, for a stair, slab or wall the game has and the table does not
name, the block it is cut from (`blockinfo.cut_shapes()`, which the block
generator bakes in as `CutFrom`), down the rest of the ladder; then rules,
wood, unknown — and `biome_color` likewise for biomes, so a reordering here
recolors worlds in both. So an oak stair is drawn as oak planks, a quartz
slab as quartz and a stone brick wall as stone bricks, where one gray used
to draw every stair and slab; a modded stair, which the game's registry
does not name, keeps the rules' stair-and-slab gray rather than a guess
from its stem. A cut whose block has no color (today five blocks, 26.3's,
since every cut 26.4 added draws in its block's color: cinnabar, sulfur,
their polished forms, and polished tuff) is unknown, and
counted on every call under that block, so `unknown` names the one entry
that would color all its cuts. Accessors hand out fresh copies.
`craft.biomes` still answers for the biome colors under its older names
(`BIOME_COLORS`, `UNKNOWN`, `build_palette`, `heuristics`, `color_for`) and
keeps what is not a color: `pretty(name)`, `FREEZING_BIOMES` /
`freezes(name)`, and the game's villager table, which `Builder.villager`
types its villagers by:

| name | is |
| --- | --- |
| `VILLAGER_TYPES` | biome → villager type for the 29 biomes the game's `VillagerType.BY_BIOME` names: desert (the desert and the three badlands), jungle, savanna, snow (eleven cold biomes, from the frozen oceans to the jagged peaks), swamp (with the mangrove swamp) and taiga |
| `VILLAGER_TYPE_DEFAULT` | `minecraft:plains`, the game's `VillagerData.DEFAULT_TYPE`: every other biome's type, and what the game loads a type it lacks as |
| `VILLAGER_KINDS` | the seven types the game's `villager_type` registry holds |
| `villager_type(biome)` | the type a villager standing in `biome` gets: its entry, else the default — the game's own fallback |

All three are curated, the way `FREEZING_BIOMES` is, and held entry for
entry to `fixtures.villager_types()`, which `tools/probe_block_shapes.py`
reads out of the jar.

---

## `heaton_voxel.craft.survey` — reading the ground first

Read-only, and the half of a session that comes before any of the above.
Every build starts with an hour of working out what is actually there, and
the library had tools for writing a build and none for surveying one.

```python
from heaton_voxel.craft import survey, walk_surface

probe = walk_surface(save, -84, 320)
probe.y, probe.block.name, probe.snow, probe.water, probe.kind, probe.buried
probe.ice, probe.bed_y, probe.lid, probe.waterline, probe.wet, probe.status
walk_surface(save, x, z, below=69)    # the floor under a point: an interior

ground = survey(save, (x0, z0), (x1, z1), step=1)
print(ground.text(legend=True))       # the character map
print(ground.text(mode="height"))     # where the ground steps
ground.counts                         # {"paving": 812, "path": 74, ...}
ground.cells("path")                  # every path column, reading order
ground.missing                        # {(x, z): "ungenerated", ...}: why each hole
```

`walk_surface` exists because "the surface" is several different numbers and
picking the wrong one is silent. A snow layer is part of `WORLD_SURFACE` and
of no motion-blocking map — those sit *under* it, so `surface_y` never sees
snow — while water stops every motion-blocking map, so over a lake they land
on the water; and `WORLD_SURFACE` lands on the snow, the leaves and the
torch. A probe reports the block you
would stand on (`y`) and reports what it stepped past rather than folding it
into the height: `snow`, read from the cell above the ground; `water`,
stepped through to the bed and counted cell by cell — kelp, seagrass and
every waterlogged state nothing solid stands in count as water (waterlogged
leaves too: canopy is not ground, wet or dry), air hanging in the run under
a waterlogged sign or in a pocket of a lake does not, and lava is a surface.
An ice sheet over water or air is stood on: `y` is the ice, `ice` its
thickness, `water` what is sealed under it, and `bed_y` the bed under that
(`None` when the sheet lies on air; elsewhere `bed_y == y`). `lid` is True
when what the probe stands on has air directly under it — ice over a room, a
lake bed over a cave, a one-block roof — and `waterline` is the top of what
stops a fall (the ice, the water's surface, else `y`:
`MOTION_BLOCKING_NO_LEAVES`), which over open water is `y + water` unless
air hangs in the run. `top_y` is what `WORLD_SURFACE` and a top-down render
see, and `buried` is True when the two disagree — the case where the map
draws snow and the survey wants the path underneath.

The column reads the same whatever the chunk carries. Where the game wrote
`WORLD_SURFACE`, `MOTION_BLOCKING_NO_LEAVES` and `OCEAN_FLOOR`, the first
two are trusted, at any status, as far as the block a map names agrees — a
map written before 26.3 stops at a sign, a stale one can name air or a cell
above the world, and the probe walks down from any of them — and the bed
under water is walked down to, since its cells are counted on the way; where
a rebuild took any of the three away, a finished chunk is read from its
blocks by the game's own heightmap tags and fluids
(`block_facts.in_heightmap`, `holds_fluid`), which give back the maps the
game wrote — `tests/test_survey.py` holds both to that on every column of
both fixtures. `below=` always reads the blocks. `None` means nothing to
stand on: no chunk (`"ungenerated"`), a partly generated chunk without its
maps (`"partial"` — its blocks are not ground yet, and scanning them invents
terrain), or a column of nothing (`"empty"`); `survey` keeps the reason per
column in `SurveyMap.missing`, and its repr counts them. A chunk that cannot
be read, and a heightmap that contradicts its own chunk, raise a plain
`NBTError` from `walk_surface` — corruption never reads as empty ground —
while `survey` records the column `"unreadable"` and surveys around it.
`NoSurface` takes the same words as `.reason`, with `.cell`: `Builder.probe`
and `Builder.ground` read through this reader, and raise one for each kind
of absence and a plain `NBTError` for a chunk that cannot be read.

### Will the game keep it?

```python
from heaton_voxel.craft import unsupported

for fault in unsupported(save, (x0, 60, z0), (x1, 120, z1)):
    print(fault.kind, fault)        # "lone half", "no footing", "falls", ...
```

The questions a render never asks:
- a bed, door or tall plant missing its other half;
- a torch, ladder, button, lever, lantern, sign, banner, pressure plate or
  carpet with nothing able to hold it, judged by the game's own sturdy faces
  (so a ladder facing into its wall, a button on a fence and a torch on
  leaves are all caught);
- sand, gravel or concrete powder over a hole;
- a plant off its soil -- each on the footing its block class asks the game's
  own tag for: a flower, a sapling or grass on `supports_vegetation`, an
  azalea on `supports_azalea` (the soil and clay), a dead bush on
  `supports_dry_vegetation` (soil, sand and terracotta, never glazed) and
  sugar cane on `supports_sugar_cane` (soil and sand, never farmland), each
  copied in `craft.survey` and held to the vendored tag -- and sugar cane
  with no water beside its block, read as the game reads it: any water (`holds_water`,
  so a flow, seagrass, kelp and a bubble column water it too, and an old
  chunk's waterlogged `chain` as the `iron_chain` it loads as) or frosted ice;
- a farm's block off its soil (`"off its soil"` too): a crop -- wheat,
  carrots, potatoes, beetroots, the torchflower crop, a pitcher crop's lower
  half -- off `supports_crops` (farmland), a melon or pumpkin stem, attached
  or not, off `supports_melon_stem` or `supports_pumpkin_stem` (farmland),
  bamboo or a bamboo shoot off `supports_bamboo` (the soil, sand and
  gravel, and bamboo itself; never farmland), and nether wart off
  `supports_nether_wart` (soul sand alone; since the later track's ninth
  group, whose run of `tools/probe_block_shapes.py` on 2026-12-14 vendored
  the tag, `"nether wart grows only on soul sand, not on <block>"`), each
  copied in `craft.survey`'s `_FARM_FOOTING` and held to the vendored tag.
  Wart's generated `block_facts.footing` stays unmodeled, since a footing
  rule may not change for the game it was read from, so the copy is what
  judges it. These are
  read by this audit alone: `scatter` decides what it plants by tables that
  name none of them, and refuses each as it always has. A crop's light,
  which its `canSurvive` reads off the light engine before its tag, is
  **not judged**: a crop in the dark passes here and is dropped by the game.
  A melon and a pumpkin ask nothing of what is under them. A pitcher crop
  under age 3 is one block and needs no upper half;
- farmland under a solid block the game's `maintains_farmland` tag does not
  name (`"covered farmland"`): it turns to dirt at its next update from
  above, and what grows on it goes. The crops, the stems, a torchflower, a
  moving piston and a fence gate keep it; a stone, a slab, glass, a piston's
  arm or a solid block a piston leaves over it do not. Read with an
  `overlay=`, it is reported only where the plan itself lays the farmland:
  farmland the world holds that a plan covers -- a grade's fill, a pad, a
  battlement, a Tree or a boulder `scatter` plants on it -- has already
  lost what grew over it to the plan, so a writer's pre-write audit
  (`Builder._audit_plan`) refuses none of it, while `finish()` and a read
  with no overlay name it as the game will treat it. Dry bare farmland,
  which the game turns to dirt on a random tick, is not reported --
  `near_water`, below, says whether it keeps moist;
- a chest -- any of the eleven, ender and copper chests included -- under a
  block that conducts power (`"blocked chest"`): the game will not open it
  (`ChestBlock.isBlockedChestByBlock` tests conduction, not opacity, so
  glass, a slab or a carpet over a chest is fine and gravel is not), nor
  either half of a double chest one half of which is blocked;
- an iron door nothing can open (`"sealed door"`), or one that opens from
  one side only (`"one-way door"`, often meant).

`overlay=` audits a plan before it is written. Every block, the plan's and
the world's, is judged as the game loads it: a property a state leaves out
takes its block's default, so a bare `minecraft:wall_torch` faces north and
hangs on the block south of it, or on nothing. Sections with nothing the
audit judges in their palettes are skipped unread, so a whole town takes
under a second.

```python
from heaton_voxel.craft.survey import near_water

near_water(save.get_block, x, y, z)   # True, False, or None
```

`survey.near_water(block_at, x, y, z)` is the game's own
`FarmlandBlock.isNearWater` for farmland at `(x, y, z)`: whether any cell of
the box four blocks out on each side, at the farmland's level or one above
-- 9 by 2 by 9, its own cell among it -- holds water by `holds_water`, a
flow as much as a source and anything waterlogged; frosted ice and lava are
no water. `block_at` reads blocks as the game loads them, as for
`unsupported` (an omitted `waterlogged` at its default, a retired name as
the block it became, an id the game never had as air). It answers `True`
where a cell holds water, `False` only where every cell was read and none
does, and `None` where none read holds water but `block_at` answered `None`
for some cell: water may stand there, and could not read is never dry.
It is not part of `unsupported`, which never reports dry farmland.
`Builder.finish()` runs it over what it wrote and two blocks around it,
and lists the result as `.unsupported`; `finish(strict=True)` refuses
instead, except for one-way doors -- a blocked chest included.

A machine's footing, water and signals are judged before it is written --
`Builder.machine`'s checks 10 to 12 hold the whole machine, laid as the
overlay, to this audit, to the water check and to the static signal model
and its surroundings rule -- and checked again by `finish()` over every
machine the session wrote, which lists what it finds in
`BuildFinish.machines` (`finish(strict=True)` refuses), since no other writer
reads a machine's claim yet.

What a block entity or an entity holds is the other thing a render never
shows. The game drops an unknown key and a slot past the container without
a word, drops a stack of an item it lacks and logs it, and keeps a stack
past its size (the witnesses of `fixtures/contents.json`), and
`craft.contents` refuses all four before anything is written. An item frame
stays on a solid block, or hung on the side of a repeater or a comparator,
and a fixed frame wherever it is; a fence, a wall or a shut gate whose
collision rises into its cell and meets it drops it first
(`ItemFrame.survives`). A minecart off rails rests on a block whose
collision reaches the top of its cell, and is written where it rests, `Pos`
at its cell's floor and `OnGround` true: one written a rail's height up
falls at its first tick. A hopper the game has ticked holds
`TransferCooldown` 0, locked or not, which is what a machine's hopper is
written at. A frame's `Rotation` is the game's to set from its facing, on
load, and a cart's is the game's as well -- its pitch at every tick, its yaw
from its motion and with a structure placed turned -- so `Occupant.read`
takes a frame's yaw and pitch from its `Facing`, and holds a cart's
`Rotation` to two floats and does not compare it, as it does a cart's
`Motion`, `OnGround`, `fall_distance` and `Pos` within its cell. A furnace,
a smoker or a blast furnace keeps a record of what it has burned --
`lit_total_time`, `cooking_total_time`, `RecipesUsed` and, from 26.3,
`speed_multiplier` -- which it sets as it works and nothing it does at rest
sets back (`AbstractFurnaceBlockEntity.serverTick` and `setItem`), so
`Contents.read` holds each to its type and does not compare it, while
`lit_time_remaining` and `cooking_time_spent` it compares: one still
burning, or with cooking progress left, reads raw. And a machine in another
casing than the one the game ran is another layout: `equivalent` where its
casing class is open (phase 3's class path, under "Proof: what the game was asked" above),
`static` otherwise, and it earns `run` through one bench run
(`tools/bench_machine.py --record`, handed to `Builder(verdicts=)`). The
item half of `equivalent` -- an item for another of its class -- is M3's.

### Can you walk it?

```python
from heaton_voxel.craft import reachable, StepSpace, step_kind

walk = reachable(save, doorstep, (x0, y0, z0), (x1, y1, z1))
walk.walked, walk.jumped, walk.stranded      # cells: the block you stand on
walk.missing(story_columns, y)              # what you cannot get to
print(walk.text(y, StepSpace(save)))         # . walked  j jumped  ! one-way  # marooned

plan = {(x, y, z): "minecraft:stone", ...}   # a build that has not happened
reachable(save, doorstep, c1, c2, overlay=plan, allow_jump=False)
```

The question no render answers. A two-cell body and the game's 0.6
auto-step, so a step onto a stair or a bottom slab (half a block) is one
you walk and a step onto a full block is one you must jump — that is the
whole reason a staircase of treads walks and a staircase of beams does
not. Give it an `overlay` and it walks a plan before the plan is written,
which costs nothing to change; the same check afterwards costs a rollback.
`Builder.flight` walks its stair that way, and `Builder.furnish` walks the
room before and after its furniture, refusing floor the furniture cuts off.

**A ladder is a way up.** The game's `climbable` tag -- ladders, vines,
scaffolding, weeping, twisting and cave vines, `survey._CLIMBABLE`, held to the
vendored tag -- is a body that holds on: a walk goes up and down it a row at a
time, neither a jump, and steps off onto a floor level with its top or anywhere
below, and a step into its column catches the rung at your own height. Nobody
jumps from a ladder, so that is as far as it reaches. A rung is a cell like a
floor's, the block under your feet, which may be air, so `walk.footing(y)`
counts the rungs of that level and a floor is asked after with
`walk.missing(columns, y)`. `StepSpace.climbable(x, y, z)` says which cells hold.

**The round trip is not optional.** Getting somewhere and getting home are
two questions, and the move relation is not symmetric: a slab overhanging
a tread is half a block going up and a wall coming down. A forward-only
search called a seventeen-story tower finished — 2,332 cells walked, none
stranded — when every floor above the door was a one-way trip. So
`reachable` records the moves it made and walks them backwards from the
doorstep; whatever cannot get home lands in `.stranded`, which is the
answer to read first.

**`step_kind` classifies by exact name, whole suffix or whole prefix —
never by bare substring — and defaults the unknown to solid.** A substring
test made `grass_block` passable because it starts with "grass", and took
every `light_blue_*` block with it. The checker deleted the floor, and a
walk check that deletes the floor reports every room as reachable whatever
is standing in it. A wrong `full` raises a false alarm somebody reads; a
wrong `air` hides a wall nobody sees.

**An iron door is a wall unless something opens it from your side.**
`step_kind` calls every door air, because its shape is a panel. Whether you
get *through* an iron door is a question of power, so `StepSpace` asks it
move by move with `iron_door_opens`: it needs an opener on the side you come
from, either in a cell touching the door or attached to a conductor that
touches it. A button on one side only is a door you go through and cannot
come back through, so it shows up as `stranded`.

It answers one of four: `air` (walk through), `half` (step onto at half a
block), `full` (jump onto) and `tall` — a fence or a wall, a block and a
half, which `StepSpace` neither stands on nor climbs, so a pen has no door
it did not build. The tables are held to the game's own collision shapes
on every block state by `tests/test_survey.py`, against
`fixtures/block_shapes.json` (`tools/probe_block_shapes.py` asks the game).
Where they depart from the game it is a choice the test names: doors and
gates are `air` because you open them, a bottom stair is `half` because you
climb it from its low side, lava and fire are `full` because nobody should
walk into them, and natural snow (one layer, with no collision) is `air`.

`survey` is that probe over a rectangle plus the character map, and `step=`
samples a coarser grid — a whole region at `step=4` costs a sixteenth of the
lookups and still shows where the roads run. The classification (`classify`,
`KIND_GLYPHS`) is game knowledge and taste, which is why it lives here and
not below: a cobbled square is *built* in a survey's eyes even though the
game will happily generate cobblestone in a cave.

### Will anything spawn in it?

```python
from heaton_voxel.craft import MONSTER_SPAWN_LIGHT, SpawnCell, spawnable

for cell in spawnable(save, (x0, 64, z0), (x1, 90, z1), overlay=plan):
    cell.x, cell.y, cell.z, cell.light    # y is the feet cell, one above the floor
MONSTER_SPAWN_LIGHT                       # {overworld: 0, the_nether: 7, the_end: 0}
                                          # (craft.light's; NO_SPAWNS is one past it)
```

Every cell in the box a monster on the game's Monster light rule can spawn
in at night, in `(y, z, x)` order. The block under it must be a floor a
monster stands on (`block_facts`' `spawn_floor`: a sturdy top, never glass,
ice, leaves or a bottom slab, and by default never a block giving off light
14 or more -- glowstone, a sea lantern, a froglight -- though a lit
redstone lamp and a jack o'lantern are floors; magma counts, for the
fire-immune), it and the cell above must pass the game's per-cell test of
room (`isValidEmptySpawnBlock`: not a whole collision cube, no signal
source -- a lever, a button, a redstone torch -- no fluid, no rail, nothing
that hurts the monster) for some monster on the rule, the feet cell's own
block must leave the middle of the cell clear -- a carpet, a fence, a slab,
a shut gate or scaffolding takes it, a ladder or a door at the cell's edge
does not -- and its lasting block light must be no more than
`MONSTER_SPAWN_LIGHT` allows for the dimension, from the dimension types
the probe vendors out of the jar. The game asks the per-cell test per
monster, and two on the rule are immune to what hurts a zombie: a stray
spawns in powder snow, and a wither skeleton, fire-immune, in a wither rose
or a fire. `block_facts`' `spawn_space` is a zombie's answer, so those four
are named beside it, each with the monster it lets in. Sky light never
makes a night spawn impossible in the overworld, so it is not read.
`overlay=` checks a plan before it is written. Drowned are on the light
rule too, but spawn in water, which this does not read; zombified piglins,
ghasts, magma cubes, blazes, piglins, slimes and phantoms spawn by rules of
their own. None of them is answered.

What is approximated errs toward listing a spawn, never toward missing one.
No single state says whether a monster's box fits, so the cell above needs
only the per-cell test: a spider is 0.9 tall and fits under a top slab at
head height that a zombie does not, and its neighbors are not read, so a
spawn listed there may be nobody's. Each cell is passed for whichever
monster it lets in rather than all of them for the same one, and neither a
stray's open sky nor a wither skeleton's third cell is read, so a spawn in
powder snow under a roof is listed too. The middle-of-the-cell test is held
to the game's collision shapes, with no departures, for every state a
monster may stand in -- asked with no entity, as the game asks it for a
spawn, which is why scaffolding stands whole there. Nothing reaches up into
the feet cell from below, because no block taller than a whole one is a
floor, which the tests hold to the game too. Only light that lasts counts,
so a lit furnace does not spawn-proof a room here. An id the game does not
have is air, and one with no namespace is minecraft's, as the game reads
it. A chunk in the box that was never generated, or that the generator set
aside part-way, is a refusal -- a `Refused` naming every such chunk -- since
"no spawns" is never the answer for ground that is not there; a chunk that
cannot be read is corruption, its own plain `NBTError`.

### Where is the water, and will it stay?

```python
from heaton_voxel.craft import water_body, contained, starved

body = water_body(save, (x, z))                   # a column: its waterline
body = water_body(save, (x, y, z), within=((x0, z0), (x1, z1)), limit=500_000)
body.cells, body.flowing, body.ice, body.lids     # frozensets of (x, y, z)
body.surface, body.still, body.shore              # shore: dry (x, z) beside it
body.clipped, body.missing                        # where it was cut off, and why
body.columns[(x, z)]                              # a SurfaceProbe, read lazily
body.depth                                        # {(x, z): cells of water}

held = contained(save, plan, spill=fountain_cells)
held.held                                         # nothing out that is not out today
for leak in held.leaks:                           # the plan's
    leak.cell, leak.block, leak.kind, leak.reason, leak.source
held.standing                                     # out already; not the plan's

starved(save, removed, overlay=plan)              # [(x, y, z), ...]: flows cut off
```

`water_body` floods from a seed -- a cell holding water or freeze ice, or
a column, meaning its waterline as `walk_surface` reads it -- through the
six neighbors of each cell, in a fixed order. A cell joins `cells` when it
holds water as the game loads it (`block_facts.holds_water`: water at any
level, a bubble column, kelp, seagrass, anything waterlogged), and freeze
ice (`minecraft:ice` and frosted ice; never packed or blue, which freezing
never writes) joins `ice` where it lies on the body, beside it, or beside
ice that has joined at its own y -- a lid on the same lake, crossed and
not counted. `lids` is the ice with air under it. `flowing` is every cell
of `minecraft:water` that is not a source: flowing and falling water, which
a tick moves, so a moat laid as sources over an air trench is not `still`.
The flood is 3-D on purpose and pools joined under their surfaces are one
body: JeffWorld's big lake takes in the fortress moat beside it, which
meets it under the waterline (1,182 columns of it), and the frozen lake
drains down a one-wide shaft to y=6. Filter `columns` by waterline and
pass `within=` for one surface. `within=` is a rectangle the flood never
leaves (a corner's y is ignored), and `clipped` names the cells past it
the flood would have entered; `missing` names every chunk it reached and
could not read -- `"ungenerated"`, `"partial"` or `"unreadable"` -- since
could not read is never dry. Past `limit` cells of water and ice it is a
`Refused`; a seed that holds neither is a plain `NBTError` naming the cell
and its block. `overlay=` reads a plan over the world (a fill's removed
cells as stone, say), though `columns` reads the world as it stands. On the
legacy fixture's sea it holds 28,948 cells -- 27,894 water, 751 kelp
plants, 141 kelp, 94 seagrass, 64 tall seagrass and 4 waterlogged glow
lichen, all sources -- over 1,280 columns, and names the 9 chunks the
fixture never had; JeffWorld's big lake is 354,213 cells over 38,177
columns, in 1.5 s and 0.7 s more for the columns.

`contained` is whether a plan keeps its water: the game's first step of
spread (`FlowingFluid.spread`, javap, 26.3), run over every cell holding
water within two steps of a plan cell, in the world with the plan over it.
Each `Leak` names the cell water would enter (or the lava it touches),
what stands there, and the water cell it comes from, `source` -- which is
where a seal goes. Its `kind` is `"falls"`, `"spreads"`, `"waterlogs"`,
`"lava"`, `"blue_ice"` or `"ungenerated"`, and the rules are the game's:

- water enters a cell only through its wall (`canPassThroughWall`: the two
  collision faces the cells meet on, `block_facts`' `collision`, do not
  cover the face between them), and only a cell that holds no water and
  that water can enter at all (`canHoldAnyFluid` -- the tag
  `washed_away_by_fluids` holds water and lava themselves, which is why
  "holds no water" is asked besides);
- **flowing water never waterlogs anything** -- a container takes a source
  only -- **but two sources do**: a cell two sources reach through their
  walls, over a block that is solid or a source, becomes a source, and a
  dry stair or slab there is waterlogged (`"waterlogs"`). That is the game
  rule `WATER_SOURCE_CONVERSION`, taken as on, its default; off, a
  `"waterlogs"` is a refusal the game would not need;
- water goes down first; where it does, it goes to the sides only with
  three sources beside it, and where it does not, a source goes to the
  sides always and a flow only where there is no water hole under it;
- a flow reaches the sides with one less than its amount, and **falling
  water -- every level from 8 to 15 -- is amount 8**, reaching them with 7;
- a flow the plan feeds is re-read by `getNewLiquid` first, along whole
  chains of flows, and keeps the more of that and what it holds, so a
  source set beside a stale rim of level-7 water lifts the rim and a cell
  four along it that the plan never touched spreads into the air beside
  it; every cell lifted widens the cells looked at by two steps more;
- lava touching water is a leak, and so is a side in a chunk never
  generated or only partly; a chunk that cannot be read raises its own
  `NBTError`, and a plan cell in a chunk not there to read, or past the
  world's top or floor, is a `Refused` naming every such chunk and the
  cells past the world;
- water at the world's floor falls into the void under it, as the game
  lets it, and that write goes nowhere: nothing is reported, and the cell,
  having fallen, goes to its sides only beside three sources;
- from 26.4, a `minecraft:water` block at any level -- never a waterlogged
  block, kelp, seagrass or a bubble column -- with blue ice on one of its
  four sides is a `"blue_ice"` leak, the cell the ice and the source the
  water: the game turns it into brittle ice when it is placed and at its
  next neighbor update (`LiquidBlock.shouldSpreadLiquid`, javap, 26.4), and
  brittle ice breaks to air under whatever stands on it. Such water is
  read every way it may stand at once -- as itself, as solid ice and as
  air -- so whatever the game makes of it is covered; and `starved` reads
  water a plan leaves beside blue ice that was not there before as the air
  its ice breaks to, so a plan that lays blue ice beside a flow's feed
  starves the flow.

The game then takes only the sides nearest a way down (`getSpread`, where a
flow beside a flow can even set the nearest without being taken); this
reports every side the rules let water into, so a side reported may be one
the game would not feed this tick -- a refusal it would not need, never a
leak missed. A shape the game offsets by position (bamboo, pointed
dripstone) is read at the origin. `spill=` is world cells water may run
into, carried on through them with what it would hold there, falls and
all: a fountain's spout over its basin, where the first cell past them is
the leak. A leak is in `standing`, not `leaks`, when water already enters
its cell the same way without the plan and the plan puts nothing of its
own there -- the lake laps against that cell today, so a build beside
water that already runs somewhere is not refused for it. Lava the plan
writes where water runs is still the plan's leak, and so is a torch, a
rail or a flower it writes there for the water to wash away; air written
there, or the block standing there written back as it is, changes
nothing. A Builder's water check, `_contain_plan`, asks it of a whole
plan and refuses what it finds or seals it (see "A plan that lets water
out is refused, or sealed", above); `grade`, `level_pad`, `road`,
`basin`, `approach`, `extrude` and `furnish` run it. Where nothing within
two steps of a plan can hold water -- read off the section palettes, a dry
pad's sections of stone, dirt and air -- it answers held without reading
the plan cell by cell, and the world without the plan is read only for the
steps into the cells the plan's water reaches.

So a plan made of the world's own blocks has no `leaks` by construction,
and `contained(save, {})` checks nothing at all: what such a plan tells
you is `standing`, every side water would take from its cells today. Read
that way against JeffWorld's settled water on 2026-10-22, read-only, with
each body's own cells passed back as the plan, the big lake (354,213
cells, 15 to 19 s; its rim of 22,663 cells, under 4), the walled city's
moat (12,513 cells within 16 of its box, 1.2 s) and the frozen lake
(11,110 cells, 0.5 s) stood at 21, 23 and 30 sides, and each of the 74 is
accounted for by the game's own `getSpread`, slope rule and all. 57 are
sides that rule passes over, the over-report above. The other 17 are
cells the game itself will run water into at its next block update there
-- water left beside a cell that was opened, or written, without one: 9
cells of air at y=62, z=0 in the ruined portal beside the big lake, each
beside one of the lake's sources at z=-1 (x=-737, -736, -734 and
-729..-724; six over the portal's blackstone, and x=-736, -734 and -726
over air); the 2 at (-754..-753, 63, -1), beside a bank's falling water
at z=0; (-561, 63, -4), beside the fortress moat's edge at (-560, 63, -4); and
(-518, 63, -31) and (-517, 63, -32), beside a source in the sand bank at
(-517, 63, -31) -- all over the lake; (-270, 66, 238), beside the city
moat's source at (-269, 66, 238); and, over a hole by the frozen lake,
(-350, 45, 221), beside a flow at (-350, 45, 222), and (-348, 45, 222),
beside falling water at (-349, 45, 222). Settling or sealing them is world
work, and nothing was written.

`starved` is what a fill across water cuts off. `removed` is the water
cells a plan takes away, read as the overlay has them or, where it says
nothing, as stone; every flow and every column of falling water beside
what is left is then re-read by the same `getNewLiquid` amounts
`contained` reads -- a source and falling water count 8, a flow its
amount, each only through its wall -- and wherever that gives less than
the cell holds, the cell is starved and the flows it fed are read again,
down to whatever else feeds them or to nothing. A source is never starved:
the game never re-reads one. A stream cut off from its source starves
whole; falling water beside a fill is fed from above, and is not.

## Reading a plan over the world: `PlanView`

```python
from heaton_voxel.craft import PlanView

view = PlanView.over(save, overlay={(10, 64, 5): "minecraft:redstone_lamp"})
view.state((10, 64, 5))       # the plan's lamp, every property spelled out
view.state((11, 64, 5))       # the world's block there, as the game loads it
view.experimental             # does level.dat enable redstone_experiments?
alone = PlanView.of(circuit_cells)   # a plan with no world: air everywhere else
```

`heaton_voxel.craft._plan` is the one reader of a plan laid over the world --
`{(x, y, z): block}`, the blocks a build is about to write -- which the walk,
light, water and signal checks, `Railway.verify` and the machine writer
share. A block in a plan is a name (`"minecraft:oak_slab[type=top]"`), a
`BlockState` or a `(name, properties)` pair, read the same way everywhere by
`as_state`, `read_overlay` and `refuse_many`; those three live in
`craft._plan_entry`, a leaf that `geometry` and `blockinfo` stand on, and
`_plan` re-exports them. `PlanView` and `WorldFlags` are on `craft` too.

**`loads_as(state)`** is a block as the game loads it, every property it has
spelled out, by one rule in the game's order: an id with no namespace, or an
empty one, is minecraft's; a retired name is the block it became
(`blockinfo.RENAMED`); an id the game does not have is `minecraft:air`, as
the game loads and writes back; then each property the block has takes the
value given where the block takes it and its default otherwise -- left out,
or a value it does not have -- and a key it does not have is dropped. Which
text a property takes is the game's `getValue`'s to say: a name, or `true`
and `false`, exactly, and a number as `Integer.parseInt` reads it, so
`power=015` is power 15 and `delay=+2` delay 2, a number out of range taking
the default. A property whose name or value is not text -- `{"delay": 3}`,
`{"powered": True}` -- is an `NBTError` naming it: no chunk stores one, and
read as the default the game would put in its place it would be another
block than the one meant. The result is complete, its properties in name
order, so its `str()` is the canonical text; answers are kept. survey's and
light's older readings (`_as_loaded`, the defaults half, and `_game_reads`,
the namespace half) live here now, one copy each, and survey's `_loads_as` is
this.

**`read_flags(save)`** is what a world's `level.dat` turns on, read where the
game reads it, as `WorldFlags(features, packs_enabled, packs_disabled)`:
`Data.enabled_features` (each id as the game parses it, so one with no
namespace is minecraft's) and `Data.DataPacks`' `Enabled` and `Disabled`, a
key left out taking the game's default -- the vanilla feature set, the
vanilla pack enabled and nothing disabled, which is `VANILLA_FLAGS`. Its
`.experiments` is the bare names of the game's experiments the world turns on
by either source (`redstone_experiments`, `minecart_improvements`,
`trade_rebalance`), and `.experimental` whether `redstone_experiments` is
among them, whose wire settles by another evaluator than the one the machine
program models. A save with nothing loaded, a `Data` that is no compound and
a key whose tag is not the kind the game stores there are `NBTError`s: the
game falls back to its default for a key it cannot read, which would take a
damaged world for vanilla.

| `PlanView` | answers |
| --- | --- |
| `PlanView.over(save, *, overlay=None, block_entities=None, entities=(), dimension=None, paste=True)` | the save's dimension with a plan laid over it. `overlay` is any form `read_overlay` reads; a cell the plan clears is in it as `minecraft:air` (there is no `cleared=`). `block_entities` maps a cell the overlay writes to the compound written there; `entities` are entity compounds, `Pos` in world doubles. `paste=True` (the machine writer's) reads every overlay cell as the lower tier's paste leaves it, the world's block entity there cleared and the plan's in its place; `paste=False` keeps a world block entity under an overlay block holding one of the same type. `level.dat` is read once, here |
| `PlanView.of(cells, *, block_entities=None, entities=(), elsewhere="minecraft:air", flags=VANILLA_FLAGS, y_range=None, border=None)` | a plan with no world: a cell outside it reads as `elsewhere`, air by default -- a plan alone in empty space, as the test server places one -- or with `elsewhere=None` as not read. `flags` stands for `level.dat`; `y_range=(lo, hi)`, two whole numbers with `lo <= hi`, its floor and top, and `border=(center_x, center_z, size)`, three finite numbers with `size` above 0, its world border -- with neither, a plan alone has no floor, no top and no border (below) |
| `.with_cells(cells)` | this view with more cells laid over it, later winning, sharing everything read so far, its world bounds among it: how a reader works out where a plan settles without reading the world again |
| `.y_range(cell)` | `(min_y, max_y)`, the level's floor and top, the game's `getMinY()` and `getMaxY()`, which are the dimension's and not the chunk's: over a save, for a cell whose chunk is read, read off what the view has already read and nothing else, never a region it did not open -- the vanilla heights in a vanilla dimension, `(-64, 319)` in the overworld and `(0, 255)` in the nether and the end, raised to a higher top a finished chunk read holds; a data pack's floor and top, as the finished 1.18-or-later chunks read state them, where they move a vanilla dimension's floor or the dimension is a data pack's; with none such read, the cell's own chunk's heights where the 1.18 or later game saved it, and `None` for a chunk Minecraft 1.13 to 1.17 saved in a dimension with no vanilla height. `None` too for a chunk not read, and for a plan alone made with no `y_range=` |
| `.y_range_why(cell)` | why `.y_range(cell)` is `None` over a save: `"the chunk holding it is not read"`, or the reason the dimension's heights are not known; `None` where it answers, and for a plan alone, whose heights are what it was given or none |
| `.in_border(cell)` | whether the cell is inside the world border, by the game's `WorldBorder.isWithinBounds(BlockPos)`: `min_x <= x < max_x and min_z <= z < max_z`. Over a save, the dimension's `save.world_border(dimension)`, read once at the first ask; `None` where the border is on the move, could not be read, or holds a figure the game's own reading refuses. A plan alone with no `border=` answers `True` |
| `.border_why()` | why `in_border` answers `None`, or `None` where it answers |
| `.state(cell)` | the block as the game would load it, the plan's where it lays one and the world's elsewhere; `minecraft:air` past the world's floor or top, and `None` only where nothing can be read -- a chunk not generated, or not readable |
| `.why(cell)` | why `state` is `None` there; `None` for a cell that was read |
| `.written(cell)` | whether the plan lays the cell |
| `.block_entity(cell)` | the block entity the cell holds once the plan is written, by the paste's rule; elsewhere the world's, not to be changed |
| `.block_entity_why(cell)` | why what `block_entity` answers there is not read, or None where it is: the answer is what stands under the plan -- at a cell the plan does not lay, under a block a set (`paste=False`) lays that holds a block entity with none of the plan's there, at a cell `with_cells` lays -- and the world's chunk there is not generated or not readable, so whether a block entity is stored there is not known; a plan alone made with `elsewhere=None` reads nothing outside its plan and says so the same way. So a `None` from `block_entity` there is never taken for the fresh block entity the game makes where none is stored |
| `.stored_items(cell)` | what the container at the cell holds once the plan is written, as the game loads it: a `StoredItems` (below), or None where the cell's block holds no container -- no block entity, or one that is no `Container` |
| `.chunk_version(cell)` | the DataVersion of the chunk holding the cell, as the lower tier reads it -- the one the machine writer pastes at, for a cell the plan lays as much as for any other; None for a plan alone and for a chunk not read |
| `.entities(corner1, corner2)` | every entity in the box as `(id, x, y, z, tag)`, the plan's and then the world's; storage that cannot be read is an `NBTError` naming each chunk, since an answer leaving them out would read as a box with nobody in it |
| `.cells`, `.flags`, `.experimental`, `.dimension`, `.save` | the cells the plan lays, sorted; what `level.dat` turns on; the dimension read and the save (`None` for a plan alone) |

A view is a snapshot -- whatever it reads it keeps, so a caller that changes
the save makes another -- and it reads and never writes. Refused as a plan
is laid: a `Mix` or a `Material` (`TypeError`), and as `NBTError` a
`minecraft:structure_void` (a paste's hole, no block a cell holds), a
property that is not text, a block entity at a cell the plan does not write,
an entity with no `id` or no three-number `Pos`, and a save with nothing
loaded. It imports nothing from the readers that use it: redstone, survey,
light, the builders, geometry.

**The world's bounds**, which the piston's `isPushable` reads of its level
and nothing else does (`craft.motion`, below). `y_range` is the heights the
lower tier reads of the dimension, which are the level's and not always the
chunk's: a chunk Minecraft 1.13 to 1.17 saved stores y 0 to 255 where the
game loading it stands the overworld's -64 to 319, and a sparse chunk, one
another tool stored without its upper sections, tops out at the highest
section it stored; `in_border` the border's walls,
`_plan.border_walls(center_x, center_z, size)` -- `(min_x, max_x, min_z,
max_z)`, each `clamp(center -+ size / 2, -BORDER_REACH, BORDER_REACH)`, as
the game's `WorldBorder$StaticBorderExtent.updateBox` stands them (javap,
26.3) -- the one home of that rule, which the machine writer's item-frame
check reads too. A border is on the move where its `lerp_time` is above 0
and its target is another size than its own (`WorldBorder.lerpSizeBetween`
makes a still extent where the two are equal), and then `in_border` is
`None`, since where its walls stand depends on when the game asks. A
border holding a figure that is no number, or a center past
`BORDER_CENTER_REACH` either way or infinite, is one the game's reading
refuses (`WorldBorder.Settings.CODEC`), standing its default border in its
place; the view does not read that default as the save's, and answers
`None`, as the writer refuses such a figure in its own words: both decline
to judge. **`BORDER_REACH`, 29,999,984, is the game's default, not a
constant of the game.** The clamp is the level's `absoluteMaxSize`
(`StaticBorderExtent.updateBox`), which is that in single player and by
default, and which a dedicated server sets from `max-world-size` in its
`server.properties` (`MinecraftServer`, `DedicatedServer.getAbsoluteMaxWorldSize`):
a file no save holds, so a server that lowers it is not read, and a cell
`in_border` answers `True` for may lie outside that server's border.
`BORDER_CENTER_REACH` is 29,999,984 too.

**What a container holds, as the game loads it.**
`_plan.stored_items(tag, *, slots, data_version=None)` reads a container's
block entity as
`ContainerHelper.loadAllItems` loads it: `tag` the block entity as stored, a
`TagCompound`, or None for one the game makes fresh, empty; `slots` its
size; `data_version` the DataVersion of the chunk it is stored in, or None
for a plan alone, written as the current game writes. It is a
`StoredItems(slots, stacks, dropped, unread)`: `stacks` the
`StoredStack(slot, item, count, size)` it holds, in slot order -- `count` as
the game loads it, 1 to 99, which may pass `size`, since the game keeps 64
of an item that stacks to 16 as they are and a comparator reads them whole,
and `size` how many it holds full, its item's default
(`item_registry.max_stack_size`) or its own `max_stack_size` component, 1
where that component is removed, which is what a comparator divides by;
`dropped` each entry of its `Items` the game leaves out as it loads them,
as `"entry <n>: <why>"` in entry order, `n` from 0 -- an entry a later entry
at its slot replaced among them, as `entry <m>: entry <n> at slot <s>
replaces it`; and `unread` why what the game loads cannot be said here,
sorted, and `()` where it can. **Where `unread` says anything, `stacks` and
`dropped` are empty**: a reader that wants the container's contents has
none to read, never a part of them. A `tag` that is no `TagCompound`,
`slots` below 1 and a `data_version` that is no whole number are
`NBTError`s.

| what is stored | as read |
| --- | --- |
| no `id`, or one of the 14 types that load `Items` through `loadAllItems` -- a barrel, a blast furnace, a brewing stand, a chest, a chiseled bookshelf, a crafter, a dispenser, a dropper, a furnace, a hopper, a shelf, a shulker box, a smoker, a trapped chest | read entry by entry, below |
| a jukebox (`RecordItem`) or a decorated pot (`item`), each keeping what it holds under a key of its own; any other type; an `id` that is no string | unread |
| a `LootTable` the game reads as an id, on a type that rolls one first (`RandomizableContainer.tryLoadLootTable`: a barrel, a chest, a trapped chest, a crafter, a dispenser, a dropper, a hopper, a shulker box) | unread: the game loads no items, and rolls them from the table the first time anything reads the container |
| a `LootTable` on a furnace, a smoker, a blast furnace, a brewing stand, a chiseled bookshelf or a shelf | ignored: they read none, and load their `Items` as ever |
| a `LootTable` the game does not read as an id, or one beside no named type | unread, with no claim of a roll |
| `Items` absent | no stacks |
| `Items` that is no list; an entry that is no compound | unread |
| `Count` or `tag` in an entry, a stack stored before item components | unread: the game's fixer converts it, and nothing here does |
| `Slot` absent | slot 0 |
| `Slot` a byte | its value, read unsigned |
| `Slot` any other tag | unread |
| a slot past the container | dropped, however its stack reads |
| an `id` absent or no string | unread |
| an item the game lacks, or `minecraft:air` | dropped, whatever its `Slot`, `count` or `components` say: the codec leaves it no partial stack, and an earlier entry at its slot stands |
| an item only an older game had (`item_registry.last_held`), in a chunk of that game or an older one | unread: its fixer may rename it, which nothing here follows |
| two entries at one slot | the later; the earlier dropped |
| `count` absent, or an int outside 1..99 | 1 |
| `count` an int 1..99 | its value, past the stack's size too |
| `count` any other tag | unread |
| `components` absent; any component but `max_stack_size` | the item's default size; ignored |
| `max_stack_size`, bare or namespaced, an int 1..99 | that size |
| `!max_stack_size`, bare or namespaced | size 1 |
| `max_stack_size` given twice or as any other value; `components` that is no compound | unread |
| a chunk at a DataVersion the item registry was not read at | unread |

An item is named by the current game's registry and sized by its default
there at either version read, since the current game reads an older chunk
only once its own fixer has upgraded it. Where a fixture has a case, the
game's own answer holds the rule. The `hand_items` cases of
`fixtures/redstone.json` -- each a hopper the game's
`BlockEntity.loadStatic` (26.4) made from the case's tag and a comparator
then read, beside a twin that reads otherwise -- hold 64 ender pearls in
one slot read whole (`a_stack_over_its_size_counts_whole`), an entry
stored with no `Slot` replaced at slot 0 by a later one
(`a_later_entry_at_one_slot_replaces_the_first`), an unknown item and
`Slot:9b` dropped
(`an_unknown_item_and_a_slot_past_the_container_are_dropped`), a
`max_stack_size` of 7 and one of 12 read as those sizes
(`the_stack_size_component_rounds_as_float32`) and a removed one read as 1
(`a_removed_stack_size_is_one`). The witnesses of `fixtures/contents.json`,
the game's own load and save at 26.2, 26.3 and 26.4, hold 64 ender pearls kept
in a hopper (`w.overstack`) and `minecraft:iron` and `Slot:7b` dropped
from one (`w.unknown_item`, `w.slot_past_size`). Three rules no case holds
yet are read off the game's bytecode (javap, 26.3). A `count` left out is
1, the default of `ItemStack`'s `count` field, and so is one outside 1..99,
since a count its range check refuses leaves that default as the entry's
partial value, and the list keeps an entry's partial
(`TagValueInput$TypedListWrapper$1.computeNext`): the comparator over the
count of 120 in `the_game_loads_a_lenient_count` reads 12, as over a count
of 1, but it would read 12 with the entry dropped as well. A type that
rolls a loot table loads no `Items` beside one
(`RandomizableContainer.tryLoadLootTable`,
`ChestBlockEntity.loadAdditional`). And a damageable stack given a size
past 1 is kept: the one check that refuses it,
`ItemStack.validateComponents`, is reached only through `validateStrict`,
which nothing on the load path calls. What neither a case nor the bytecode
says is unread, never guessed. `Contents.read` and `stored_items` read
every container case of `fixtures/contents.json` alike.

`PlanView.stored_items(cell)` is that over the block entity the cell holds
once the plan is written, at `chunk_version(cell)` -- the plan's own read at
the version of the chunk it is laid in, since the writer pastes at each
chunk's own -- and besides: `StoredItems(0, (), (), (why,))` where nothing
is read at the cell; `StoredItems(slots, (), (), ())` where the block holds
a container and none is stored, since the game makes a fresh, empty one the
first time anything asks the level for it (`Level.getBlockEntity`); unread,
in `block_entity_why`'s words, where the block entity answered there is not
read -- the world's, kept under a set (`paste=False`) or `with_cells`, where
its chunk is not read; unread, naming both, where a block entity of another
type than the block holds is stored, which is not judged before phase 4;
and unread, naming the chunk, where the plan lays a block entity in a chunk
that is not read, since it has no version to be read at. A chunk whose block
entities cannot be read at all is an `NBTError` naming it.

## `craft.redstone`: the static signal model

```python
from heaton_voxel.craft import PlanView, redstone

view = PlanView.over(save)
redstone.signal(view, (10, 64, 5), "east")   # what that block gives its east neighbor
report = redstone.rest_state(view, cells)    # what would change at the next update
print(report.text())                         # ends: This says it sits as written.
                                             # Nothing here has run it.
```

What the game's own redstone code says of a plan laid over a world, worked
out without running the game. Twelve families are modeled, each by its
block's own class (`FAMILIES`): dust (`RedstoneWireBlock`), the repeater,
the standing and the wall redstone torch, the redstone lamp, the lever, the
comparator, the hopper, the dispenser and the dropper, whose own class
shadows the dispenser's it extends, the piston and the sticky piston
(`PistonBaseBlock`, `"piston"`), and the trapdoor (`TrapDoorBlock`,
`"trapdoor"`: the iron trapdoor, the wooden ones and the four waxed
copper ones; the four copper trapdoors that are not waxed have
`WeatheringCopperTrapDoorBlock` for their own class, with `TrapDoorBlock`
behind it, and stay unjudged, as the copper chests do beside the chest),
and the note block (`NoteBlock`, `"note"`, since the later track's eighth
group): **a note block** is at rest where its `powered` is what reaches it
and its `instrument` the one the blocks over and under it give it, a head
over it, else the block under it; otherwise its next neighbor update sets
`powered`, in that tick and with no tick scheduled, sounding its note
(`playNote`) only where the signal rises and the cell over it is air or its
instrument a head's -- the sound play, never followed -- and a shape update
from above or below sets its `instrument`, so one stored with another is a
`RestFault`. Five containers are judged at rest
beside them, each by its own class too, in a table of their own and never
among the families (`CONTAINER_RESTS`: the chest, the barrel, the furnace,
the smoker and the blast furnace), so no block whose classes hold
`ChestBlock` without being a chest -- the trapped chest, the copper chests
-- is ever taken for one; and a piston's arm and a moving piston, which
read no signal, are judged at rest in a third table (`ARM_RESTS`:
`PistonHeadBlock` is `"piston arm"`, `MovingPistonBlock` `"moving
piston"`). `PISTONS`, `ARM` and `MOVING` are the three ids, the plain
piston first. The observer and the daylight detector, which read none
either, are judged at rest in a fourth (`SENSOR_RESTS`: `ObserverBlock` is
`"observer"`, `DaylightDetectorBlock` `"daylight detector"`; both checked
to have no family, `block_facts.family_of` None, on 2026-11-30), so
`FAMILIES` stays the signal readers: **an observer** is at rest whatever its
neighbors -- no side's shape update changes its state, it has no neighbor
update, and an unpowered one's shape update from the side it watches
schedules its pulse (`Update.watch`, `("tick", 2, "NORMAL")`), which only a
change of that cell sends, a stimulus -- but for one stored powered, a fault
no update clears (`"stuck"`); **a daylight detector** is at rest by every
update, its power the sky's and the clock's, re-read every 20 game ticks,
which the model takes as the world's and names (`"world"`), never judges.
The lectern and the waxed copper bulb, which read none either, are judged
at rest in a fifth and a sixth (`LECTERN_RESTS`: `LecternBlock` is
`"lectern"`; `BULB_RESTS`: `CopperBulbBlock` is `"bulb"`, the own class of
the four waxed bulbs, both checked to have no family): **a lectern** has
no shape update and no neighbor update (javap 26.3), so no update changes
it, but for one stored powered -- a page turn powers it and schedules the
tick 2 on that clears it, and one written into a chunk powered has none --
a fault no update clears (`"stuck"`), as an observer stored powered is;
**a waxed copper bulb** is at rest where its `powered` is what reaches it,
whatever its `lit` says, since its neighbor update does nothing where the
signal is its `powered`, and where the signal rises cycles `lit` -- a
flip, play -- and sets `powered`. The four copper bulbs that are not waxed
have `WeatheringCopperBulbBlock` for their own class, which weathers on a
random tick, and stay unjudged at rest, as the copper trapdoors that are
not waxed do; a settle follows every bulb's signal alike. Their rules are narrow, read off what each block
declares: a chest is judged single and dry, and its next shape update
changes it only where a chest half of its own block beside it, facing its
way, has its other half where this chest stands, so that the two would
pair; a barrel, open or shut, never changes; and a furnace, a smoker or a
blast furnace is judged unlit, with its input or its fuel slot empty and
no lit or cooking time left to count down, and then never changes. A
double or a waterlogged chest is `Unjudged`, naming phase 4, as is a
furnace lit, holding both what it smelts and its fuel, or with a time left
to count down. **The piston** is its block's own code: powered as its
private `getNeighborSignal` reads it (`quasi_powered`), it extends at its
next neighbor update where its structure resolves and retracts where
nothing powers it, each a block event `checkIfExtend` queues; a powered,
retracted piston whose structure does not resolve is **jammed** -- at rest
by the game, since `checkIfExtend` queues nothing then, and asked again by
nothing but an update: it extends at its next update once what holds it has
gone. The arm breaks at a shape update from its base's side unless that
base fits it or is a moving piston facing its way (`PistonHeadBlock`); a
moving piston is a travel in progress, never a machine at rest. **A
trapdoor** is at rest wherever its `powered` is what reaches it
(`powered`), whatever its `open` says, so one a hand opened rests open
while nothing powers it; otherwise its next neighbor update sets `open`
and `powered` both to that, in the tick of the update, with no tick
scheduled (`TrapDoorBlock.neighborChanged` 0-129, javap 26.3) -- and,
where `open` moves, plays its sound and sends `BLOCK_OPEN` or
`BLOCK_CLOSE`, which a sculk sensor hears and nothing here follows. No
shape update changes one (`updateShape` 0-51 only schedules the water of
a waterlogged one), it declares no `canSurvive` and stands anywhere, and a
waterlogged one is an `Unknown`, its updates scheduling the water. It
reads its six neighbors, as a lamp does, and conducts and gives a signal
alike open and shut, in every state the facts know: what its `open`
moves is what stands on it -- a shut top trapdoor has a rigid top that
dust, a repeater, a comparator, a torch or a lever stands on, an open one
none -- and the faces dust climbing it meets, which is the settle's rule
for it, below. A report says what a trapdoor would do: `would open at its
next neighbor update: it is powered`, `would shut ...: nothing powers
it`, or `would set powered=... at its next neighbor update, staying open`
(or `shut`). Every other
block takes part only as the generated facts record it
(`block_facts.mechanics` and `facts`): the signal it gives each way, weak
and strong, whether it conducts, whether dust joins it, and what dust stands
on and climbs. Its classes and the functions below are imported from the
module (`from heaton_voxel.craft import redstone`); `RestReport` and
`Unknown` are on `craft` as well.

**Conventions.**

- A cell is `(x, y, z)`; a side is one of `SIDES` (`down`, `up`, `north`,
  `south`, `west`, `east`, the game's `Direction.values()` order), with
  `STEP`, `OPPOSITE`, `HORIZONTAL` and `CLOCKWISE`. A malformed cell or side
  is an `NBTError` naming it.
- A signal function names the emitter's cell and `toward`, the side of it
  the receiver is on: `signal(view, lamp, "east")` is what the block at
  `lamp` gives the cell east of it. The game names the receiver's view
  instead, so the game's direction is `OPPOSITE[toward]`, everywhere.
- A value is an `int` 0..15 -- or more, for what a comparator reads of a
  container whose stacks hold more than their size, and what it works out
  from that -- a `bool`, a `BlockState` or an `Unknown`.
  Nothing returns `None` for a cell it could not read: where the game would
  read something the model cannot -- a chunk not generated, a signal that
  reads a block entity -- the answer is an `Unknown` saying why. Each
  function reads cells where, and in the order, the ported method reads
  them, so an `Unknown` stands only where the game would have read
  something, and a known answer that dominates it (a known 15 in a maximum, a
  known signal in "is anything powering it") is given as known.
- States are read through the view, as the game loads them (`loads_as`);
  the game's identity tests (`is(Blocks.REDSTONE_WIRE)`) are made by exact
  id, as the game makes them.
- The comparator, the containers and the item routes read the view's
  `block_entity`, `block_entity_why`, `stored_items` and `entities`. A
  block entity the plan does not carry is the fresh one the game makes the
  first time anything asks for it, empty; one the model cannot read is an
  `Unknown`, never a guess. **Entities are never guessed**: wherever the
  game asks the level for entities -- an item frame past a comparator's
  conductor, a cat sitting on a chest, a cart a hopper would use or an item
  it would pick up -- an entity standing within a block there makes the
  answer an `Unknown`, and a view that keeps a `seen` list is told each
  place the model asks, as `(kind, cell)`.
- Every public function refuses a view whose world runs the experimental
  redstone (`Refused`): its dust follows another evaluator, which nothing
  here ports.
- Nothing writes, schedules or ticks, and every sweep over cells runs in
  sorted cell order, so an answer never depends on the order of a set.
- A report says what it read and what it did not judge, and ends `This
  says it sits as written. Nothing here has run it.`: only a verdict of the
  game's says a machine ran.

**`Unknown` is never a number.** `Unknown(reason, *, cells=(), low=0,
high=15)` knows only the bounds the value lies in (`0 <= low < high <= 15`;
a yes or no is `0..1`, and a point would be a known value), its reasons in
plain words (`.reasons`, and `.reason` joined by `"; "`) and the cells it
came from. `bool()`, `int()`, `float()`, an index, `<`, `<=`, `>`, `>=`, `+`
and `-` raise `TypeError`: ask `known(value)` first. Two are equal when all
four fields are, and an `Unknown` never equals an `int` or a `bool`.

| function | answers (the game's method) |
| --- | --- |
| `emission(view, cell, toward, *, for_wire=False)` | the weak signal the block gives the cell on its `toward` side before any conducting (`BlockState.getSignal`) |
| `strong(view, cell, toward, *, for_wire=False)` | the strong signal, which powers a conductor through (`getDirectSignal`); dust gives as strongly as weakly |
| `signal(view, cell, toward, *, for_wire=False)` | what that neighbor receives (`SignalGetter.getSignal`): the block's own emission, and for a conductor the larger of that and `strong_into` -- weak power never goes through a block |
| `strong_into(view, cell, *, for_wire=False)` | the strongest strong signal any neighbor gives the cell (`getDirectSignalTo`): what a conductor hands on |
| `power_into(view, cell, *, for_wire=False)` | the strongest signal reaching the cell (`getBestNeighborSignal`); with `for_wire=True` the wire's own `getBlockSignal`, asked with every dust silenced |
| `powered(view, cell)` | whether any neighbor gives the cell a signal (`hasNeighborSignal`): what a lamp is lit by |
| `control_input(view, cell, toward, *, diodes_only)` | what a diode on that side takes from the cell as a side input (`getControlInputSignal`) |
| `wire_side(view, cell, side)`, `wire_sides(view, cell)` | which way a dust meets a side, `"none"`, `"side"` or `"up"` (`getConnectingSide`), and the dust with its four sides derived and its power as stored (`getConnectionState`): which ways it points, which decides what it powers |
| `incoming_wire(view, cell)`, `wire_target(view, cell)` | the power a dust takes from other dust (`getIncomingWireSignal`), and the power it comes to at its next neighbor update (`calculateTargetStrength`) |
| `settle_wires(view, cells)` | `{dust cell: int or Unknown}`: the one power every dust among the cells comes to, every other cell held as the view holds it, whatever order the game updates them in |
| `diode_input`, `alternate`, `locked`, `prioritized` (`view, cell`) | a diode's input from the block at its `facing` (its input side), its side input from the diodes beside it, whether the world locks it, whether it ticks ahead (`DiodeBlock`, `RepeaterBlock`, `ComparatorBlock`) |
| `torch_fed(view, cell)` | whether the block a torch stands or hangs on gives it a signal, which puts it out |
| `survives(view, cell)` | whether a block of the families stays where it stands (`canSurvive`), by its generated footing; a piston `True` (its footing is `()`), and an arm by `PistonHeadBlock.canSurvive`: its base behind it, fitting it, or a moving piston facing its way |
| `quasi_powered(view, cell, facing)` | whether a piston standing at the cell and facing `facing` would be powered: the game's private `PistonBaseBlock.getNeighborSignal`, in its order -- a signal from each neighbor but the one it faces (a block at its face never powers it), then the cell itself as its own neighbor below, then each neighbor of the cell above but the cell itself, which is the reach past its own cell a player calls quasi-connectivity. Asked of any cell, whatever stands there; `True`, `False` or an `Unknown` yes or no |
| `analog_signal(view, cell, toward)` | what a comparator on the `toward` side of the block reads of it (`getAnalogOutputSignal`); `toward` is the game's own argument here, never its opposite, since the game passes the comparator's facing reversed |
| `comparator_output(view, cell)` | the output a comparator works out from its inputs (`calculateOutputSignal`): 0 where its input is 0 or its side input is greater, its input less its side input in subtract mode, its input in compare mode -- more than 15 where its input is |
| `turns_on(view, cell)` | whether a repeater or a comparator would be powered by its inputs (`shouldTurnOn`) |
| `stored_output(view, cell)` | what a comparator gives while powered, its block entity's `OutputSignal` (`getOutputSignal`): 0 where none is stored, and an `Unknown` for a value that is no int 0..15, a block entity of another type, or one the view cannot read |
| `comparator_tick(view, cell)` | `(state, output)`, what a comparator comes to when its scheduled tick runs (`refreshOutputState`) |
| `comparator_reads(view, cell)` | the cells, sorted, whose blocks a comparator's input reads past its rear signal -- behind it, past a conductor there, and for a chest the cell above it and its other half's: what a machine's surroundings are held to |
| `ticker(view, cell)` | whether the block entity there ticks on its own on a server, which no stimulus decides: a hopper's and a furnace's, a smoker's or a blast furnace's do; a comparator's, a dispenser's, a dropper's, a chest's and a barrel's do not |

**Analog signals.** `container_strength(stacks, slots)` is what a
comparator reads of a container (`AbstractContainerMenu.getRedstoneSignalFromContainer`):
`stacks` its filled slots in slot order, each a `(count, size)` pair, summed
as `count / size` over the slots in order, divided by `slots` and stepped by
`Mth.lerpDiscrete`, **every operation rounded to float32** as the game's
`float` is -- exact arithmetic is not the game's, and reads a level higher
wherever float32 lands just under a step; a double chest is one container
of both halves' slots, its `RIGHT` half first. A count over its stack's size
counts for what it holds, so such a container reads past 15. `least_count(level,
*, slots, stack=64)` is the fewest items of one kind, filled slot by slot,
that read a level: a hopper of 64-stacks reads 2 at 23 items, 3 at 46 and
15 at 320; where a container holds 14 items or fewer in all, each item
moves the reading a level or more, so a hopper of unstackable items reads
only 0, 3, 6, 9, 12 and 15, and `least_count` asked for another level is
refused naming the levels every count reads. `analog_signal` is the generated number where
the state alone says (`block_facts.analog_of`: a cake's bites, a
composter's level), and otherwise the block's rule (`ANALOG_RULES`): the
container formula over what its block entity holds as the game loads it
(the view's `stored_items`); a chest's, its blocked test and its other half
included; a copper bulb's light; and a lectern's page
(`"lectern"`): where its state says `has_book`, the block entity's
`getRedstoneSignal` -- 14 with no book, and otherwise `floor(14 f) + 1` in
float32, `f` the page over the pages less one, or 1 for a book of one page
-- the book read as the game's codec reads it (a writable book past 100
pages as 100, a written one whose title the codec refuses as none) and the
page clamped to it as `loadAdditional` clamps it, and 0 where the state
holds no book (`LecternBlock.getAnalogOutputSignal`). Any other block whose
reading reads the world -- a chiseled bookshelf, a crafter, a jukebox, a
decorated pot, a sculk sensor, a detector rail's cart -- is an `Unknown`
naming the phase that brings a rule for it, and a block no comparator
reads an `NBTError`.

**Item routes.** `item_container(view, cell)` is the container a hopper
finds at a cell (`HopperBlockEntity.getContainerAt`), an
`ItemContainer(kind, cells, block)`: `"block"`, a block whose block entity
is a container, with none stored too; `"double"`, a chest and its other
half, one container, its `RIGHT` half first; `"worldly"`, a composter; or
`"none"` -- and an `Unknown` where the game would look for a container
entity and one stands within a block there, since what it is is not judged.
`item_routes(view, cells, nets)` reads a circuit's hoppers at rest -- an
enabled one pushes into the container it faces and pulls from the one above
it, a locked one moves nothing -- and follows each declared item net,
`(name, sources, sinks)` of world cells among `cells`, from its sources,
into a `RouteReport`: `.routes`, an `ItemRoute(net, source, sink, reached,
path)` for every source against every sink; `.findings`, a `Finding` for
each fault and each thing not judged; `.unjudged`, an `Unjudged` for each
cell the settle its hoppers are read by could not say; and `.text()`, the
report in lines, ending as every static report does. A sink none
of the sources reach is `"unreached"`, naming the locked hoppers that would
carry them on or the hoppers that face no container; a hopper pushing items
into a container outside the cells `"escapes"`; one on the net pulling
items in from such a container above it `"joins"`; a container the items
reach and can leave neither toward a sink nor out of the machine
`"stranded"`; and every edge it does not judge -- into or out of a
container whose slots take items by side (a furnace, a shulker box, a
composter), past an entity, through a hopper whose lock cannot be said --
`"unjudged"`, never a fault and never dropped. A dropper among the cells
makes an edge of its own, never judged: into the container it faces,
among the cells or not, or into the open where it faces none, since a
dropper passes an item on only when it is fired, and what fires it is not
followed. So a sink only a dropper might lead to is `"unjudged"`, and the
dropper is never `"stranded"`, nor one facing a container outside the
cells `"escapes"`. The pass is named only where it can matter: at a dropper the net's items
reach, where no judged edge carries them on from it to a sink, or where a
source whose items reach it falls short of a sink. A dropper that is a
sink of the net is where its items end, and its pass is no part of that
net; one a judged route already carries on from toward every sink is one
more way out, as a second hopper under a chest is, and is not named. A
dispenser makes no edge. `ROUTED_CONTAINERS` are the
classes a route runs through with no slot rule: a hopper, a chest, a barrel,
a dispenser and a dropper. `unreached_items(view, nets, *, cells)` is the
writer's form, its findings sorted by net, cell, kind and reason. What a
hopper moves, and when, is not followed: counts, order and timing are not
read, so a full container still takes items here.

**One update, and rest** -- a machine is at rest when no block changes
without a stimulus. `next_update(view, cell)` is what one round of updates
does to a cell of the twelve families, the five containers, the arm, the
moving piston, the observer or the daylight detector -- a shape update from
each of its six sides and one neighbor update -- as an `Update(cell,
stored, shape, neighbor, after, more, block_entity, note, watch)` with
`.at_rest`, `watch` the tick an unpowered observer's shape update from the
side it watches schedules (`()` for any other cell; `at_rest` does not read
it), `more` the further actions the same
update takes in the game's order (a dispenser's `("set", state)` after the
tick it schedules first), `block_entity` each key of the cell's block
entity it leaves changed (a comparator's `OutputSignal`) and `note` what a
report must say of the cell beyond its next update, `(kind, cell, words)`
or `()` -- `"jammed"`, a powered piston held back by the block at `cell`;
`"headless"`, a piston extended with no arm of its own before it;
`"moving"`, a moving piston; `"stuck"`, an observer stored powered, which
nothing clears once written into a chunk; and `"world"`, a daylight
detector, whose power is the sky's -- or an `Unjudged(cell, block, reason)` where
it cannot be said -- a double chest, a lit furnace, an unlit one holding
both what it smelts and its fuel. A piston's neighbor update that sends its
block event is the action `("event", n, facing)`, `n` 0 to extend
(`TRIGGER_EXTEND`) or 1 to contract (`TRIGGER_CONTRACT`) and `facing` the
piston's side: a change, as a `set` is. `rest_state(view,
cells=None, *, intended=())` judges every cell into a `RestReport`: `.read`
(the cells read), `.judged` (the cells of the families, the containers, the
arm and the moving piston whose rule ran), `.faults` (a `RestFault(cell,
block, kind, props, derived, by, delay, reason, block_entity)` for each
cell the game would change, `breaks` or `stale`, or would never leave so:
`headless`, a piston extended with no arm before it, `moving`, a moving
piston, and `stuck`, an observer stored powered, each with no `props`, `derived` the stored state, `by` `""` and
`delay` 0), `.intended` (the same on cells the caller declared not at
rest), `.jammed` (a `Jammed(cell, block, at, reason)` for each powered
piston held back, `at` the cell that stops it, at rest by the game whatever
the caller declared: named, never passed over, and never a fault of its
own) and `.unjudged` (an `Unjudged` for each cell no rule here judges --
every other source, reader or block a comparator reads,
`considered(state)` -- each daylight detector, whose power is the world's,
never a fault and never passed over in silence, and each cell that could
not be read), and `.text()`,
which says the jammed pistons under `jammed` only where there are any, so a
report with no piston reads byte for byte as it did.
Stone, glass and air are counted in `read` and nothing else; there is no
yes-or-no "at rest" on the report, and consumers read `.cell` and `.reason`
by attribute. A block outside the twelve families, the five containers, the
arm, the moving piston, the observer and the daylight detector is named
with the phase that brings its rule: phase 4. A container's contents moving at rest is the one change the report
excepts: `ticker` says which block entities tick by themselves, and where a
hopper stands among the cells the report says that what it moves is not
judged. A daylight detector's ticks where its dimension type has sky light
-- True in the overworld and the end, False in the nether -- and where the
view reads no dimension, or one that is not vanilla, `ticker` is an
`Unknown` yes or no saying so.

**The power view**, `power_level(view, cell, *, derived=False)`, is the one
number a cell shows, the first that applies: `Unknown` where it was not read;
`None` for any air; a dust's stored power (`derived=True`: `wire_target`);
for a signal source the most it gives any side; for a block that reads a
signal what reaches it (`power_into`); for a conductor the strong power it
hands on; anything else 0. `output_sides(view, cell, *, strong=False)` is
the sides a block could give a signal toward at all, over every state of its
block aimed as it is.

**Steady state and nets.** `settle(view, cells, *, forced=None, rounds=64)`
brings the families among some cells to rest, a `forced` cell (a lever
thrown) held at its state, round by round -- a comparator's output carried
from round to round as its block entity would hold it -- into a
`Settled(states, changed, rounds, loops, outside, unjudged, outputs)`,
`outputs` the `(cell, output)` of every comparator settled, more than 15
where it reads a container whose stacks hold past their size; it names an
`Unknown` wherever no rest can be named: a loop through a torch, a repeater
or a comparator it disturbs, a lock that moves while it settles, a
comparator reading a container whose contents a hopper moves or a
dispenser's firing stirs, a cell that would break, a circuit still changing
after its rounds, and whatever reads an observer whose watched cell settles
otherwise than it stands at rest, which fires (`it fires; a pulse is play,
which nothing here follows`) -- an observer at rest gives 0; a container its rest rule does not judge, and a
dispenser or a dropper that fires as the circuit settles, are held as they
stand and named in `unjudged`. **A piston settles with the rest**, to its
update's `after`: extended where it is powered and its structure resolves,
retracted where nothing powers it, held where it is jammed. Its travel is
not followed -- no arm is laid or cleared and no block moves; what a travel
moves is `craft.motion`'s -- so a piston that travels at any round is named
in `unjudged` when it does, and from then on what reads the cells its
travel changes cannot be said of the world the settle reads: a piston that
would travel a second time, or that is powered again and held back by what
its first travel left, is an `Unknown` for the rest of the settle, and so
is any other piston whose update reads a cell a travel changes -- its
resolver or its arm's cell reading the traveling piston's cell, its arm's
or a cell a block moves through, or its power a cell a block moves
through, since a piston, its arm and a moving piston give and carry no
signal -- or that travels in the same round as one it reads, the order of
the two being the game's. A piston held as laid, extended and powered with
no arm of its own before it (headless), is named too, since no update gives
it one; an arm or a moving piston among the cells is held as it stands, and
named where its rule cannot judge it or finds a fault. `rest_states(view,
cells)` is the states a machine is written in, and `rest_outputs(view,
cells)` the output, 0 to 15, each comparator among them is written with --
`{cell: int}` -- or a `Refused` naming every cell either cannot say, a
comparator settling past 15 among them; `rest_states` refuses as well a
piston that would extend or retract at rest -- a machine is written in the
pose it rests in, its arm and what it has moved laid by the rule
(`motion.apply`) -- and a headless one. `reach(view, cells, trials)`
settles a circuit again with each `Driver(cell, active)` of each
`Trial(name, drivers, loads)` thrown and compares every load's reading -- a
lamp lit, a hopper locked, a dispenser triggered, a comparator powered, a
piston `"extended"` or `"retracted"`, a trapdoor `"open"` or `"shut"`, so a
signal net may name a piston as its sink --
into a `ReachReport` of `Reach` values, `Finding`s, what it could not judge
and what changed `outside` the cells; `worked(state)` is a lever with
`powered` flipped, and an `NBTError` for anything else -- a button's press is
a pulse, which no rule here follows. A daylight detector is a source
`unreached` tries too, at `other_reading(state)`: power 1, the weakest
night, where it is written at 0, and 0 otherwise -- so a sink reached only
at a higher power is unreached by it, and a rule makes its loads read the
detector's least power, or stands them beside it. A lectern is a source
`unreached` tries at every other reading a page of its book gives
(`other_pages(view, cell)`: one `(state, block entity)` a reading, its
`Page` the nearest page that gives it, in the order of those pages'
distance from its own), since a hand turns it to any page it likes and a
lock's lamp is lit at the key page alone; the turn's own pulse, `powered`
for 2 ticks, is play, so a cell that reads the lectern's signal is
unjudged in the trial and what reads it through a conductor sees only its
reading. A lectern with no book, a book of one page or stored powered is
no such source, an `NBTError` naming why. **A bulb the settle flips.** A
settle that raises the signal reaching a bulb meets a flip, play the model
names and does not follow: the bulb and all it feeds are a sticky
`Unknown`, and a net through one -- `JebDoor`'s -- is unjudged. `unreached(view, nets, *, cells)` is the
writer's form: `nets` as `(name, sources, sinks)` triples of world cells,
giving, sorted by net and cell, a `Finding("unreached", net, cell, reason)`
for each sink no source of its net changes and a `Finding("unjudged", ...)`
for each sink, source or net it could not try. It never raises for what it
cannot judge, and raises `NBTError` for a source or sink outside `cells`.

**A trapdoor the settle moves.** `settle` reads each cell's footing
(`survives`) and each dust's shape once, from the cells as laid, since no
other play property moves either; a trapdoor's `open` moves both. So when
the rounds come to rest with a trapdoor's `open` other than as laid, or
with one whose own signal cannot be said, `settle` reads again, over the
cells as laid with that trapdoor at its other `open`: the footing of every
family cell within one cell of it on each axis -- a held one too, such as a
lever thrown on its top, which the game drops however it is held -- and the
shape of every dust beside it not held; and where a cell that stood would
then go, or may, the shape of every dust within one cell of that cell, read
with it gone as well, since dust joined to a lever, a torch or dust that
drops reshapes. Each cell that then reads otherwise, or cannot be said, is
a sticky `Unknown` -- `<block> at <cell> stands on` (`hangs on`, `joins`)
`the trapdoor at <cell>, which opens` (`shuts`, `may open or shut`) `as the
circuit settles: what the game does to it then is play, which nothing here
follows` -- and the rounds run again, so everything it feeds is unknown by
the settle's own propagation, a dust that may reshape giving toward every
side a dust can; until no cell is added. A held cell keeps its forced
state in `Settled.states` and is named in `unjudged` in the same words,
and whatever reads it is unknown for the rest of the settle. A cell whose reading
does not move stays judged: `HatchEntrance`'s rim dust stands beside its
trapdoors and reads nothing of their `open`, so the hatch's net is reached.
An observer watching a trapdoor the settle moves fires by the watcher rule,
as for any cell it watches, and a settle that moves no trapdoor reads
nothing again. The game pops such a dust, and the trapdoor under it shuts
again: nothing settles, which is why the answer is `Unknown` and never a
popped block, and a machine built that way is refused at `static` as not
judged. A rail on a trapdoor is no cell of the model, so what a moving
trapdoor does to one stays the survival audit's (`survey.unsupported`).
`next_update` and `rest_state` are one round over the cells as they stand
and need no such rule: the trapdoor is the cell that would change.

**Not promised:** tick timing and pulse widths; the order updates spread in
(the default evaluator walks a `HashSet`, and its order is the hash class's,
which only the game's run covers); torch burnout; inputs an entity drives,
and any entity a block's rule asks the level for -- an item frame, a cat on
a chest, a minecart a hopper would use, an item it would pick up; random
ticks; what a block event does once queued (a piston's travel is
`craft.motion`'s, below), and whether a signal that comes or goes while one
waits is asked again; the experimental evaluator; what a hopper moves, a
dispenser or a dropper fires and a furnace burns, which their block
entities do over time -- how many items, in what order, how fast, and
whether a container is full; a route into or out of a container whose slots
take items by side; a double or a waterlogged chest's rest, and the rest of
a furnace that is lit, holds both what it smelts and its fuel, or counts a
time down; a block entity of another type than its block holds; anything in
a chunk not read; what a daylight detector will read, and an observer's
pulse and anything else timed; what a bulb's flip
does, and a lectern's page-turn pulse; any block but the twelve families,
the five containers, the arm, the moving piston, the observer, the daylight
detector, the lectern and the waxed copper bulb, which a later phase names
rather than judges quietly; a
trapdoor's sound and the game event it sends as it opens or shuts; and
what the game does to a block standing on, hanging on or joining a
trapdoor that moves as a circuit settles, which `settle` names as
unknown.

`tools/probe_redstone.py` holds the model to the game: it asks the
jar's own redstone code, 26.4's since 2026-12-10, with no server, what this module answers over
generated cases, every answer compared token for token, and writes
`fixtures/redstone.json`, a sample of them the suite re-answers, only when
every answer agrees: 56,849 cases in ten sweeps and 1,425,496 answers on
2026-11-24, a sample of 1,400; and on 2026-11-30, with two sweeps of the
observer and the daylight detector added (`sensor_update`, 4,096 cells;
`sensor_settle`, 256 circuits and 582 configurations), 61,527 cases in
twelve, every answer agreeing, a sample of 1,570; and later that day, with
two sweeps of the trapdoor added, 66,481 cases in fourteen, every answer
asked agreeing, a sample of 1,704; and on 2026-12-09, with three sweeps of
the lectern and the waxed copper bulb added, 73,745 cases in seventeen, every
answer asked agreeing, the fourteen committed sweeps as committed, a sample
of 2,064 (`python tools/probe_redstone.py --version 26.3`, 35 s, after its
`--check`, 35 s); and on 2026-12-10, at 26.4 (`python
tools/probe_redstone.py --version 26.4`, 34 s), the same 73,745 cases,
every answer agreeing, a sample of 2,064, the run printing that
`DaylightDetectorBlock.updateSignalStrength`, which no sweep asks, had
changed since the fixture, so the rules' game runs decide it -- and the
night lights and the daylight clock passed at 26.4 in every case; and on
2026-12-11, with two sweeps of the note block added, 78,609 cases in
nineteen, every answer asked agreeing, the seventeen committed sweeps as
committed (`python tools/probe_redstone.py --version 26.4 --check`, 37 s,
then the same without `--check`, 36.9 s), a sample of 2,216, 80 and 72 of
them the new sweeps'.
`lectern_analog` is 2,400 cases, a lectern of every
facing, `has_book` and `powered` with no book, written books of 1 to 100
pages, writable ones as `craft.contents.Book` writes them and books at the
codecs' bounds, open at the first, second, middle and last page and one
past each end, asked what a comparator reads from each side, its six shape
updates, its neighbor update and its own signals; `lectern_settle` is 256
circuits of a comparator reading a lectern, directly or through a block,
down a line into a comparator compared with a second lectern's reading and
a lamp, in 768 configurations -- at rest, with the first lectern stored
powered, which the model names unjudged, and a twin, its lamp flipped,
which the game does not find at rest; and `bulb_update` is 4,096 cells, a
waxed copper bulb in all four of `lit` and `powered` at the center of a
ball of the signal pool, asked its six shape updates, `hasNeighborSignal`
and what a comparator reads -- **and never its neighbor update**, since
`CopperBulbBlock.neighborChanged` acts only on a `ServerLevel`, which the
grid is not: of the 4,096, 1,370 rise and would flip, 678 fall and would
only clear `powered`, and 2,048 rest, which the run counts and prints by
the pose the model gives each. The flip is held by the premises' digests
of the bulb's methods and by `JebDoor`'s game runs. `note_update` is 4,096
cells, a note block at the center of a ball in all four of its `powered`
and its `instrument` the one the blocks over and under it give it or
another, asked its six shape updates and `hasNeighborSignal` at every cell
-- **and its neighbor update only where the model reads it at rest**:
where `powered` would move, `NoteBlock.neighborChanged` writes it through
`Level.setBlockAndUpdate`, which the grid does not answer, and a rise whose
stored instrument is a head's, or under air, sounds the note first through
`Level.blockEvent`, which it refuses. Of the 4,096, 2,048 rest and are
asked, and 1,302 rise and 746 fall, left unasked, which the run counts and
prints. A model that misread the signal would ask a changing pose, which
the grid refuses naming the case, so the signal is held in full and the
instrument by the shape updates; the note block's write -- `powered` set in
the tick of its neighbor update, with no tick scheduled -- is asked of no
grid, and is held by the premises' digests of `NoteBlock.neighborChanged`,
`playNote`, `updateShape`, `setInstrument` and `triggerEvent` and by the
`notes` family's game run. `note_settle` is 256 circuits, 768
configurations, of a lever, a repeater, a note block read by a second one
beside it and a repeater behind it, and a lamp, each twin's lamp flipped,
never a note block. `trapdoor_update` is 4,096 cells, an
iron or an oak trapdoor at the center of a ball of the signal pool in all
four of `open` and `powered`, asked its six shape updates, whether it
survives and its neighbor update -- **but not the neighbor update that
would move both `open` and `powered`**, 1,024 of the 4,096: there the game
plays the trapdoor's sound, drawn through `level.getRandom()`, which the
grid refuses as a read of the world. Of each ball the three states that
play nothing are asked -- the two at rest and the one that sets `powered`
alone -- so a model that read the signal wrong would part from the game in
one of them, and the run refuses where a state left unasked is not one
whose `open` and `powered` agree, or a ball leaves more than one. The
opening itself is held by the premises' digests of the trapdoor's methods
-- its neighbor update, its shape update, its toggle by hand, its shape,
the ladder's, and `LivingEntity.trapdoorUsableAsLadder` -- and by
`HatchEntrance`'s game runs. `trapdoor_settle` is 256 circuits of the
settle grammar, 858 configurations, each spine's end lamp a trapdoor: in 64
of them a dust of the line lies on a top trapdoor in place of its block,
and thrown, the model must give that dust and all it feeds as unknown
naming the trapdoor (it does), while the game is asked one thing, whether
the dust survives over the trapdoor open, which it does not in any of
the 64 -- the game saying what the `Unknown` stands for. The `Level`-taking methods
(a wire's target strength, a diode's input, a torch's, a comparator's,
every `neighborChanged`) are asked over a generated `Level` that answers a
case's blocks out of a grid, the block entities the game's own
`BlockEntity.loadStatic` makes from the case's tags (its tiles), and every
entity query with none, recorded where it was asked, and refuses the run on
any other read (`stages.getter.level` is `"grid"` in the fixture), so that
half of the getter stage stands on a grid; the committed `update`,
`item_update` and `analog` cases of `fixtures/redstone.json` were asked
again inside the game's own test server by `tools/probe_level.py`, each
through a recorder that hands the server's level its reads and records its
writes without making them, and each question that writes nothing of the
server's level itself, every answer agreeing -- on 2026-11-29, `python
tools/probe_level.py --version 26.3 --older 26.2`, 672 cases and 7,058
answers, 2,651 of them of the server's level itself, and again in each of
its `--check` runs since, the last that day over the model as phase 3 left
it, the same 672 cases every answer as committed, and again at 26.4 on
2026-12-10 (`--version 26.4 --older 26.3 --older 26.2`) -- and
`fixtures/level_stage.json` records it (its
`reask`). That fixture holds no piston: the piston family's cases are the
level stage's (`fixtures/level_stage.json`'s `piston` and `hand` sweeps,
`craft.motion` below), and `tests/test_redstone.py` names the piston as the
one family `redstone.json` does not hold. `python examples/redstone_rest.py
<world> --box X0 Y0 Z0 X1 Y1 Z1 [--dimension ID]` prints `rest_state` over a
box of a world, the twelve families -- the trapdoor among them -- the five
containers, the arm, the moving piston, the observer, the lectern and the
waxed copper bulb judged, the
daylight detector named as the world's, a jammed piston named as such, every other signal
source, reader or block a comparator reads named as not judged, and where
the box holds hoppers, that what they move is not judged -- reading only
(exit 0, the report printed; 1, the world could not be read; 3, it runs the
experimental redstone).

## `craft.motion`: what a piston's travel moves

```python
from heaton_voxel.craft import PlanView, motion

view = PlanView.over(save)
motion.pushable(view, (10, 64, 5), "east", allow_destroy=False,
                piston_facing="east")             # isPushable, as the game asks it
motion.structure(view, piston, "east", extending=True)   # the raw resolver
found = motion.resolve(view, piston, extending=True)     # PushSet | Blocked | Unknown
cells = motion.apply(view, found)                 # {cell: state} once it has set down
done = motion.replay(view, [(piston, True), (piston, False)])
print(motion.describe(done))   # ends: This says where each travel's own writes
                               # leave the blocks. Nothing here has run it.
```

What a piston moves, worked out without running the game. It is imported
by name (`from heaton_voxel.craft import motion`) and is on neither
`craft` nor `craft.build`. The game's piston code is ported line for line,
and its bodies live in `craft.redstone` -- the piston's rest rule asks the
resolver before it extends (`checkIfExtend`), and the signal model stands
below this module -- where they are private; here they take their public
names, and everything built on them is owned here. It imports only the
lower tier's blocks and NBT, `_plan`, the generated facts and registry,
`errors` and `redstone`.

**The two ports.**

- `pushable(view, cell, push_dir, *, allow_destroy, piston_facing)` is
  `PistonBaseBlock.isPushable(state, level, cell, push_dir, allow_destroy,
  piston_facing)` (javap, 26.3, 0-205), in its order: `False` outside the
  world's heights (`PlanView.y_range`) and outside its border
  (`PlanView.in_border`); `True` for air; `False` pushed down on the
  world's floor or up at its top; a piston moves only retracted; an
  unbreakable block and an `IMMOVEABLE` one never move; a `POPPED` one only
  where `allow_destroy` (a line ending in it); a `PUSH` one only pushed the
  way the piston faces, never dragged or pulled; any other moves unless it
  holds a block entity. An `Unknown` yes or no where the cell was not read,
  the border is not known, or the heights at the cell are not known -- a
  cell the plan lays over a chunk of the world that was not read, where
  every answer but a `False` the heights do not decide is unknown.
- `structure(view, piston, facing, *, extending)` is
  `PistonStructureResolver(level, piston, facing, extending)` and its
  `resolve()` over the view as given, whatever stands at the piston's cell:
  a `Structure(piston, facing, extending, resolves, to_push, to_destroy,
  reason, at)` -- `to_push` and `to_destroy` in the game's own list order
  (`getToPush`, `getToDestroy`): what is stuck behind a sticky start first,
  farthest back first, a line that walks into a cell already listed moved
  in before that cell (`reorderListAtCollision`), and both lists standing
  as the game's stand where it does not resolve; `reason` where it stopped
  then, `"start"` (the first block cannot be pushed and does not pop),
  `"blocked"` (a line meets a block it cannot push, or the piston itself)
  or `"limit"` (more than `block_facts.MAX_PUSH_DEPTH`, 12, blocks would
  move), `""` where it resolves; `at` the cell it stopped at, or None.
  `STICKY` is the two blocks it drags by, slime and honey, each tested by
  identity.
- `arm_of(piston)` is the arm an extension sets before it: `piston_head`
  facing its way, `short=false`, its `type` the piston's.

**`resolve` against `structure`.** `structure` is the raw resolver, which
the level stage holds to the game's own answers (below). `resolve(view,
piston, *, extending)` is what `triggerEvent` and `moveBlocks` do with its
answer -- one **travel**, one extension or one retraction of one piston
(`Travel(piston, extending, dropping=False)`; a rule declares strokes, and
a stroke is one travel, or two). An extension is the structure's: a `PushSet` where it
resolves, a `Blocked` where it does not, and a `Blocked` for a piston
already out. A return is never blocked by what stands before the piston,
since its arm goes whatever the resolver says (`moveBlocks` clears it
before it asks, and `triggerEvent` removes it on every other branch): a
plain piston's moves nothing and takes its arm; a sticky piston's pulls the
block two before it where that block can be moved toward the piston with
the piston's own facing (`isPushable`, so a `PUSH` block is never pulled)
and is pushed both ways or is a piston, by the resolver over the view with
the arm read as air, and otherwise pulls nothing -- among them a pull that
does not resolve, whose `false` `triggerEvent` drops -- `PushSet.unpulled`
saying why. **A dropped return** (`resolve(view, piston, *, extending,
dropping=False)`, `dropping=True`) is a return whose power ended while the
piston's own extension was still under way, which the game makes where the
block it pushed is still a moving piston two before it, extending the
same way, and under half way, or already ticked this game tick, or the
level mid-tick (`checkIfExtend`'s event 2, 97-208, javap, 26.3; at half
way or more, not yet ticked this game tick and outside the level's tick,
the return is event 1, an ordinary one): `triggerEvent` ends that block's travel
where it is and pulls nothing (360-420), so a sticky piston's dropped
return takes its arm and pulls nothing, `unpulled` saying the block was
left where its extension put it, whatever stands two before it, which is
not read; a plain piston's is its ordinary return. The model keeps no
tick, so whether a pulse was short is **the caller's word**, never the
model's -- a flying machine's `"drop"` -- and the game's runs of the rule
that declares it are what hold it (gate 8, `tools/README.md`);
`dropping=True` with `extending=True` is an `NBTError`. A `Blocked` for a piston already in. An `Unknown` where a cell
it reads was not read, where a moving piston stands at the arm's cell or
two before a sticky piston's return (a travel in progress), and where an
extended piston has a block other than its arm before it, which its return
removes by a rule not ported. It asks no signal: what powers a piston is
`redstone.quasi_powered`'s to say. Writers, the bridge and the probe's gate
8 go through `resolve`; only the level stage compares `structure`.

| value | holds |
| --- | --- |
| `PushSet(piston, facing, extending, to_push, to_destroy, sticky=False, unpulled="")` | what one travel moves: `to_push` one cell toward `.direction` (the piston's facing as it extends, the opposite as it retracts), `to_destroy` popped, each in the resolver's order; `.arm` the cell before the piston; `.moved()` each pushed block's cell and the cell it lands in; `.swept()` every cell the travel writes but the piston's own, sorted; `.vacated()` the swept cells it leaves air |
| `Blocked(piston, reason, at, block)` | a travel the game does not make, the piston staying as it is: the resolver's three reasons, or `"extended"` / `"retracted"` for a piston asked to go where it is already; `str()` the words a jammed piston's note says them in (`redstone`'s one home of them), over the view it was resolved over |
| `Traveled(travel, result, cells, view)` | one travel of a `replay`: what `resolve` answered, the cells `apply` wrote (`{}` unless a `PushSet`) and the view after it |
| `MotionFault(travel, kind, cell, words)` | one thing `check` finds: `travel` its place among the travels, from 0; `kind` `"blocked"`, `"unjudged"`, `"unclaimed"` or `"pops"` |

**`apply(view, pushset)`** is the cells one travel writes, `{cell:
BlockState}` in sorted order: what `moveBlocks` and the moving pistons it
makes leave once they have set down what they carry. Every popped cell and
every pushed block's cell becomes air (a waterlogged block's water with
it), and each pushed block lands one cell on, `waterlogged` cleared
(`PistonMovingBlockEntity.tick`); an extension sets the arm before the
piston and the piston `extended=true`; a return leaves the arm's cell air
unless a pulled block lands there, and the piston `extended=false`. **It is
not the game's arrival**: it moves each block as it was carried and models
no update of its own on arrival -- the game gives each arriving block one
round of shape updates and one neighbor update and runs its `onPlace` (a
fence's arms, an observer's pulse, sand falling), none of which is followed
here -- and nothing between the block event and the block set down. It
refuses (`NBTError`) a view that does not hold the piston it was resolved
for, in the pose the travel leaves, and the blocks it carries.

**`replay(view, travels)`** resolves each travel over the view the last one
left, in the order given -- `Travel` values, `(piston, extending)` pairs or
`(piston, extending, dropping)` triples -- into a list of `Traveled`: a `PushSet` applied and the next travel
reading the view with its cells laid over it, a `Blocked` leaving the view
as it was and the replay going on, as the game would, and after an
`Unknown` every later travel an `Unknown` naming the first.
`working_volume(view, travels)` is every cell the travels write but the
pistons' own, a `Blocked` travel sweeping nothing, and a `Refused` where
any travel cannot be judged. **`check(view, travels, *, claimed,
pops=())`** is the model's half of the writer's check 13: a `MotionFault`
in travel order and, within a travel, cell order, for a travel that is
`Blocked` (at its `at`, in its words, the limit of 12 among them), one that
is an `Unknown` (at the piston, with its reason), each swept cell outside
`claimed` and each popped cell outside `pops`; a piston's own cell is never
swept. That the replay ends in a declared pose, and that a stroke comes
back to rest, is the writer's to hold (`machines.standing.motion_check`).

**`flight(view, cycle, step, *, limit)`** is a flying machine's engine
replayed: `cycle` (travels as `replay` takes them, each piston cell where
that piston stands when its travel is made in the first cycle) again and
again, cycle `n` (from 1) `(n - 1) * step` further on, over the view the
last travel left, into a **`Flown(cycles, replayed, view, stop, torn)`**:
`cycles` the whole cycles replayed, `replayed` every `Traveled`, `view`
the view its last travel left. It ends at the first of: a cycle whose
**first** travel is `Blocked` by the resolver (`stop`, in a jammed
piston's words: a dock, or a block in the engine's way); a travel blocked
later in a cycle, one that cannot be judged, a cell that holds no piston
where the cycle names one, or a piston asked to go where it is already
(`torn`, in words naming the cycle and the travel, each counted from 1 --
never an `NBTError`, since a twin whose engine falls apart ends so); or
`limit` whole cycles, with neither. Which travels a signal starts, and
when, is the caller's to say, as each `dropping` is. `NBTError` for an
empty cycle, a malformed step and a `limit` that is no whole number of 1
or more. The writer's check 13 asks it with `limit` one more than a
flight declares, and gate 8 at each flight pose the game left (8.11).
`tests/test_motion.py` holds the design's hand vectors: the level engine
at distances 1, 3 and 8 in slime and 3 in honey and the upright one at 1,
3 and 8, `d` cycles out to
the far stop and `d` back to rest; the twin, one whole cycle and torn at
the first travel of cycle 2; a cobblestone ahead of the slime row pushed
to the far stop, the flight stopped after `d - 1` cycles, and one ahead of
the observer row pushed into the far lever's cell, the lever among the
last cycle's `to_destroy`; and a chest in the corridor stopping it short.

`describe(replayed)` says a replay one travel a line -- the piston extends
or retracts, moving and popping how many blocks, or pulls nothing and why,
or the `Blocked`'s or the `Unknown`'s words -- then a line for each carried
block the game updates as it arrives and `apply` does not (a signal source,
a block that reads a signal, one a comparator reads, one on a footing), and
last `D7`, which every motion report ends with. A `Flown` is said as a
flight: a first line saying how many whole cycles it replayed and how it
ended -- stopped and by what, torn and where, or at its limit -- naming the
ending travel's number in the lines below it, which count travels from 0
across the whole flight, as a replay's do; then its travels, and `D7`.

Every answer is a value or an `Unknown` naming why, read where and in the
order the game reads it, so an `Unknown` stands only where the game would
have read something. No function here refuses a world that runs the
experimental redstone: `isPushable` and the resolver read no feature flag.
A malformed cell or side, and a flag that is no `bool`, is an `NBTError`.

**Not promised:** tick timing; the order a travel clears and updates its
cells (a `HashMap`, `moveBlocks` -- what a site's hash class fixes, which
only the game's run covers, "Hash classes, and what a verdict covers"
above); entities, and what a travel does to whatever stands in its way that
is no block; a block's own updates on arrival; deciding `TRIGGER_DROP` --
whether a return drops is the caller's word -- and any travel in progress;
which travels a signal starts, and when -- a flight's cycle is the
caller's, as a stroke is; a signal that comes or goes while a block event waits
(`triggerEvent` asks it again); the experimental update order; anything in
a chunk not read. Two travels are replayed in the order given, and which
order the game fires them in is not judged.

**The level stage holds it to the game.** `tools/probe_level.py` asks the
jar's own `isPushable` of every block state (37,840 in 26.4), its
`PistonStructureResolver` of 20,480 configurations -- among them U shapes
built so a line walks into a cell already listed, the cases whose list the
game's reorder changes (`reordered`), at least 256 of them -- a piston's
updates and quasi-power of 4,096 cases and 48 cases written down whole with
their answers, over the probe's grid level and again inside the test
server, and writes `fixtures/level_stage.json` only where the model, the
grid and the server agree on every answer (`tools/README.md`); it did
on 2026-11-29 (`python tools/probe_level.py --version 26.3 --older
26.2`): 914,134 answers of 60,659 cases over the grid, 920,984 inside the
test server, 887,888 of them of the `ServerLevel` itself, 914 of the
resolver's cases `reordered`, and 336,660 bytes written; its `--check`
gave the same counts four times more that day, the second and third over
the model as the build's first and second reviews left it and the last over
the model as phase 3 left it: 35,723 states and 857,352 push answers agreeing
three ways, 20,480 configurations agreeing on the result and on both lists
in order, 336,660 bytes composed and nothing written. It did so again at
26.4 on 2026-12-10 (`python tools/probe_level.py --version 26.4 --older 26.3
--older 26.2`, 37 s): 964,942 answers of 62,776 cases over the grid,
971,792 of 63,344 inside the test server, 938,696 of them of the
`ServerLevel` itself, 914 of the resolver's cases `reordered`, 37,840
states and 908,160 push answers agreeing three ways, 20,480 configurations
agreeing on the result and on both lists in order, the 672 re-asked cases
every answer as committed, and 337,828 bytes written.
`tests/test_level_stage.py` answers its committed sample again with this
module, and holds the reorder by a mutation: with the reorder swapped out,
the reordered cases answer otherwise than the game.

**26.3 and 26.2.** The model was ported from 26.3's code. 26.4 changed the
bytecode of `PistonBaseBlock.moveBlocks`, the resolver's constructor and
`PistonStructureResolver.reorderListAtCollision`, which the run of
2026-12-10 printed; the sweeps decide, and every answer agreed. That it
gives 26.3's answers rests on `--older 26.3`, recorded under `older`:
35,723 states at DataVersion 5023, each answered as the generated facts
answer it, none differing in the three values, since 26.3's `isPushable`,
read off its jar, names no block but the pistons, whose own branch it
reads first, as 26.4's does. That it gives 26.2's answers rests on
two things, each of which can be made again: the five piston classes'
bytecode compared method by method (javap, 26.2 and 26.3: the resolver's
instructions are the same but for one constant's name, and `isPushable`
refuses obsidian, crying obsidian, the respawn anchor and reinforced
deepslate by name where 26.3 gives each `IMMOVEABLE`); and, for every state
26.2 has, the three values `isPushable` reads -- its push reaction, whether
it is unbreakable, whether it holds a block entity -- and the answer it
takes from them, asked of the 26.2 jar by `tools/probe_level.py --older
26.2` and recorded under `older` in `fixtures/level_stage.json`: on
2026-11-29, 32,366 states at DataVersion 4903, each answered as the
generated facts answer it, 6,869 `POPPED`, 64 `PUSH`, 25,342 `PUSH_PULL`
and 91 `IMMOVEABLE`, the raw values of 8 states in 4 blocks -- obsidian,
crying obsidian, the respawn anchor and reinforced deepslate, which 26.2
refuses by name -- differing from 26.3's (and, on 2026-12-10, the same 8
differing from 26.4's). Nothing else of 26.2 or 26.3 is asked.

## `heaton_voxel.craft.block_facts` and `block_registry` — the game's answers

Both are generated by `tools/probe_block_shapes.py` from the jar, never
edited, and held to `fixtures/block_shapes.json` state by state by
`tests/test_block_facts.py` and `tests/test_block_registry.py`. Omitted
properties take their defaults throughout.

```python
from heaton_voxel.craft.block_facts import (
    facts, holds_fluid, holds_water, in_heightmap, known)
from heaton_voxel.craft.block_registry import (
    BLOCK_IDS, FALLS, FLUIDS, WATER_FLUIDS, properties_of)

f = facts("minecraft:oak_slab", {"type": "bottom"})
f.holds("up"), f.solid, f.conductor  # what hangs on it, what power crosses it
f.emission, f.dampening              # the light it gives and takes
f.spawn_floor, f.spawn_space         # a floor to spawn on / per-cell room
f.faces                              # six 256-bit masks: what it closes to light
f.enters, f.container, f.takes_source  # water gets in; it waterlogs; a source
f.collision                          # six 256-bit masks: what it shows water
in_heightmap("minecraft:oak_leaves", leaves=False)  # False: MBNL passes leaves
holds_fluid("minecraft:sea_pickle")                 # True: waterlogged by default
holds_water("minecraft:lava")                       # False: fluid, not water
known("minecraft:quartz_wall")                      # False: the game has no such block
properties_of("minecraft:stone")                    # {}; None for an id it lacks
```

`facts` answers `CUBE` for an id it has never heard of, the safe guess for a
wall, while the game loads that id as air; `known` is how a caller tells the
two apart. The light flood and `spawnable` ask it, and take an unknown id as
the air the game makes of it; the walk checks keep it solid. `in_heightmap`
is the block test of the two `blocks_motion_in_heightmap` tags; the game also
stops MOTION_BLOCKING and MOTION_BLOCKING_NO_LEAVES at any state holding
fluid, so a reader adds `holds_fluid` the way the game does, and an unknown
block counts, so the unknown is solid. Snow is in neither tag: the
motion-blocking maps sit under it. `holds_fluid` is true of the seven
`FLUIDS` and of a waterlogged state, an omitted `waterlogged` taking the
block's default (a bare coral is wet), and never of a block that has no such
property. `spawn_floor` is the game's `isValidSpawn` for a zombie or a wither
skeleton (so magma counts) and `spawn_space` its `isValidEmptySpawnBlock` for
a zombie, both asked with the game's own block tags bound, so a rail or a
fire is no room, and nor is a signal source (a lever, a button, a redstone
torch) or anything that hurts a zombie (a wither rose, a berry bush, a
cactus, powder snow). `spawn_space` is the per-cell half of the game's test
only: a spawn also needs the mob's box clear of collision (`noCollision` on
`getSpawnAABB`), which no one state answers, so a fence, a wall, a chest or a
bottom slab passes it. Only stairs, slabs, snow layers, farmland, path,
shelves and a handful of other shaped blocks close faces to light; two
neighbors close the face between them exactly when their masks together make
`FULL_FACE`.

How water moves through a state is the game's `FlowingFluid`, asked the same
way. `enters` is its `canHoldAnyFluid`: a `LiquidBlockContainer`, or a block
tagged `washed_away_by_fluids` -- air, plants, torches, rails, carpets, snow
layers, and water and lava themselves, so a flow beside a flow is somewhere
water goes; sugar cane, cactus and doors are in neither half. `container` is
a `LiquidBlockContainer`, which water waterlogs rather than washes away, and
`takes_source` whether it takes a water source (`canPlaceLiquid`: a bottom
or top slab does, a double one does not); no container takes flowing water,
which the probe refuses to write otherwise. `collision` is the six faces of
the state's collision shape that water's wall test (`canPassThroughWall`)
sees, laid out as `faces` is, and water passes between two cells exactly
when the two masks they show each other together are not `FULL_FACE` -- held
to the game for every pair of distinct collision shapes when the table was
written. A shape that runs past a face shows it nothing (a fence's top), a
sixteenth counts only where the shape covers it whole (a chain stands on
thirty-seconds), and a block the game offsets by position (bamboo, pointed
dripstone) is read at the origin. A plain cube is a wall all over
(`FULL_FACES`), and so is an id the game does not have. `holds_water` is
`holds_fluid` without lava: the six `WATER_FLUIDS` and a waterlogged state,
the game's `#water` fluid tag, a flow as much as a source. It is the water
test survey and render read: what `classify` calls water, what the column
reader wades through, what `render_area` darkens by depth, and what waters
sugar cane in `unsupported` (a retired name read as the block it became, so
an old chunk's waterlogged `chain` is wet). The builders' own tests for
water -- a railway's, a session's shaped ground, `clear_vegetation`'s --
read `holds_fluid`, which counts lava too; those that follow water read
`holds_water`: a grade's `beside_drained`, the split check
(`_split_faults`), and the water a furniture piece or an extrusion holds,
which the water check follows. What those two refuse of fluid -- lava, and
flowing water, which the game re-reads from its sources -- is
`_fluid_unlaid`, which reads both.

`block_registry` is every block id the game has (`BLOCK_IDS`), the values
each property takes (`properties_of`, values ascending, as numbers where
they are numbers), the `Fallable` blocks (`FALLS`) and the blocks every
state of which holds fluid (`FLUIDS`) or water (`WATER_FLUIDS`: every one
but lava). It is the judged tier's: the lower
tier writes whatever it is given, by design, and `block_defaults` (which the
26.3 palette codec needs) is a different generator's table, held to this
one by test so the two cannot be regenerated from different games.

How every state takes part in a machine is in tables of their own beside
those, written by the same run:

```python
from heaton_voxel.craft.block_facts import (
    WORLD, WIRE_SIDES, mechanics, analog_of, footing, block_entity_of,
    classes_of, family_of, instrument_of)
m = mechanics("minecraft:lever", {"face": "floor", "powered": "true"})
m.weak, m.strong   # (15,)*6 and (0, 15, 0, 0, 0, 0): strong into the block under it
mechanics("minecraft:observer", {"facing": "west"}).connects
                   # (False, False, True, False, False): the dust east of it, at its back
mechanics("minecraft:shulker_box").push       # "POPPED": popped, contents and all
mechanics("minecraft:redstone_wire", {"power": "15"}).weak  # (0, 15, WORLD, WORLD, WORLD, WORLD)
analog_of("minecraft:cake", {"bites": "1"})   # 12: its state alone says
analog_of("minecraft:chest")                  # WORLD: its contents are the world's
analog_of("minecraft:stone")                  # None: no comparator reads it
footing("minecraft:repeater")                 # (("down", "rigid"),)
footing("minecraft:wheat")                    # "unmodeled:it reads getLightEngine"
footing("minecraft:rail", {"shape": "ascending_east"})  # unmodeled: neighborChanged's rule
footing("minecraft:nether_portal")            # unmodeled: no complete frame, no portal
block_entity_of("minecraft:hopper")           # ("minecraft:hopper", 5)
block_entity_of("minecraft:vault")            # ("minecraft:vault", -1): no Container
family_of("minecraft:comparator")             # "DiodeBlock"
family_of("minecraft:observer")               # None: it gives a signal and reads none
```

A signal index is the face the game asks toward: the receiver sits on the opposite side, and `WORLD` means the answer read the world. `connects[i]` is `shouldRedstoneWireConnectTo` toward `WIRE_SIDES[i]`, the direction from the dust to the block, so it is about dust on the block's side opposite `WIRE_SIDES[i]`; None is the climb check, asked of a block a step up or down from the dust. `push` is the game's `PushReaction` and not the whole of `PistonBaseBlock.isPushable`, which, past the world's edges and air, asks a piston by a branch of its own (an extended one refused, a retracted one pushed), then refuses an unbreakable block, then reads `push` -- `IMMOVEABLE` refuses, `POPPED` pops the block where the piston may destroy, whatever it holds, and `PUSH` passes only where the block is pushed, never pulled or dragged -- and refuses a block entity only for `PUSH_PULL` and `IGNORE_ENTITY`. `analog_of` is `getAnalogOutputSignal` asked with no level, `WORLD` where it read the world, which the probe knows by a `NullPointerException` naming the `level`. `footing` is `canSurvive`'s rule: one a block keeps in `neighborChanged` or `updateShape` is outside it unless named, and the three named (an ascending rail, a bell between two walls, a nether portal) are unmodeled, saying so; every modeled state was updated from each side, and only a lone bed half, a door's or a tall plant's lower half with no upper half over it, and an attached stem whose fruit is gone came back another block, which the footing does not say. Kinds are tests of the neighbor's face toward the block, and tied kinds name one rule. An unknown id answers as a plain cube, and `analog_of` None.

## `heaton_voxel.craft.blockinfo` — what a block is

The game refuses nothing: an id it does not know loads as air, and a
property or value a block does not take loads as the block's default, with a
line in a log nobody reads the only trace. `check_state` is the refusal the
game never makes, and every `Builder` write runs it (strict writes, under
`craft.build`). The categories beside it are a builder's judgments, each a
hand copy of the game's own block tags that `tests/test_blockinfo.py` holds
to the tags the probe vendors.

```python
from heaton_voxel.craft import IllegalBlock, check_state, material_of
from heaton_voxel.craft.blockinfo import RENAMED, subsoil_of

check_state("minecraft:oak_stairs[facing=east]")   # the state, exactly as given
check_state("create:gearbox", allow=("create:",))  # a modded namespace, unchecked
try:
    check_state("minecraft:chain[axis=y]")
except IllegalBlock as refused:
    refused.suggestions                            # ("minecraft:iron_chain",)
RENAMED["minecraft:chain"]                         # ("minecraft:iron_chain", 4541)
material_of("minecraft:stone_brick_stairs")        # ("minecraft:stone_bricks", "stairs")
subsoil_of("minecraft:grass_block")                # "minecraft:dirt"; None for an ore
```

`check_state` takes a name, a `BlockState` or a `(name, properties)` pair and
returns the state as given, defaults unfilled: a property left out is legal,
because the game fills it. It raises `IllegalBlock`, a `Refused`, for an id
the game lacks -- naming its replacement if the game renamed it
(`RENAMED`, the two block renames since 1.18), or else the cuts its block
does come in and the nearest real spellings, all in `.suggestions` -- and
for every property the block does not take and every value outside one,
each a fault. A value is text: `waterlogged=True` is refused. A name with no
namespace is refused too, naming the id it means (the game would read `stone`
as `minecraft:stone`, but every table here keys by the whole id). `allow=`
takes exact ids or namespaces ending in `":"`, and raises `NBTError` for an
entry no id could match (uppercase, a space, a state's `[...]`). `is_block`
and `is_air` (the game's `air` tag: cave air is air) answer by name, `falls`
is the game's `Fallable` blocks less the speleothems, which hang, and
`holds_fluid`, `holds_water` (also `craft.holds_water`: water at any level,
never lava), `properties_of` and `FLUIDS` are the generated tables' own,
re-exported. `AIR_BLOCKS` is `blocks.AIR_BLOCKS`, the deterministic tier's
own set, which `tests/test_block_registry.py` holds to the jar's `air` tag.

| category | the game's tags it copies | named choices on top |
| --- | --- | --- |
| `is_tree` | `logs`, `leaves`, `saplings`, `wart_blocks` (by whole suffix, so a modded log counts) | huge mushrooms, the bee nest and a pale oak's creaking heart are trees; a potted sapling, a bamboo shoot and a shroomlight are not |
| `is_vegetation` | `replaceable_by_trees` and `small_flowers`, less the leaves (trees, so nothing is both) | water and seagrass are left; berry bushes, cane, wild pumpkins and melons, small mushrooms and lying snow are cleared |
| `subsoil_of` / `is_natural_ground` | `dirt`, `sand`, `base_stone_overworld`, `base_stone_nether`, `substrate_overworld`, `terracotta` | suspicious sand is no ground; gravel, clay, both sandstones, snow block, calcite, dripstone, soul sand and soil and end stone are; grass, podzol and mycelium lie on dirt |
| `material_of` | `stairs`, `slabs`, `walls` (by whole suffix) | bamboo cuts are planks'; the petrified oak slab is oak planks' |
| `form_of` | `material_of`'s, plus the panes, which no tag lists: the ids ending `_pane` | none: each pane's stem leads to its glass |

`form_of(name)` is `(base, form)`, the form one of `FORMS` (`"block"`,
`"stairs"`, `"slab"`, `"wall"`, `"pane"`): what a `craft.style.Material`
reads a family by. `cut_shapes()` is every stair, slab and wall the game
has, mapped to `material_of`'s block in sorted id order (245 in 26.4, 230
in 26.3; a fresh dict on every call), and no modded cut, whose stem is only a guess:
what `render.ColorMap` draws a cut in the color of, and what the Unity
app's block palette generator bakes into the app.

The builders judge by these: `clear_vegetation` fells and strips what
`is_tree` and `is_vegetation` say, `smooth_terrain` raises a column with
`subsoil_of`, `Vault.read` takes a vault's stone by `material_of` (stone
bricks under a stone vault are its wall, not its roof), and a railway's
water and falling supports, like `unsupported`'s sand over a hole, are
`holds_fluid` and `falls`.

Every category reads a retired name as the block it became, since a chunk
saved before the rename still holds it; only `is_block` and `check_state` say
no to one. A choice that stops excusing anything -- the game adds a log to
its tags, or a stair whose name leads to its block -- fails the test as
stale, and the test keeps its own list of the choices, so an edit to a table
here that changes a verdict fails by name too.

## `heaton_voxel.craft.iteminfo` and `item_registry` — items, entities, block entities and components

The game refuses none of these out loud: it reads a container's stacks one
at a time, leaving out a stack it cannot read and keeping what it can of
one it can read in part, and says so only in a log nobody reads.
`iteminfo`'s checks are the refusal it never makes. Each takes a whole id
or a bare one (minecraft's, as the game reads one with nothing before its
first colon), returns the whole id, and raises `craft.IllegalItem`, a
`Refused`, with `.kind` -- the registry it was held to -- and
`.suggestions`.

```python
from heaton_voxel.craft import IllegalItem
from heaton_voxel.craft.iteminfo import check_item, check_component, stack_size
from heaton_voxel.craft.item_registry import lacks, max_stack_size

check_item("redstone")                        # 'minecraft:redstone'
stack_size("minecraft:ender_pearl")           # 16
check_item("minecraft:redstone_wire")         # IllegalItem: a block; it makes minecraft:redstone
check_item("minecraft:poplar_boat", data_version=4903)  # IllegalItem: 26.2 lacks it
lacks(4903, "entity")                         # the 3 entity types 26.2 lacks
max_stack_size("minecraft:air")               # None: the empty stack holds nothing
```

`check_item`, `check_entity`, `check_block_entity` and `check_component`
are `check_id(name, kind, *, data_version=None)` for each of `KINDS`
(`"item"`, `"entity"`, `"block_entity"`, `"component"`). What is refused,
in the order `check_id` asks: a name the game's own reader cannot read,
with its lowercase spelling where that is an id of the kind; one of another
namespace; the empty stack's air, the item registry's default
(`EMPTY_ITEM`), which no slot holds; an id only an older game had
(`last_held`), naming that game -- **taken where `data_version` is that
game's own DataVersion**, a whole number, since a chunk of that game holds
what that game writes and the newest game's fixer reads it up on load, and
otherwise refused, with `, and only a chunk at DataVersion <held> takes
it, not one at <data_version>` after the sentence where a `data_version`
was given (`last_held` names the newest game read that had it, so a chunk
of a still older one is refused); a block named as an item, told the item the
game makes of it, or that it makes none; any other id the game lacks, with
the nearest spellings, best first; an entity type or a data component the
game never saves (`UNSAVED_ENTITIES`, `TRANSIENT_COMPONENTS`); and, given a
chunk's `data_version`, an id that chunk's game lacks (`lacks`). Once the
id itself has passed, a DataVersion the registry was not read at is a plain
`Refused`: what another game's chunks hold is never guessed at. A component
patch's removal key, an id after a `!`, is the caller's to strip.
`stack_size(item, *, data_version=None)` is how many of an item one stack
holds when the stack says nothing else -- the item's default
`max_stack_size` component -- refused as `check_item` refuses, so never
None.

`item_registry` is generated by `tools/generate_item_registry.py` from the
game's own data generator and a few lines of Java, for 26.4, 26.3 and
26.2, and
held to `fixtures/items.json` by `tests/test_item_registry.py`:
`GAME_VERSION`, `DATA_VERSION` and `VERSIONS`, the ids of each kind
(`ITEM_IDS`, `ENTITY_IDS`, `BLOCK_ENTITY_IDS`, `COMPONENT_IDS`, and
`ids(kind)`), `max_stack_size(item, data_version=None)` -- None for an id
no stack holds and for a DataVersion not read -- `item_of(block)`, the item
the game makes of a block (`Item.byBlock`), `lacks(data_version, kind)`,
what this game has and an older one read does not (`frozenset()` for this
game, None for a DataVersion never read, so "lacks nothing" and "never
read" never look alike), `last_held(kind, name)` and `game_of(data_version)`.
A stack may carry its own `max_stack_size` component, which
`max_stack_size` does not know: it is the item's default. A leaf, the
judged tier's alone; the lower tier writes whatever it is given.

## `heaton_voxel.craft.geometry` — one compass, round shapes, lines, profiles, frames

The shape of things, with no world in it: nothing here reads or writes a
save. Each piece was promoted out of builds that kept their own copies, and
where the copies differed the difference is a **named choice** at the call,
never a second rule.

```python
from heaton_voxel.craft.geometry import (
    CLOCKWISE, COMPASS, OPPOSITE, ROAD_WINDOW, ROUNDINGS, WALL_WINDOW, Frame,
    axis_of, disc, heading_of, line, ring, smoothed_profile, turn)

COMPASS["east"]                    # (1, 0): +x is east and +z is south, the game's axes
turn("north"), turn("north", -1)   # "east", "west": clockwise seen from above
OPPOSITE["west"], axis_of("west")  # "east", "x"
heading_of(5, -2)                  # "east": the word of the larger component
heading_of(3, -3)                  # "north": an exact diagonal breaks toward z...
heading_of(3, -3, ties="x")        # "east": ...unless the call names x
disc(4, center=(120, -40))         # a filled circle, 69 cells, sorted by (x, z)
ring(4, center=(120, -40))         # its rim, 32 cells in order around the center
disc(4, rounding="inside")         # 49 cells: the park's rule
line([(0, 0), (6, 3), (6, 9)])     # the cells road's centerline crosses
smoothed_profile(ground, window=ROAD_WINDOW)          # the heights a road rides at
smoothed_profile(ground, window=WALL_WINDOW, anchors={0: 70})   # a wall's, pinned
smoothed_profile(rim, window=0, max_step=1, closed=True)        # a loop's, clamped
```

`COMPASS` keeps the order the builders' tables always had, the z pair and
then the x pair, since refusals print it; it and `OPPOSITE` are read-only.
`turn` and `axis_of` raise `NBTError` for anything but the four words, and
`heading_of` for `(0, 0)` -- no step has no heading -- and for a `ties`
other than `"x"` or `"z"`. The default, `"z"`, is `examples/castle.py`'s
and the Roman city's rule; `"x"` is the secret lab's.

**Round shapes have one rule.** A cell is in a `disc(r)` when its center
lies within `r` plus the rounding's slack of the shape's center, tested in
exact integers as `16·(dx² + dz²) <= (4r + slack)²`, the slack in quarter
blocks (`ROUNDINGS`): `"inside"` (0) is `dx² + dz² <= r²`, the park's;
`"quarter"` (1) is `<= r² + r/2`, the secret lab's; `"half"` (2, the
default) is `<= r² + r`, the castle's and the Roman city's. `ring(r)` is
`disc(r)` less `disc(r - 1)`, ordered by angle as `atan2(dz, dx)` ascends
-- just north of due west, then clockwise seen from above, due west last --
computed exactly, so every other cell is a merlon marching around a tower
(`Builder.battlement(ring=)` crowns one so); `ring(0)` and `disc(0)` are the
center alone. A ring and the disc inside it
tile the disc, the ring holds every disc cell with a side neighbor outside
(it encloses), and every ring cell touches two others. A radius must be a
non-negative int and a center a pair of ints; an unknown rounding is
refused naming `ROUNDINGS`. `tests/test_geometry.py` holds all three
roundings to the tools' own functions and the default to the castle's
`disc_offsets` and `ring_offsets`, cell for cell and in order.

**A line is road's rule.** `line(points)` walks each segment in
`max(|dx|, |dz|)` steps, landing step `i` on
`(ax + round(dx·i/n), az + round(dz·i/n))` -- half to even, so
`line([(0, 0), (2, 1)])` is `((0, 0), (1, 0), (2, 1))` and its reverse
`((2, 1), (1, 1), (0, 0))`: a line is not its reverse. Consecutive cells
always touch, a waypoint shared by two segments is kept once, and a
segment of no length is skipped. It raises `NBTError` for a waypoint that
is not a pair of ints and when no two consecutive waypoints differ.
`Builder.road` walks it, and no other module of the package keeps a copy,
so anything laid along a road's waypoints follows the road cell for cell.
A road holds its waypoints to the same rule, in the same words, before it
reads or writes anything: a waypoint that is not a pair of ints -- a
float, even a whole one, or a bool -- is refused by name rather than
rounded into a road that ends somewhere it was not asked to go. A road
whose waypoints are all one cell keeps its own refusal, "a road needs at
least two distinct waypoints".

**A profile is road's smoothing.** `smoothed_profile(heights, *, window,
max_step=1, anchors=None, closed=False)` takes the ground along a path, one
int per cell, and returns a tuple of ints. Each height becomes the mean of
the heights within `window` cells of it, `round(sum / count)` -- half to
even, the float expression road always used -- clipped at the ends of an
open profile, and wrapped round a closed one (`closed=True`, a loop whose
last cell lies beside its first), where a cell is counted once however wide
the window, so a window as long as the loop gives every cell the loop's
mean. `anchors` (`{index: y}`) are pinned over the means; then every cell
is lowered to the lower envelope `min over j of (p[j] + max_step·|i - j|)`
(round the loop when closed), and the anchors are pinned again.
`max_step=None` skips the clamp, and 0 lowers the whole profile to its
lowest pinned mean, a low anchor's included -- the envelope does not stop
at an anchor -- leaving each anchor above that standing alone; `window=0`
takes the heights as they are. The window is the
named choice: `ROAD_WINDOW` (3) is road's, from the first town's road, and
`WALL_WINDOW` (5) the JeffWorld Roman wall's
(`tools/roman_city/jw_groundwork.py`); the secret lab's wall averaged
nothing, `window=0`. One sweep each way reaches the envelope exactly (twice
round when closed), so the three or four forward-and-back passes those
copies ran were one pass and repeats that moved nothing;
`tests/test_geometry.py` holds the rule to road's loop as it stood, over
lines that double back and anchors on every visit, to the two walls'
functions compiled out of the tools' own source, and to the envelope's
definition by brute force. It only lowers: nothing ends above its mean or
its anchor, so a low anchor pulls its neighbors down to within `max_step`
of it and a high one stays a step, never ramped up to, as road has always
left one where it meets a terrace above the ground. Every other step is
within `max_step`, the last cell to the first too when closed. An empty
profile is `()`; a height that is not an int (a bool is not one), a bad
`window`, `max_step` or `closed`, `anchors` that are not a mapping, and an
anchor outside the profile or not a whole height are `NBTError`, naming the
value.

`Builder.road` rides `smoothed_profile(window=ROAD_WINDOW)` over the ground
under its centerline. Its `anchors` are keyed by cell, `{(x, z): y}`: one
pins every visit the centerline makes to its cell (a line that doubles back
passes one twice), one off the line pins nothing, and a height that is not
an int -- a float, a whole one too, or a bool, which was once a road
anchored at y = 1 -- is refused naming its cell before anything is read.
The pin is the profile's, one height per centerline cell, and each swath
column is cut to the first stretch whose square reaches it. On a road
wider than 1 the stretch before every centerline cell but the first
already reaches it, so the anchored cell's own column stands at an earlier
stretch's height, and the anchor's height is laid on the columns its
stretch reaches first: `width // 2` cells further along a straight road
(over flat ground at 63, `road([(0, 4), (12, 4)], anchors={(6, 4): 66})`
stands (7, 4) at 66 and leaves (6, 4) at 63). At `width=1` every column is
its own cell's.

### `Frame`: a component placed facing some way

```python
frame = Frame((100, 64, 200), "west")          # out points west; mirrored=False
frame.cell(2, 0, 1)                            # (99, 64, 202): local (across, up, out) -> world
frame.local(99, 64, 202)                       # (2, 0, 1)
frame.step(1, 0), frame.heading("south")       # (0, 1), "west": an offset, a word, turned
frame.box((0, 0, 0), (4, 3, 6))                # ((94, 64, 200), (100, 67, 204))
frame.state("minecraft:oak_stairs[facing=north]")   # oak_stairs[facing=east]
frame.unstate(state)                           # a world state in the frame's own terms
inner.within(outer)                            # the one frame that is inner, then outer
```

The identity is `facing="south"`: across is +x, up is +y, out is +z, so a
schematic's own coordinates are local ones. `facing` is where out points,
and seen from outside the face +across runs to the viewer's right;
`mirrored=True` negates across before the turn, changing hands. `quarters`
is the clockwise turn from south (south 0, west 1, north 2, east 3). The
arithmetic is exact -- `cell`, `step`, `local` and `box` take ints and
refuse anything else, a bool included, with `NBTError` -- and states
turn with the cells by the schematic vocabulary --
`properties_mirrored(..., "x")` when mirrored, then
`properties_rotated_cw` once per quarter, each stage handing its input back
when nothing changes -- so a frame puts the same states in the same places,
property order included, as `Schematic.flipped("x").rotated(90 * quarters)`.
`state` and `unstate` take a name, a `BlockState` or a `(name, properties)`
pair and invert each other for every state the game has, in all eight
orientations. In a frame that turns, a state with a direction-looking
property the vocabulary does not cover (`directional_leftovers`) is
`craft.Refused`, never guessed at; the identity turns nothing and refuses
nothing. Frames are immutable values, equal when origin, facing and hand
are, and a copy, a deep copy or a pickle of one is an equal frame; a bad
origin, facing or `mirrored` is an `NBTError`. `Frame` is also importable
from `heaton_voxel.craft`. A Builder writes through one with
`b.framed(frame)`, and `b.stamp(rotate=, mirror=)` lands a schematic as
one would (see [a component through a frame](#a-component-through-a-frame-and-a-schematic-stamped-whole)).

## `heaton_voxel.craft.style` — mixes, families and palettes

The materials a builder names, as values with no world in them: a surface
mixed from several blocks, a family of blocks cut from one stone, and the
set of materials a style builds with. Each was written again by every
build script that needed it (`mixpick` twice, `weighted` twice, the Roman
and lab families by hand); these are the one copy, held to the game's own
block list.

```python
from heaton_voxel.craft import FROM_PALETTE, Material, Mix, Palette
from heaton_voxel.craft.style import DEFAULT_PALETTE, ROLES, ROAD_MIX

cobbles = Mix([("minecraft:cobblestone", 8), ("minecraft:andesite", 5),
               ("minecraft:mossy_cobblestone", 1)], seed=0, clump=3)
cobbles.pick(10, 64, -3)             # one of the entries' blocks, the same every time
Material("minecraft:brick_stairs").forms
# {"block": "minecraft:bricks", "stairs": "minecraft:brick_stairs",
#  "slab": "minecraft:brick_slab", "wall": "minecraft:brick_wall"}
Material("minecraft:glass").form("pane")         # "minecraft:glass_pane"
Material("minecraft:smooth_quartz").form("wall") # IllegalBlock: no such wall
roman = Palette(roof="minecraft:granite", gable="minecraft:smooth_sandstone")
roman["roof"].form("stairs")         # "minecraft:granite_stairs"
Palette()["road"] is ROAD_MIX        # True: the default palette is the defaults
```

**A `Mix` is picked by position.** `Mix(entries, *, seed=0, clump=1)` takes
`(block, weight)` pairs -- a block is an id or a `BlockState`, a weight a
whole number of at least 1 -- and `pick(x, y, z)` gives each cell one
entry's block, as given, in proportion to the weights. The pick is a pure
function of the Mix and the cell: `craft.noise.cell_hash` of the cell,
keyed on the seed folded with a CRC of the entries (each as its state,
properties sorted, and its weight), then scaled exactly onto the running
weights. No session, call order or random stream touches it, so the same
cell picks the same block from any Builder in any order on any run, and
two different mixes on one seed are independent fields rather than one
pattern in two materials (one mix spelled two ways is one field).
`clump=n` (1 to 1024) picks whole patches about `n` blocks across,
three-dimensional, so a wall clumps as a floor does: the proportions hold,
and what changes is the picture -- at 1 a neighbor matches about as often
as two independent dice (Σp², television static), at 3 about two in three
do and about 1% of cells stand alone. A plain list of pairs, as `ROAD_MIX`,
`LANE_MIX` and `PLAZA_MIX` are, is still a list: a Builder draws it from
its `rng` in the order its writes come, so one changed call re-rolls every
surface after it. A Builder's `set`, `fill`, `level_pad`, `road` and `pave`
pick a Mix at every cell they write (see the Builder's "A `Mix` is written
where it is picked"). A Mix checks syntax only -- no entries, a weight that is
not a whole number of at least 1, or a clump out of range is `NBTError`; an
entry that is not a block (a `Material` included) or a seed that is not a
whole number is `TypeError`; text that does not parse is the parser's
`ValueError` -- and leaves whether the game has a block to the writer, under
its own `allow=`. `pick` takes whole numbers only (`TypeError` for a float).
Mixes are immutable and hashable, and equal when they pick alike: the same
states in the same order however spelled (an id and its `BlockState`,
properties in any order), the same weights and clump, and seeds equal in
the 32 bits the key is made from; equal Mixes hash alike.

**A `Material` is a family.** `Material(name)` is named by any block of the
family or by its stem: `brick_stairs`, `bricks` and the stem `brick` give
the bricks; `quartz_stairs` and the stem `quartz` the quartz block;
`glass_pane` the glass; the oak stem the oak planks. A stem must lead to a
family's block: `oak_stair`, which the stem rule leads to `oak_stairs`, is
that id a letter short and is `IllegalBlock`, suggesting it. `.base` is
the block the family is named for -- the full block its forms are cut
from, or, for a block that is no form of another (a fence, a door,
calcite), that block itself, a family of one; `.forms` maps each form the
game has, of
`blockinfo.FORMS` (`"block"`, `"stairs"`, `"slab"`, `"wall"`, `"pane"`), to
its id, the block first. A cut is the one `material_of` reads, with its
named exceptions (the bamboo stairs and slab are the bamboo planks', oak
planks' slab is the oak slab and never the petrified one), and a pane the
`_pane` id its stem leads to (`blockinfo.form_of` answers which form of
which block any id is). `.form(f)` is that form's id; a form the family
lacks is `IllegalBlock`, naming the forms it does come in, the family
whose form the conventional id is (the bamboo plant's stairs are its
planks') and, in `.suggestions`, the nearest real ids of that form. `.has(f)`
says whether it exists. A form name not in `FORMS` is `NBTError` from
both, never a quiet no. A name with a state is `NBTError` (a Material is
named by an id), and a retired or invented name is `check_state`'s
`IllegalBlock`. A modded block has no family here; it goes in a block role
as itself. Materials are equal when their bases are.

**A `Palette` is a closed vocabulary.** `ROLES` is its thirteen roles, in
order, each a `Role(kind, default, read_by, mixes, none, forms)`: the
material one of the eight legacy writers reads, and the default that
writer wrote before it read a palette, so `Palette()` (`DEFAULT_PALETTE`) is
those defaults -- a name for them, not a style. A `Builder(palette=)` is
where a palette is read: each writer reads its roles for every material
its caller leaves out (see the Builder's "A palette is where a writer's
materials come from").

| role | kind | default | read by |
| --- | --- | --- | --- |
| `pad` | block, Mix ok | `minecraft:grass_block[snowy=false]` | `level_pad(surface=)` |
| `retaining` | block, Mix ok | `minecraft:stone_bricks` | `level_pad(wall=)` |
| `road` | surface | `ROAD_MIX` (the same list) | `road(mix=)` |
| `paving` | surface | `PLAZA_MIX` (the same list) | `pave(mix=)` |
| `trim` | block or None, Mix ok | `None` | `pave(trim=)` |
| `light` | one block | `minecraft:glowstone` | `pave(light=)`, `light_cells(light=)` |
| `plinth` | block, Mix ok | `minecraft:cobblestone` | `frame_walls(plinth=)` |
| `frame` | block, Mix ok | `minecraft:stripped_spruce_log[axis=y]` | `frame_walls(log=)` |
| `wall` | block, Mix ok | `minecraft:white_terracotta` | `frame_walls(infill=)` |
| `floor` | block, Mix ok | `minecraft:spruce_planks` | `floor(block=)` |
| `roof` | family with stairs and slab | `Material("minecraft:dark_oak_planks")` | `gable_roof(stair=, slab=)` |
| `gable` | block, Mix ok | `minecraft:dark_oak_planks` | `gable_roof(plank=)` |
| `glass` | one block, or a Material read as its pane | `minecraft:glass_pane` | `window(block=)` |

`Palette(**roles)` takes any of them by name and checks each as it is
given, so a palette is refused when it is made, not halfway through a
build: a role `ROLES` lacks is a `TypeError` listing them, with the
nearest (`Palette(rooof=...)` asks whether you meant `roof`) -- a typo
must not fall back to a default; a family role whose family lacks a form
its reader needs is one `IllegalBlock` naming every missing form
(`Palette(roof="minecraft:calcite")`), as is a glass Material with no
pane; and a value of the wrong kind is a `TypeError` -- a Mix where the
reader derives a state from the block (the roof's stairs, the window's
pane) or for a light, whose level is read off the one state it writes; a
list of pairs anywhere but a surface; `None` anywhere but `trim`. An empty
surface list or a bad weight is `NBTError`. Whether the game has a plain
block is left to the Builder that writes it, under its own `allow=`.
`palette[role]` is the value as held -- a family role's id made a
`Material`, everything else as given, so `Palette()["road"] is ROAD_MIX` --
and an unknown role is a `KeyError` naming the nearest. `.roles` is every
role in order, `.replace(**roles)` a checked copy, palettes are equal when
every role is, and a palette may hold a list, so it is not hashable.
`craft` ships no style: two samples, `ROMAN` and `LAB`, read off the Roman
town and the secret lab, are in `examples/palettes.py`, and
`examples/craft_session.py` builds in either (see "A whole session").

`FROM_PALETTE` is the sentinel a writer argument left to the palette
defaults to -- not `None`, which already means "none" to `pave(light=)` and
`pave(trim=)`; a copy or a pickle of it is itself. `ROAD_MIX`, `LANE_MIX`
and `PLAZA_MIX` live here and are the same objects under
`heaton_voxel.craft` and `heaton_voxel.craft.build`.

Where one exact state is read through the plan-entry reader or the
builders' coercion -- `check_state`, a plan overlay, the light tables,
`Builder.place`, the stair, vault and railway rules (`SpiralStair`,
`SwitchbackStair`, `StraightStair`, `Vault`, `Railway`) -- a Mix or a
Material is a `TypeError` saying what it is and what to pass instead
(`.pick(x, y, z)`, `.form(...)`), rather than a parser's complaint naming
neither. The rule objects that came after them -- `Roof`, `Facade`,
`Opening`, `battlement`'s blocks and a `Piece` -- take a Material as the
form each role needs and a Mix in their whole-block roles, picked at each
world cell as the plan is made (see each one's section).

### `heaton_voxel.craft.noise` — dice keyed on a cell

```python
from heaton_voxel.craft.noise import cell_hash, patch

cell_hash(-599, 0, -53, 4211)        # 4291811685: tools/lake/noise.py's _hash(-599, -53, 4211)
patch(10, 64, -3, 3, 0)              # (3, 21, -1): the cube whose patch the cell is in
```

`cell_hash(x, y, z, seed)` is a 32-bit roll: the coordinates and seed each
multiplied by an odd constant, folded, and put through murmur3's
finalizer, in whole-number arithmetic with no `hash()` and no `random`, so
it is the same on every run, platform and Python. At `y = 0` it is the
lake build's own `_hash` bit for bit, which `tests/test_noise.py` holds it
to by loading `tools/lake/noise.py` by path, with golden values besides.
`patch(x, y, z, size, seed)` is a jittered grid's nearest feature (Worley
F1): space cut into cubes `size` across by floor division, each cube's
feature placed in it by its own roll, the cell given the cube of the 27
around its own whose feature is nearest, ties to the least `(distance²,
cy, cz, cx)`. `size` 1 is the cell itself; a size that is not a whole
number from 1 to 1024 is `NBTError`, as a Mix's `clump` is, and a
coordinate that is not a whole number `TypeError`. Rolling once per patch
clumps a picture and keeps its weights; thresholding smooth noise at the
weights would not (value noise piles up mid-range, so a mix's rare ends
vanish). The module is a leaf: it imports nothing from the judged tier,
and from the lower tier only `NBTError`.

### `heaton_voxel.craft.field` — distance fields over columns

```python
from heaton_voxel.craft.field import blur, chessboard, distance_to_edge, edt

lake = {(x, z) for x in range(-4, 5) for z in range(-4, 5)}
distance_to_edge(lake)[(0, 0)]       # 5.0: the nearest dry column is five away
distance_to_edge(lake)[(-4, 0)]      # 1.0: on the shore, the box's edge included
chessboard(lake)[(3, 3)]             # 2: a king walks out in two steps
```

Both fields take any iterable of `(x, z)` pairs of ints and give every cell
of the set its distance to the nearest column **not** in it, center to
center, as a dict in sorted `(x, z)` order: 1 on the edge, never 0, and a
hole is outside, so it is a shore too. `distance_to_edge` is Euclidean and
exact (a float): the lake bed's metric, since a chamfer approximation put
diamond ridges down the lake that showed on the floor as terraces, and
`Builder.basin`'s, which cuts its default bed `round(slope * distance)`
deep. A
cell whose only outside neighbor is a corner away is `sqrt(2)`. Each
4-connected piece is measured on its own bounding box padded by a column
all round -- `lakeplan.build_floor`'s lesson that a column on the box's
edge would otherwise have no shore on that side -- which is exact, since
the nearest outside column always touches the cell's own piece (another
piece's column in the box is never nearer, so each piece's field is the
one it has alone), and costs two far-apart lakes what each costs. The
field is 1-Lipschitz between side neighbors, so `round(s * distance)`
never steps two blocks for a slope `s <= 1` (at 1 neither side can sit on
a half, since the square root of a whole number never does);
`tests/test_field.py` finds a two-block step at 1.05. `chessboard` is how
many king steps it is out (an int): a hip roof's metric --
`Roof(rings="square")` over a footprint rises by it, less one -- since it
puts a straight 45-degree valley at a reentrant corner, where the
Euclidean distance's floor puts a bump; on a rectangle it is `min(x - x0,
x1 - x, z - z0, z1 - z) + 1`, the rectangle's hip ring plus one. It is a
breadth-first walk by king moves, exact because a shortest king walk to
the nearest outside column stays inside until its last step. An empty set,
or a cell that is not a pair of ints (a bool included), is `NBTError`.

`edt(mask, w, h)` (squared distances from each True cell of a row-major
grid to the nearest False one, Felzenszwalb and Huttenlocher's separable
transform) and `blur(field, mask, w, h, passes, radius=1)` (a box blur over
the masked cells with the outside held at 0) are the lake build's own,
promoted verbatim from `tools/lake/field.py` with their docstrings;
`tests/test_field.py` loads that file by path and holds the two to it node
for node and output for output. A grid they are handed is measured inside
itself, so it must be padded, which `distance_to_edge` does. The module is
a leaf: it imports nothing from the judged tier, and from the lower tier
only `NBTError`.

---

## Writing a new example

Follow `examples/gold_box.py` (writes) or `examples/world_map.py` (read-only):

```python
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
```

- take the world path as a positional argument
- refuse, with a clear message, if `world_is_open()` and you intend to write
- offer `--dry-run` for anything destructive
- report what you could *not* do — incomplete fills, unreadable chunks,
  unmapped blocks — rather than quietly succeeding
- build with `save.place_block()` rather than `set_block()` — beds and
  doors are two blocks, and connections are stored state; placement
  handles both. Bulk-built areas get `save.connect_blocks()` instead
- call `save.reset_lighting()` over any area whose blocks you changed —
  stored light is baked, and a torch in a new room otherwise lights only
  itself
- call `release()` (or let `fill` do it) on any pass over many chunks
