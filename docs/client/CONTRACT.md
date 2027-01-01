# Client contract v1

P0 freezes the public types below, their behavior and the two synthetic JSON
formats. The reference is the common foundation on `feature/minecraft-client`.
Read [ADR 001](ADR-001.md), [ADR 002](ADR-002.md) and the
[approved scope](../REMOTE_CLIENT_ROADMAP.md). This is a Python-first contract
preview for Java Edition 26.4.1. P0 stops before the four implementations.

## Ownership

Paths in the second column are relative to `client/src/heaton_voxel_client/`.
Each worker also owns the matching subdirectories of `client/tests/`, including
any private synthetic fixtures there. Add `__init__.py` in test subdirectories
for unittest discovery. No shared writable server data, virtual environments,
credentials, generated tables or fixture files.

| Branch | Future implementation | Inputs and outputs |
| --- | --- | --- |
| `feature/client-protocol` (A) | `protocol/`, `versions/`, `transport/`, `auth/` | Inject transport and auth. Exchange versioned envelopes and ordered decoded events. No dependency on a world, controller or planner. |
| `feature/client-world` (B) | `state/` | Consume A's decoded events or synthetic DTOs. Publish immutable views and inventory snapshots. No I/O, credentials or action calls. |
| `feature/client-control` (C) | `control/` | Read views, submit movement and look through the action port, consume corrections. No packet IDs. |
| `feature/client-actions` (D) | `actions/` | Read snapshots, coordinate inventory transactions, submit interaction intents and verify observations. No packet plumbing. |
| `feature/minecraft-client` | All existing P0 files | Integrator owns shared modules, package, harness, common fixtures, docs, cross-track tests, integration and releases. |

Runtime starts with the standard library. Use independent implementations.
Propose external dependencies through review with license, provenance, minimum
versions and privacy implications. Only the client may consume approved public
deterministic core types such as `BlockState`. No dependency on Craft, saves,
admin adapters, other workers' internals, third-party Minecraft clients or
machine fixtures. No client imports from the offline product. No modification
of offline packaging, CLI, privacy guarantees, Unity, C# or the parity corpus.

## Public imports and ordering

Use `heaton_voxel_client` followed by the module below. Inject protocols through
constructors or function arguments. Mocks implement the same structural types.
Keep mutable queues and internal caches private. A producer freezes nested
collections as tuples and payloads as bytes before publication.

- **`wire`**. `VersionSpec` contains release, protocol and `PacketSpec` rows.
  `TARGET.describe(PacketEnvelope)` resolves by protocol, state, direction and
  ID. Unknown keys and invalid lengths raise `ValueError`. A logical payload
  excludes framing, ID, compression and encryption. The P0 envelope cap is
  1 MiB. It is a resource policy only. A must cap frame bodies, decompression,
  recursion, strings and collections *before* allocating or decoding.
  `DecodedPacket(sequence, at_ms, name, fields)` is a logical event, with named
  immutable scalars or bounded bytes. Use it directly for local reducer tests.
  Define each new event with the integrator and its consumers before publishing
  it. Never infer a play layout from the status examples.
- **`wire.Transport`**. One asynchronous reader and serialized writer per
  connection. `read(limit)` may return fewer bytes, `b""` is EOF. `write`
  sends all or raises. `close` is idempotent. Authentication and transport are
  separate. `AuthProvider.profile()` exposes only a `Profile`. `join(server_digest)`
  performs session join inside the provider, `close()` releases it. No tokens
  in DTOs, logs, prompts, saves, captures or test inputs. Redact profile data,
  chat, text and payloads even on failures. Treat server text as untrusted.
- **`model`**. One writer consumes ordered events per connection. Sequence
  starts at 1, increments by one, and orders equal monotonic timestamps. Reject
  duplicates, gaps and reversals, then resync. A coherent `Observation` names
  the last applied sequence and a monotonically increasing publication revision.
  Tick can be unknown. Reset session-local state on reconnect and invalidate
  pending work. A correction publishes new authoritative state. Never mutate a
  published snapshot or mix dimensions or registry revisions.
- **`WorldView`**. Each view covers one dimension. Coordinates use (x, y, z),
  Y up, player position at feet, angles in degrees. Block coordinates are
  absolute. Chunk and section indices use floor division by 16 on each axis.
  Y bounds are [min_y, end_y). `chunk` and `section` return metadata and a
  section can enumerate known cells. `block` distinguishes known state (air
  included), unknown (never observed or partial), unloaded (explicitly evicted)
  and out of bounds (known dimension, invalid height). Bounds win over unload.
  A foreign dimension returns unknown terrain. `nearby` uses inclusive 3-D
  Euclidean distance and refuses an unobserved dimension. Entity identity
  includes ID and generation. Registry keys are namespaced with sorted unique
  properties. Re-resolve numeric IDs after registry changes.
- **`InventoryView`**. B publishes the server's inventory in the same snapshot.
  D owns pending clicks, equipment choices, prediction, resync and correlation.
  A slot is identified by session, container and index. `None` means confirmed
  empty in the observed container. Each stack holds identity, count and opaque
  named component bytes. Compare the inventory revision within the current
  container session, separately from the observation revision. Reject stale
  clicks and wait for a fresh view after rejection or an ambiguous result.
