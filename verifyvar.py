"""Read-only VAR inspection. No archive members are extracted or executed."""
from __future__ import annotations

import binascii
import hashlib
import json
import os
import re
import zipfile
from bisect import bisect_left
from collections import defaultdict


_MIB = 1 << 20
_MAX_ZIP = 8192 * _MIB
_MAX_EXPANDED = 12288 * _MIB
_MAX_TEXT = 48 * _MIB
_MAX_META = 8 * _MIB
_MAX_TEXT_TOTAL = 256 * _MIB
_MAX_ENTRIES = 100_000
_MAX_REFERENCES = 50_000
_MAX_ISSUES = 200
_PAYLOAD = (".json", ".vap", ".cs", ".cslist", ".vaj", ".vam", ".vmi")
_SUFFIXES = set(("json vap cs cslist vaj vam vmi vmb vab vac vax vaa assetbundle "
                 "jpg jpeg png tga bmp tif tiff dds exr hdr gif wav ogg mp3 mp4 "
                 "webm txt xml obj mat fbx dae shader bytes bin dll").split())
_ID = re.compile(r'[^.\\/:*?"<>|\r\n]{1,180}\.[^.\\/:*?"<>|\r\n]{1,180}\.(?:latest|min\d{1,10}|\d{1,10})', re.I)
_CS_TOKENS = re.compile(r'//[^\r\n]*|/\*.*?(?:\*/|\Z)|@"(?:[^"]|""){0,4096}"|"(?:[^"\\\r\n]|\\.){0,4096}"', re.S)


def _path(name):
    return name.replace("\\", "/").removeprefix("./").rstrip("/")


def _literals(text, suffix):
    """Only inspect literal paths. Do not attempt to evaluate expressions."""
    if suffix == "cs":
        if ":/" in text:
            for token in _CS_TOKENS.finditer(text):
                raw = token.group()
                if raw.startswith('"') and ":/" in raw:
                    yield raw[1:-1].replace("\\\\", "\\")
                elif raw.startswith('@"') and ":/" in raw:
                    yield raw[2:-1].replace('""', '"')
    elif suffix == "cslist":
        for line in text.splitlines():
            if ":/" in line:
                yield line.strip().strip('"')
    else:
        # Numeric mesh data can be huge. Decode only candidate JSON strings.
        text = text.replace("\\/", "/")
        for mark in re.finditer(":/", text):
            pos = mark.start()
            start = text.rfind('"', max(0, pos - 400), pos)
            if start < 0 or text[pos + 2:pos + 3] == "/":
                continue
            prefix = text[start + 1:pos]
            if prefix.casefold() != "self" and not _ID.fullmatch(prefix) and "\\u" not in prefix:
                continue
            try:
                value, _ = json.decoder.scanstring(text[start:start + 4096], 1, False)
            except ValueError:
                continue
            yield value


def _scan(raw, name, uid, local, external):
    text = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig")
    suffix = name.rsplit(".", 1)[-1].lower()
    for count, value in enumerate(_literals(text, suffix)):
        if count >= _MAX_REFERENCES or len(local) + len(external) >= _MAX_REFERENCES:
            raise ValueError("Reference scan limit reached")
        who, mark, path = value.partition(":/")
        if not mark or not path or path.startswith("/") or len(value) > 4096:
            continue
        if who.casefold() in ("self", uid.casefold()):
            # Exclude storable IDs, directories, templates and partial strings.
            if (path.rpartition(".")[2].lower() in _SUFFIXES
                    and not any(c in path for c in '{}:*?"<>|\r\n')):
                local.setdefault(_path(path), name)
        elif _ID.fullmatch(who):
            external[who].add(name)


