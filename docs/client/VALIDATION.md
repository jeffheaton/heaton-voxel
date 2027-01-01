# P0 verification record

The clean integration worktree began at fetched `origin/main`
`6815b3e8e2b96b5eec4d235abff9f35a7110a24b`. The primary checkout's local edits
are outside this comparison. Both runs used macOS, Python 3.12.13, an isolated
environment with pytest 9.2.0, pytest-xdist 3.9.0, mypy 2.5.0, setuptools 84.2.1,
wheel 0.48.0 and .NET SDK 10.0.301. No live-save environment variable, fixture
updates or production world. The approved document is preserved byte for byte,
including Markdown hard breaks and its ending blank line.

## Existing library

| Gate | Before | After |
| --- | --- | --- |
| Full Python regressions | 11,221 passed, 5 skipped, 126,668 subtests passed (91.41 s) | 11,221 passed, 5 skipped, 126,668 subtests passed (86.39 s) |
| Architecture and fixture drift, linked checkout | 26 passed, 1 skipped, 95 subtests passed | 26 passed, 1 skipped, 95 subtests passed |
| Configured mypy | 44 files, no issues | 44 files, no issues |
| Core wheel | Built, 174 members | Built, same paths and bytes for all 174 members |
| Release build and NuGet pack | Clean build, package and symbols | Clean build, package and symbols |
| C# corpus | 32,190 checks passed | 32,190 checks passed |
| Formatting verification | Exit 0, 0 of 51 files changed | Exit 0, 0 of 51 files changed |

No failures or new skips. One fixture lacks Motion, two worksite checks require
Python 3.13 and one file-lock check requires Windows. The fifth skip is the
source-ignore guard, which expects `.git` to be a directory. Run the two guard
files in a normal temporary clone as well (baseline 27 passed, 95 subtests).
Both mypy runs include notes on existing untyped bodies. Both formatter runs
reported a project reference without matching metadata for HeatonVoxel. This
also reproduced with Debug builds on the untouched clone and on P0. No build
warnings or compiler errors. Wheel ZIP metadata can differ between builds.

Run from a clean checkout root with the development tools above. Set `OUT`
to a new private output directory for each run.

```sh
unset MINECRAFT_SAVE PYTHONPATH
python -m pytest tests -p no:cacheprovider -n 8 --dist loadfile -q -rs
python -m pytest tests/test_architecture.py tests/test_conformance.py -p no:cacheprovider -q
python -m mypy
python -m pip wheel --no-deps --no-build-isolation --no-index -w "$OUT" .
dotnet build csharp/HeatonVoxel.slnx -c Release -p:ContinuousIntegrationBuild=false
dotnet run --project csharp/HeatonVoxel.Conformance -c Release --no-build
dotnet format csharp/HeatonVoxel.slnx --verify-no-changes --no-restore --verbosity diagnostic
dotnet pack csharp/HeatonVoxel/HeatonVoxel.csproj -c Release --no-build -o "$OUT"
```

## Client

```sh
PYTHONPATH=client/src python -m pytest client/tests -q -p no:cacheprovider
(cd client && python -m mypy)
python -m pip wheel --no-deps --no-build-isolation --no-index -w "$OUT" ./client
python -m venv "$OUT/smoke"
"$OUT/smoke/bin/python" -m pip install --no-index --no-deps "$OUT"/heaton_voxel_client-*.whl
"$OUT/smoke/bin/python" -I -m heaton_voxel_client fixtures/client
"$OUT/smoke/bin/python" -I -m unittest discover -s client/tests
```

23 passed with 19 pytest subtests. Strict mypy checked eight files without
issues. A fresh venv without the core imported the client wheel, validated four
events in 21 simulated milliseconds and six course cases, and passed all 23
unittests. The source suite also passed under Python 3.11.12. These are local
runs, not the full platform matrix.

[ADR 002](ADR-002.md) records the exact offline packet probes. Paper build 94
beta was downloaded from PaperMC outside the checkout and passed its official
SHA-256 and size checks, including harness staging. The harness tests use a
dummy file and mocked process for start and refusal paths. Vanilla download
and all real launches await the [owner handoff](../../client/SERVERS.md).
No EULA accepted, authentication performed or server contacted for gameplay.
