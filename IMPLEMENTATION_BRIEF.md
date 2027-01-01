# Track D · P4 · Inventory and survival interactions

Start only when the owner launches this track. This brief is a handoff from P0.
It authorizes no other track. Work only on `feature/client-actions` in
`/Users/jeff/projects/heaton-voxel-client-actions`.
The common foundation is `5a9751d8545c735048ed8c99c9644abf3421978f`.
The first commit after P0 contains only this brief. The integrator works
on `feature/minecraft-client` in the separate `heaton-voxel-client` checkout.

## Mission

Drive ordinary survival interactions using only visible, confirmed state.
From empty inventory, demonstrate a logical sequence that harvests wood, collects
drops, makes planks, a crafting table and sticks, uses the table and makes a
wooden pickaxe. Make progress independently with scripted server observations.
Prove that refusal, loss of a drop or stale inventory cannot manufacture success.

## Owned paths and boundaries

- `client/src/heaton_voxel_client/actions/` and `client/tests/actions/`

Keep new test data, source notes and reproduction instructions within those
paths. Add `__init__.py` to each new test directory. Use Python 3.10+ and American
English. Before editing, read the root `AGENTS.md` and `CLAUDE.md` rules,
[porting policy](PORTING.md), [contract v1](docs/client/CONTRACT.md), both
[package](docs/client/ADR-001.md) and [wire](docs/client/ADR-002.md) decisions
and the [client quick start](client/README.md). The [roadmap](docs/REMOTE_CLIENT_ROADMAP.md)
preserves the earlier P0 task for context. Do not repeat branch setup or take
its later phases as authorization.

Consume `model.WorldView`, `Observation`, `InventoryView`, `ItemStack`,
`RegistryEntry` and player state. B publishes authoritative snapshots. You own
transaction reconciliation, hotbar, equipment, interaction and recipe logic.
Use `intents.ActionPort`, `Clock` and `PlayerIntent` with `Select`, `Click`,
`Dig`, `Use` and `Craft`, observing `ActionResult` and subsequent state.
Use `testing.SyntheticWorld`, `ManualClock`, `Reply` and `ScriptedActions`.
The shared course includes an example stack. Derive a separate empty initial
snapshot for your tests and supply independent server outcomes.

Use the standard library and P0 contracts. No direct NBT, file/world edits,
operator commands, creative inventory, free items, fake success, authentication,
packet encoding, pathfinding or dependency on other workers' modules. Request
movement through agreed prerequisites only. Never bypass reach or tool checks.

## Ordered milestones

1. Represent slot identity by session, container and slot plus the expected
   revision. Track hotbar selection, held stack, equipment, components, pending
   requests and confirmed transitions. Set finite retry, tick and action budgets.

2. Exercise single transactions with explicit preconditions, deadlines, refusal
   and cancellation. Invalidate predictions when the server differs. Resync before
   a retry, especially after a container changes or a reply is lost.

3. Implement verified mining, collection, use and placement interactions. Check
   reach, tool and survival prerequisites. Treat break, dropped entity and actual
   inventory gain as distinct evidence. Use named, version-verified recipe inputs.

4. Assemble the empty-to-pickaxe sequence. Show material accounting, crafting
   grid or table availability, placement and consumption. Check every step against
   independently scripted responses. Include rejection followed by fresh state.

5. Prepare integration with A and B for real inventory and world updates and
   with C for reachable poses. Extend only within the agreed P4 interaction scope
   after the initial gate. Keep the later survival planner separate.

## Tests and acceptance

Unit tests must cover stale revisions, slot reuse, partial stacks, insufficient
materials, full inventory, unsupported recipes, tool and reach failure, refused
placement, vanished drops, duplicated replies, delayed confirmation, timeout,
disconnect and cancellation. Test a rejection followed by deliberate resync.
Require matching newer observations before any success. Verify that retrying
an ambiguous click or craft cannot duplicate an effect.

For integration, demonstrate the sequence on a separately authorized disposable
survival server with a non-operator profile, recording redacted inventory and
block deltas. Report missing evidence as a failure. Distinguish simulated and
real results. Risks include container ID reuse, recipe drift, client prediction,
delayed pickups and ambiguous commits. Stop on unresolved mismatches.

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

Deliver transaction and interaction modules, scenario fixtures, a per-action evidence trace, resync tests and a supported-recipe and failure matrix.
Commit small, tested changes only in your owned paths on `feature/client-actions`.
Review staged changes and use `git diff --cached --check`. Keep the brief commit
separate. Do not rewrite history, overwrite uncommitted work, switch branches,
force push, merge, deploy or start any other agent. Push only if separately
authorized for the implementation session. Return commit SHAs, changed paths,
test results, risks and unmet gates for independent review. The integrator
incorporates reviewed implementation commits on the feature branch, omitting
the brief-only commit. Stop after this track's handoff.

## Copy-ready Codex goal

```text
/goal Work in /Users/jeff/projects/heaton-voxel-client-actions on feature/client-actions. Read IMPLEMENTATION_BRIEF.md and execute only Track D (P4). Implement bounded inventory and interaction transactions. Verify harvesting wood, crafting a table and making a wooden pickaxe under confirmation, rejection and resync. Follow the brief’s ownership, approval, testing and stop rules.
```
