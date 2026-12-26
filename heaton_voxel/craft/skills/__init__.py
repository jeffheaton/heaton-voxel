"""Install the bundled Craft skill from a checkout, wheel or sdist.

Only the listed resources belong to the installer. Check both destinations
before writing either and publish the entry point last.
"""

from __future__ import annotations

import argparse
import os
import sys
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

_NAME = "heaton-voxel"
_FILES = (
    "agents/openai.yaml",
    "references/worlds.md",
    "references/building.md",
    "references/machines.md",
    "scripts/inspect_world.py",
    "scripts/preview_build.py",
    "SKILL.md",
)


def _bundle(personal: bool) -> dict[str, bytes]:
    root = files(__name__).joinpath(_NAME)
    contents = {}
    for name in _FILES:
        resource = root
        for part in name.split("/"):
            resource = resource.joinpath(part)
        contents[name] = resource.read_bytes()
    # A personal skill may run in a different project with no active venv.
    # Never put a local interpreter path in a shared project's files.
    if personal:
        contents["SKILL.md"] += (
            f"\n## Local Python\n\nThis skill was installed with "
            f"`{sys.executable}`. Use that interpreter if the current "
            "environment lacks `heaton_voxel`.\n"
        ).encode("utf-8")
    return contents


def _destinations(target: str, project: Path | None) -> list[Path]:
    if project is not None:
        base = project.expanduser().absolute()
        if not base.is_dir():
            raise ValueError(f"project directory does not exist: {base}")
        claude = base / ".claude"
    else:
        base = Path.home()
        config = os.environ.get("CLAUDE_CONFIG_DIR")
        claude = Path(config).expanduser().absolute() if config else base / ".claude"
    roots = {"claude": claude, "codex": base / ".agents"}
    return [root / "skills" / _NAME for agent, root in roots.items()
            if target in ("both", agent)]


def _changes(dest: Path, contents: dict[str, bytes], update: bool) -> list[str]:
    """Never follow links inside a client's skills directory."""
    folders = {dest / Path(name).parent for name in contents}
    for folder in (dest.parent.parent, dest.parent, *sorted(folders)):
        if folder.is_symlink() or (folder.exists() and not folder.is_dir()):
            raise ValueError(f"expected a directory, not a link or file: {folder}")
    changed = []
    for name, data in contents.items():
        path = dest / name
        if path.is_symlink() or (path.exists() and not path.is_file()):
            raise ValueError(f"expected a regular file: {path}")
        if path.exists():
            if path.read_bytes() == data:
                continue
            if not update:
                raise ValueError(f"{path} differs. Review local changes, then "
                                 "use --update to replace bundled files.")
        changed.append(name)
    return changed


def _install(dest: Path, contents: dict[str, bytes], changed: list[str]) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=dest.parent, prefix=".heaton-voxel-") as temp:
        stage = Path(temp)
        for name in changed:
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(contents[name])
        if not dest.exists():
            stage.rename(dest)
            return
        for name in changed:
            path = dest / name
            path.parent.mkdir(parents=True, exist_ok=True)
            (stage / name).replace(path)


def _main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="heaton-voxel skill")
    sub = parser.add_subparsers(required=True)
    install = sub.add_parser("install", help="install the bundled Heaton Voxel Craft skill")
    install.add_argument("--target", choices=("both", "claude", "codex"), default="both",
                         help="install for Claude Code, Codex or both (default)")
    install.add_argument("--project", type=Path, nargs="?", const=Path("."),
                         metavar="DIR", help="install in a project (default: current "
                         "directory) instead of your personal skills")
    install.add_argument("--dry-run", action="store_true",
                         help="check destinations and print changes without writing")
    install.add_argument("--update", action="store_true",
                         help="replace differing bundled files, including local edits")
    args = parser.parse_args(argv)
    try:
        contents = _bundle(personal=args.project is None)
        destinations = _destinations(args.target, args.project)
        plan = [(dest, _changes(dest, contents, args.update)) for dest in destinations]
        for dest, changed in plan:
            if not changed:
                print(f"Already current: {dest}")
            elif args.dry_run:
                print(f"Would install in {dest}: {', '.join(changed)}")
            else:
                _install(dest, contents, changed)
                print(f"Installed Heaton Voxel Craft in {dest}")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0