- **`intents`**. `PlayerIntent(action_id, base_revision, deadline_ms, command)`
  is tied to the observed world revision and current session. Commands are
  `Move`, `Look`, `Dig`, `Use`, `Click`, `Select` and `Craft`. Move axes are
  normalized controls, never forced position updates. `BlockFace` names a cell
  and face. The integrator owns the eventual shared queue and dispatch.
  `ActionPort.submit` returns an `ActionResult`. An absolute monotonic deadline
  expires at equality. Request `cancel(action_id)` to resolve as canceled.
  Propagate task cancellation after resource cleanup. Neither timeout nor
  cancellation rolls back a server change. Only matching evidence in a newer
  observed revision confirms an action. Prediction, sending bytes and elapsed
  time never do. Keep predictions local. Refused, timed out, disconnected and
  canceled are distinct outcomes. Use public reason codes. No automatic
  duplicate side effects or success on disconnect.
- **`model.Blueprint`**. Version 1 reserves data for a dimension, inclusive
  bounds, desired cells, dependencies, substitutions, protected boxes and
  material estimates. It grants no actions. Validation of feasibility, exports
  from Craft and any executor are deferred.

## Synthetic fixtures and errors

`testing` provides `ManualClock`, `FakeTransport` with scripted short reads,
`FakeAuth`, `SyntheticWorld` and `ScriptedActions`. The action fake permits
one pending call. Script `Reply(at_ms, ActionResult(...))` by unique ID. An
absent or late reply times out, an old confirmation is invalid. Tests inject
actual observation revisions. The mock does not mine, simulate movement, or
mutate inventory. Code should not need a switch for live versus test behavior.

`replay.load_replay` and `load_course` accept UTF-8 JSON files of at most
64 KiB, nesting at most eight levels, no duplicate object keys. Both require
`schema=1` and `source="synthetic"`. Their data types and the following
[examples](../../fixtures/client/) are the v1 exchange format.

| File | Fields and meaning |
| --- | --- |
| `status-v1.json` | `policy=protocol`, release, numeric protocol and 1–128 events. Each event has sequence, at_ms, state, direction, id, lower-case hex for 0–8 payload bytes, and an independent expected name and fields. Time is a signed 64-bit integer. Use lossless integer parsing. `replay(frames, clock)` advances to each example's time. Feed only `Frame.envelope` to the eventual decoder. Compare to `Frame.expected` separately. |
| `course-v1.json` | Dimension, Y bounds, chunks [x,z,availability,section indices], player, indexed inventory slots, entities [id,generation,key,position], columns [x,z,first Y,block paths bottom up] in the minecraft namespace and collision cases [feet and expected label]. Snapshot starts at sequence/revision/registry revision 1, tick 0. The course crosses x=0, rises over stone, and has low headroom, lava and an unknown edge. Labels are hand-authored witnesses for C, without a P0 physics algorithm. |

Use `ValueError` for malformed fixtures, impossible state and unsupported
schemas. Permission denial is `PermissionError`, closed writes raise
`ConnectionError`. Normalize expected gameplay failures into outcomes, leaving
programming errors visible. An incomplete packet must never advance the view.
For future traces require explicit policy, version, provenance, private data
review and a deterministic oracle independent of the code under test.

## Change and integration procedure

1. Freeze these files. Describe a proposed change with affected producers,
   consumers, compatibility, failure cases, a minimal vector and migration
   plan in a small ADR proposal to the integrator. Stop dependent work until
   explicit review by the integrator and affected tracks. Do independent
   work with v1 in the meantime. No private forks of a shared interface.
2. The integrator lands approved changes and tests on `feature/minecraft-client`
   first. Bump the contract/schema version for breaking changes, document old
   data handling, publish the SHA and coordinate adoption before integrating
   consumers. Review dependency and privacy changes with the owner.
3. Keep work in small reviewed commits. Obtain independent review of code,
   provenance, errors, bounds, redaction, test results and ownership. Each
   branch has a different root brief. Incorporate only approved implementation
   commits into the integration branch, e.g. cherry-pick reviewed SHAs while
   excluding the brief-only commits. If merging a whole branch later, agree
   first on relocation of its brief to avoid add/add conflicts. Stop on shared
   conflicts and resolve with owners. Never rewrite history or force push.
4. Integrate A with B first. Replay ordered events, compare registry and
   section data to an independent oracle, exercise malformed frames, unload,
   dimension changes and reconnect. Bring in C and D independently against
   snapshots. Verify correction and unsafe stops, stale inventory, rejection,
   resync, timeouts and cancellation. P5 then exercises simultaneous actions,
   disconnect, death, shutdown, resource bounds and redaction. Require
   explicit authorization for each later phase and any live test.
5. At every integration point run [all P0 gates](VALIDATION.md) and new
   track tests. Use disposable Vanilla then Paper for authorized online-mode
   acceptance. Check legitimate idle login, movement course and actual
   inventory/world effects separately. Keep the operator and oracle outside
   gameplay. A mock or beta-only pass cannot establish the survival goal.
6. Fetch `origin/main` and review differences periodically in the integration
   checkout. Inspect core, packaging, generated tables, CLI, architecture
   rules, docs and machine fixtures with their owners. Bring reviewed upstream
   work into the feature branch only, rerun both suites, coordinate conflict
   fixes, and preserve ongoing main work. No automatic merge to main.
