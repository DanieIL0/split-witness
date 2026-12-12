import copy
import unittest

from split_witness import DEMO, check


class TestCore(unittest.TestCase):
    def test_clean_is_ok(self):
        data = {"samples": [{"id": "a", "split": "train"},
                            {"id": "b", "split": "test"}],
                "links": [], "embargo_ms": 10}
        r = check(data)
        self.assertTrue(r["ok"])
        self.assertEqual(r["findings"], [])
        self.assertEqual(r["quarantine"], [])

    def test_group_leak(self):
        data = {"samples": [{"id": "tr", "split": "train", "group": "g"},
                            {"id": "te", "split": "test", "group": "g"}],
                "links": [], "embargo_ms": 0}
        r = check(data)
        self.assertFalse(r["ok"])
        self.assertEqual(r["quarantine"], ["tr"])
        self.assertEqual(len(r["findings"]), 1)
        f = r["findings"][0]
        self.assertEqual((f["train"], f["test"]), ("tr", "te"))
        self.assertEqual(f["path"], ["tr", "te"])
        self.assertEqual(f["edges"], ["group"])

    def test_demo_mixed_path(self):
        r = check(DEMO)
        self.assertFalse(r["ok"])
        self.assertEqual(r["quarantine"], ["tr1", "tr2"])
        by = {f["train"]: f for f in r["findings"]}
        f1 = by["tr1"]
        self.assertEqual(f1["path"], ["tr1", "tr2", "te1"])
        self.assertEqual(len(f1["edges"]), 2)
        self.assertNotEqual(f1["edges"][0], f1["edges"][1])
        self.assertIn("group", f1["edges"])
        self.assertIn("capture", f1["edges"])
        self.assertEqual(len(r["review"]), 1)
        self.assertNotIn("tr3", r["quarantine"])

    def test_suspect_review_only(self):
        data = {"samples": [{"id": "tr", "split": "train"},
                            {"id": "te", "split": "test"}],
                "links": [{"a": "tr", "b": "te", "kind": "suspect"}],
                "embargo_ms": 0}
        r = check(data)
        self.assertTrue(r["ok"])
        self.assertEqual(r["findings"], [])
        self.assertEqual(r["quarantine"], [])
        self.assertEqual(len(r["review"]), 1)

    def test_capture_embargo_inclusive(self):
        data = {"samples": [
            {"id": "tr", "split": "train", "capture": "c", "time_ms": 0},
            {"id": "te", "split": "test", "capture": "c", "time_ms": 100}],
            "links": [], "embargo_ms": 100}
        r = check(data)
        self.assertFalse(r["ok"])
        self.assertEqual(r["quarantine"], ["tr"])
        self.assertEqual(r["findings"][0]["edges"], ["capture"])

    def test_capture_embargo_exclusive(self):
        data = {"samples": [
            {"id": "tr", "split": "train", "capture": "c", "time_ms": 0},
            {"id": "te", "split": "test", "capture": "c", "time_ms": 101}],
            "links": [], "embargo_ms": 100}
        r = check(data)
        self.assertTrue(r["ok"])
        self.assertEqual(r["findings"], [])

    def test_empty_group_no_join(self):
        data = {"samples": [{"id": "tr", "split": "train", "group": ""},
                            {"id": "te", "split": "test", "group": ""}],
                "links": [], "embargo_ms": 0}
        r = check(data)
        self.assertTrue(r["ok"])
        self.assertEqual(r["quarantine"], [])

    def test_duplicate_transitive(self):
        data = {"samples": [{"id": "t1", "split": "train"},
                            {"id": "t2", "split": "train"},
                            {"id": "e1", "split": "test"}],
                "links": [{"a": "t1", "b": "t2", "kind": "duplicate"},
                          {"a": "t2", "b": "e1", "kind": "duplicate"}],
                "embargo_ms": 0}
        r = check(data)
        self.assertFalse(r["ok"])
        self.assertEqual(r["quarantine"], ["t1", "t2"])
        by = {f["train"]: f for f in r["findings"]}
        self.assertEqual(by["t1"]["path"], ["t1", "t2", "e1"])
        self.assertEqual(by["t1"]["edges"], ["duplicate", "duplicate"])
        self.assertEqual(by["t2"]["path"], ["t2", "e1"])

    def test_invalid_rejects(self):
        bads = [
            {"samples": [], "links": [], "embargo_ms": -1},
            {"samples": [{"id": "x", "split": "oops"}],
             "links": [], "embargo_ms": 0},
            {"samples": [{"id": "x", "split": "train", "capture": "c"}],
             "links": [], "embargo_ms": 0},
            {"samples": [{"id": "x", "split": "train"}],
             "links": [{"a": "x", "b": "zzz", "kind": "duplicate"}],
             "embargo_ms": 0},
            {"samples": [{"id": "d", "split": "train"},
                         {"id": "d", "split": "test"}],
             "links": [], "embargo_ms": 0},
            {"samples": [{"id": "a", "split": "train"},
                         {"id": "b", "split": "test"}],
             "links": [{"a": "a", "b": "b", "kind": "nope"}],
             "embargo_ms": 0},
            "not-a-dict",
        ]
        for i, b in enumerate(bads):
            with self.subTest(i=i):
                with self.assertRaises(ValueError):
                    check(b)

    def test_no_mutation(self):
        data = copy.deepcopy(DEMO)
        snap = copy.deepcopy(data)
        check(data)
        self.assertEqual(data, snap)


if __name__ == "__main__":
    unittest.main()