def verify(pkg: dict, progress=None) -> dict:
    """Inspect a selected package. Progress receives (done_bytes, total_bytes)."""
    uid = pkg["uid"]
    result = dict(uid=uid, status="pass", sha256="", entries=0, verified=0,
                  declared=0, selfRefs=0, scanned=0, skipped=0, refs=[], issues=[], checks=[])
    checks = {
        "zip": "Archive CRC",
        "meta": "Content list",
        "local": "Internal files",
        "refs": "Package references",
    }
    states = dict.fromkeys(checks, "skipped")
    notes = dict.fromkeys(checks, "Could not inspect this package.")
    omitted = 0

    def issue(check, level, kind, path, detail):
        nonlocal omitted
        if level == "error":
            result["status"] = states[check] = "fail"
        elif level == "warning":
            if result["status"] == "pass":
                result["status"] = "review"
            if states[check] != "fail":
                states[check] = "review"
        if len(result["issues"]) < _MAX_ISSUES:
            result["issues"].append(dict(level=level, kind=kind, path=path[:1024], detail=detail[:1500]))
        else:
            omitted += 1

    def finish():
        if omitted:
            result["issues"].append(dict(level="info", kind="limit", path="",
                                         detail=f"{omitted:,} additional findings omitted."))
        for key, label in checks.items():
            result["checks"].append(dict(label=label, status=states[key], detail=notes[key]))
        return result

    if pkg.get("loose"):
        result["status"] = "unsupported"
        notes = dict.fromkeys(checks, "This is an unpacked folder. Select a VAR archive.")
        return finish()

    local, external = {}, defaultdict(set)
    files, directories = {}, set()
    meta_raw = None
    text_bytes = 0
    try:
        with open(pkg["path"], "rb") as source:
            original = os.fstat(source.fileno())
            if original.st_size > _MAX_ZIP:
                raise ValueError("Archive exceeds the 8 GiB inspection limit.")
            with zipfile.ZipFile(source) as archive:
                entries = archive.infolist()
                expanded = sum(i.file_size for i in entries)
                if len(entries) > _MAX_ENTRIES or expanded > _MAX_EXPANDED:
                    raise ValueError("Inspection limited to 100,000 entries and 12 GiB expanded.")
                total = original.st_size + expanded
                done = 0
                if progress:
                    progress(0, total)
                source.seek(0)
                digest = hashlib.sha256()
                while chunk := source.read(_MIB):
                    digest.update(chunk)
                    done += len(chunk)
                    if done > original.st_size:
                        raise ValueError("File grew while reading it. Retry after saving.")
                    if progress:
                        progress(done, total)
                result["sha256"] = digest.hexdigest()
                states["zip"] = "pass"
                for info in entries:
                    name = _path(info.filename)
                    key = name.casefold()
                    if info.is_dir():
                        directories.add(key)
                        continue
                    result["entries"] += 1
                    if key in files:
                        if name == files[key]:
                            issue("zip", "error", "duplicate", name, "Duplicate ZIP file name.")
                        else:
                            issue("zip", "warning", "case", name, f"Only capitalization differs from {files[key]}.")
                    if ".." in name.split("/") or name.startswith("/") or ":" in name:
                        issue("zip", "warning", "path", name, "Unexpected absolute or parent path.")
                    files[key] = name
                    is_meta = key == "meta.json"
                    is_text = not is_meta and key.endswith(_PAYLOAD)
                    keep = (is_meta and info.file_size <= _MAX_META) or (
                        is_text and info.file_size <= _MAX_TEXT and text_bytes + info.file_size <= _MAX_TEXT_TOTAL)
                    raw = bytearray()
                    crc = consumed = 0
                    try:
                        with archive.open(info) as item:
                            while part := item.read(_MIB):
                                consumed += len(part)
                                if consumed > info.file_size:
                                    raise ValueError("Unexpected expanded size.")
                                crc = binascii.crc32(part, crc)
                                if keep:
                                    raw.extend(part)
                                done += len(part)
                                if progress:
                                    progress(done, total)
                        if consumed != info.file_size or crc != info.CRC:
                            raise ValueError("Expanded size or CRC mismatch.")
                    except Exception as exc:
                        issue("zip", "error", "crc", name, f"Cannot verify entry. {exc}")
                        result["skipped"] += int(is_text)
                        continue
                    result["verified"] += 1
                    if is_meta:
                        if keep:
                            meta_raw = raw
                        else:
                            issue("meta", "error", "metadata", name, "Metadata exceeds the 8 MiB limit.")
                    elif is_text:
                        if keep:
                            text_bytes += len(raw)
                            try:
                                _scan(raw, name, uid, local, external)
                                result["scanned"] += 1
                            except ValueError as exc:
                                result["skipped"] += 1
                                issue("refs", "warning", "text", name, f"Partial or unreadable text. {exc}")
                        else:
                            result["skipped"] += 1
                            issue("refs", "warning", "limit", name, "Text scan exceeds 48 MiB per file or 256 MiB combined.")
                current = os.stat(pkg["path"])
                if not os.path.samestat(original, current) or (original.st_size, original.st_mtime_ns) != (current.st_size, current.st_mtime_ns):
                    result["sha256"] = ""
                    issue("zip", "error", "changed", "", "Archive changed during inspection. Rescan and try again.")
                if progress:
                    progress(total, total)
    except Exception as exc:
        issue("zip", "error", "archive", "", f"Could not complete archive inspection. {exc}")
        return finish()

    notes["zip"] = f'{result["verified"]:,} of {result["entries"]:,} files verified.'
    meta = {}
    try:
        if meta_raw is None:
            raise ValueError("No readable root meta.json.")
        payload = json.loads(meta_raw.decode("utf-8-sig"), strict=False)
        if not isinstance(payload, dict):
            raise ValueError("Expected an object in meta.json.")
        meta = payload
        contents = meta.get("contentList")
        if not isinstance(contents, list):
            raise ValueError("Missing or invalid contentList.")
        result["declared"] = len(contents)
        states["meta"] = "pass"
        # VaM contentList items may be folders without explicit ZIP entries.
        names = sorted(files)
        found = 0
        for path in contents:
            key = _path(path).casefold() if isinstance(path, str) else ""
            offset = bisect_left(names, key + "/")
            if key and (key in files or key in directories or
                        (offset < len(names) and names[offset].startswith(key + "/"))):
                found += 1
            else:
                issue("meta", "error", "missing_content", str(path), "Listed in meta.json but absent from the archive.")
        notes["meta"] = f"{found:,} of {len(contents):,} listed files or folders found."
    except (ValueError, RecursionError) as exc:
        issue("meta", "error", "metadata", "meta.json", str(exc))
        notes["meta"] = str(exc)

    result["selfRefs"] = len(local)
    states["local"] = "review" if result["skipped"] else "pass"
    found = 0
    for path, where in local.items():
        actual = files.get(path.casefold())
        if actual is None:
            issue("local", "error", "missing_self", where, f"Missing internal file {path}")
        else:
            found += 1
            if actual != path:
                issue("local", "warning", "case", where, f"Path case differs from {actual}.")
    notes["local"] = f"{found:,} of {len(local):,} distinct literal file paths found."

    if states["refs"] == "skipped":
        states["refs"] = "review" if result["skipped"] else "pass"
    deps = meta.get("dependencies", {})
    if not isinstance(deps, dict):
        issue("refs", "warning", "metadata", "meta.json", "Invalid dependency map.")
        deps = {}
    declared = {k.casefold() for k in deps}
    groups = defaultdict(list)
    for dep in deps:
        groups[dep.rpartition(".")[0].casefold()].append(dep)
    for ref, where in sorted(external.items(), key=lambda item: item[0].casefold()):
        group = ref.rpartition(".")[0].casefold()
        listed = ref.casefold() in declared
        paths = sorted(where)
        result["refs"].append(dict(uid=ref, declared=listed, files=paths[:50]))
        if group == uid.rpartition(".")[0].casefold():
            issue("refs", "warning", "other_version", paths[0], f"References another version of this package ({ref}).")
        elif not listed and group in groups:
            issue("refs", "warning", "version", paths[0], f"Uses {ref}. Metadata lists {', '.join(groups[group][:4])}.")
        elif not listed:
            issue("refs", "warning", "undeclared", paths[0], f"{ref} is not a direct dependency in meta.json.")
    notes["refs"] = (f'{len(external):,} external IDs in {result["scanned"]:,} text files. '
                     f'{result["skipped"]:,} skipped. Literal paths only, no runtime checks.')
    return finish()
