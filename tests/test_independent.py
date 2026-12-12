"""Compare shortest paths with brute-force pair construction on a tiny graph."""
import unittest
from itertools import combinations, product
from split_witness import check


class Oracle(unittest.TestCase):
    def test_small_graphs(self):
        ids = "abcd"
        pairs = list(combinations(ids, 2))
        for flags in product([False, True], repeat=len(pairs)):
            links = [dict(a=a, b=b, kind="duplicate")
                     for (a, b), flag in zip(pairs, flags) if flag]
            samples = [dict(id=x, split="test" if x == "d" else "train",
                            group="crop" if x in "ab" else "") for x in ids]
            report = check(dict(samples=samples, links=links, embargo_ms=0))
            distance = {(a, b): 0 if a == b else 99 for a in ids for b in ids}
            for a, b in [("a", "b")] + [(x["a"], x["b"]) for x in links]:
                distance[a, b] = distance[b, a] = 1
            for k in ids:
                for a, b in product(ids, repeat=2):
                    distance[a, b] = min(distance[a, b], distance[a, k] + distance[k, b])
            expected = {x: distance[x, "d"] for x in "abc" if distance[x, "d"] < 99}
            self.assertEqual({f["train"]: len(f["edges"]) for f in report["findings"]}, expected)

    def test_one_sided_split_is_not_evidence(self):
        with self.assertRaises(ValueError):
            check({"samples": [{"id": "x", "split": "train"}], "embargo_ms": 0})
