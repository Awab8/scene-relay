"""Use 'python -B -m unittest test_varindex' from this folder."""
import json
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

import varindex
from varindex import Catalog


class IndexTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "VaM"
        self.f = self.root / "AddonPackages"
        self.f.mkdir(parents=True)
        self.cache = Path(temp.name) / "cache"

    def make(self, name, meta=None, scenes=()):
        dest = self.f / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(dest, "w") as z:
            raw = meta if isinstance(meta, bytes) else json.dumps(meta or {}).encode("utf-8-sig")
            z.writestr("meta.json", raw)
            for scene in scenes:
                z.writestr(scene, "{}")
        return dest

    def test_versions(self):
        self.make("foo.box.07.var")
        self.make("foo.box.4.var")
        self.make("folder/FOO.Box.14.VAR")
        c = Catalog(self.f)
        self.assertEqual(c.root, self.root)
        self.assertIs(c.resolve("foo.BOX.7"), c.packages["foo.box.07"])
        self.assertEqual(c.resolve("foo.box.latest")["uid"], "FOO.Box.14")
        self.assertIsNone(c.resolve("foo.box.9"))
        self.assertEqual(c.resolve("Foo.Box.MIN8")["version"], 14)
        self.assertEqual(c.resolve("foo.box.min14")["version"], 14)
        self.assertIsNone(c.resolve("foo.box.min15"))
        self.assertIsNone(c.resolve("foo.box"))
        self.assertEqual([p["version"] for p in c.versions("FoO.Box")], [14, 7, 4])
        self.assertEqual(c.versions("foo.box.8"), c.versions("foo.box"))
        self.assertFalse(c.issues)

    def test_duplicate_disabled_badname(self):
        first = self.make("One.A.1.var")
        self.make("deps/one.a.01.var")
        self.make("One.A.2.var")
        (self.f / "One.A.2.var.disabled").touch()
        self.make("One.A.3.var.disabled")
        self.make("One.A.latest.var")
        c = Catalog(self.root)
        self.assertEqual(c.total_bytes, first.stat().st_size)
        self.assertEqual(c.resolve("One.A.latest")["path"], str(first))
        self.assertCountEqual([p["kind"] for p in c.issues],
                              ["duplicate", "disabled", "disabled", "invalid_name"])

    def test_metadata(self):
        deps = {"One.A.latest": {"dependencies": {"One.C.min2": {"dependencies": {"One.D.1": {}}}}},
                "One.B.3": {"dependencies": {"One.C.min2": {}, "One.A.latest": {}}}}
        self.make("One.Scene.7.var", {"dependencies": deps, "licenseType": "CC BY"},
                  ["Saves/scene/file.json", "saves/scene/Folder/Name.JSON", "Saves/scene/../bad.json",
                   "Saves/scene/not.json.txt", "Custom/scene/other.json"])
        c = Catalog(self.root)
        a = c.resolve("One.Scene.7")
        self.assertEqual(a["deps"], list(deps))
        self.assertCountEqual(a["nested"], ["One.C.min2", "One.D.1"])
        self.assertEqual(a["license"], "CC BY")
        self.assertEqual(a["scenes"], ["Saves/scene/file.json", "saves/scene/Folder/Name.JSON"])
        self.assertFalse(a["error"])
        self.assertFalse(a["loose"])
        self.assertFalse(c.issues)

    def test_fault_tolerance(self):
        self.make("B.Meta.2.var", b"{invalid metadata", ["Saves/scene/file.json"])
        (self.f / "B.ZIP.3.var").write_bytes(b"not a zip")
        self.make("A.Good.1.var")
        c = Catalog(self.root, self.cache)
        self.assertEqual(c.resolve("B.Meta.2")["scenes"], ["Saves/scene/file.json"])
        self.assertTrue(c.resolve("B.Meta.2")["error"])
        self.assertTrue(c.resolve("B.ZIP.3")["error"])
        self.assertEqual(len(c.issues), 2)
        self.assertFalse(c.resolve("A.Good.1")["error"])

    def test_archives_with_specific_diagnostics(self):
        self.make("Bad.Meta.1.var", b'{"dependencies":{"One.A.2": {}}')
        self.make("Bad.Meta.2.var", b'{"dependencies":{"One.A.2": {}')
        (self.f / "Wrong.File.2.var").write_bytes(b" <!DOCTYPE html>")
        c = Catalog(self.root)
        self.assertEqual(c.resolve("Bad.Meta.1")["deps"], ["One.A.2"])
        self.assertIn("closing brace", c.resolve("Bad.Meta.1")["error"])
        self.assertIn("Incomplete", c.resolve("Bad.Meta.2")["error"])
        self.assertIn("HTML", c.resolve("Wrong.File.2")["error"])
        self.assertEqual(len(c.issues), 3)

    def test_cache(self):
        archive = self.make("B.Meta.2.var", {"licenseType": "One"})
        progress = []
        c = Catalog(self.root, self.cache, lambda d, n: progress.append((d, n)))
        self.assertEqual(progress, [(0, 1), (1, 1)])
        with patch.object(varindex, "_archive", side_effect=AssertionError("cache miss")):
            warm = Catalog(self.root, self.cache)
            self.assertEqual(c.packages, warm.packages)
        st = archive.stat()
        self.make("B.Meta.2.var", {"licenseType": "Two"})
        os.utime(archive, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))
        self.assertEqual(Catalog(self.root, self.cache).resolve("B.Meta.2")["license"], "Two")
        for f in self.cache.glob("*.json"):
            f.write_text("partial")
        rebuilt = Catalog(self.root, self.cache)
        self.assertEqual(rebuilt.resolve("B.Meta.2")["license"], "Two")
        self.assertEqual(rebuilt.issues[0]["kind"], "cache")
        self.assertFalse(Catalog(self.root, self.cache).issues)
        bad_cache = self.root / "cache"
        self.assertEqual(Catalog(self.root, bad_cache).issues[0]["kind"], "cache")
        self.assertFalse(bad_cache.exists())

    def test_loose(self):
        folder = self.f / "C.Loose.9.var"
        scene = folder / "Saves/scene/Example.json"
        scene.parent.mkdir(parents=True)
        scene.write_text("{}")
        meta = folder / "meta.json"
        meta.write_text("{}")
        c = Catalog(self.root, self.cache)
        self.assertTrue(c.resolve("C.Loose.9")["loose"])
        self.assertEqual(c.total_bytes, 4)
        self.assertEqual(c.resolve("C.Loose.9")["scenes"], ["Saves/scene/Example.json"])
        meta.write_text('{"dependencies": ["Another.Deps.3"]}')
        scene.unlink()
        changed = Catalog(self.root, self.cache)
        self.assertEqual(changed.resolve("C.Loose.9")["deps"], ["Another.Deps.3"])
        self.assertEqual(changed.resolve("C.Loose.9")["scenes"], [])

    def test_skips_links(self):
        target = self.make("folder/B.Target.3.var")
        try:
            (self.f / "B.Linked.4.var").symlink_to(target)
            (self.f / "link").symlink_to(target.parent, target_is_directory=True)
        except OSError:
            # Non-admin Windows accounts may lack symlink creation rights.
            # Exercise the Win32 reparse attribute and the actual scan path.
            marker = SimpleNamespace(st_mode=stat.S_IFDIR,
                                     st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT)
            self.assertTrue(varindex._reparse(marker))
            with patch.object(Path, "lstat", return_value=marker):
                c = Catalog(self.root)
                self.assertFalse(c.packages)
                self.assertEqual(c.issues[0]["kind"], "reparse")
            return
        c = Catalog(self.root)
        self.assertEqual([p["kind"] for p in c.issues], ["reparse", "reparse"])
        self.assertEqual(list(c.packages), ["B.Target.3"])


if __name__ == "__main__":
    unittest.main()
