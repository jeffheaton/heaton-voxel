# Heaton Voxel — Approved roadmap and P0 execution specification

> **Codex:** Read the complete file. Part I supplies the approved architectural roadmap; Part II is the operative execution instruction for this session. P0 only is authorized.

---

# Part I — Approved implementation roadmap

# Heaton Voxel — Remote worlds and native survival client

**Status:** Roadmap approved by Jeff Heaton. Phase P0 only is authorized by the execution directive in Part II. All later phases require a separate decision.  
**Repository:** [jeffheaton/heaton-voxel](https://github.com/jeffheaton/heaton-voxel)  
**Reviewed baseline:** `main` at `6815b3e8e2b96b5eec4d235abff9f35a7110a24b`  
**Target:** Minecraft Java Edition 26.4.1, Python first; C# follow-on.  
**Proposed destination:** `docs/REMOTE_CLIENT_ROADMAP.md` on `feature/minecraft-client`.

## 1. Product goal and success criterion

Expand Heaton Voxel beyond offline save editing, without disrupting its existing construction and machine research. The endpoint is an independently implemented, headless, authenticated Java Edition player that can act in survival mode on an unmodified, authorized server. No graphical client, keyboard automation, existing Minecraft networking/bot library, server plugin, operator status, creative inventory, teleportation, or direct server-world manipulation is needed by that player. Ordinary networking, compression, cryptography, and standard authentication libraries are acceptable; do not implement cryptographic primitives from scratch.

**First survival release:** In a controlled, ordinary survival world, starting as a fresh player with an empty inventory and no operator privileges, find wood, harvest it, craft planks/table/sticks/wooden pickaxe, mine cobblestone, craft a stone pickaxe, acquire food as needed, construct a simple shelter, and survive the first night. Run without human input after launch. Record task outcomes, failures, elapsed ticks, and action provenance. First demonstrate one reproducible seed; then use a predeclared set of ten suitable seeds with at least eight successful independent runs, reporting every failure (rather than claiming general survival competence). The harness may seed and reset disposable worlds outside the bot process, but cannot provide privileged observations or actions to the bot. Ordinary survival constraints, reach, tool requirements, hunger, damage, inventory, and server rules are authoritative.

Non-goals for the first release: graphical clone, all versions, all blocks/crafting special cases, PvP, full combat or ocean navigation, industrial redstone construction, multi-agent civilization, Unity networking, and an LLM dependency. Explicitly report unsupported capabilities; do not silently simulate success.

## 2. Repository assessment and evidence

| Existing code | Observed behavior and reuse decision |
| --- | --- |
| [`AGENTS.md`](../AGENTS.md), [`PORTING.md`](../PORTING.md), [`tests/test_architecture.py`](../tests/test_architecture.py) | Deterministic tier has a C# twin, Python reference, and shared conformance artifacts; judged `craft` is Python-only. The architecture test classifies modules under `heaton_voxel` outside `craft` as lower tier. Do not insert an agent layer inside that namespace or weaken the test. |
| [`pyproject.toml`](../pyproject.toml), [`PRIVACY.md`](../PRIVACY.md) | Python 3.10+, zero core dependencies, explicit package enumeration; the desktop app presently promises no network access and its macOS sandbox lacks network-client entitlement. Preserve existing packages and offline privacy guarantees. |
| [`nbt.py`](../heaton_voxel/nbt.py), [`snbt.py`](../heaton_voxel/snbt.py) | Reuse typed tags and proven parsing primitives where compatible. Network NBT framing is not the file format; implement and test a network-specific adapter, with depth/length/allocation limits. Do not transplant the Anvil codec into the wire layer. |
| [`blocks.py`](../heaton_voxel/blocks.py), [`block_defaults.py`](../heaton_voxel/block_defaults.py), [`compatibility.py`](../heaton_voxel/compatibility.py) | Reuse `BlockState` and semantic knowledge; build packet containers from verified network registries and wire palette formats. Disk DataVersion 5141 is tested for 26.4.1; it does not establish protocol compatibility or the numeric protocol ID. |
| [`world/save.py`](../heaton_voxel/world/save.py), [`world/dimension.py`](../heaton_voxel/world/dimension.py) | `MinecraftSave.load` indexes on-disk region files lazily; `Dimension` owns terrain/entity/POI files and caches. Keep it as an offline backend rather than subclassing it into a live client. `save(before_write=...)` and change detection can support incremental remote deployment. Local per-file atomic replacement is not remote multi-file transaction safety. |
| [`world/player.py`](../heaton_voxel/world/player.py), [`world/inventory.py`](../heaton_voxel/world/inventory.py), [`world/entities.py`](../heaton_voxel/world/entities.py) | `_load_player` prefers `singleplayer_uuid` or the first player file; server snapshots need explicit UUID selection, with no silent default on ambiguity. Reuse item semantics as appropriate, not direct NBT mutations or offline entity spawning. |
| [`place.py`](../heaton_voxel/place.py), [`connect.py`](../heaton_voxel/connect.py), generated block tables | Useful predictions and state verification; server remains authoritative for real placements and updates. Reject unexplained divergences rather than authoring the expected state. |
| [`craft/build/builder.py`](../heaton_voxel/craft/build/builder.py) | `_commit` checks ordered set/fill/place/paste/ground operations before writing through save methods. `_read`/`_peek` use `get_block`; `_write_faults` checks chunk metadata and `finish` performs offline aftercare. Existing plans are not yet a public transport-independent execution contract. Capture them through a deliberately designed public adapter in a later phase; no monkey-patching private methods in production. |
| [`craft/survey.py`](../heaton_voxel/craft/survey.py), [`craft/render.py`](../heaton_voxel/craft/render.py) | Existing terrain survey and surface reachability, and top-down/section/plan renderers. Reuse read-only algorithms behind an adapter where assumptions can be satisfied; grid reachability is not continuous player physics and renders are not first-person vision. Unknown cells must remain unknown. |
| [`craft/motion.py`](../heaton_voxel/craft/motion.py), [`craft/redstone.py`](../heaton_voxel/craft/redstone.py), `craft/build/machines/` | Motion is a piston/block-travel model, not player locomotion. Preserve all machine proof, fixture, and verdict paths; construction validity is distinct from whether a survival agent can actually gather and place every component. |
| [`craft/worksite.py`](../heaton_voxel/craft/worksite.py), `world/history.py` | Good examples of exact snapshots, protected zones, drift refusal, and undo. Remote maintenance requires a separate server-side lifecycle and backup contract; live actions cannot promise offline-style atomic undo. |
| [`schem/`](../heaton_voxel/schem/), `fixtures/conformance/`, `csharp/HeatonVoxel/World/Save.cs` | Reuse blueprint formats and the Python/C# parity strategy; preserve byte-exact deterministic tests. Unity app lives in its own repository per AGENTS.md and was not reviewed. |

Reviewed source and documentation, not runtime behavior. No local tests, server probes, credentials, or production world inspections were performed for this plan. Verify all baseline assumptions after checkout.

## 3. Architecture and package boundaries

Recommend separate optional distributions initially in this same repository, not extra dependencies on `heaton-voxel` itself. Exact names provisional:

```text
heaton_voxel/                     # existing offline core and Python-only Craft
client/
  pyproject.toml                  # optional client distribution
  src/heaton_voxel_client/
    protocol/                     # bounded wire codec and packet schemas
    versions/v26_4_1/             # packet IDs, layouts, registry mappings
    transport/                    # async TCP, encryption, compression
    auth/                         # authorized session/token provider interface
    state/                        # immutable observations, world/player caches
    control/                      # intent, physics, navigation
    actions/                      # server-acknowledged player interactions
    cli.py
remote/
  pyproject.toml
  src/heaton_voxel_remote/         # file transfer, maintenance, snapshots
agents/                           # later Python-only planners/skills; optional
bridge/                           # later optional Java Paper plugin
fixtures/client/                  # independently sourced, redacted wire vectors
client/tests/                     # isolated unit + integration suites
```

The package boundaries are deliberate: `heaton_voxel_client` may depend on stable deterministic core APIs; core must never import it or Craft. `heaton_voxel_agents` may depend on client and Craft. `heaton_voxel_remote` depends on core, not the live gameplay client. CLI integration, changes to existing public APIs, and packaging decisions require explicit review. C# client can be an independent project under `csharp/` later rather than silently modifying the existing .NET Standard 2.1 twin. Preserve the unchanged privacy policy of the existing offline product; a network-enabled companion needs its own transparent disclosure and, if eventually integrated into Unity, explicit entitlements and owner-approved policy changes.

```mermaid
flowchart TD
  Agent[Python agent / optional planner] --> Skills[Survival skill executor]
  Craft[Existing Python Craft] --> Blueprint[Versioned neutral blueprint]
  Blueprint --> Skills
  Blueprint --> Offline[Offline executor]
  Skills --> Client[Headless client: observations + player actions]
  Client --> Wire[Native Java protocol]
  Wire --> MC[Authorized Vanilla or Paper server]
  Offline --> Save[MinecraftSave on local snapshot]
  Remote[Remote maintenance adapter] --> Save
  Remote --> MC
  Blueprint --> Admin[Optional Paper admin bridge]
  Admin --> MC
  Client --> Core[Shared deterministic types]
  Save --> Core
```

### Core contracts to freeze before delegation

- `VersionSpec`: explicit release, protocol ID, state/direction packet definitions, height and registry handling. Unknown protocol must fail with a diagnostic.
- `PacketEnvelope`: protocol state, direction, packet ID, bounded payload; transport owns compression/encryption boundaries. Codec cannot read network or call agents. Reject malformed lengths before allocation.
- `Observation`: immutable sequence/revision, tick (when known), dimension key, position/orientation, health, hunger, inventory, entities and chunk availability. `BlockObservation` distinguishes KNOWN (including air), UNKNOWN, and OUT_OF_BOUNDS. Never infer air from missing packets.
- `WorldView`: read-only, dimension-aware block/section/nearby-entity query; registry identity uses stable names and explicit state properties, not unstable numeric IDs. Server updates invalidate affected snapshots.
- `PlayerIntent` and `ActionResult`: typed bounded actions such as move, look, dig, use, click, craft; asynchronous completion distinguishes confirmed, refused, timed out, disconnected, and canceled. Use observed changes rather than fictional local success; deduplicate only when safe.
- `InventoryView`: slot identity, item and components, container/session IDs, revisions and pending transactions; server snapshot wins over predictions.
- `Transport` and `AuthProvider`: injectable mock implementations; credential secrets never flow into logs, saves, test vectors, or LLM prompts.
- `Blueprint`: immutable versioned target cells and dependencies, allowed substitutions, protected zones, bounds, material estimates; offline plans may request operations a survival executor cannot perform. Deferred adapter owns that translation.

Do not define a single mutable mega-interface that gives an ordinary player `set_block`, `spawn_entity`, or a complete map. Privileged reads/writes and normal observations/actions must be type- and process-separated. No raw `force=True` or bypass of the server's authority.

## 4. Phased roadmap and release gates

Hours below are provisional summed agent execution estimates, not calendar time; integration can dominate. P0–P7 form the survival critical path. P8/P9 can be deferred or run independently; a simple shelter is P7, not full Craft execution.

| Phase | Scope and dependencies | Acceptance gate | Effort |
| --- | --- | --- | ---: |
| P0 Foundation | Worktree, interfaces, packaging, test harness, explicit version schema, architecture ADRs | Existing regressions pass; synthetic fixtures, replay format and fake transport; no changes to production worlds; four independently runnable briefs | 8–15h |
| P1 Protocol and login | P0; DNS/SRV, status, TCP framing, VarInts, compression, encryption, auth, handshake/login/config/play states, keepalive, disconnect, bounded packet decoder, required configuration acknowledgements | Ping local server; login through a legitimate test account to an online-mode disposable server; remain connected 30 minutes; reconnect cleanly; negative malformed/truncated/incorrect-version tests; no secrets in output | 18–35h |
| P2 World state | P0; versioned registries, streamed chunks/sections/light, block/entity updates, unload, teleport/dimension transitions, player and inventory state | Replay deterministic traces; compare observable chunk/state coordinates to a separate oracle; negative coordinates and heights, unknown vs air, stale/reordered events, bounded memory; optional map of bot-observed terrain | 15–28h |
| P3 Embodiment | P0/P2 contract; collision shapes, velocity, gravity, walking, jumping, stepping, rotation, sneaking, sprinting, fall safety, basic pathfinding and replanning | Synthetic movement tests; navigate a local obstacle course through real control packets, no teleport or flying, tolerate latency/corrections, stop/replan on unknown or unsafe terrain | 25–45h |
| P4 Interaction | P0/P2 contract; inventory and containers, hotbar, dig, use/placement, drop retrieval, crafting and basic equipment/food | On survival test server mine appropriate blocks, collect drops, make a crafting table and tools, place blocks, handle rejection or resync; inventory and world changes confirmed from packets | 20–35h |
| P5 Integration and controls | P1–P4; bring modules together, action queue, deadlines/cancel, disconnect/reconnect, logging, test harness metrics | Full clean checkout starts local test server and bot; no hangs on malformed input, correction, rejected action, death or shutdown; resource bounds and redaction tests pass | 10–20h |
| P6 Survival skills | P5; deterministic gather, craft, shelter, food and recovery goals; explicit task/precondition graph | Logged sequence from empty inventory to stone pickaxe and shelter with no privileged actions; fixed seed passes reproducibly; known failure categories surfaced | 12–25h |
| P7 Survival benchmark | P6; first-night benchmark, ten declared seeds, report success/failure and traces | At least eight successes of ten, no manual recovery or bypass; document supported terrain/conditions, reproducibility and remaining failures | 10–25h |
| P8 Remote snapshots | P0; optional remote adapter, stopped-server lifecycle, UUID player selection, diff/transfer/rollback | Mock transport and disposable hosted world: download, edit, verify checksums, upload changed files, restart, recover simulated transfer interruption; no overwrite after stale baseline | 8–18h |
| P9 Paper admin bridge | P0; optional server plugin with authenticated bounded read/batch APIs and isolated credentials | Local Paper plugin integration, bounded tick schedule, read-only default, token scopes/permissions, replay/idempotency where meaningful, safe refusal and audit; no dependency from survival client | 12–30h |
| P10 Craft execution + agents | P7; neutral blueprint and material graph, supported survival actions, optional provider-agnostic LLM planner | Build a modest existing Craft-derived structure using harvested resources, compare authorized observable final cells; scripted planner works without a model | 25–60h |
| P11 Multi-agent + C# | After Python gates; separate qualified accounts, coordination, replay/corpus port, Unity evaluation | Two or more genuine survival clients cooperate, no shared hidden state unless explicitly declared; port deterministic codecs/cache with conformance; platform-specific auth/UI separate | Research scope; estimate after P7 |

P0–P7 total **118–228 agent-hours**; add P8/P9/P10 independently. This estimate assumes one release, working authentication, constrained early survival behavior, and a usable server oracle. It excludes model usage fees, human approval time and broad C# parity. Do not treat upper estimates as guarantees.

### Implementation details that warrant early decisions

- Packet structure is keyed by protocol version, state and direction, not DataVersion. Verify the precise 26.4.1 protocol ID and schema from allowed documentation and observed traffic; do not guess current packet IDs from older versions.
- Use a standard device-code or other documented Microsoft/Minecraft session workflow where available for legitimately authorized accounts, with encrypted or OS-keyring token storage and revocation. Prototype auth quickly; account/client registration constraints are a release risk. Never request passwords in agent prompts.
- Build parser limits for packet length, decompressed length, recursion, strings, collections and section bounds. Test fragmented/coalesced TCP input, compression threshold changes and partial writes. Captures use only owned test sessions and remove tokens, keys, chat, and identifying data.
- Separate packet decoding from a single-writer state reducer. Snapshot readers see consistent revisions. Evict unloaded chunks and track entities by ID plus identity/generation. Cancellation and shutdown are first-class.
- Prediction is an aid, not authority. The control loop uses server position corrections, world changes, inventory transitions, and bounded timeouts. Use a deterministic controller on a fixed simulation cadence; LLM inference at task cadence only. Test lag and tick slowdown.
- Initial survival scope: solid surfaces, basic slabs/stairs and step/jump where verified; avoid deep water, lava, complex climbing, advanced combat, and ambiguous mechanics until explicitly supported. Do not make success claims outside that scope.

## 5. Worktree strategy and parallel implementation briefs

The existing Craft and machine research may be active. Never run checkout, stash, reset, clean, rebase or pull in the user's main working tree. Inspect it read-only, and use a sibling worktree based on freshly fetched `origin/main`. If the branch already exists, inspect and coordinate; never overwrite it. No automatic force-push. The roadmap is approved; create the planning commit, then proceed with P0 only under Part II.

```bash
# Run from the existing clone, after checking ownership and branch availability.
git fetch origin main
git worktree add -b feature/minecraft-client ../heaton-voxel-client origin/main
# Put this document under docs/REMOTE_CLIENT_ROADMAP.md in that worktree.
git -C ../heaton-voxel-client add docs/REMOTE_CLIENT_ROADMAP.md
git -C ../heaton-voxel-client commit -m "Plan native Minecraft client and remote world integration"
git -C ../heaton-voxel-client push -u origin feature/minecraft-client
```

If the target branch exists remotely, create a worktree tracking it instead of using `-b` blindly. Before P1–P4, commit P0 contract fixtures and freeze their first version; branch four workers from that exact integration commit. Example worker names `feature/client-protocol`, `feature/client-world`, `feature/client-control`, `feature/client-actions`. Separate worktrees and test credentials; no shared writable fixtures or data directories. Agents may propose interface changes through small ADRs; integrator owns accepted common schema changes.

| Worker | Owned paths (proposed) | May depend on | Exclusions and independent test |
| --- | --- | --- | --- |
| A Protocol/auth | `client/src/heaton_voxel_client/{protocol,versions,transport,auth}/`, matching test folders | P0 wire interfaces and fixtures, approved auth/crypto libs | No world/controller knowledge. Fake TCP state machine and status, then online-mode idle client. |
| B World/cache | `client/src/heaton_voxel_client/state/`, matching tests | P0 decoded packet DTOs, core BlockState | No socket/auth, no mutation actions. Replay synthetic and redacted observations; chunk unload and stale-data tests. |
| C Control | `client/src/heaton_voxel_client/control/`, matching tests | P0 WorldView, PlayerIntent; mock state/transport | No protocol IDs or credentials. Collision fixtures, obstacle navigation and correction/replan tests. |
| D Interactions | `client/src/heaton_voxel_client/actions/`, matching tests | P0 inventory view, intent/result, mock world | No privileged edit calls or packet plumbing. Inventory resync, simulated acceptance/rejection, recipes, mining and placement intent traces. |
| Integrator | shared interfaces, packaging, integration harness, docs | Reviewed outputs of workers | Owns cross-component tests and merges, never changes Craft semantics merely to fit the live client. |

Remote P8 can be a fifth branch with its own package and test doubles if resources permit. Dependency chain:

```mermaid
flowchart LR
  P0[P0 contracts] --> A[P1 protocol]
  P0 --> B[P2 cache]
  P0 --> C[P3 control]
  P0 --> D[P4 actions]
  A --> P5[P5 integration]
  B --> P5
  C --> P5
  D --> P5
  P5 --> P6[P6 survival skills]
  P6 --> P7[P7 benchmark]
  P7 --> P10[P10 Craft + agents]
  P10 --> P11[P11 multi-agent / C#]
  P0 --> P8[P8 remote snapshots]
  P0 --> P9[P9 optional bridge]
```

Merge via reviewed commits/PRs into the feature integration branch, not main. Keep changes small and run existing regression and conformance checks at every integration point. Regularly compare latest `main`, integrate after review of conflicts in shared core/generated tables, `pyproject.toml`, CLI, `API.md`, tests, architecture rules, and machine fixtures. Prefer no changes to those in the first planning/foundation commits; do not merge the feature to main without owner approval. Never use machine research fixtures as writable test worlds.

## 6. Test and conformance strategy

1. **No network unit tests:** externally sourced or hand-authored goldens for framing, VarInts, NBT network adapter, compression, encryption interoperability, protocol transitions, palettes, state reduction, inventory revisions, collision geometry, recipes and action results. Property/fuzz tests enforce finite bounds and malformed inputs. Goldens must not be generated solely by the implementation they validate.
2. **Synthetic replay:** versioned capture format identifies direction/state/time/sequence, schema, provenance, expected state or error. Use sanitized post-decryption logical packets rather than secret-bearing raw login exchanges. Record deterministic ordering and injected time; do not demand byte-exact wire replay of nondeterministic authentication.
3. **Disposable local real servers:** obtain legally distributed server software through authorized official channels, pin release/build and checksum, initialize EULA through owner-approved tooling, start on loopback or isolated network with independent temporary world directories. Run both Vanilla and Paper; use a harness/oracle distinct from the bot. Keep credentialed online-mode tests opt-in; an isolated offline test instance may test non-auth plumbing but cannot satisfy the online-mode acceptance gate.
4. **Integration and failure testing:** fragmented packets, disconnect/reconnect, dimension change, movement corrections, inventory rejection, chunk unload, death, full inventory, unavailable resources, timeout and cancellation. Record reproducible seeds, config, build hashes, tick and wall-time. No LLM required for deterministic survival test.
5. **Hosted tests:** separately authorized disposable PebbleHost subserver only, allowlisted dedicated test profile(s), no operator privileges, authenticate normally. Check provider network/API and server lifecycle capabilities before promising them. Use supervised, rate-limited tests and clear teardown. No automated traffic to the owner's current personal world.
6. **Regression:** run existing Python tests (`python -m pytest tests` with repo-approved dev environment), architecture guards, mypy as configured, existing fixture drift and C# conformance workflows per PORTING.md. Preserve deliberate byte-exactness; no hidden baseline regeneration to make tests green. Separate client fixtures from existing conformance corpus until C# port contracts are approved.
7. **C# follow-on:** deterministic packet codecs, registry mapping and cache reducer replay share language-neutral vectors; compare logical state/errors, not runtime timing or auth bytes. Port after Python API stabilizes. Auth credential storage, I/O adapters and Unity integration can be platform-specific; core parity policy remains intact.

## 7. Remote snapshot and optional bridge security

Remote transfer is a distinct administrative workflow. Provider adapter reports whether stop/start, verified status, backup and safe replacement are actually supported. Prefer secure transfer (SFTP or FTPS if supported); if only insecure FTP or manual export exists, document limitation and require owner-approved alternative. Do not assume SSH/root, arbitrary background processes, RCON, or control-panel API access. No credentials in repo.

Maintain a manifest of the complete world tree, dimensions, entity/POI/sidecar files, and explicit data roots; retain path, size, hash and version. Stop and verify stopped (or obtain provider-consistent snapshot), stage local copy, edit, validate with core compatibility gates, prepare independent pre-edit backup, verify remote manifest unchanged, upload staged replacements/deletions explicitly, verify bytes, and restart only after consistency checks. Treat unknown lifecycle state and hash mismatch as hard blocks. On interruption report partial state and leave stopped until rollback/repair; do not claim cross-file atomicity. Local lock and `Worksite` do not prove remote quiescence. Never upload unrelated files or expose server access details in public documents.

The bridge may use authenticated encrypted API requests over an explicitly allowed channel, separate read and write permissions, per-world bounds, monotonic revisions, bounded batches on the proper Paper game thread, asynchronous network/serialization, and audit receipts. Prefer authenticated outbound channel or protected endpoint, not an unauthenticated public HTTP port. Establish conflict handling and best-effort compensating edits, not a false transaction/undo promise. Do not enable remote command execution or expose administrative access to AI gameplay workers.

## 8. AI integration and research controls

Use a model-independent, deterministic planner first. A later LLM supplies goals or skill choices, not per-tick movement or packet bytes. Skills have typed inputs, preconditions, resource limits, timeouts, explicit success/failure, observation provenance and progress. Store persistent memory per agent, scoped to permitted observations. Treat chat, signs and external world text as untrusted content, not instructions. Set budgets for actions, time, exploration, agent count, and model cost; provide cancellation and a human kill switch.

Observation policies: `protocol` (ordinary packets, potentially including unseen underground data), `line_of_sight` (structured visible facts), `visual` (separate optional first-person observation research, not current map renderer), and `privileged` (explicit separate administrative oracle, never enabled for survival benchmark). Report policy/version in each trace. No credentialed bot may use raw server save files, side channels from the testing oracle, or admin plugin state to plan survival behavior. Use separate qualified Minecraft profiles for concurrent online-mode agents; no account impersonation, bypass, public-server automation without permission, or cheating tools.

For Craft adaptation, generate a neutral target plan from an authorized observation/snapshot or an offline sandbox, then translate it into an ordered material/placement graph. Represent substitutions, support dependencies, orientation, temporary blocks, reachable placement faces, blocked actions, and recovery. Direct `fill`, `set` and offline aftercare cannot be emitted as player actions. Preserve existing machine proof gates; a valid redstone diagram is not automatically feasible under survival constraints. Begin with one small cottage before complex machines.

## 9. Risk register

| Risk | Mitigation and checkpoint |
| --- | --- |
| 26.4.1 documentation or registry drift | Freeze exact target; verify schema and packet IDs empirically, record provenance/version; refuse unsupported version. |
| Authentication changes or registration constraints | Early online-mode spike; test legitimate auth on separate account; isolate provider implementation; never relax production authentication. |
| Disk/network codec conflation | Separate adapter and goldens; test current wire registries independently from DataVersion and file palettes. |
| Physics edge cases or server corrections | Start constrained movement; differential fixtures/obstacle course, incremental mechanics; bounded retries and safe-stop. |
| Inventory divergence and failed placement | Server-authoritative revisions, resync before retry, do not assume local predictions committed. |
| Parallel merge conflict and interface drift | P0 freeze, ownership, integration branch, contract tests and reviewed ADRs. Keep Craft untouched until explicit integration task. |
| Remote save corruption | Stopped server, full backup, hash checks, verified restart and rollback. Fail closed on unknown state. |
| Test flakiness | Pin server version/seed/config, deterministic mocks and controlled real-server assertions; report flaky runs rather than averaging away. |
| Privacy and credentials | Separate optional packages, local-only defaults, no tokens in Git or traces, opt-in telemetry if ever proposed; update only relevant policy with owner approval. |
| Licensing and independent implementation | Write new code from public protocol descriptions and observed authorized behavior; track source/license provenance and dependency inventory, do not vendor Mojang code, assets, server jars or third-party client implementations. |
| Provider limitations | Verify secure transfer, custom ports and lifecycle API independently; local test server remains first choice. |

## 10. Documentation and release sequence

- Planning approval: the roadmap is approved. Part II authorizes P0 only; resolve detailed ADR choices and any material blockers before proceeding.
- P0 contract preview: separate package README, interfaces, test setup, four worker briefs, known exclusions; CI may be branch-only initially.
- P1 dev alpha: status/login/idle, explicit one-version support; no autonomous claims.
- P2–P5 alpha: live observations and manual typed controls, integration report.
- P7 research preview: published benchmark protocol and results, known limits, example CLI for owned-world use. Do not market as a general Minecraft client before validation.
- Remote and bridge releases independent of gameplay, only if their safety gates pass.
- C# and Unity integration after stabilized wire/state interfaces; Unity app repo requires separate access and approval. Document privacy and licensing changes before release.

References for implementation validation: [Minecraft Java protocol](https://minecraft.wiki/w/Java_Edition_protocol), [protocol encryption](https://minecraft.wiki/w/Java_Edition_protocol/Encryption), [Paper scheduling](https://docs.papermc.io/paper/dev/scheduler/), [Paper migration](https://docs.papermc.io/paper/migration/), [PebbleHost world upload](https://help.pebblehost.com/en/minecraft/uploading-your-own-world), and [PebbleHost subservers](https://help.pebblehost.com/en/minecraft/how-to-use-sub-servers). Existing client projects such as [Mineflayer](https://github.com/PrismarineJS/mineflayer) may inform an architectural comparison only; they are not dependencies or production implementation sources. Revalidate references at implementation time for the exact target release. No private hostname/IP or account credentials are needed in the public roadmap.

## 11. Immediate next task (approved P0)

Create the P0 worktree foundation only: inspect applicable AGENTS.md and actual local state; demonstrate an untouched core build/test baseline; write two ADRs (separate optional package and wire vs save representation); establish minimal mock `Transport`, `WorldView`, `PlayerIntent`, action results and versioned fixture schemas; define synthetic world and packet replay fixtures; set up disposable local server harness with explicit EULA/credential handoff; create the four concrete worker briefs. No new production connection, no existing Craft rewriting, no deployment. Report commands and test results, deviations, package/API ownership and known blockers. Commit to the feature branch. Then review and launch workers A–D concurrently.

### Decisions and verification for P0/P1

- Confirm separate optional packages versus expanding the existing library (recommend separate).
- Confirm 26.4.1 and Python-first (recommend both), plus what constitutes acceptable reference/fixture derivation.
- Confirm offline-only product remains network-free; future Unity integration separately approved.
- Confirm disposable local test server and authorized dedicated Microsoft profile(s) for credentialed integration; do not share credentials in chat or git.
- Approve initial survival target and ten-seed benchmark; agree stop/cost limits for hosted/model-driven experiments.

**Baseline provenance:** The prior review was read-only; the connected GitHub integration could not create the branch. Recheck actual branches and worktrees in the authenticated local checkout. The authorization below supersedes the original planning-only restriction.

---

# Part II — Codex execution directive: P0 foundation and parallel worktree setup

**Owner approval:** Jeff Heaton has approved the roadmap above and authorizes P0 implementation now. Read and apply the complete roadmap before carrying out the instructions below. This is a standalone task specification; no additional chat context is required.

## 1. Repository isolation

Existing Heaton Voxel development, in particular Craft, redstone machines, and machine verification research, must continue uninterrupted.

- Inspect the current repository status, branches, worktrees, and applicable repository instructions (`AGENTS.md`, `CLAUDE.md`, `PORTING.md`) without modifying the primary working directory.
- Create or reuse the `feature/minecraft-client` integration branch in a dedicated sibling Git worktree.
- Save the approved roadmap (Part I of this file) at `docs/REMOTE_CLIENT_ROADMAP.md`. Preserve this execution directive, either as part of that document or as a separate P0 task specification in the feature branch.
- Never stash, reset, clean, switch branches, or overwrite uncommitted work in another worktree. Do not merge anything into `main`.
- Verify the actual checkout and existing work before acting; if a requested branch or worktree exists, inspect and preserve it instead of recreating or overwriting it.

## 2. Architectural foundation

Implement the minimum functional infrastructure required to let four independent agents develop concurrently.

- Use a separate optional Python client distribution and namespace, provisionally `heaton_voxel_client`, following the architecture in Part I.
- Preserve the dependency-free offline Heaton Voxel core, existing public APIs, and Python/C# deterministic parity requirements.
- Keep Craft and machine research unchanged.
- Target Minecraft Java Edition 26.4.1 initially. Verify the exact protocol revision and schema before encoding version-specific facts; save DataVersion alone is not evidence of wire compatibility.
- Implement the Minecraft client independently, without adopting an existing Minecraft networking or bot library as production code. Normal networking, crypto, compression, and legitimate authentication libraries are allowed.
- Keep privileged remote administration separate from ordinary player gameplay.
- Establish executable and testable package structure, dependency boundaries, types, interfaces, mock implementations, and fixtures. Do not merely create empty directories or implement entire subsystems prematurely.

## 3. Shared interfaces and contracts

Define and document the initial contracts connecting the four implementation tracks.

- Version-specific protocol descriptions, packet envelopes, decoded packet representations.
- Transport and authentication provider interfaces.
- Read-only world observations, block/chunk/entity/player types, registry identity and dimension semantics.
- Inventory state and revision tracking.
- Player movement and interaction intents; action outcomes, failures, and cancellation.
- Event sequencing, snapshot revisions, timeout behavior, and server-confirmed versus predicted state.
- Distinguish known air, unknown, unloaded, and out-of-bounds terrain.
- Keep privileged server operations outside ordinary player interfaces.

Provide dependency injection, deterministic test doubles, and contract tests so each track can implement and test independently. Establish a simple, versioned interface contract and an ADR/change approval procedure. Avoid premature abstractions that would compromise existing file-backed editing or give a player administrator capabilities.

## 4. Test infrastructure

Prepare a test environment independent of the production Minecraft world:

- Synthetic voxel worlds, movement/collision fixtures, and deterministic clock or replay support.
- Versioned packet fixtures and bounded parser tests; no unredacted credentials or personally identifying data in the fixtures.
- Mock transport, world observations, player state, inventory state, and simulated action acceptance/rejection.
- Disposable local Vanilla and Paper integration test harness, with reproducible startup, reset, and shutdown procedures. Download permitted official server software through the appropriate authorized mechanisms if available; do not commit server jars or assets.
- Do not accept license agreements on my behalf without explicit authorization; if authorization or an account is missing, document the exact handoff and keep other P0 work moving.
- No automated connections or modifications to my personal PebbleHost world. Online-mode authentication must remain enabled for the eventual credentialed acceptance test, with an authorized dedicated test account.
- Run and record the pre-change baseline for existing regression tests, architecture guards, mypy and applicable C# conformance; distinguish preexisting failures from regressions. Run them again after P0.
- Do not commit secrets, tokens, private captures, or production host/access details.

## 5. Establish integration branch and freeze P0

Commit the tested foundation to `feature/minecraft-client` before creating any worker branches. Record its exact SHA.

Create an architectural contract document covering interfaces, module ownership, allowed dependencies, state/concurrency assumptions, errors, tests, change procedures, and integration strategy. Shared interfaces may only change through explicit coordination with the integration branch.

All four worktrees must derive from the same P0 foundation commit. If a branch already exists with independent work, report the conflict and coordinate rather than rewriting history.

## 6. Prepare four independent worktrees

| Sibling worktree directory | Git branch | Assignment |
|---|---|---|
| `heaton-voxel-client-protocol` | `feature/client-protocol` | Protocol and authentication |
| `heaton-voxel-client-world` | `feature/client-world` | Live world representation |
| `heaton-voxel-client-control` | `feature/client-control` | Physics and navigation |
| `heaton-voxel-client-actions` | `feature/client-actions` | Inventory and survival actions |

The `heaton-voxel-client` worktree on `feature/minecraft-client` remains the integration workspace. Keep the original checkout as-is for existing development.

Create a self-contained `IMPLEMENTATION_BRIEF.md` in each worker worktree, committed to its branch if possible. Each brief must specify mission, owned paths, permitted dependencies, shared interfaces, exclusions, ordered milestones, unit and integration tests, acceptance criteria, deliverables, risks, contract-change procedures, commit instructions, and a ready-to-use Codex `/goal` prompt. The agent should be able to begin from that document without access to this conversation.

### Track A — Network protocol and authentication

Own networking, packet codecs, version-specific schemas, protocol state transitions, compression/encryption, legitimate Microsoft/Minecraft authentication, session handling, keep-alives, and disconnect diagnostics.

Initial milestone: status query and authenticated login to an authorized disposable online-mode server; stay connected for 30 minutes and disconnect cleanly. Test independently with mock transport and validated packet fixtures. Do not implement rendering, physics, navigation, or agent reasoning.

### Track B — Live world representation

Own the client-side cache, chunk/section decoding, block-state registry resolution, entity tracking, dimensions, player observations, and incremental updates. Use synthetic or redacted packet streams independently of Track A.

Initial milestone: reconstruct accurate bounded terrain and state from known input, and expose correct read-only queries including unknown/unloaded semantics. No sockets, auth, privileged queries, or gameplay actions.

### Track C — Player physics and navigation

Own movement, gravity, collisions, walking/jumping, rotation, basic hazard avoidance, pathfinding, and replanning on corrections. Use synthetic worlds and mock control interfaces independent of Tracks A and B.

Initial milestone: navigate a reproducible obstacle course with legitimate movement intents, handle unknown terrain and corrections, and stop/replan when unsafe. No packet encoding, auth, or admin shortcuts.

### Track D — Inventory and survival interactions

Own inventory synchronization, equipment, hotbar, mining, placement, item collection, crafting, and bounded interaction transactions. Use mock world and server responses independently of the other tracks.

Initial milestone: execute and verify harvesting wood, crafting a table, and making a wooden pickaxe as logical action sequences; handle rejection and resync. No direct save edits, operator commands, or fake success.

## 7. Integration and review procedure

Document integration sequencing, contract validation, cross-component tests, independent review, conflict resolution, regression gates, and safe incorporation of ongoing changes from `main`. Merge reviewed worker changes only to the feature integration branch. No automatic merging to main, destructive Git commands, or force pushes.

## 8. Final report and stop condition

Return:

1. Exact filesystem paths to all five feature/integration worktrees.
2. Branch names and commit SHAs, including the common P0 foundation SHA.
3. Implemented package and module organization.
4. Shared interfaces and ADR decisions.
5. Baseline and final tests, commands, actual results and any failures.
6. Remaining risks, blockers and decisions needing owner input.
7. Paths to all four implementation briefs.
8. Four separate copy-ready Codex `/goal` prompts.
9. Recommended integration milestones and review gates.
10. GitHub push results or precise permission/network blockers.

Commit the foundation and the briefs on their designated branches. Push the new feature branches to GitHub if the existing authorization permits it. Do not request personal access tokens in chat or weaken security controls.

**Stop after verified P0 and preparation of the four independent worktrees. Do not implement the four full subsystems, spawn their coding agents, deploy to a live server, or merge into main. Jeff will review the completion report and launch the four implementation sessions separately.** If blocked, preserve all work and report what remains, rather than claiming success.

