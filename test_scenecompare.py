"""Run with python -m unittest discover -s work -p test_scenecompare.py."""
import copy
import json
from pathlib import Path
import unittest
import zipfile

from scenecompare import compare, summarize


def sample():
    return {"atoms": [
        {"id": "P", "type": "Person", "storables": [
            {"id": "geometry", "character": "Female Custom",
             "morphs": [{"uid": "A", "name": "Same name", "value": "1.0"},
                        {"uid": "B", "name": "Same name", "value": "-0.5"}],
             "clothing": [{"id": "A.Gown.1:/Custom/The Gown.vam", "internalId": "A:The Gown", "enabled": "true"},
                          {"id": "Hidden", "enabled": "false"}],
             "hair": [{"id": "Braid", "enabled": True}]},
            {"id": "A:The GownMaterialCloth", "tint": {"h": "0", "s": "0.75", "v": "1"}},
            {"id": "A:The Gown:plugin#0_Foo.Widget", "plugins": {"plugin#0": "A.Scripts.1:/Scripts/Check.cs"},
             "storables": [{"id": "plugin#0_Foo.Widget", "active": "true"}]},
            {"id": "textures", "faceDiffuseUrl": "SELF:/Custom/Test/Face.png"},
            {"id": "lHandControl", "localPosition": {"x": 0, "y": 2, "z": 0}},
            {"id": "Misc", "entries": [{"uid": "A", "value": 0}, {"uid": "B", "value": 1}]},
        ]},
        {"id": "Rig", "type": "Empty", "storables": [
            {"id": "PluginManager", "plugins": {"plugin#0": "Light.cslist"}}]},
    ]}


class TestSceneCompare(unittest.TestCase):
    def test_summary(self):
        result = summarize(sample())
        self.assertEqual(result, {
            "atoms": 2, "people": 1, "plugins": 2, "morphs": 2, "clothing": 1, "hair": 1,
            "persons": [{"id": "P", "character": "Female Custom", "morphs": 2,
                         "clothing": ["The Gown"], "hair": ["Braid"], "plugins": ["Check.cs"]}],
        })

    def test_scalar_and_keyed_reordering(self):
        new = sample()
        s = new["atoms"][0]["storables"]
        s[0]["morphs"][0]["value"] = 1
        s[0]["morphs"].reverse()
        s[0]["clothing"][0]["enabled"] = True
        s[0]["clothing"].reverse()
        s[2]["storables"][0]["active"] = True
        s[4]["localPosition"]["x"] = "-0e3"
        s[5]["entries"].reverse()
        s.reverse()
        new["atoms"].reverse()
        original = copy.deepcopy(new)
        self.assertEqual(compare(sample(), new)["total"], 0)
        self.assertEqual(original, new)

    def test_categories_and_precise_fields(self):
        new = sample()
        s = new["atoms"][0]["storables"]
        s[0]["character"] = "Female Dummy"
        s[0]["morphs"][1]["value"] = "0"
        s[0]["clothing"][0]["enabled"] = False
        s[0]["hair"].clear()
        s[1]["tint"]["h"] = 0.25
        s[1]["tint"]["s"] = 0.1
        s[2]["storables"][0]["active"] = False
        s[3]["faceDiffuseUrl"] = "SELF:/Different/Face.png"
        s[4]["localPosition"]["y"] = 3
        s[5]["entries"][1]["value"] = 0
        new["atoms"].pop()
        new["atoms"].append({"id": "Sun", "type": "InvisibleLight"})
        r = compare(sample(), new)
        self.assertEqual(r["counts"], {"Body": 1, "Morphs": 1, "Skin": 1, "Hair": 1,
                                     "Clothing": 2, "Plugins": 1, "Pose": 1, "Scene": 2, "Other": 1})
        self.assertEqual(r["total"], 11)
        self.assertFalse(r["truncated"])
        self.assertEqual(r["changes"][0]["label"], "Character")
        morph = next(c for c in r["changes"] if c["category"] == "Morphs")
        self.assertIn("/B/", morph["path"])
        self.assertEqual((morph["before"], morph["after"]), ("-0.5", "0"))
        skin = next(c for c in r["changes"] if c["category"] == "Skin")
        self.assertIn("/Different/", skin["after"])
        self.assertTrue(all(c["before"] != c["after"] for c in r["changes"]))
        self.assertEqual([c["kind"] for c in r["changes"] if c["category"] == "Scene"],
                         ["removed", "added"])
        json.dumps(r, allow_nan=False)

    def test_missing_and_empty(self):
        self.assertEqual(compare({}, {"atoms": []})["total"], 0)
        self.assertEqual(summarize({"atoms": [None, {"id": "P", "type": "Person"}]})["people"], 1)
        self.assertEqual(compare({}, sample())["total"], 2)
        self.assertEqual(compare(sample(), {})["total"], 2)

    def test_duplicate_ids_and_large_results(self):
        a = {"list": [{"uid": "A", "value": 1}, {"uid": "A", "value": 2}]}
        b = copy.deepcopy(a)
        b["list"][0]["value"] = 3
        self.assertEqual(compare(a, b)["total"], 1)
        r = compare({"list": []}, {"list": list(range(4100))})
        self.assertEqual((len(r["changes"]), r["total"], r["truncated"]), (4000, 4100, True))



if __name__=="__main__": unittest.main()
