"""Read-only inventory of one VaM AddonPackages tree. Standard library only.

Catalog stores one record per active package UID, with declared dependencies
from meta.json. Discovering a file does not guarantee VaM can load its assets.
Archive contents are never extracted or executed.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import tempfile
from typing import Callable
import zipfile


_SCHEMA = 1
_MAX_META_BYTES = 8 * 1024 * 1024
_UID = re.compile(r"([^.\\/:]+)\.([^.\\/:]+)\.([0-9]+|latest|min[0-9]+)", re.I)
_META_LISTS = ("deps", "nested", "scenes")


def _parts(uid):
    """Case-fold group keys and treat version .07 and .7 as the same pin."""
    if not isinstance(uid, str):
        return None
    match = _UID.fullmatch(uid.strip())
    if not match or len(match[3]) > 32:
        return None
    group = f"{match[1]}.{match[2]}".casefold()
    version = match[3].lower()
    return group, int(version) if version.isdecimal() else version


def _reparse(st):
    return stat.S_ISLNK(st.st_mode) or bool(
        getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def _scene(name):
    norm = name.replace("\\", "/").casefold()
    return (norm.startswith("saves/scene/") and norm.endswith(".json")
            and not any(s in ("", ".", "..") or ":" in s for s in norm.split("/")))


def _dependencies(value):
    """Some older metadata has arrays in place of dependency dictionaries."""
    if not value:
        return ()
    if isinstance(value, dict):
        return value.items()
    if isinstance(value, list) and all(isinstance(k, str) for k in value):
        return ((k, None) for k in value)
    raise ValueError("Invalid dependencies in meta.json")


def _parse(raw, fields):
    text = raw.decode("utf-8-sig")
    try:
        meta = json.loads(text, strict=False)
    except json.JSONDecodeError as exc:
        # A few published VARs omit only the last closing brace. Keep their
        # declarations visible, but don't present the manifest as valid.
        if exc.pos != len(text) or not text.lstrip().startswith("{"):
            raise
        try:
            meta = json.loads(text + "}", strict=False)
        except json.JSONDecodeError:
            raise ValueError("Incomplete meta.json. Cannot read its dependency list.") from exc
        fields["error"] = "Missing closing brace in meta.json. Showing recovered declarations."
    if not isinstance(meta, dict):
        raise ValueError("Expected a JSON object in meta.json")
    fields["license"] = str(meta.get("licenseType") or "").strip()
    direct, nested = {}, {}
    todo = []
    for key, child in _dependencies(meta.get("dependencies")):
        if key.strip():
            direct.setdefault(key.strip().casefold(), key.strip())
        if isinstance(child, dict):
            todo.append(child)
    fields["deps"] = list(direct.values())
    while todo:
        child = todo.pop()
        for subkey in ("dependencies", "subdependencies"):
            for key, data in _dependencies(child.get(subkey)):
                folded = key.strip().casefold()
                if folded and folded not in direct:
                    nested.setdefault(folded, key.strip())
                if isinstance(data, dict):
                    todo.append(data)
    fields["nested"] = list(nested.values())


def _empty():
    return {"license": "", "deps": [], "nested": [], "scenes": [], "error": ""}


def _reason(exc):
    return f"{type(exc).__name__}: {str(exc)[:350]}"


def _archive(path):
    fields = _empty()
    try:
        with zipfile.ZipFile(path) as z:
            meta = None
            for info in z.infolist():
                if info.filename.casefold() == "meta.json":
                    meta = info
                elif _scene(info.filename):
                    fields["scenes"].append(info.filename)
            if meta is None:
                raise ValueError("No meta.json at the package root")
            if meta.file_size > _MAX_META_BYTES:
                raise ValueError("meta.json exceeds the 8 MiB scan limit")
            _parse(z.read(meta), fields)
    except zipfile.BadZipFile as exc:
        fields["error"] = _reason(exc)
        try:
            with open(path, "rb") as f:
                header = f.read(256).removeprefix(b"\xef\xbb\xbf").lstrip().lower()
            if header.startswith((b"<!doctype html", b"<html")):
                fields["error"] = "This .var contains an HTML page. Download the package again."
        except OSError:
            pass
    except Exception as exc:  # malformed archives should not stop other scans
        fields["error"] = _reason(exc)
    return fields


def _valid_cached(data, package):
    return (isinstance(data, dict)
            and data.get("size") == package["size"]
            and data.get("mtime_ns") == package["mtime_ns"]
            and data.get("error") == ""
            and isinstance(data.get("license"), str)
            and all(isinstance(data.get(k), list) and
                    all(isinstance(v, str) for v in data[k]) for k in _META_LISTS)
            and all(_scene(v) for v in data["scenes"]))


class Catalog:
    """Index a VaM installation or its AddonPackages folder, synchronously.

    Package dictionaries can be serialized directly to JSON. 'error' records
    an unreadable manifest or ZIP. Such files stay visible for diagnosis.
    'issues' also lists skipped paths, disabled packages, and UID collisions.
    'total_bytes' counts the canonical files only, once per UID.
    """

    def __init__(self, root, cache_dir=None, progress: Callable[[int, int], None] | None = None):
        root = Path(root).absolute()
        self.root = root.parent if root.name.casefold() == "addonpackages" else root
        self.folder = root if root.name.casefold() == "addonpackages" else root / "AddonPackages"
        self.packages = {}
        self.issues = []
        self.total_bytes = 0
        self._pins = {}
        self._groups = {}
        self._discover()
        cache = None
        if cache_dir is not None:
            key = sha256(os.fsencode(os.path.normcase(str(self.folder)))).hexdigest()[:20]
            dest = Path(cache_dir).absolute()
            if dest.resolve().is_relative_to(self.root.resolve()):
                self._issue("cache", dest, "Cache folder inside installation ignored")
            else:
                cache = dest / f"varindex-{_SCHEMA}-{key}.json"
        self._read(cache, progress)
        self.total_bytes = sum(p["size"] for p in self.packages.values())
        for items in self._groups.values():
            items.sort(key=lambda p: p["version"], reverse=True)

    def _issue(self, kind, path, detail):
        self.issues.append(dict(kind=kind, path=str(path), detail=detail))

    def _entries(self, folder):
        try:
            with os.scandir(folder) as it:
                entries = sorted(it, key=lambda f: (f.name.casefold(), f.name))
        except OSError as exc:
            self._issue("read", folder, _reason(exc))
            return
        for entry in entries:
            try:
                st = entry.stat(follow_symlinks=False)
            except OSError as exc:
                self._issue("read", entry.path, _reason(exc))
                continue
            if _reparse(st):
                self._issue("reparse", entry.path, "Skipped symbolic link or reparse point")
                continue
            yield entry, st

    def _discover(self):
        try:
            for top in (self.root, self.folder):
                if _reparse(top.lstat()):
                    self._issue("reparse", top, "Skipped linked installation or package folder")
                    return
        except OSError as exc:
            self._issue("read", self.folder, _reason(exc))
            return
        # Root-level files take precedence over copies in subdirectories.
        folders = [self.folder]
        while folders:
            subdirs = []
            entries = list(self._entries(folders.pop()))
            names = {entry.name.casefold() for entry, _ in entries}
            for entry, st in entries:
                name = entry.name.casefold()
                loose = stat.S_ISDIR(st.st_mode)
                if name.endswith(".disabled"):
                    if name.endswith(".var.disabled") and name[:-9] not in names:
                        self._issue("disabled", entry.path, "Disabled package")
                    continue
                if not name.endswith(".var"):
                    if loose:
                        subdirs.append(entry.path)
                    continue
                if name + ".disabled" in names or name[:-4] + ".disabled" in names:
                    self._issue("disabled", entry.path, "Disabled by a marker file")
                    continue
                uid = entry.name[:-4]
                pin = _parts(uid)
                if pin is None or not isinstance(pin[1], int):
                    self._issue("invalid_name", entry.path, "Expected Creator.Name.Number.var")
                    continue
                if pin in self._pins:
                    chosen = self._pins[pin]["path"]
                    self._issue("duplicate", entry.path, f"Duplicate UID. Using {chosen}")
                    continue
                creator, package, _ = uid.split(".")
                record = dict(uid=uid, group=f"{creator}.{package}", creator=creator,
                              name=package, version=pin[1], path=entry.path,
                              size=st.st_size, mtime=st.st_mtime, mtime_ns=st.st_mtime_ns,
                              loose=loose)
                self.packages[uid] = self._pins[pin] = record
                self._groups.setdefault(pin[0], []).append(record)
            folders.extend(reversed(subdirs))

    def _loose(self, package):
        """Unpacked VARs are always walked anew. A parent mtime can miss edits."""
        root = Path(package["path"])
        fields = _empty()
        meta = None
        folders = [root]
        package["size"] = 0
        while folders:
            for entry, st in self._entries(folders.pop()):
                if stat.S_ISDIR(st.st_mode):
                    folders.append(entry.path)
                    continue
                path = Path(entry.path)
                rel = path.relative_to(root).as_posix()
                package["size"] += st.st_size
                package["mtime"] = max(package["mtime"], st.st_mtime)
                package["mtime_ns"] = max(package["mtime_ns"], st.st_mtime_ns)
                if rel.casefold() == "meta.json":
                    meta = path
                elif _scene(rel):
                    fields["scenes"].append(rel)
        try:
            if meta is None:
                raise ValueError("No meta.json at the package root")
            with meta.open("rb") as f:
                raw = f.read(_MAX_META_BYTES + 1)
            if len(raw) > _MAX_META_BYTES:
                raise ValueError("meta.json exceeds the 8 MiB scan limit")
            _parse(raw, fields)
        except Exception as exc:
            fields["error"] = _reason(exc)
        return fields

    def _read(self, cache, progress):
        old = {}
        if cache is not None:
            try:
                parsed = json.loads(cache.read_bytes())
                if isinstance(parsed, dict):
                    old = parsed
            except FileNotFoundError:
                pass
            except (OSError, ValueError, RecursionError) as exc:
                self._issue("cache", cache, "Rebuilding index. " + _reason(exc))
        total = len(self.packages)
        done = 0
        if progress:
            progress(0, total)

        def finish(package, fields):
            nonlocal done
            package.update({key: fields[key] for key in _empty()})
            if package["error"]:
                self._issue("metadata", package["path"], package["error"])
            done += 1
            if progress and (done % 12 == 0 or done == total):
                progress(done, total)

        pending = []
        for record in self.packages.values():
            previous = old.get(record["path"])
            if record["loose"]:
                finish(record, self._loose(record))
            elif _valid_cached(previous, record):
                finish(record, previous)
            else:
                pending.append(record)
        if pending:
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = pool.map(_archive, (p["path"] for p in pending))
                for record, fields in zip(pending, results):
                    finish(record, fields)

        if cache is None:
            return
        keys = [*_empty(), "size", "mtime_ns"]
        updated = {p["path"]: {k: p[k] for k in keys}
                   for p in self.packages.values() if not p["loose"] and not p["error"]}
        if old == updated:
            return
        temp = None
        try:
            cache.parent.mkdir(exist_ok=True, parents=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=cache.parent,
                                             prefix="varindex-", delete=False) as f:
                temp = Path(f.name)
                json.dump(updated, f, separators=(",", ":"))
            os.replace(temp, cache)
        except OSError as exc:
            self._issue("cache", cache, "Cache not written. " + _reason(exc))
            if temp is not None:
                try:
                    temp.unlink(missing_ok=True)
                except OSError:
                    pass

    def resolve(self, uid):
        """Resolve an exact pin, .latest or .minN. Never silently upgrade a pin."""
        parts = _parts(uid)
        if not parts:
            return None
        group, version = parts
        if isinstance(version, int):
            return self._pins.get(parts)
        candidates = self._groups.get(group)
        if candidates and (version == "latest" or candidates[0]["version"] >= int(version[3:])):
            return candidates[0]
        return None

    def versions(self, uid):
        """Return all local versions of a group or UID, newest first."""
        parts = _parts(uid)
        group = parts[0] if parts else str(uid).strip().casefold()
        return list(self._groups.get(group, ()))
