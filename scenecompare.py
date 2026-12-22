"""Compare saved VaM scene data without starting VaM or executing plugins."""
from collections import defaultdict
from decimal import Decimal, InvalidOperation
import json
import re


_CATEGORIES = ("Body", "Clothing", "Hair", "Morphs", "Skin", "Plugins", "Scene", "Pose", "Other")
_MISSING = object()
_LIMIT = 4000
_VECTOR_KEYS = ("xyz", "xyzw", "xy", "hsv", "hsva", "rgb", "rgba")
_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[Ee][+-]?\d+)?")
_CAMEL = re.compile(r"(?<=[a-z0-9])(?=[A-Z])")
_PACKAGE = re.compile(r"^(?:SELF|[^:/\\\r\n]+\.[^:/\\\r\n]+\.(?:\d+|latest|min\d+)):/", re.I)
_TITLE = {
    "femaledummy": "Female Dummy", "maledummy": "Male Dummy",
    "id": "ID", "uid": "UID", "internalId": "Internal ID",
    "customTexture_MainTex": "Custom texture", "PluginManager": "Plugin manager",
}


def _records(value):
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _active(value):
    return [item for item in _records(value)
            if str(item.get("enabled", True)).strip().lower() not in ("false", "0", "off", "no")]


def _file(value):
    return str(value).replace("\\", "/").rsplit("/", 1)[-1]


def _item_name(item):
    item_id = item.get("internalId") or item.get("name")
    if item_id:
        return str(item_id).rsplit(":", 1)[-1]
    return re.sub(r"\.(vam|vmi|vab)$", "", _file(item.get("id") or item.get("uid") or "Unnamed"), flags=re.I)


def _plugins(storables):
    for storable in storables:
        plugins = storable.get("plugins")
        if isinstance(plugins, dict):
            for source in plugins.values():
                if isinstance(source, str) and source.strip():
                    yield _file(source)
        # Clothing plugin managers can declare additional scripts.
        yield from _plugins(_records(storable.get("storables")))


def summarize(scene: dict) -> dict:
    """Count saved morph entries, enabled geometry items and declared plugin scripts."""
    atoms = _records(scene.get("atoms"))
    persons = []
    scripts = 0
    for atom in atoms:
        storables = _records(atom.get("storables"))
        plugins = list(_plugins(storables))
        scripts += len(plugins)
        if atom.get("type") != "Person":
            continue
        geometry = next((s for s in storables if s.get("id") == "geometry"), {})
        persons.append({
            "id": str(atom.get("id") or "Person"),
            "character": str(geometry.get("character") or "Unknown"),
            "morphs": len(_records(geometry.get("morphs"))),
            "clothing": [_item_name(i) for i in _active(geometry.get("clothing"))],
            "hair": [_item_name(i) for i in _active(geometry.get("hair"))],
            "plugins": plugins,
        })
    return {
        "atoms": len(atoms), "people": len(persons), "plugins": scripts,
        "morphs": sum(p["morphs"] for p in persons),
        "clothing": sum(len(p["clothing"]) for p in persons),
        "hair": sum(len(p["hair"]) for p in persons), "persons": persons,
    }


def _keyed(arr, keys):
    """Use stable VaM identities. Keep repeated IDs and unkeyed entries by position."""
    occurrences = defaultdict(int)
    result = {}
    for index, item in enumerate(arr):
        key = None
        if isinstance(item, dict):
            key = next((str(item[k]) for k in keys if item.get(k) not in (None, "")), None)
        key = key if key is not None else f"[{index}]"
        occurrences[key] += 1
        result[(key, occurrences[key])] = item
    return result


def _pairs(left, right, keys=("uid", "id")):
    a, b = _keyed(left, keys), _keyed(right, keys)
    for key in dict.fromkeys((*a, *b)):
        name = key[0] if key[1] == 1 else f"{key[0]} ({key[1]})"
        yield name, a.get(key, _MISSING), b.get(key, _MISSING)


def _scalar(value):
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, (str, int, float)):
        text = str(value).strip()
        if text.lower() in ("true", "false"):
            return ("bool", text.lower() == "true")
        if len(text) <= 80 and _NUMBER.fullmatch(text):
            try:
                return ("number", Decimal(text))
            except InvalidOperation:
                pass
    return ("raw", value)


def _vector(value):
    if isinstance(value, dict) and 2 <= len(value) <= 4:
        for axes in _VECTOR_KEYS:
            if value.keys() == set(axes) and all(not isinstance(v, (dict, list)) for v in value.values()):
                return axes
    return ""


