# Heaton Voxel Client · P0

An optional, dependency-free Python 3.10+ contract preview. It validates synthetic data
offline. No socket, login, live cache, physics, gameplay executor or remote administration
is implemented. The existing offline product, privacy policy and CLI are unchanged.

From a checkout root on macOS or Linux, run without installing anything.

```sh
PYTHONPATH=client/src python -m heaton_voxel_client fixtures/client
PYTHONPATH=client/src python -m unittest discover -s client/tests
```

The first command should report contract v1, 26.4.1 protocol 779, four events in
21 simulated milliseconds and six collision cases. The second exercises the contracts
and mocked server launch. Tests use the checked-out source and never need a world,
Java, a credential, a server or another worker. On Windows PowerShell set
`$env:PYTHONPATH = "client/src"` first and run the Python commands without the prefix.

For an installation test, use a fresh venv and `python -m pip install ./client`.
Pass the checkout's `fixtures/client` directory explicitly. Test data and the
[harness](SERVERS.md) stay in the repository. For development install mypy in the venv
and run `(cd client && python -m mypy)`. Keep the root's mypy gate separate.

## Start here

- [Contract v1 and integration gates](../docs/client/CONTRACT.md) lists ownership,
  APIs, fixture formats, error handling and change control.
- [Package decision](../docs/client/ADR-001.md) and [version evidence](../docs/client/ADR-002.md)
  explain the boundaries and exact limits of the schema.
- [Disposable server handoff](SERVERS.md) covers manual approval and local tests.
- [Approved roadmap and original P0 directive](../docs/REMOTE_CLIENT_ROADMAP.md)
  records scope. Each prepared worker branch has its own `IMPLEMENTATION_BRIEF.md`.
  The owner launches those sessions separately.
