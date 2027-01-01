# Track A · P1 · Protocol and authentication

Start only when the owner launches this track. This brief is a handoff from P0.
It authorizes no other track. Work only on `feature/client-protocol` in
`/Users/jeff/projects/heaton-voxel-client-protocol`.
The common foundation is `5a9751d8545c735048ed8c99c9644abf3421978f`.
The first commit after P0 contains only this brief. The integrator works
on `feature/minecraft-client` in the separate `heaton-voxel-client` checkout.

## Mission

Establish a native, headless Java Edition 26.4.1 connection for an ordinary
qualified player. The first live gate is a status query followed by legitimate
authenticated login, 30 minutes in play, orderly disconnect and clean reconnect.
The mock milestones can proceed without an account or any of B, C or D.

## Owned paths and boundaries

- `client/src/heaton_voxel_client/protocol/` and `client/tests/protocol/`
- `client/src/heaton_voxel_client/versions/` and `client/tests/versions/`
- `client/src/heaton_voxel_client/transport/` and `client/tests/transport/`
- `client/src/heaton_voxel_client/auth/` and `client/tests/auth/`

Keep new test data, source notes and reproduction instructions within those
paths. Add `__init__.py` to each new test directory. Use Python 3.10+ and American
English. Before editing, read the root `AGENTS.md` and `CLAUDE.md` rules,
[porting policy](PORTING.md), [contract v1](docs/client/CONTRACT.md), both
[package](docs/client/ADR-001.md) and [wire](docs/client/ADR-002.md) decisions
and the [client quick start](client/README.md). The [roadmap](docs/REMOTE_CLIENT_ROADMAP.md)
preserves the earlier P0 task for context. Do not repeat branch setup or take
its later phases as authorization.

Use `wire.Transport` for asynchronous reads, complete writes and close.
Inject `wire.AuthProvider` for identity and session join. It must retain secrets
internally. Resolve `PacketEnvelope` by `VersionSpec`, `State` and `Direction`.
Emit immutable `DecodedPacket` events with monotonic sequence and time to a
supplied consumer. Use `testing.FakeTransport`, `FakeAuth`, `ManualClock` and
`replay.load_replay`. The fixture contains isolated examples, not a valid session.

The standard library is available. Only reviewed networking, compression, crypto,
credential-store and legitimate authentication libraries may be added through the
integrator. Never implement cryptographic primitives or adopt an existing Minecraft
protocol or bot implementation. No rendering, cache, inventory, physics,
navigation, planning or operator features. Do not add a second version table.
Request the coordinated move of `TARGET` before expanding the canonical schema.

## Ordered milestones

1. Reproduce [ADR 002](docs/client/ADR-002.md). Independently source the
   additional state, direction, ID and field definitions for protocol 779. Record
   source, version, license, probe and limitations for every packet family.

2. Develop bounded byte framing and state-keyed codecs against scripted I/O.
   Bound declared and expanded sizes, strings, recursion, collections and buffered
   input. Exercise fragmented reads, coalescing, incomplete writes and EOF.

3. Support deadline-bound resolution, TCP, handshake and status. Keep compression
   and encryption changes on explicit frame boundaries. Reject mismatched versions
   and unexpected transitions with a public error code.

4. Coordinate authentication provider registration before the live gate. Implement
   legitimate sign-in, provider-owned secure storage, renewal, revocation and session
   join. Handle login, configuration acknowledgments, play keep-alives, disconnect
   and reconnect, with complete shutdown and redaction on every exit.

5. After separate authorization and the owner handoff, run the live gate against
   Vanilla and then Paper. Capture elapsed time, version, applicable build, transition
   counts and a redacted result. Distinguish any missing profile or build from a pass.

## Tests and acceptance

Unit tests must compare signed boundary values and independent known bytes,
reject malformed or oversized lengths before allocation, and exercise compression
thresholds, bad state/ID pairs, timeout, cancellation, denied auth and dropped
connections. Test redaction with synthetic sentinels across errors, repr and logs.
Drive a fake session independently. Feed only envelopes to your decoder and
compare its outputs to the expected fields. Never log account identifiers.

For integration, coordinate events with B, verify login and reconfiguration
against an authorized disposable online-mode server, maintain play for at least
1,800 seconds and disconnect cleanly. Reconnect without stale state or resource
leaks. Document each edition separately. The principal risks are schema drift,
account registration, credential exposure and stalled reads. Refuse unsupported
features and stop on an authentication or trust error. No offline-mode substitute.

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

Deliver the codec and session modules, independently derived vectors, a mock-session test, a protocol coverage table and sanitized idle/reconnect evidence.
Commit small, tested changes only in your owned paths on `feature/client-protocol`.
Review staged changes and use `git diff --cached --check`. Keep the brief commit
separate. Do not rewrite history, overwrite uncommitted work, switch branches,
force push, merge, deploy or start any other agent. Push only if separately
authorized for the implementation session. Return commit SHAs, changed paths,
test results, risks and unmet gates for independent review. The integrator
incorporates reviewed implementation commits on the feature branch, omitting
the brief-only commit. Stop after this track's handoff.

## Copy-ready Codex goal

```text
/goal Work in /Users/jeff/projects/heaton-voxel-client-protocol on feature/client-protocol. Read IMPLEMENTATION_BRIEF.md and execute only Track A (P1). Implement the bounded Java 26.4.1 protocol and authentication track. Verify status and the online-mode 30-minute idle gate only on authorized disposable servers. Follow the brief’s ownership, approval, testing and stop rules.
```
