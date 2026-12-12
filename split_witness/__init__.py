"""Explain train/test leakage with labelled paths to a frozen holdout."""
from collections import defaultdict, deque

__all__ = ["check", "DEMO"]

DEMO = {
    "samples": [
        {"id": "tr1", "split": "train", "group": "g1"},
        {"id": "tr2", "split": "train", "group": "g1",
         "capture": "c1", "time_ms": 1000},
        {"id": "te1", "split": "test", "capture": "c1", "time_ms": 1050},
        {"id": "tr3", "split": "train"},
        {"id": "te2", "split": "test"},
    ],
    "links": [{"a": "tr3", "b": "te2", "kind": "suspect"}],
    "embargo_ms": 100,
}


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def check(data):
    """Validate input and find train->test leakage paths. Never mutates input."""
    if not isinstance(data, dict):
        raise ValueError("data must be dict")
    samples = data.get("samples")
    links = data.get("links", [])
    embargo = data.get("embargo_ms")
    if not isinstance(samples, list):
        raise ValueError("samples must be list")
    if not isinstance(links, list):
        raise ValueError("links must be list")
    if not _is_int(embargo) or embargo < 0:
        raise ValueError("embargo_ms must be int >= 0")
    ids = set()
    split_of, group_of, cap_of, time_of = {}, {}, {}, {}
    for s in samples:
        if not isinstance(s, dict):
            raise ValueError("sample must be dict")
        sid, sp = s.get("id"), s.get("split")
        if not isinstance(sid, str) or not sid.strip():
            raise ValueError("sample id must be nonempty str")
        if sid in ids:
            raise ValueError("duplicate sample id")
        if sp not in ("train", "test"):
            raise ValueError("split must be train|test")
        ids.add(sid)
        split_of[sid] = sp
        g = s.get("group")
        if g is None:
            group_of[sid] = ""
        elif not isinstance(g, str):
            raise ValueError("group must be str")
        else:
            group_of[sid] = g
        has_c, has_t = "capture" in s, "time_ms" in s
        if has_c != has_t:
            raise ValueError("capture and time_ms must be paired")
        if has_c:
            c, t = s["capture"], s["time_ms"]
            if not isinstance(c, str) or not c.strip():
                raise ValueError("capture must be non-empty")
            if not _is_int(t) or t < 0:
                raise ValueError("time_ms must be int >= 0")
            cap_of[sid] = c
            time_of[sid] = t
    if set(split_of.values()) != {"train", "test"}:
        raise ValueError("both training and test samples are required")
    for link in links:
        if not isinstance(link, dict):
            raise ValueError("link must be dict")
        if "a" not in link or "b" not in link or "kind" not in link:
            raise ValueError("link needs a,b,kind")
        a, b, k = link["a"], link["b"], link["kind"]
        if not isinstance(a, str) or not isinstance(b, str):
            raise ValueError("link endpoints must be str")
        if a not in ids or b not in ids:
            raise ValueError("link endpoint unknown")
        if a == b:
            raise ValueError("link self-loop")
        if k not in ("duplicate", "suspect"):
            raise ValueError("link kind must be duplicate|suspect")
    adj = {sid: {} for sid in ids}

    def add(u, v, typ):
        adj[u].setdefault(v, set()).add(typ)
        adj[v].setdefault(u, set()).add(typ)

    groups = defaultdict(list)
    for sid in ids:
        if group_of[sid]:
            groups[group_of[sid]].append(sid)
    for members in groups.values():
        members.sort()
    for link in links:
        if link["kind"] == "duplicate":
            add(link["a"], link["b"], "duplicate")
    caps = defaultdict(list)
    for sid, c in cap_of.items():
        if c:
            caps[c].append((time_of[sid], sid))
    for lst in caps.values():
        lst.sort()
        for i in range(len(lst) - 1):
            (t1, u), (t2, v) = lst[i], lst[i + 1]
            if t2 - t1 <= embargo:
                add(u, v, "capture")
    tests = {sid for sid in ids if split_of[sid] == "test"}
    # A single search from all test nodes gives shortest paths to the holdout.
    # Expand each shared group once, avoiding a quadratic clique of pairs.
    queue = deque(sorted(tests))
    seen = set(tests)
    toward_test = {}
    while queue:
        u = queue.popleft()
        neighbours = {v: min(types) for v, types in adj[u].items()}
        for v in groups.pop(group_of[u], []):
            neighbours.setdefault(v, "group")
        for v in sorted(neighbours):
            if v not in seen:
                seen.add(v)
                toward_test[v] = (u, neighbours[v])
                queue.append(v)

    findings = []
    for tr in sorted(seen - tests):
        path, edges = [tr], []
        while path[-1] not in tests:
            parent, kind = toward_test[path[-1]]
            path.append(parent)
            edges.append(kind)
        findings.append({"train": tr, "test": path[-1], "path": path, "edges": edges})
    quarantine = sorted(f["train"] for f in findings)
    review = []
    for link in links:
        if link["kind"] == "suspect":
            x, y = sorted([link["a"], link["b"]])
            review.append({"a": x, "b": y, "kind": "suspect"})
    review.sort(key=lambda d: (d["a"], d["b"]))
    return {"ok": not findings, "findings": findings,
            "quarantine": quarantine, "review": review}
