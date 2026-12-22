import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from verifyvar import verify


class TestVerify(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "Example.Check.2.var"
        self.pkg = {"path": str(self.path), "uid": self.path.stem, "loose": False}

    def make(self, entries, contents=None, dependencies=()):
        with zipfile.ZipFile(self.path, "w", compression=zipfile.ZIP_STORED) as z:
            if contents is None:
                contents = list(entries)
            meta = {"contentList": contents, "dependencies": {d: {} for d in dependencies}}
            z.writestr("meta.json", json.dumps(meta))
            for name, data in entries.items():
                z.writestr(name, data)
        self.pkg["size"] = self.path.stat().st_size

    def test_success_and_checksum(self):
        self.make({
            "Custom/Assets/rig.json": "{}",
            "Custom/Assets/Tést.png": b"123",
            "Custom/Scripts/Test.cs": r'''
              // "Not.ADependency.1:/File.cs"
              /* "Removed.Package.99:/File.cs" */
              string local="Example.Check.2:/Custom/Assets/rig.json";
              string dir="SELF:/Custom/Fake/";
              string dep=@"Other.Tools.1:/Custom/Scripts/Plugin.cs";''',
            "Saves/scene/s.json": json.dumps({
                "file": "SELF:/Custom/Assets/Tést.png",
                "ignored": "SELF:/dynamic/{file}.png",
                "storable": "SELF:/NotAFile",
                "url": "https://example.com"
            }).replace("/", "\\/"),
            "Test.cslist": "Second.Project.min9:/File.cs\n".encode("utf-16"),
        }, [r"Custom\Assets", "Custom/Scripts/", "Saves/scene/s.json", "Test.cslist"],
           ["Other.Tools.1", "Second.Project.min9"])
        progress = []
        result = verify(self.pkg, lambda n, t: progress.append((n, t)))
        self.assertEqual(result["status"], "pass", result["issues"])
        self.assertEqual(result["verified"], 6)
        self.assertEqual(result["declared"], 4)
        self.assertEqual(result["selfRefs"], 2)
        self.assertEqual(result["scanned"], 4)
        self.assertEqual(result["sha256"], hashlib.sha256(self.path.read_bytes()).hexdigest())
        self.assertEqual([r["uid"] for r in result["refs"]], ["Other.Tools.1", "Second.Project.min9"])
        self.assertEqual(progress, sorted(progress))
        self.assertEqual(progress[-1][0], progress[-1][1])
        json.dumps(result)

    def test_versions_and_hidden_dependencies(self):
        self.make({
            "script.cs": 'var path = "Example.Check.1:/Custom/Files/";',
            "more.vap": '{"asset":"Never.Declared.latest:/Custom/a.vmi"}',
            "test.vmi": '{"asset":"Dep.Here.4:/Custom/b.vmi"}',
        }, dependencies=["Dep.Here.3"])
        result = verify(self.pkg)
        self.assertEqual(result["status"], "review")
        self.assertEqual({r["kind"] for r in result["issues"]}, {"other_version", "undeclared", "version"})

    def test_missing(self):
        self.make({"Test.vaj": '{"asset":"SELF:/Missing.png"}'}, ["Test.vaj", "Folder", "No.jpg"])
        result = verify(self.pkg)
        self.assertEqual(result["status"], "fail")
        self.assertEqual([r["kind"] for r in result["issues"]], ["missing_content", "missing_content", "missing_self"])

    def test_crc(self):
        self.make({"a.png": b"corruptME", "b.jpg": b"good"})
        self.path.write_bytes(self.path.read_bytes().replace(b"corruptME", b"corruptED"))
        result = verify(self.pkg)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["verified"], 2)
        self.assertEqual(result["issues"][0]["kind"], "crc")

    def test_bounds(self):
        self.make({"a.vam": b'{"id":"story"}'})
        with patch("verifyvar._MAX_TEXT", 1):
            result = verify(self.pkg)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(result["verified"], 2)
        with patch("verifyvar._MAX_EXPANDED", 1):
            self.assertEqual(verify(self.pkg)["status"], "fail")

    def test_invalid(self):
        self.assertEqual(verify(dict(self.pkg, loose=True))["status"], "unsupported")
        self.assertEqual(verify(self.pkg)["status"], "fail")
        self.path.write_bytes(b"broken")
        self.assertEqual(verify(self.pkg)["status"], "fail")
        with zipfile.ZipFile(self.path, "w") as z:
            z.writestr("meta.json", b'{"contentList":null}')
        self.assertEqual(verify(self.pkg)["status"], "fail")

    def test_case_overlap(self):
        self.make({"One.vaj": "{}", "one.vaj": "{}"})
        result = verify(self.pkg)
        self.assertEqual(result["status"], "review")
        self.assertEqual(result["issues"][0]["kind"], "case")


if __name__ == "__main__":
    unittest.main()
