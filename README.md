# Split Witness

**The train and test images have different filenames. One crop still connects them.**

Show exactly how training data connects to a frozen test set through duplicates, groups and nearby frames. Everything runs locally on Python 3.10+ with no runtime dependencies.

## Try it in a clone

```sh
python -m split_witness demo
python -m split_witness example
python -m split_witness check examples/case.json
```

The demo prints a worked result. The example command prints a complete input. A check returns 0 when clear, 1 for findings, and 2 for invalid input. Read the JSON output before acting.

## Follow the shortest path

In the synthetic example, `tr1` shares a group with `tr2`, which is only 50 ms from held-out frame `te1`. A filename check misses both links.

```text
tr1  ── group ──  tr2  ── capture, 50 ms ──  te1 [test]
tr3  ·· suspect ··  te2 [test]
```

The proposed quarantine contains **tr1 and tr2**. The suspect link stays in the review list. No files are moved. This case intentionally returns 1.

| JSON input | Rule |
|---|---|
| `samples` | Unique string `id`, `split` of train or test. Include both splits. |
| `group` | Optional nonempty shared identity, e.g. a source photo before augmentation. Empty means unspecified. |
| `capture`, `time_ms` | Optional pair. Use a distinct capture ID per recording and nonnegative integer timestamps. |
| `embargo_ms` | Required nonnegative integer. Within each capture, consecutive rows at most this far apart are connected, including equality. |
| `links` | Optional pairs `a`, `b` with `kind` set to `duplicate` or `suspect`. Only confirmed duplicates join the graph. |

A chain of close frames can span the entire recording. This is deliberate when testing independence across continuous sequences. Choose the embargo before looking at scores. A clean result means there is no path in the supplied evidence. Unreported duplicates and bad group IDs can still leak. Review suspect links even on exit 0.

## Use it in your workflow

```python
from split_witness import DEMO, check

result = check(DEMO)
print(result["ok"], result["findings"])
```

Install from the repository with `python -m pip install .` for the `split-witness` command. In Codex, open this repository and ask `$split-witness` to explain the [case](examples/case.json). To use it elsewhere, install the CLI and copy the [skill folder](.agents/skills/split-witness) into that project's `.agents/skills/` directory. Keep real reports local, as identifiers can be sensitive.

### Why one search is enough

Start a breadth-first search at all test nodes together. Every newly reached training node records one step towards its nearest test sample in the declared graph. Expand each group once, without constructing every pair. Ties use a stable traversal order. The compact search avoids a search per training sample. Returning every full path can still require quadratic output for long chains.

[Splittrace](https://github.com/DTT-PRO/splittrace) handles shared source and content identities. [FiftyOne](https://docs.voxel51.com/api/fiftyone.brain.html#fiftyone.brain.compute_leaky_splits) can find visually similar samples. This audit works from supplied links and time metadata and explains which training samples reach an existing holdout.

## Verification

Run `python -m unittest discover -s tests -v`. The tests use synthetic fixtures and require no external services.

Developed with AI assistance. MIT licensed. The initial Git author date is a selected portfolio date. The commit and first publication are from December 2026.
