"""Prepare or launch a single-use, local Java 26.4.1 test server. No downloads."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Build:
    name: str
    size: int
    algorithm: str
    digest: str
    port: int


BUILDS = {
    "vanilla": Build("vanilla-26.4.1", 64187408, "sha1",
                     "20079a472e74225dc17f924ae69eb7710b372f58", 25581),
    "paper": Build("paper-26.4.1-94", 55765464, "sha256",
                   "63ed116cc87ad2741044ee235b12f1bbcceddbf5699dfbfda6b528e2acf64010", 25582),
}


def properties(build: Build) -> str:
    return f"""server-ip=127.0.0.1
server-port={build.port}
level-name=world
level-seed=260401
online-mode=true
white-list=true
enforce-whitelist=true
gamemode=survival
force-gamemode=true
difficulty=normal
enable-rcon=false
enable-query=false
enable-command-block=false
management-server-enabled=false
max-players=2
motd=Disposable Heaton Voxel test
"""


def prepare(build: Build) -> Path:
    """Reset means a new directory. Never remove a world or reuse an old one."""
    root = Path(tempfile.mkdtemp(prefix=f"hv-{build.name}-")).resolve()
    (root / "server.properties").write_bytes(properties(build).encode())
    (root / "build.txt").write_text(build.name, encoding="ascii")
    return root


def _stage(build: Build, jar: Path, destination: Path) -> None:
    if not jar.is_file() or jar.stat().st_size != build.size:
        raise ValueError("unexpected server jar size")
    digest = hashlib.new(build.algorithm)
    with jar.open("rb") as source, destination.open("xb") as target:
        while chunk := source.read(1024 * 1024):
            digest.update(chunk)
            target.write(chunk)
    if digest.hexdigest() != build.digest:
        raise ValueError("server checksum mismatch, discard this run directory")


def start(build: Build, root: Path, jar: Path, java: str) -> int:
    if root.is_symlink() or not root.name.startswith(f"hv-{build.name}-"):
        raise ValueError("expected a prepared directory for this build")
    required = {"build.txt", "server.properties", "eula.txt"}
    if {p.name for p in root.iterdir()} != required or any(
        p.is_symlink() or not p.is_file() for p in root.iterdir()
    ):
        raise ValueError("need a fresh prepared directory and owner-supplied eula.txt")
    if ((root / "build.txt").read_text(encoding="ascii") != build.name
            or (root / "server.properties").read_bytes() != properties(build).encode()):
        raise ValueError("changed build or server settings")
    if (root / "eula.txt").read_bytes().strip() != b"eula=true":
        raise ValueError("owner EULA acceptance required")
    executable = shutil.which(java)
    if executable is None:
        raise ValueError("supply a Java 25 executable with --java")
    _stage(build, jar, root / "server.jar")
    # Inherit the terminal so the owner can use the server's normal stop command.
    return subprocess.run([str(Path(executable).absolute()), "-Xms512M", "-Xmx2G",
                           "-jar", "server.jar", "nogui"], cwd=root, check=False).returncode


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("prepare", "reset", "start"):
        sub = commands.add_parser(command)
        sub.add_argument("edition", choices=BUILDS)
        if command == "start":
            sub.add_argument("directory", type=Path)
            sub.add_argument("jar", type=Path)
            sub.add_argument("--java", default="java")
    args = parser.parse_args()
    build = BUILDS[args.edition]
    try:
        if args.command == "start":
            raise SystemExit(start(build, args.directory, args.jar, args.java))
        print(prepare(build))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
