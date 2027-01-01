# Track B · P2 · Live world representation

Start only when the owner launches this track. This brief is a handoff from P0.
It authorizes no other track. Work only on `feature/client-world` in
`/Users/jeff/projects/heaton-voxel-client-world`.
The common foundation is `5a9751d8545c735048ed8c99c9644abf3421978f`.
The first commit after P0 contains only this brief. The integrator works
on `feature/minecraft-client` in the separate `heaton-voxel-client` checkout.

## Mission

Reconstruct exactly what an ordinary Java Edition 26.4.1 player can observe.
Start with independent synthetic decoded events. Publish consistent bounded
snapshots and demonstrate correct terrain, entity, player and inventory queries
without any dependency on a socket or a running implementation of Track A.

## Owned paths and boundaries

- `client/src/heaton_voxel_client/state/` and `client/tests/state/`

Keep new test data, source notes and reproduction instructions within those
paths. Add `__init__.py` to each new test directory. Use Python 3.10+ and American
English. Before editing, read the root `AGENTS.md` and `CLAUDE.md` rules,
[porting policy](PORTING.md), [contract v1](docs/client/CONTRACT.md), both
[package](docs/client/ADR-001.md) and [wire](docs/client/ADR-002.md) decisions
and the [client quick start](client/README.md). The [roadmap](docs/REMOTE_CLIENT_ROADMAP.md)
preserves the earlier P0 task for context. Do not repeat branch setup or take
its later phases as authorization.

Consume ordered `wire.DecodedPacket` input, never raw TCP. Implement
`model.WorldView` over immutable `Observation`, `Dimension`, `Chunk`, `Section`,
`BlockObservation`, `RegistryEntry`, `Entity`, `Player` and `InventoryView`.
Use `replay.load_course` and `testing.SyntheticWorld` as witnesses. Hand-author
a small independent decoded-event stream in your test directory. The status
replay is for ordering practice only. Coordinate names and fields with A through
the integrator before treating them as production schemas.

Use the standard library and P0 contracts. Public deterministic `BlockState`
semantics may be reused after dependency approval. No sockets, authentication,
controller, inventory commands, server queries, save access or Craft. You own
the confirmed inventory snapshot. D owns transaction coordination and prediction.

## Ordered milestones

1. Specify an ordered synthetic stream and independent expected snapshots. Start
   with negative coordinates, a nonzero minimum Y, known air, one unobserved area,
   an unload and a registry transition. Define entry, byte and distance budgets.

2. Implement a single-writer reducer. Track contiguous sequence, optional tick,
   publication revision and registry epoch. Reject stale or missing data. Publish
   whole snapshots with no later mutation or cross-dimension carryover.

3. Resolve names and explicit state properties from verified configuration.
   Decode section containers, palettes, light and subsequent block deltas within
   bounds. Keep disk packing and wire formats separate. Coordinate which bytes A
   passes through. Never infer unverified packet fields from save DataVersion.

4. Handle entity creation, updates, despawn and ID reuse, player corrections,
   health, hunger and inventory snapshots, dimension switch, unload, eviction and
   reconnect. Drop stale references and limit retained history.

5. Compare replayed views to the independent oracle at each revision. Prepare
   the A-to-B integration test, including a trace consumed by C and D without any
   access to hidden server facts.

## Tests and acceptance

Unit tests must cover negative floor division, min/max Y, partial and absent
sections, all four availability states, malformed palette indices, truncated
sections, lighting and bounded allocations. Verify exact property names,
entity generation, nearby radius, slot identity, retained snapshot immutability,
duplicate and missing events, correction and unload/reload under repeated churn.

Integration uses redacted or synthetic events supplied through the agreed A/B
boundary. Compare cells, entities, player state and inventory to separately
prepared expectations at every checkpoint. Verify a stable memory bound under
streaming. No privileged information may enter the view. Risks include stale
registry mappings, treating unknown as air, partial publication and leaking
old dimensions. Fail explicitly and request resynchronization on ambiguity.

Start at the checkout root with a private environment. Verify the current branch
and ancestry before making changes. Stop for a branch mismatch or unexpected
work in the owned paths. The following offline commands work without credentials
or another track. Run them before editing and after each milestone.

```sh
git status --short --branch
git branch --show-current
git merge-base --is-ancestor 5a9751d8545c735048ed8c99c9644abf3421978f HEAD
unset MINECRAFT_SAVE
PYTHONPATH=client/src python -m heaton_voxel_client fixtures/client
PYTHONPATH=client/src python -m unittest discover -s client/tests
```

P0 prints four synthetic events, 21 ms and six cases, and has 23 passing client
tests. Run your new tests through the same discovery command. With mypy installed
in your own venv, run `(cd client && python -m mypy)`. Before handoff run
the [existing regression gates](docs/client/VALIDATION.md), including root
mypy, architecture and drift checks, Python regressions and C# conformance.
Report exact commands and results, skips, environmental blockers and new errors.
Never regenerate the baseline to hide a disagreement.

All live checks require separate owner authorization and the
[server handoff](client/SERVERS.md). Only disposable loopback Vanilla and Paper,
online mode, an authorized dedicated profile, no operator privileges. Never accept
a license for the owner, request secrets in chat, contact a personal or hosted
world, or commit account data, jars, private captures, chat or raw logs. Record
independent source and license provenance. Keep mock results distinct from live
evidence. If the handoff is missing, complete the independent checks and mark
the live gate outstanding.

## Contract changes and review

The integrator owns shared types, fixtures, packaging, CLI, documentation outside
your paths and the harness. Do not modify the offline core, Craft, machines,
C# twin or other workers' files. Do not add competing behavior or change
contract v1 locally. Propose an ADR with reason, impacted consumers, alternatives,
migration, failing vector and tests. Coordinate with the integrator and affected
tracks. Wait for explicit approval and a shared integration SHA before using any
change. Continue independent work meanwhile.

## Deliverables and stop rule

Deliver the reducer and view, event fixtures and expected snapshots, memory-budget evidence and a table of supported fields and remaining unknowns.
Commit small, tested changes only in your owned paths on `feature/client-world`.
Review staged changes and use `git diff --cached --check`. Keep the brief commit
separate. Do not rewrite history, overwrite uncommitted work, switch branches,
force push, merge, deploy or start any other agent. Push only if separately
authorized for the implementation session. Return commit SHAs, changed paths,
test results, risks and unmet gates for independent review. The integrator
incorporates reviewed implementation commits on the feature branch, omitting
the brief-only commit. Stop after this track's handoff.

## Copy-ready Codex goal

```text
/goal Work in /Users/jeff/projects/heaton-voxel-client-world on feature/client-world. Read IMPLEMENTATION_BRIEF.md and execute only Track B (P2). Implement the bounded read-only world cache from synthetic decoded events. Verify registry identity, revisions, terrain availability, unloading and corrections. Follow the brief’s ownership, approval, testing and stop rules.
```
