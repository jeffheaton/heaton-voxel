# Track C · P3 · Player physics and navigation

Start only when the owner launches this track. This brief is a handoff from P0.
It authorizes no other track. Work only on `feature/client-control` in
`/Users/jeff/projects/heaton-voxel-client-control`.
The common foundation is `5a9751d8545c735048ed8c99c9644abf3421978f`.
The first commit after P0 contains only this brief. The integrator works
on `feature/minecraft-client` in the separate `heaton-voxel-client` checkout.

## Mission

Move an ordinary survival player over a small reproducible obstacle course.
Keep all movement legitimate and bounded. Start from synthetic geometry and a
mock action port without waiting for protocol or cache implementation. Demonstrate
a safe stop or a new route after a correction, unknown terrain or an unsafe step.

## Owned paths and boundaries

- `client/src/heaton_voxel_client/control/` and `client/tests/control/`

Keep new test data, source notes and reproduction instructions within those
paths. Add `__init__.py` to each new test directory. Use Python 3.10+ and American
English. Before editing, read the root `AGENTS.md` and `CLAUDE.md` rules,
[porting policy](PORTING.md), [contract v1](docs/client/CONTRACT.md), both
[package](docs/client/ADR-001.md) and [wire](docs/client/ADR-002.md) decisions
and the [client quick start](client/README.md). The [roadmap](docs/REMOTE_CLIENT_ROADMAP.md)
preserves the earlier P0 task for context. Do not repeat branch setup or take
its later phases as authorization.

Consume `model.WorldView` and immutable `Observation`, `Player` and
`BlockObservation`. Inject `intents.Clock` and `ActionPort`, and submit
`PlayerIntent` wrapping `Move` or `Look`. Consume `ActionResult` plus new
observations. Use `replay.load_course`, `testing.SyntheticWorld`, `ManualClock`,
`Reply` and `ScriptedActions`. A scripted acceptance is no evidence of real
locomotion. Keep predicted position and velocity local to the controller.

Use only the standard library and shared v1 interfaces. No packet IDs, bytes,
sockets, credentials, server files, Craft reachability or piston motion,
interaction implementation, operator shortcuts, teleportation or flying.
No omniscient map or position writes. Keep movement actions independent of D.

## Ordered milestones

1. Define supported shapes, units, per-tick cadence, latency model, player
   bounds, fall limits and finite search budgets. Record sources for movement
   parameters. Confirm the hand-labeled course cells and add independent witnesses.

2. Develop local stepping, gravity, swept collision and rotation. Test grounded
   walking, head clearance, jumping and verified steps before adding harder shapes.
   Treat unresolved shapes and unobserved cells as unsafe.

3. Plan and execute a deterministic route from the course start across x=0 to
   a supported landing before the lava. Bound search expansions and elapsed ticks.
   Use intent IDs and deadlines for controls. Stop movement on cancellation.

4. Inject position corrections, blocked cells, unloads, damage and delayed
   observations. Discard stale predictions, reconcile against the newest view,
   then stop or replan within the declared budget.

5. Prepare a disposable obstacle-course acceptance plan for integration with A
   and B. Keep the operator's setup and scoring separate from player inputs.

## Tests and acceptance

Test every `collision_cases` witness, negative coordinates, low ceilings,
ground edges, ledges, jumps, landing, obstacle corners, lava, unknown sections
and a route with no solution. Assert finite input ranges, no clipping,
deterministic traces and bounded failure on refusals, timeouts and disconnects.
Add a correction midway through a route and verify stale inputs stop.

Show a mock course traversal and safe failure cases without other workers.
With separately authorized integration, complete a local course using real
movement controls and server-observed positions. Report route, tick count,
corrections, error bounds and reasons for every stop. Risks include tunneling,
accumulated drift, packet lag, unsupported collision shapes and unsafe falls.
Keep unsupported movement explicit and refuse questionable routes.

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

Deliver movement and planning code, independent geometry witnesses, reproducible control traces, correction cases and an explicit supported-mechanics list.
Commit small, tested changes only in your owned paths on `feature/client-control`.
Review staged changes and use `git diff --cached --check`. Keep the brief commit
separate. Do not rewrite history, overwrite uncommitted work, switch branches,
force push, merge, deploy or start any other agent. Push only if separately
authorized for the implementation session. Return commit SHAs, changed paths,
test results, risks and unmet gates for independent review. The integrator
incorporates reviewed implementation commits on the feature branch, omitting
the brief-only commit. Stop after this track's handoff.

## Copy-ready Codex goal

```text
/goal Work in /Users/jeff/projects/heaton-voxel-client-control on feature/client-control. Read IMPLEMENTATION_BRIEF.md and execute only Track C (P3). Implement player movement and navigation against synthetic views and mock intents. Verify a reproducible obstacle course, correction handling and safe stops. Follow the brief’s ownership, approval, testing and stop rules.
```
