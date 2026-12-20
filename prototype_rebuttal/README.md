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

## Attempt 3

The candidate now directly specializes Node child iteration and uses the committee's corrected
memoizing singledispatch wrapper inside the implementation. Rebuild recipes provide both a normal
callable and an equivalent static expression; import-time specialization removes the per-level
helper call from the translator while `tree_map` exercises the common `rebuild` API. Both the
untouched-main baseline and a main-derived baseline with the same wrapper are measured. Pre/post and
translator controls use separate main-derived implementations, while the both-memo BFS rows are an
explicit same-deque-algorithm noise calibration, not an independent algorithmic contrast. Outputs use
`attempt3.json` and `attempt3.txt`. BFS/deque and memoization gains are reported separately from
recipe overhead.

## Attempt 4

Collection recipes are specialized once at mapper creation, avoiding the recursive generic rebuild
call chain, and default tuple/type-map policy objects use bounded static instances. The implementation
is explicitly a **contract-derived specialization**: checked recipes specify generic rebuild behavior
that hot paths specialize into efficient code, sometimes matching current main's algorithm.

Walker APIs now match main's `node=` keyword. Unguarded direct dispatcher calls validate the registry
on every lookup. Traversals and outer translator visits instead validate once at entry and carry a `ContextVar`-scoped
registry and ABC-token snapshot so nested occurrences avoid repeated validation. Registration and
pre-captured alias changes clear state at operation boundaries; mutation during an active traversal
is outside the supported contract, and no thread-safe dynamic-registration claim is made. Scoped
visitor calls preserve the original frame count and annex behavior by invoking `NodeVisitor.visit`
directly and applying its annex rule once.

Focused ABBA benchmarks add fresh/persistent tiny maps, `unpack=True` (81 and 729 leaves), small named
maps, a larger type map and shallow BFS values with inner repeats and bootstrap CIs. Both-algorithm
and both-accelerated results remain distinct from contract-specialization gains. Run the swapped
contract corpus with:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=. uv run pytest -p prototype_rebuttal.swap_plugin -q \
  tests/eve_tests/unit_tests/test_tree_contracts.py \
  tests/next_tests/unit_tests/test_tree_contracts_next.py \
  tests/eve_tests/unit_tests/test_trees.py \
  tests/eve_tests/unit_tests/test_visitors.py \
  tests/eve_tests/unit_tests/test_concepts.py
```

Only known BFS golden changes should differ; no keyword shim is required. The first two files
collect 324 contract tests (319 pass, 5 expected BFS golden failures); the other three add 99
tree/visitor/concept tests, yielding 418 passes with those same 5 failures.

## Attempt 5

The custom memoized dispatcher and the `ContextVar` registry scopes are removed. Raw existing
singledispatchers are used directly, so registration and revalidation behavior is stdlib's; no
new mid-iteration limitation or candidate-owned scope state exists. `CodecTranslator` inherits
`NodeTranslator` without overriding `visit`, restoring the complete cooperative MRO, including
`(CodecTranslator, VisitorWithSymbolTableTrait)` and other trait orders.

Run the pooled rebuild and tiny-tree sweeps with:

```bash
PYTHONDONTWRITEBYTECODE=1 nice -n 10 uv run python -m prototype_rebuttal.pooled_rebuild
PYTHONDONTWRITEBYTECODE=1 nice -n 10 uv run python -m prototype_rebuttal.tiny
```

The pooled run uses six fresh processes × 20 ABBA pairs for each identity/deletion cell. Tiny walks
and rebuilds use 60 interleaved pairs at 1–64 leaves. Full raw results are under
`prototype_rebuttal/results/attempt5*.json`.

## Attempt 6

Phase 2 removes the parallel generic callable/rebuild API and benchmark-only accelerated clones.
Unchanged pre/post walks are direct aliases of `trees` functions. One `RebuildRecipe.expression`
per structural kind specializes translator source; the collection recipe binds the existing value-map
constructor once at mapper creation, with no per-occurrence helper call or policy allocation.
Translator child dispatch reads `trees.iter_children_*` attributes at call time, preserving
`mock.patch` behavior. Generated source is registered with `linecache` and has a real generated
filename for tracebacks, coverage, and `inspect.getsource`. BFS retains its iterative deque algorithm
and restores the original annotations and private keyword/queue behavior.

The full benchmark writes `attempt6.json`; the tiny and pooled protocols write the corresponding
`attempt6-*.json` files. A new F2-style control compiles byte-identical main walker source into a
fresh namespace in six subprocesses, measuring both copy-vs-main and same-object cells:

```bash
PYTHONDONTWRITEBYTECODE=1 nice -n 10 uv run python -m prototype_rebuttal.measurement_floor
```

This floor control is benchmark-only and is not a candidate consumer or an accelerated-clone control.
The two noisy in-process tiny sweeps are preserved separately. A further fresh-process ABBA check
covers exactly the 4- and 16-node walk/rebuild cells with 120 measurements per cell:

```bash
PYTHONDONTWRITEBYTECODE=1 nice -n 10 uv run python -m prototype_rebuttal.pooled_tiny
```

Attempt-6 core code is 297 physical/211 code lines, versus 545/385 in attempt 5 and 270/185 for the
main-equivalent regions. Thus attempt 6 removes 248 physical/174 code lines but still has 27/26 more
lines than main-equivalent; production integration and production lines removed remain zero.

## Attempt 7 — structural plateau

The single-use generic BFS-items helper and duplicate item-children adapter were inlined. Cold-reader
module docstrings now explain which specifications drive translator generation and value-map binding,
and why decomposition remains with Eve's stdlib dispatchers. BFS docstrings distinguish own-children
and supplied-queue behavior. Generated translator annotations now match main exactly; an explicit
`Any` namespace binding supports evaluated annotation introspection.

Final core totals are **291 physical/203 code lines**, 6/8 fewer than attempt 6 and 254/182 fewer than
attempt 5. The verifier's main-equivalent is 270/185. The remaining code gap includes 17 import
statements and one explicit annotation namespace binding. Excluding the import statements alone gives
186 code lines; excluding the annotation namespace binding too gives 185, the comparator's functional
code total. This is explanatory accounting, not a replacement headline metric.

Set `REBUTTAL_ATTEMPT=7` on any benchmark command to write attempt-7 outputs without overwriting the
attempt-6 evidence. The attempt-7 report records the remaining tiny/real-identity directional timing
residuals and the same-source floor controls. No custom memoization was reintroduced: literal stdlib
registration behavior and unmodified visitor MRO are preferred to the optional walk speedup.
