# Kimi author rebuttal prototypes

Private implementation attempts for the committee rebuttal. Nothing in this package is enabled by
GT4Py production imports. The new `gt4py.eve.tree_codec` module is itself an implementation change
under `src/`; older claims that prototypes leave production source untouched do **not** apply.

## Attempt 1

Thin decomposition aliases and original-aware one-level rebuild, with private consumers for the
GTIR walk family, `NodeTranslator.generic_visit`, `tree_map`, `tree_map_type`, and
`tree_map_named_collection`.

Run from the assigned worktree:

```bash
uv sync
uv run pytest -q \
  tests/eve_tests/unit_tests/test_tree_contracts.py \
  tests/next_tests/unit_tests/test_tree_contracts_next.py --disable-warnings
PYTHONDONTWRITEBYTECODE=1 nice -n 10 uv run python -m prototype_rebuttal.benchmark
```

Optional repetition controls default to seven pairs per operation:

```bash
REBUTTAL_WALK_PAIRS=15 REBUTTAL_VALUE_PAIRS=15 \
  PYTHONDONTWRITEBYTECODE=1 nice -n 10 uv run python -m prototype_rebuttal.benchmark
```

Outputs are `prototype_rebuttal/results/attempt1.json` (all samples and host facts) and
`attempt1.txt` (console summary). The BFS candidate intentionally includes an iterative deque
repair; its gains must be attributed to that independent algorithmic fix, not to the codec.

## Attempt 2

The rebuild contract now takes a static `StructureKind` tag already known by the consumer, avoiding
a second type-classification pass and a value-constructor probe on IR paths. Consumers bind the
existing dispatchers directly. The harness expands differential coverage and defaults to 15 pairs.
Run it with the same module command; outputs use `attempt2.json` and `attempt2.txt`. The attempt is
still partial because translator rebuild measures about 1.06x current main.