def _clip(text, size=600):
    return text if len(text) <= size else text[:size // 2] + " … " + text[-size // 2:]


def _display(value):
    if value is _MISSING:
        return None
    if value is None:
        return "null"
    if isinstance(value, (list, dict)):
        axes = _vector(value)
        if axes:
            return "  ".join(f"{axis.upper()} {_display(value[axis])}" for axis in axes)
        return _clip(json.dumps(value, ensure_ascii=False, separators=(", ", ": ")))
    kind, normal = _scalar(value)
    if kind == "bool":
        return "On" if normal else "Off"
    text = str(value)
    if len(text) <= 600 and _PACKAGE.match(text) and "\n" not in text:
        prefix, path = text.split(":/", 1)
        return f"{_file(path)} · {prefix}"
    return _clip(text) if text else "(empty)"


def _title(key):
    key = str(key)
    if key in _TITLE:
        return _TITLE[key]
    if ":plugin#" in key:
        parent, plugin = key.rsplit(":plugin#", 1)
        return f"{parent.rsplit(':', 1)[-1]} · {_title('plugin#' + plugin)}"
    if key.startswith("plugin#"):
        key = key.split("_", 1)[-1].rsplit(".", 1)[-1].replace("plugin#", "Script ")
    if len(key) > 1 and key[0] in "lr" and key[1].isupper():
        key = ("Left " if key[0] == "l" else "Right ") + key[1:]
    key = _CAMEL.sub(" ", key.replace("_", " ")).strip().replace(" Url", " URL")
    return key[:1].upper() + key[1:]


def _category(sid, person, item_types, settings):
    key = sid.casefold()
    if "plugin#" in key or key.endswith("pluginmanager") or "plugins" in settings:
        return "Plugins"
    if not person:
        return "Scene"
    for prefix, category in item_types:
        if key.startswith(prefix):
            return category
    if key in {"skin", "textures", "femaledummy", "maledummy", "irises", "sclera",
               "iris", "mouth", "maleeyelashes", "femaleeyelashes", "cornea", "teeth"}:
        return "Skin"
    if key.startswith("hair") and "tool" not in key:
        return "Hair"
    if key in {"breastcontrol", "breastphysicsmesh", "lowerphysicsmesh", "autobreastcontrol",
               "autocolliders", "eyelidcontrol", "eyes", "scale"}:
        return "Body"
    if (key.endswith(("control", "animation")) or
            {"position", "rotation", "localPosition", "localRotation", "relativeRootPosition",
             "relativeRootRotation", "rootPosition", "rootRotation"} & settings.keys()):
        return "Pose"
    return "Other"


class _Comparison:
    def __init__(self):
        self.counts = dict.fromkeys(_CATEGORIES, 0)
        self.rows = {name: [] for name in _CATEGORIES}
        self.atom = "Scene"

    def emit(self, category, path, label, a, b):
        self.counts[category] += 1
        if self.counts[category] > _LIMIT:
            return
        before, after = _display(a), _display(b)
        # File and package names alone can hide a change between two subfolders.
        if before == after:
            before, after = _clip(str(a)), _clip(str(b))
        self.rows[category].append({
            "category": category, "atom": self.atom, "path": _clip(path, 1000),
            "label": _clip(label, 200), "before": before, "after": after,
            "kind": "added" if a is _MISSING else "removed" if b is _MISSING else "changed",
        })

    def walk(self, category, path, label, a, b):
        if a is b:
            return
        if isinstance(a, dict) or isinstance(b, dict):
            av, bv = _vector(a), _vector(b)
            if av or bv:
                if av != bv or any(_scalar(a[k]) != _scalar(b[k]) for k in av):
                    self.emit(category, path, label, a, b)
                return
            left = {} if a is _MISSING else a
            right = {} if b is _MISSING else b
            if isinstance(left, dict) and isinstance(right, dict):
                for key in dict.fromkeys((*left, *right)):
                    title = f"{label} · {_title(key)}" if label else _title(key)
                    self.walk(category, f"{path}/{key}", title,
                              left.get(key, _MISSING), right.get(key, _MISSING))
                return
        if isinstance(a, list) or isinstance(b, list):
            left = [] if a is _MISSING else a
            right = [] if b is _MISSING else b
            if isinstance(left, list) and isinstance(right, list):
                for key, old, new in _pairs(left, right):
                    self.walk(category, f"{path}/{key}", f"{label} · {_title(key)}", old, new)
                return
        if _scalar(a) != _scalar(b):
            self.emit(category, path, label, a, b)

    def geometry(self, a, b):
        for group, cat in (("clothing", "Clothing"), ("hair", "Hair")):
            for key, old, new in _pairs(_active(a.get(group)), _active(b.get(group)),
                                        ("internalId", "uid", "id", "name")):
                item = new if new is not _MISSING else old
                label, path = _item_name(item), f"geometry/{group}/{key}"
                if old is _MISSING or new is _MISSING:
                    value = item.get("id") or item.get("uid") or "Enabled"
                    self.emit(cat, path, label, _MISSING if old is _MISSING else value,
                              _MISSING if new is _MISSING else value)
                else:
                    for field in dict.fromkeys((*old, *new)):
                        if field != "enabled":
                            name = "Source" if field in ("id", "uid") else _title(field)
                            self.walk(cat, f"{path}/{field}", f"{label} · {name}",
                                      old.get(field, _MISSING), new.get(field, _MISSING))
        for key, old, new in _pairs(_records(a.get("morphs")), _records(b.get("morphs")),
                                    ("uid", "id", "name")):
            item = new if new is not _MISSING else old
            label = str(item.get("name") or _item_name(item))
            path = f"geometry/morphs/{key}"
            x = old.get("value", "Saved") if old is not _MISSING else _MISSING
            y = new.get("value", "Saved") if new is not _MISSING else _MISSING
            self.walk("Morphs", path + "/value", label, x, y)
            if old is not _MISSING and new is not _MISSING:
                for field in dict.fromkeys((*old, *new)):
                    if field != "value":
                        self.walk("Morphs", f"{path}/{field}", f"{label} · {_title(field)}",
                                  old.get(field, _MISSING), new.get(field, _MISSING))
        for field in dict.fromkeys((*a, *b)):
            if field not in ("id", "clothing", "hair", "morphs"):
                self.walk("Body", f"geometry/{field}", _title(field),
                          a.get(field, _MISSING), b.get(field, _MISSING))

    def compare_atom(self, a, b):
        person = a.get("type") == "Person" or b.get("type") == "Person"
        for field in dict.fromkeys((*a, *b)):
            if field not in ("id", "storables"):
                category = "Pose" if person and field.lower().endswith(("position", "rotation")) else "Scene"
                self.walk(category, field, _title(field), a.get(field, _MISSING), b.get(field, _MISSING))
        sa, sb = _records(a.get("storables")), _records(b.get("storables"))
        item_types = set()
        for storable in sa + sb:
            if storable.get("id") == "geometry":
                for field in ("clothing", "hair"):
                    for item in _records(storable.get(field)):
                        if item.get("internalId"):
                            item_types.add((str(item["internalId"]).casefold(), field.title()))
        item_types = sorted(item_types, key=lambda x: (-len(x[0]), x))
        for sid, old, new in _pairs(sa, sb, ("id",)):
            left = {} if old is _MISSING else old
            right = {} if new is _MISSING else new
            if sid == "geometry" and person:
                self.geometry(left, right)
                continue
            category = _category(sid, person, item_types, {**left, **right})
            label = _title(sid)
            if category in ("Clothing", "Hair"):
                for prefix, _ in item_types:
                    if sid.casefold().startswith(prefix):
                        item = sid[:len(prefix)].rsplit(":", 1)[-1]
                        suffix = sid[len(prefix):]
                        label = _title(item) + (" · " + _title(suffix) if suffix else "")
                        break
            fields = [key for key in dict.fromkeys((*left, *right)) if key != "id"]
            if not fields and (old is _MISSING or new is _MISSING):
                self.emit(category, sid, label, "Present" if left else _MISSING,
                          "Present" if right else _MISSING)
            for field in fields:
                title = label if field == "plugins" else f"{label} · {_title(field)}"
                self.walk(category, f"{sid}/{field}", title, left.get(field, _MISSING),
                          right.get(field, _MISSING))

    def run(self, before, after):
        for key in dict.fromkeys((*before, *after)):
            if key != "atoms":
                self.walk("Scene", key, _title(key), before.get(key, _MISSING), after.get(key, _MISSING))
        for name, old, new in _pairs(_records(before.get("atoms")), _records(after.get("atoms")), ("id",)):
            self.atom = name
            if old is _MISSING or new is _MISSING:
                self.emit("Scene", f"atoms/{name}", f"Atom · {name}",
                          _MISSING if old is _MISSING else old.get("type", "Atom"),
                          _MISSING if new is _MISSING else new.get("type", "Atom"))
            else:
                self.compare_atom(old, new)
        total = sum(self.counts.values())
        rows = []
        for category in _CATEGORIES:
            rows.extend(self.rows[category][:_LIMIT - len(rows)])
        return {"total": total, "counts": self.counts, "changes": rows, "truncated": total > len(rows)}


def compare(before: dict, after: dict) -> dict:
    """Return categorized changes to saved settings. Never change either input."""
    return _Comparison().run(before, after)
