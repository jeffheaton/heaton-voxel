"""In-memory edit records, including files opened lazily during an edit.

Records retain compressed chunk payloads, not decoded block trees. Completing
an edit captures any newly opened file's original bytes before a save can
replace them. Restoring a record preserves each handle's current disk digest,
so undoing an edit after saving still produces a modified file on the next save.
"""

from __future__ import annotations

import os

from .. import compatibility
from ..nbt import NBT, NBTError, encode
from ._state import SaveState


def _files(save: SaveState, *, player_only: bool = False) -> dict[str, NBT]:
    if player_only:
        player = save._player
        if player is None or player.path is None:
            raise NBTError("player data has no file for undo")
        return {os.path.abspath(player.path): player}
    result = {}
    handles = [save.level, save._player, *save._settings_files.values()]
    for dim in save.dimensions.values():
        handles.extend(dim.regions.values())
        handles.extend(dim.entity_regions.values())
        handles.extend(dim.poi_regions.values())
    for handle in handles:
        if handle is not None and handle.path is not None:
            result[os.path.abspath(handle.path)] = handle
    return result


def _clear_accessors(save: SaveState) -> None:
    for dim in save.dimensions.values():
        dim._blocks_cache.clear()


def _snapshot(handle: NBT) -> NBT:
    return handle._snapshot(release_source=True)


def _signature(handle: NBT) -> tuple:
    if handle.kind != "region":
        return (handle.root_name, handle.compression,
                encode(handle.root, handle.root_name) if handle.root is not None else None)
    return tuple((key, chunk.timestamp, chunk.compression, chunk.payload())
                 for key, chunk in sorted(handle.chunks.items()))


def _check_change(before: NBT | None, after: NBT, subject: str) -> None:
    """Guard typed edits and direct changes to raw NBT alike."""
    if after.kind == "region":
        compatibility.check_region_changes(before, after)
        return
    for file in (before, after):
        if file is None or file.root is None:
            continue
        compatibility.check_record(file.root, subject)
        if os.path.basename(subject) == "level.dat":
            compatibility.check_record(file.root.get("Data"), subject)


def check_pending_files(save: SaveState) -> None:
    """Preflight every candidate before offering the first file for backup."""
    for path, file in _files(save).items():
        if file.kind != "region" and not file.is_modified():
            continue
        original = NBT.load(path) if os.path.isfile(path) else None
        _check_change(original, file, path)


class SaveEdit:
    """A reversible edit of one open save. Call complete before saving.

    Undo/redo change memory only; call save.save() to write the result. Records
    must be used in stack order. Reacquire block accessors after beginning or
    restoring a record. The caller owns its world lock and history budget.
    """

    def __init__(self, save: SaveState, *, _player_only: bool = False):
        self._save = save
        self._complete = False
        self._player_only = _player_only
        self._before = {path: _snapshot(handle) for path, handle in self._capture_files().items()}
        self._after: dict[str, NBT] = {}
        self._targets: dict[str, NBT] = {}

    @property
    def player_only(self) -> bool:
        """Whether this record leaves all terrain and block accessors untouched."""
        return self._player_only

    def _capture_files(self) -> dict[str, NBT]:
        if not self.player_only:
            _clear_accessors(self._save)
        return _files(self._save, player_only=self.player_only)

    @property
    def changed(self) -> bool:
        return bool(self._targets)

    @property
    def paths(self) -> tuple[str, ...]:
        """Changed file paths, in deterministic order."""
        return tuple(sorted(self._targets))

    @property
    def byte_size(self) -> int:
        return sum(sum(chunk.compressed_size for chunk in handle.chunks.values())
                   + (len(encode(handle.root, handle.root_name)) if handle.root is not None else 0)
                   for states in (self._before, self._after) for handle in states.values())

    def complete(self) -> None:
        if self._complete:
            return
        for path, handle in sorted(self._capture_files().items()):
            if path not in self._before:
                if os.path.isfile(path):
                    self._before[path] = _snapshot(NBT.load(path))
                elif handle.kind == "region":
                    empty = _snapshot(handle)
                    empty.chunks.clear()
                    self._before[path] = empty
                else:
                    raise NBTError(f"cannot capture original state of missing file '{path}'")
            after = _snapshot(handle)
            if _signature(self._before[path]) != _signature(after):
                self._targets[path] = handle
                self._after[path] = after
        self._before = {path: self._before[path] for path in self._targets}
        self._complete = True
        self._save._active_edit = None
        try:
            for path, after in self._after.items():
                _check_change(self._before[path], after, path)
        except NBTError:
            # Reject the entire operation, including supported neighbors.
            self.undo()
            self._targets.clear()
            self._before.clear()
            self._after.clear()
            raise

    def _check_restore(self) -> None:
        if not self._complete:
            raise NBTError("complete the edit before restoring it")
        if self._save._active_edit is not None:
            raise NBTError("finish the active edit before restoring history")

    def _restore(self, states: dict[str, NBT]) -> None:
        self._check_restore()
        if not self.player_only:
            _clear_accessors(self._save)
        for path, state in sorted(states.items()):
            target = self._targets[path]
            baseline = target._load_digest
            sidecars = target._loaded_sidecars.copy()
            restored = _snapshot(state)
            target.__dict__.update(restored.__dict__)
            target._load_digest = baseline
            target._loaded_sidecars |= sidecars

    def undo(self) -> None:
        self._restore(self._before)

    def redo(self) -> None:
        self._restore(self._after)

    def try_redo(self) -> bool:
        """Apply a rolled-back preview only if every target still matches.

        Check the open save, not the disk. Restoring changes whole files,
        so even an unrelated edit in the same region invalidates a preview.
        A mismatch leaves every file and live accessor alone.
        """
        self._check_restore()
        current = _files(self._save, player_only=self.player_only)
        for path, before in self._before.items():
            if current.get(path) is not self._targets[path]:
                return False
            if _signature(current[path].snapshot()) != _signature(before):
                return False
        self.redo()
        return True

    def rollback(self) -> None:
        self.complete()
        self.undo()


def _begin_edit(save: SaveState, *, player_only: bool = False) -> SaveEdit:
    if save._active_edit is not None:
        raise NBTError("finish the active edit before beginning another")
    if player_only:
        save._refuse_read_only("move the player of")
        save._load_player()
    record = SaveEdit(save, _player_only=player_only)
    save._active_edit = record
    return record


class HistoryOps(SaveState):
    def begin_edit(self) -> SaveEdit:
        """Begin a reversible in-memory edit; complete or roll it back.

        Nested edits and saving an incomplete edit are refused. Nothing is
        written by this method or the record it returns.
        """
        return _begin_edit(self)
