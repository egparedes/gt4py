# A reference definition of the `gt4py.next` DSL and its conformance suite: plan

- **Status:** draft plan, for discussion with the maintainers. On 2026-12-09
  the author accepted the recommendations of the former open questions. They
  are recorded in the section "Decisions" and are **not yet reviewed by the
  other maintainers**. Phase 0 exists as drafts: four ADRs
  (`docs/development/ADRs/next/XXXA-…`, `XXXB-…`, `XXXC-…`, `XXXD-…`), the issue drafts in
  `issue-drafts/`, and the re-adjudication of the 40 cases in Appendix B.
  Phase 1 is done on this branch, pending the maintainers' review (§3.9,
  "Phase 1: state on 2026-12-09" and the records after it); the language
  decisions it needed are in "Decisions". A third round of author decisions on the same day (Python numbers:
  follow Python or reject) is in "Decisions", third table, and changed some
  earlier rules. A fourth round settled D1–D10, a fifth, on 2026-12-10, D11,
  and a sixth, the same day, D12, with a fourth ADR draft (`XXXD-…`)
  ("Decisions", fourth to sixth tables). Porting the earlier tests
  (Appendix C) raised D13–D16. A seventh round, on 2026-12-16, settled them,
  the placement of `DSLError.rule` and the update from `main` ("Decisions",
  seventh table). A probe of the forms that no rule or catalogue entry
  covered, made the same day for the abstract grammar, raised D17–D23; an
  eighth round settled them ("Decisions", eighth table). Writing the grammar
  then raised D24, module attributes read in a body, which a ninth round
  settled ("Decisions", ninth table). Applying D24 reopened D25, calls
  through a module attribute, which a tenth round settled ("Decisions",
  tenth table). An eleventh round, on 2026-12-24, settled D26 and D27, calls
  whose `out` is also an input ("Decisions", eleventh table).
- **Where the work is:** six branches, `dsl-reference-1-adrs` to
  `dsl-reference-6-syntax`, stacked on `reference-suite-core`, the
  infrastructure shared with the definition of GTIR. This branch,
  `dsl-reference-plan`, holds only this plan and `issue-drafts/`. The commit
  hashes in the records of §3.9 belong to the branch on which phase 1 was
  developed, `next-dsl-reference-plan`, which is not published; "this branch"
  means that one there. The records are kept as written, apart from the
  corrections marked as such.
- **Base:** `main` at `11e41f3b7` (2026-12-07). Merged with `main` at
  `a4b2d1f34` on 2026-12-16, without conflicts and without a change in any
  result. Parts 1 and 2, Appendix A and the phase-1 records before the seventh
  round cite the old base; the issue drafts were re-run at `a4b2d1f34`.
- **Inputs:** this repository, and the two draft PRs in `GridTools/gt4py_knowledge`:
  #45 (work plan, PurePy comparison, probe record) and #48 (phase 1: `core`
  chapter, table source, reference checker, 221 tests, runner). Paths into that
  repository are written `KN:<path>`, relative to `personal/egparedes/`.

The document has three parts. Part 1 analyses how this repository tests and
documents `gt4py.next`. Part 2 analyses and judges the earlier work. Part 3 is
the plan. Appendix A describes what was run to check the claims. Appendix B
re-adjudicates the 40 cases of §2.5, and Appendix C places the other 181
tests of the earlier work. The document closes with the decisions
taken and the questions that remain for the team.

______________________________________________________________________

## Part 1. How this repository tests and documents `gt4py.next`

### Conclusions

1. **A conformance suite fits in `tests/next_tests/` without new
   infrastructure.** Backend parametrisation, per-backend exclusions, optional
   dependencies and CI selection all go through one fixture
   (`exec_alloc_descriptor`), pytest markers and the existing `test_next` nox
   sessions. Anything placed under `tests/next_tests/` runs on the full backend
   matrix in PR CI and in the daily CI.
2. **Accepting or rejecting a definition is a backend-free check, but computed
   values are backend-dependent.** The layout already separates them:
   `unit_tests/` is per-module and backend-free, while
   `integration_tests/feature_tests/` runs one DSL feature across the matrix.
3. **The exclusion matrix cannot detect a stale entry.** The fixture calls
   `pytest.xfail()` imperatively (`tests/next_tests/integration_tests/cases_utils.py:162`),
   which ends the test before its body runs. A matrix entry for a feature that
   now works therefore never turns into a failure, although the comment at
   `tests/next_tests/definitions.py:210-219` says `xfail_strict` catches it.
   Verified with a small experiment and with the real fixture (Appendix A). A
   suite that needs "proposed" behaviour to fail loudly once it is implemented
   must use a declarative `xfail(strict=True)` mark. A fixture can apply one
   with `request.applymarker`, which the same experiment showed to work.
   PR #3082 ("apply exclusion-matrix xfails as strict markers"), merged on
   2026-12-19, makes exactly this change to the shared fixture. It reports 205
   formerly xfailed items that now pass.
4. **The frontend already has a catalogue of rejected constructs and a
   diagnostic data model meant for tooling.** These are
   `_UNSUPPORTED_FEATURE_HINTS` in `src/gt4py/next/ffront/dialect_parser.py:31`
   and the stable `DSLError.code` in `src/gt4py/next/errors/exceptions.py:61-65`,
   which is documented as "intended for searching documentation and for
   tooling". The reference has to plug into both rather than add a second
   catalogue.
5. **The user documentation is a Sphinx site of MyST pages with a `dsl/`
   section, and it is published only on release.** The `docs` build is a
   required check on every PR. Executable pages fail the build on any failing
   cell, so pages that show rejected code must not be executable. The new user
   guide (`docs/user/next/dsl/field-operators.md`, added after the earlier
   work's baseline) documents today's behaviour, and several of its statements
   contradict decisions the reference will adopt.
6. **The PR path filter skips `test_next` for every Markdown-only change.** The
   `*.md` ignore-path in `nox-sessions-config.yml` is matched with `fnmatch`
   (`scripts/python/nox_sessions.py:112-131`), where `*` also matches `/`. A
   consistency check between reference pages and their table source must
   therefore also run in pre-commit or in the `docs` session.
7. **Decisions go into ADRs, and "tests are the spec".** The project
   instructions require an ADR for public-API-shaped choices. They ask that a
   behaviour change come with a test, and that a feature some backend cannot
   handle be marked rather than its backend silently dropped. ADRs for `next`
   go up to `0029` on `main`. Open PRs claim numbers up to `0031`, some of them
   twice:
   - `0027`–`0029` are claimed again by other open PRs;
   - `0030` by #2899 and #2956;
   - `0031` by #2907, #2910 and #2912.

   The ADR drafts therefore use the placeholders `XXXA`–`XXXD` and take the
   next free number at merge time.

### 1.1 Project instructions that constrain the plan

- `AGENTS.md` and `src/gt4py/next/AGENTS.md` are the agent-facing summaries;
  `CODING_GUIDELINES.md` is authoritative for style and test layout;
  `CONTRIBUTING.md` covers the workflow.
- Tests are the spec: a behaviour change comes with a test in the matching
  `tests/<subpackage>_tests/` tree (`AGENTS.md`, "Conventions").
- Non-trivial architectural choices need an ADR under
  `docs/development/ADRs/<subsystem>/`. ADRs are append-only and indexed in
  `docs/development/ADRs/next/README.md`.
- Docstrings are Google style. There is a small inconsistency here:
  `AGENTS.md` forbids Sphinx roles in docstrings, while
  `CODING_GUIDELINES.md` §Docstrings allows Python-domain roles. It does not
  affect this plan.
- Everything goes through `uv`; QA is `pre-commit` (ruff, mypy, `tach`,
  mdformat with GFM/MyST tables, `pretty-format-toml`). Generated Markdown
  tables must therefore come out in mdformat's canonical form, or the hook
  rewrites them.
- Diagnostics: `docs/development/next/error-messages.md` defines the
  structured `DSLError` (span, label, related spans, notes, hints, `code`). It
  requires that every diagnostic be pinned by a test in
  `tests/next_tests/unit_tests/ffront_tests/test_diagnostic_messages.py`.
  Unsupported Python constructs get one entry in `_UNSUPPORTED_FEATURE_HINTS`,
  plus `_NEWER_UNSUPPORTED_FEATURE_HINTS` for `ast` nodes newer than Python
  3.12.

### 1.2 Layout of the test suites

`CODING_GUIDELINES.md` §Testing fixes one suite per subpackage under `tests/`
(`next_tests`, `cartesian_tests`, `eve_tests`, `core_tests`, `storage_tests`,
`package_tests`). `tests/` itself is not a package; each suite is. Each suite
has:

- `unit_tests/`, mirroring the source tree (`ffront_tests/`,
  `type_system_tests/`, `embedded_tests/`, `iterator_tests/`, ...).
  Backend-free.
- `integration_tests/feature_tests/<starting_end>_tests/test_<feature>.py`:
  one feature in a larger context. For `next` this means one DSL feature across
  the backend matrix, for example
  `integration_tests/feature_tests/ffront_tests/test_math_unary_builtins.py`.
- `integration_tests/multi_feature_tests/`: end-to-end programs (`test_laplacian.py`,
  `test_icon_like_scan.py`).
- `regression_tests/`: one module per fixed bug.

`tests/next_tests/` also holds the shared definitions (`definitions.py`), the
`cases` framework (`integration_tests/cases.py`, `cases_utils.py`), fixtures
(`fixtures/`), and importable test data (`artifacts/`, for example
`custom_named_collections.py`). A test is placed in the file of the feature it
is the *subject* of. A feature it only uses as a vehicle is recorded as a
`uses_*` marker, which also makes markers a queryable index
(`pytest -m uses_<feature>`).

A separate top-level `typing_tests/` (`test_next.yaml`, run with
pytest-mypy-plugins by the `test_typing_exports` nox session) checks how
`gt4py.next` behaves under mypy in typed client code. It is the precedent for a
suite that lives outside `tests/` and has its own session.

### 1.3 Backend parametrisation: fixtures, markers, exclusion matrix, `cases`

- **One fixture is the backend matrix.**
  `exec_alloc_descriptor` (`tests/next_tests/integration_tests/cases_utils.py:148`)
  has 16 parameters: `roundtrip`, `gtir` (iterator embedded), `gtfn` CPU/GPU,
  embedded NumPy, CuPy, JAX, array-api-strict, torch and torch-CUDA, `jax_jit`,
  `torch_compile` CPU/CUDA, and DaCe CPU/GPU/no-opt. Optional ones carry
  `requires_*` or `uses_dace` marks.
- **"Embedded" is no longer one execution mode.** Since the earlier work's
  baseline, embedded execution covers several array libraries and two tracing
  compilers (#3027 "embedded executions as backends", #3017 `torch.compile`,
  #2895 JAX, #3030 traced scalars). Each behaves differently for traced scalars
  and for floating point, so claims about "embedded" have to be made per
  backend.
- **The `cases` framework.** `cartesian_case` and `unstructured_case`
  (`integration_tests/cases.py`) bundle backend, allocator, sizes and offset
  provider. Inputs come from `cases.allocate(...)`, and results are checked with
  `cases.verify` or `cases.verify_with_default_data`. Default data starts at 1
  (`UniqueInitializer.start = 1`), so negative operands appear only when a test
  builds them itself.
- **Comparison policy.** `cases.verify` compares with `np.allclose` defaults
  (`rtol=1e-5`, `atol=1e-8`) on every backend, embedded NumPy included
  (`cases.py:417-419`). Nothing is compared bit-exactly.
- **The exclusion matrix (ADR 15).**
  `tests/next_tests/definitions.py` maps each backend to
  `(marker, XFAIL|SKIP, message)` triples (`BACKEND_SKIP_TEST_MATRIX`). The
  fixture applies them when a test carries the marker. Markers are registered in
  `pyproject.toml` (`[tool.pytest.ini_options] markers`), and
  `xfail_strict = true`. Relevant entries:
  - `USES_FLOORDIV` is an XFAIL on `gtfn` (issue #1136);
  - `USES_NEGATIVE_MODULO` is an XFAIL on `gtfn` and DaCe;
  - `USES_SCALAR_IN_CONTROL_FLOW` is an XFAIL on `jax_jit` and
    `torch_compile`, because traced scalars cannot drive Python control flow;
  - `CHECKS_SPECIFIC_ERROR` is an XFAIL on all embedded backends.
- **Optional dependencies.** `tests/conftest.py` auto-skips `requires_*` tests
  whose dependency is missing. `--require-optional-deps` turns those skips into
  failures, and the nox sessions pass it.
- **Package-level marks.** `tests/conftest.py` also applies a module attribute
  `package_pytestmarks` to every test below a package. A suite can therefore
  mark a whole directory.

### 1.4 The rejected-construct catalogue and diagnostic tests

- `_UNSUPPORTED_FEATURE_HINTS` maps an `ast` node type to a user-facing name
  and hints. Entries include `for`, `while`, comprehensions, `lambda`, `try`,
  `raise`, `with`, `assert`, `class`, f-strings and `match`, with t-strings
  added on 3.14. Unlisted nodes fall back to the `ast` class name. Other
  rejections are scattered in the parser: `and`/`or` at
  `func_to_foast.py:464`, bare declarations at `func_to_foast.py:345-351`, and
  chained comparisons.
- `DSLError.code` is a per-subclass category, and only three are set:
  `unsupported-syntax`, `undefined-symbol` and `invalid-annotation`
  (`test_diagnostic_codes_are_stable`). There is no finer per-rule identifier.
- `test_diagnostic_messages.py` checks message rendering. It is a UI test, not
  a test of verdicts.

### 1.5 Selection and execution: pytest, nox, CI

- `noxfile.py` has the `test_next-<py>(internal|dace, cpu|cuda12|cuda13|rocm6|rocm7, nomesh|atlas)`
  sessions. Each builds a marker expression (`not uses_dace` / `uses_dace`,
  `not requires_gpu`, `not requires_atlas`, `not requires_torch`) and runs
  `pytest -n auto --dist loadgroup --require-optional-deps tests/next_tests`,
  then the doctests of `src/gt4py/next`. Other sessions: `test_examples`
  (executable doc pages, workshop notebooks and `examples/` with nbmake),
  `test_typing_exports`, `docs`, and `test_next_dace_determinism`.
- `.github/workflows/test-components.yml` runs on every PR and on pushes to
  `main`. It runs the CPU sessions for Python 3.12–3.14, filtered by changed
  paths through `nox-sessions-config.yml` and `scripts/python/nox_sessions.py`.
  `test_next` is skipped when only `src/gt4py/cartesian/**`,
  `tests/cartesian_tests/**`, `examples/**`, `*.md` or `*.rst` change
  (conclusion 6).
- `daily-ci.yml` runs every CPU session nightly without path filters. GPU
  sessions run on CSCS (`.cscs-ci/`, `docs/development/tools/cscs-ci.md`).
  `docs.yml` builds the site on every PR as the required `Build documentation`
  check. `code-quality.yml` runs pre-commit.

### 1.6 Documentation: where it lives and how it is built

- User documentation: `docs/user/` with three independent Sphinx projects. The
  `gt4py.next` subsite is `docs/user/next/`, in MyST Markdown, with the
  sections `dsl/` (field operators, premap, scan operators, programs) and
  `python/` (grids and fields, running), all listed in `docs/user/next/index.md`.
  There is no API reference for `gt4py.next`.
  `docs/development/tools/documentation.md` describes the build.
- Executable pages are those with a jupytext `myst` header. They run at build
  time (`nb_execution_raise_on_error = True`) and again in `test_examples`.
  Markdown without that header is rendered as written. `literalinclude` and
  `sphinx-design` are available.
- Publication: on GitHub releases only, or by manual dispatch. A merge to
  `main` does not change the published site.
- Development documentation: `docs/development/` (ADRs, `next/error-messages.md`,
  toolchain notes, CI and documentation tooling). It is not part of the Sphinx
  site.
- The user guide states current behaviour that the reference will change
  (all in `docs/user/next/dsl/field-operators.md`; full list in
  `issue-drafts/12-user-guide-statements-to-revise.md`):
  - `:98-99`: "An integer has type `int32`, or `int64` if it does not fit";
  - `:101-112`: write `2.0 * a`, not `2 * a`; `float32(2.0) * a`;
    `int64(1)`;
  - `:190-194` and `:393`: `and`/`or` are "not supported, not even for
    scalars";
  - `:396`: "Mixing data types, `2 * a`".

  `:188` (`%` only for integers) stays: decision 3 keeps `%` integer-only.

### 1.7 Precedents in the cartesian and eve trees

- `gt4py.cartesian` has a declarative suite generator,
  `gt4py.cartesian.testing.StencilTestSuite` (`src/gt4py/cartesian/testing/suites.py:377`).
  A suite class declares `definition`, `validation` (a NumPy reference),
  `dtypes`, `domain_range` and `backends`. A metaclass generates the pytest
  tests and compares with `assert_allclose`.
  `integration_tests/multi_feature_tests/stencil_definitions.py` keeps a
  `REGISTRY` of definitions that `test_code_generation.py` runs across
  `ALL_BACKENDS` (`tests/cartesian_tests/definitions.py`).
- Both show that the project accepts data-driven suites in which a DSL
  definition plus its expected behaviour is the unit, and the harness supplies
  the backend loop.
- `tests/eve_tests/` is conventional per-module unit tests (`test_datamodels.py`,
  `test_trees.py`, ...) plus benchmarks. It has no relevant precedent beyond
  the layout.

______________________________________________________________________

## Part 2. The earlier work (`gt4py_knowledge` PRs #45 and #48)

### Conclusions

1. **The method is sound and worth keeping.** It has named rules with stable
   ids, at least one accepting and one rejecting test per rule, hand-written
   verdicts as ground truth, one machine-readable table source from which the
   document's tables are generated, a `current`/`proposed` status with detection
   of stale entries, and "a crash is never a rejection". None of this depends on
   PurePy.
2. **The content is anchored on PurePy throughout, and that has to be
   undone.** The `core` kind is defined as "valid in both PurePy and GT4Py".
   Rule names are PurePy's, the syntax catalogue carries a PurePy verdict,
   three consistency checks enforce agreement with PurePy, test files are
   decorator-less whole modules with a `print` scaffold because PurePy requires
   that, and the exit statuses are PurePy's.
3. **The 221 tests cannot be ported by deleting the `# purepy:` line.** At
   current `main`, 40 tests that the core rejects are accepted by the frontend.
   Re-classified:
   - 16 sit in module-level items or the test scaffold. Read case by case
     (Appendix B), 13 of them concern only the module and are dropped. The
     other 3 are cases about the definition: a capture, a host value and a
     named collection;
   - 9 encode PurePy's single-assignment discipline, which the DSL does not
     have;
   - 7 are GT4Py constructs that PurePy lacks;
   - 5 needed a DSL decision. The author has decided all five (section
     "Decisions"); two of them are still listed for the team to ratify;
   - 3 look like real frontend laxness.

   The 27 that are kept are re-adjudicated under the DSL's own rules (§2.5,
   Appendix B).
4. **The findings about GT4Py still hold at current `main`, with one
   change.**
   - All 54 probes give identical results on decoration, embedded NumPy and
     `itir_python`.
   - On the 221 tests the frontend now gives 89 accept, 122 reject, 10 crash,
     against 89/120/12 at the baseline: the two tuple-index-out-of-range
     crashes are now proper `DSLError`s.
   - The remaining 10 crashing tests are all frontend crashes on input a user
     can write, from 6 distinct root causes (issue drafts 01–06).
     - Four tests share the attribute-lookup defect.
     - Two share the AST-pass defect (`global`, keyword-only parameters).
     - `decorator_on_function` arose because the earlier harness stacked
       `field_operator` on another decorator. A hand-written
       `gtx.field_operator(staticmethod(f))` fails the same way, so it counts
       as a defect, not as an artefact.

     The earlier probes add 2 more decoration-time root causes: chained
     assignment and annotated locals (drafts 07, 08). They also add 3
     failures after decoration, on compiled backends only (drafts 09, 10).
   - The 20 `proposed` tests are still rejected.
   - `gtfn` and DaCe were not re-run. Their status comes from source and from
     the exclusion matrix (Appendix A).
5. **Several pieces should not come into this repository as they are.**
   - The reference checker is a second implementation of the frontend's typing
     rules. It is affordable for 40 scalar rules, costly for fields, scans and
     programs, and its strongest use, running PurePy's own suite, belongs to the
     PurePy comparison.
   - The recorded baseline file is redundant once the suite asserts outcomes
     itself.
   - The earlier work rejected "use gt4py's own test tree as the conformance
     suite". This plan reverses that on purpose: the corpus is new, but it runs
     through the existing fixtures, because the backend matrix is exactly what
     conformance must be checked against.

### 2.1 What it contains and how the pieces fit

| Piece | Content |
|---|---|
| `KN:next-dsl-formal-specification/next-dsl-formal-specification.md` | Plan: deliverables D1–D5 (specification, reference checker, definition-validity suite, implementation-conformance suite, runner); four kinds (`core`, `field_operator`, `scan_operator`, `program`); extensions E1–E6; "Decisions taken"; verdict protocol; test format; phases 0–5 |
| `..._core.md` | Phase-1 chapter for kind `core`: grammar (with a `print` scaffold production), types `bool`/`int`/`float`/tuples/dataclasses without subtyping, a literal rule, 25 rules "shared with PurePy", 11 `core-*` restrictions, 4 type-level "omitted" rules, semantics by reference to PurePy's, and an annex of 48 excluded constructs split by PurePy's verdict |
| `..._probes.md`, `gt4py_probes.py`, `purepy_probes.py` | Phase-0 evidence: 54 GT4Py probes (decoration, embedded, `itir_python`, `gtfn_cpu`) and 17 PurePy probes |
| `..._purepy-compatibility.md` | Comparison of the two languages; the shared core and the changes that would make it usable |
| `KN:next-dsl-documentation/` | Earlier descriptive snapshot of the DSL, with the conflict register C1–C22 (`..._specification.md` §8) |
| `conformance/core.toml` | Table source: 6 `binop` rows and 3 `unop` rows over `int`/`float`/`bool`, 40 rules with `origin = purepy|core`, 48 syntax entries with `verdict` and `purepy` |
| `conformance/gt4py_conformance/` | `checker.py` (794 lines: syntax pass, then bidirectional typing; `check_source`, `check_function`, `check_definition`), `adapters.py` (checker, python, mypy, purepy, gt4py-frontend, plus a purepy-suite run), `consistency.py`, `spec.py` (regenerates the chapter's `<!-- generated -->` blocks), `testfile.py` (header parser), `gt4py_worker.py` (decorates every function with `field_operator` and imports the module) |
| `conformance/tests/core/` | 221 one-module tests with `# entry/expect/purepy/judgement/status/needs` headers |
| `conformance/expected-failures/gt4py-frontend.txt`, `baselines/gt4py-frontend.jsonl` | Per-implementation expected failures (12 crashes) and the recorded outcome of the frontend on every test |

How the pieces fit:

- The table source feeds the checker, the chapter's tables and the
  consistency check.
- Headers are the ground truth. The checker is tested against them for verdict
  and rule.
- Each adapter tests one claim:
  - the `python` adapter runs the accepted modules, and their output becomes
    the expected output;
  - the `mypy` adapter checks the modules are mypy-clean;
  - the `purepy` adapter checks PurePy's verdict, the rule it names and the
    printed values;
  - the `gt4py-frontend` adapter accepts every `current` test, does not yet
    accept a `proposed` one, never crashes, and matches the baseline.
- The checker is also run over PurePy's 896 conformance tests as an extra
  oracle.

### 2.2 What it found about GT4Py, re-checked at current `main`

Re-checked on 2026-12-08 with CPython 3.12.13 and GT4Py
`1.2.6.post21+11e41f3b7` (method in Appendix A):

- **Unchanged (probed again):**
  - `and`/`or` are rejected (B1a, B1b);
  - a bare declaration is rejected (B2);
  - an integer literal is `int32` and breaks `x + 1` for `int`, `float`,
    `int64` fields and `float32` (B3a–B3e);
  - the Python int `3` for an `int` parameter runs on embedded and is rejected
    by `itir_python` (A7);
  - an undecorated callee runs on embedded and fails lowering with
    `EveValueError` (B4);
  - a scalar-signature operator called directly with a field `out` runs on
    embedded, for a field argument (B5b) or a scalar one (B5c). On
    `itir_python` it fails the assertion at `foast_to_past.py:115-117`, which
    compares `out` with the return type. Inside a definition, applying it to a
    field is already a `DSLError` (B5a). So the defect is the direct call's
    missing `out` check, not lifting as such;
  - integer `/` keeps an `int` static type while embedded and `itir_python`
    compute a float, so `(-7 / 2) * 2` gives `-7` (D1c);
  - `//` and `%` follow Python on embedded and `itir_python` (D2a, D2b);
  - float division by zero gives `inf`/`nan`, integer `//` by zero gives `0`,
    and `int64` overflow wraps (D3a, D3b, D4);
  - `~` with a Python `True` for a 0-d bool field gives `True` on embedded and
    `False` on `itir_python`, and `not field` gives `TypeError` on embedded and
    the negation on `itir_python` (D5, D6b);
  - chained assignment fails with `AssertionError`, local `Field[...]` and
    `gtx.float64` annotations fail with `NameError`, and same-named captures
    fail with `NotImplementedError` on `itir_python` (C1, C2a, C2b, C3);
  - the nested `def` diagnostic is misattributed (B7e).
- **Changed:** a tuple index out of range, positive or negative, is now a
  `DSLError`, no longer an `IndexError`.
- **Still crashing: 10 tests, 6 root causes** (re-run 2026-12-09, issue drafts
  01–06):
  - an unknown attribute of a scalar, of a tuple, or of a named collection
    (4 tests). The lookup uses `getattr` on the type specification, so
    `x.kind` on a scalar also gets through and fails later with a
    `TypeError`;
  - inherited dataclass fields;
  - a path that does not return ("Malformed block statement");
  - an expression statement. A string statement inside an `if` branch fails
    the same way: only top-level strings are removed, by `RemoveDocstrings`;
  - `global` and a keyword-only parameter (2 tests, one AST pass);
  - `field_operator` applied to a non-function (`decorator_on_function`).
- **Found in phase 0:** rebinding or redeclaring a declared name at another
  type is accepted (`x: float64 = a; x = b` with `b: int64`).
- **gtfn and DaCe, from source and the matrix (not executed):**
  - `gtfn` lowers `divides` to `std::divides` (truncating) and `mod` to
    `std::modulus`, and has no `floordiv` entry
    (`program_processors/codegens/gtfn/codegen.py`,
    `itir_to_gtfn_ir.py:236`);
  - DaCe emits Python `//` and `%` into tasklets
    (`runners/dace/lowering/gtir_python_codegen.py:63,73`), and the matrix
    marks negative modulo as an XFAIL on DaCe;
  - the `//` test uses only positive data (`test_math_unary_builtins.py:67`),
    so negative floor division is not tested on any backend.

### 2.3 Its own limits (as stated, and beyond)

Stated by the earlier work:

- no values computed on any GT4Py backend;
- `undefined` tests declared but not checked;
- E4 and E5 not exercised;
- DaCe, GPU and JAX not probed;
- the decisions not reviewed by the team.

Beyond those:

- **Only two dtypes.** The `core` types are `int` and `float`, which map only
  to `int64` and `float64`. The operator table does not cover the other 8
  dtypes GT4Py exports, nor mixed field/scalar operands.
- **Probes are not tests.** The phase-0 probes assert nothing. They are
  evidence of one run.
- **The new user guide is not considered.** It came after the baseline and
  contradicts several decisions (Part 1, §1.6).
- **The backend set has grown.** array-api-strict, torch, `jax_jit` and
  `torch_compile` affect the floating-point and traced-scalar decisions.
- **The checker is "sound only as far as these two suites reach".** That is
  its own wording. Ten of the defects that PurePy's suite found were in the
  checker, not in GT4Py.

### 2.4 Assessment: keep, change, move out, drop

| Element of the earlier design | Verdict | Reason |
|---|---|---|
| Stable rule ids; every rule with ≥1 accepting and ≥1 rejecting test; rule coverage checked by tooling | **Keep** | Independently good; gives "which rule" for every verdict |
| Hand-written verdicts as ground truth; generated tests only for table rows, each row also with a hand-written test | **Keep** | Avoids validating the tables with themselves |
| One table source; document tables generated into marked blocks with a staleness check | **Keep, adapt** | Must emit mdformat-canonical tables; staleness check in pre-commit because of the `*.md` path filter |
| `current`/`proposed` status; a `proposed` test that starts passing is an error | **Keep, rename** | `implemented`/`proposed`; realised as `xfail(strict=True)` in pytest |
| "A crash is never a rejection" | **Keep** | Matches the internal-error/`DSLError` split in `docs/development/next/error-messages.md` |
| `undefined` as a property of an execution (overflow, integer division by zero, negative integer exponent) | **Keep** | A standard notion for array languages; nothing to compare, but the frontend must accept |
| Excluded-by-design versus not-yet-supported | **Keep as an attribute** | Useful to users; but an implementation only has to reject, so it is a catalogue attribute (`disposition`), not a verdict |
| Precise definite-assignment rules (from E2) | **Keep** | Needed for bare declarations whatever PurePy does |
| Literal exactness bound \|n\| ≤ 2\*\*53 in a float context | **Keep, re-justify** | "No silent rounding of a literal" stands on its own; the reference adds 2\*\*24 for `float32` (D4) |
| Per-implementation expected-failure lists with a reason | **Change** | In this repository these are feature markers plus the exclusion matrix (backend-specific), and a small deviation table for frontend-wide defects |
| Kind `core` = "valid in PurePy and in GT4Py" | **Drop as a kind** | A profile, not a DSL kind; the DSL has three kinds over a scalar fragment with its own rules |
| Rule names copied from PurePy (`var`, `synth-other`, "unnamed in PurePy"), `origin`, the `purepy` field, `meta.purepy`, the `# purepy:` header | **Move out** | Into the mapping file of the PurePy comparison |
| Chapter §1.2 (soundness, shared rejections, restrictions relative to PurePy) and the three PurePy consistency checks | **Move out** | They are claims about the relationship, not about the DSL |
| Verdict exit statuses 0/1/3/4/5 with 6–7 kept free | **Drop** | Existed to share PurePy's runner; pytest outcomes replace them |
| `reject-syntax`/`reject-type` as separate verdicts | **Change** | One `reject` verdict; the rule says whether it is a syntax or a typing rule |
| Whole-module test unit, `print` scaffold, module-level rules (`core-single-module`, `module`, `import*`, `name-keyword`, reserved PurePy builtin names) | **Drop** | The DSL unit is a decorated definition plus what it captures |
| Decorator-less test files with decorators added by the harness | **Drop** | Existed because PurePy forbids decorators; cases should be real GT4Py code |
| PurePy's single-assignment discipline, no `& \| ^ ~`, no unpacking, no keyword arguments | **Drop from the DSL** | GT4Py accepts these; they define the PurePy profile instead |
| The "core only" narrowing of literal conversion (only a direct operand becomes `float`) | **Drop** | Existed to match Python's `y: float = 1` keeping an `int`; the DSL follows the general literal decision (E3) and records the Python difference in the secondary part |
| `python`, `mypy`, `purepy` adapters and the run over PurePy's suite | **Move out** | Into the secondary checks (§3.7) |
| Reference checker | **Not in the main suite; move to the relationship suite** (Q6) | In the main suite it would duplicate the frontend's typing, and attribution is better checked on the frontend's own diagnostics. Re-scoped to the PurePy profile, it stays the executable definition of that profile and keeps the 896-test cross-check |
| `baselines/gt4py-frontend.jsonl` | **Drop** | The suite asserts outcomes directly |
| Phase-0 probe scripts | **Replace** | Their claims become cases; the scripts stay as history in `gt4py_knowledge` |

### 2.5 The 221 tests cannot be ported as they are

The table lists the tests that the `core` rejects but the frontend accepts at
`main`. They come from joining the test headers with a baseline recorded at
`main`. Appendix B gives each one its verdict in the DSL, the rule, and
whether `main` implements it. This is the summary.

| Group | Tests | Outcome (Appendix B) |
|---|---|---|
| Module-level items or the test scaffold only (13) | `import_typing`, `import_library`, `import_after_statement`, `import_star`, `module_bare_declaration`, `module_duplicate_function`, `module_function_then_constant`, `module_import_twice`, `reserved_name_constant`, `print_two_arguments`, `assign_module_level`, `class_undecorated`, `class_without_fields` | Dropped from the corpus: they test the module, not the definition. The definition `f` itself is accepted |
| Definition cases found among the module-level ones (3) | `name_soft_keyword` (a capture named `case`), `promotion_scaffold_argument` (a Python `int` for a float parameter), `class_duplicate_field` (a named collection) | Kept. `accept`; the host value needs literal typing (decision 1) and is not implemented |
| PurePy's binding discipline (9) | `assign_twice`, `assign_undeclared`, `assign_parameter`, `def_local_redeclared`, `def_local_shadows_parameter`, `def_declared_in_both_branches`, `assign_declared_in_other_branch`, `unpacking_assignment`, `reserved_name_parameter` | 7 `accept`, implemented; `assign_parameter` and `def_local_shadows_parameter` `reject` since the third round (a Python number returned or declared) |
| GT4Py constructs PurePy lacks (7) | `bitwise_and`, `bitwise_invert`, `binop_bitwise_or`, `call_keyword_argument`, `class_frozen`, `type_string_annotation`, `module_type_alias` | All `accept`, implemented at decoration. `~` with a Python `bool` argument gives backend-dependent values (C6). They move to the PurePy differences table |
| Needed a DSL decision (5) | `pow_variable_exponent`, `binop_pow_float_exponent`, `seq_unreachable`, `def_unannotated_return`, `stmt_docstring_not_first` | Decided by the author (Appendix B): reject `pow_variable_exponent` and `seq_unreachable`; accept `binop_pow_float_exponent`, `def_unannotated_return` and `stmt_docstring_not_first`. `seq_unreachable` and `def_unannotated_return` are still listed for the team to ratify |
| Likely frontend laxness (3) | `default_argument`, `parameter_varargs` (C12), `type_str` | `reject`, not implemented; known deviations with an issue |

The other 181 tests (those not listed above) mostly carry over. Each needs a
header rewritten to the DSL's rule ids, explicit decorators, and explicit
expected values in place of the `print` scaffold. With the 27 kept from the
table, 208 cases come over (221 minus the 13 dropped).
Phase 1 placed them by construct instead (Appendix C): 195 of the 221 have a
case, 18 are dropped, and 8 wait for phase 2 or the `lit-host-value` value
tests.

______________________________________________________________________

## Part 3. Plan

### Conclusions

1. **The reference.** It is a set of MyST pages under
   `docs/user/next/reference/`, published as a "Language reference" section of
   the GT4Py Next documentation, with one TOML table source in the same
   directory. It defines the three existing kinds (`field_operator`,
   `scan_operator`, `program`) over a scalar fragment, entirely in its own
   terms: its own grammar over Python's concrete syntax, its own rule ids and
   judgements, three verdicts (`accept`, `reject`, `undefined`), and its own
   semantics. It mentions neither PurePy nor any other language normatively.
2. **The compatibility decisions are DSL rules, each with a status.** Of the
   decisions taken earlier, only scalar-only `if` is implemented, and the
   undefined-operation rules hold trivially. Integer `//` and `%` are
   implemented in the frontend, embedded NumPy and `roundtrip`, but not in
   `gtfn`, and DaCe's `%` does not conform. Literal typing, integer `/`
   returning `float64`, `and`/`or`, bare declarations and source-order IEEE
   arithmetic are not implemented. Of the six explicit conflict-register
   resolutions, four are not implemented (C2, C5, C6, C18) and two are partly
   implemented (C9 reductions, C14 NaN in `maximum`/`minimum`) (§3.4.1).
3. **The suite.** A corpus of case modules (real GT4Py code with a short
   header) lives under `tests/next_tests/reference_cases/`, with a thin harness:
   - backend-free verdict tests under `unit_tests/ffront_tests/`;
   - value tests under `integration_tests/feature_tests/ffront_tests/` through
     `exec_alloc_descriptor`;
   - table-driven tests and a consistency test.

   It runs in the existing `test_next` sessions. No new CI workflow is needed
   for the main suite.
4. **Status and deviations.** `proposed` cases are `xfail(strict=True)` with a
   tracking issue. Backend deviations use feature markers and the exclusion
   matrix, turned into declarative strict xfails so that stale entries fail.
   Frontend-wide defects go in a small deviation table, each with an issue.
5. **Rule attribution.** A rejection is tied to a rule through an optional
   `rule` attribute on `DSLError`, rendered as a link to the reference and
   adopted incrementally. The earlier reference checker is not part of the main
   suite. It moves to the relationship suite as the executable definition of
   the PurePy profile (Q6).
6. **The secondary part.** The relationship to Python (per version), the array
   API standard, mypy and PurePy is described in informative pages. Its checks
   (plain Python, mypy, PurePy, PurePy's suite through the GT4Py frontend) live
   in a separate suite with its own nox session, run on a schedule outside the
   required PR checks. It reads the main corpus; the main suite never imports
   it.
7. **Phases.**
   - Phase 0: decisions and ADR.
   - Phase 1: infrastructure and scalar fragment.
   - Phase 2: pointwise field operators.
   - Phase 3: remapping, reductions, scans and programs.
   - Phase 4: values and numerics across backends.
   - Phase 5: the relationship part, which can run in parallel from phase 1.

   Implementing the `proposed` rules is separate work, visible as xfails
   turning into passes.

### 3.1 What the reference defines, and how it stands on its own

- **Unit.** A *definition*: one function decorated with `field_operator`,
  `scan_operator` or `program`, together with the module-level values it
  captures. Module structure (imports, other module items) is Python's concern
  and is not specified.
- **Layers.**
  - A **scalar fragment**: scalar types, literals, expressions, local binding
    (including rebinding, unpacking and bare declarations), `if` and the
    conditional expression, tuples, named collections, and calls between
    definitions.
  - The **field layer** builds on it: dimensions, field types, dimension
    promotion, pointwise application, builtins, `where`, `broadcast`,
    `astype`, remapping, neighbor reductions, and `concat_where` marked
    experimental.
  - Then **scans** and **programs** (domains, `out`, multiple outputs,
    aliasing).

  The scalar fragment is not a separate kind. It is the part of every kind's
  rules that does not involve fields.
- **Concrete syntax.** DSL source is Python source parsed by `ast` on the
  supported Python versions (3.12–3.14, `.python-versions`). The reference
  defines an abstract grammar over that concrete syntax and cites Python's
  lexical grammar and operator precedence normatively. That is the only
  normative dependency on another language; semantics are stated in the
  reference itself. Version-specific syntax is listed in the secondary part.
- **Rules.** Each rule has a stable id in the DSL's own namespace, for example
  `expr-binop-dtype`, `stmt-assign-declared`, `lit-int-context` or
  `if-cond-scalar-bool`. It also has a judgement defined in the reference
  (expression typing, statement checking, definition checking, call checking),
  a category (`syntax` or `typing`) and a status (`implemented` or
  `proposed`). Each rule gets a MyST target such as `(rule-expr-binop-dtype)=`
  so it can be linked from diagnostics.
- **Verdicts.**
  - `accept`: the definition is valid for its kind.
  - `reject`: it is not, and the reference names the rule. An implementation
    must raise a `DSLError` at decoration. Any other exception is a defect.
  - `undefined`: the definition is valid, but an execution reaches an
    operation the reference leaves undefined. Nothing is required of the
    result.

  The excluded-construct catalogue marks each entry `excluded` (by design) or
  `not-yet`. This is documentation for users; both must be rejected.
- **Semantics.** Stated directly, without "as Python" or "as the array API":
  for example "integer `//` rounds the quotient toward negative infinity" and
  "`maximum(x, y)` is NaN if either operand is NaN". Where a rule coincides
  with Python or with the array API standard, the secondary part says so.

### 3.2 Location and format

| What | Where | Format |
|---|---|---|
| Normative reference | `docs/user/next/reference/*.md`, a new "Language reference" `toctree` in `docs/user/next/index.md` | MyST Markdown, **not** executable (no jupytext header), so pages can show rejected and proposed code without failing the required docs build |
| Table source | `docs/user/next/reference/tables.toml` | TOML: operators × operand dtypes × operand kinds → result; builtin signatures; dtypes; excluded constructs (with `ast` node, `disposition`, rule id); rule index (id, judgement, category, status, tracking issue, ADR) |
| Generated tables in the pages | `<!-- generated: name -->` blocks | Written by `scripts/python/dsl_reference.py` (a `typer` CLI like the other `scripts/python` modules, run through `./scripts/run`), in mdformat's canonical table form |
| Examples in the pages | `{literalinclude}` of case modules from `tests/next_tests/reference_cases/` | The examples are then tested by the suite rather than by notebook execution |
| Decision records | `docs/development/ADRs/next/XXXA-…`, `XXXB-…`, `XXXC-…`, `XXXD-…` (drafts; numbered at merge) | One ADR for the reference and suite, one for scalar semantics, one for the conflict-register resolutions (Q7), and one for the constructor of `bool` (D12) |
| Relationship to Python and Python subsets | `docs/user/next/reference/python.md`, `.../purepy.md`, marked "informative" | MyST Markdown |

- **User guide versus reference.** The guide (`docs/user/next/dsl/`) stays
  tutorial and describes implemented behaviour only, linking to reference
  rules. The PR that implements a `proposed` rule flips its status, removes the
  xfail, and updates the guide in the same change, for example
  `field-operators.md:98-99`, `:101-112`, `:190-194`, `:393` and `:396`
  (tracked in `issue-drafts/12-user-guide-statements-to-revise.md`).
- **Why `docs/user/` and not `docs/development/`.** The reference answers
  users' questions ("is this valid, what does it compute"), and the
  diagnostics will link to it.

### 3.3 Structure of the reference

| Page | Content |
|---|---|
| `index.md` | Scope (the unit, the kinds, the layers); conformance and verdicts; statuses; notation; how to read rule ids |
| `syntax.md` | Abstract grammar per kind, over Python's concrete syntax |
| `types.md` (written as `datatypes.md` in phase 1, see the departures in §3.9) | Dtypes (all exported ones), dimensions and their identity (after PR #2899), field types, tuples, named collections, callable types; equality and promotion of dimensions; no implicit dtype conversion |
| `literals.md` | Literal typing, host-boundary values and captured constants |
| `expressions.md` | Operators (generated table), conditional expression, `and`/`or`, calls, attribute access, tuple indexing |
| `statements.md` | Binding, rebinding, declarations, definite assignment, `if`, `return`, reachability |
| `field-operators.md` | Pointwise application, builtins (generated table), `where`, `broadcast`, `astype`, captures |
| `remapping.md` | Shifts, connectivities, neighbor reductions, `concat_where` (experimental) |
| `scan-operators.md` | The current `scan_operator`, kept self-contained so that a scan redesign can replace it |
| `programs.md` | Calls with `out`, domains, multiple outputs, aliasing (C2, C18, C22) |
| `numerics.md` | IEEE 754 per operation in source order; undefined operations; division by zero; reductions (C9); NaN |
| `excluded.md` | Catalogue of excluded constructs (generated), with dispositions |
| `python.md`, `purepy.md` | Informative: the relationship part (§3.7) |

The rule index and the resolved conflict register are kept in `tables.toml`
and rendered on each chapter page. Unresolved conflicts stay out of the
normative pages and are tracked as issues.

### 3.4 The DSL definition: decisions and their status at `main`

#### 3.4.1 Decisions taken in the earlier work, as rules of the DSL

The ADR drafts record these decisions as decided by the author and not yet
reviewed by the maintainers. Rows 1–6 and 8 are in `XXXB` (scalar semantics,
numbered there 1–7, with row 8 as its rule 7), and rows 9–14 are in `XXXC`.

Evidence: **P** = probed again at `main` (decoration, embedded NumPy,
`itir_python`); **S** = source or exclusion-matrix reading at `main`;
**B** = probed at the earlier baseline only (`gtfn`). Other embedded backends
(array-api-strict, CuPy, torch, JAX) and the tracing backends were not probed.

| # | Decision as a DSL rule | Status at `main` | Evidence |
|---|---|---|---|
| 1 | **Literal typing; Python numbers.** A Python number (a literal, `-1` included, a captured number, a name bound to one, `not`'s result) takes the dtype of a typed other operand or of the parameter it is passed to; GT4Py converts an argument before the body sees it. Range and exactness (\|n\| ≤ 2\*\*53 for `float64`, 2\*\*24 for `float32`, D4) are checked; a float with an integer operand is rejected; a builtin without context gives `int64` or `float64`. Where only Python numbers are involved, the DSL follows Python or rejects (third round): a name bound to one is one at every use; operators on known ones are evaluated as Python does; a returned, declared or typed-merged Python number is rejected | **Not implemented.** Integer literals are `int32` if they fit (`type_system/type_translation.py:314-345`). `x + 1` is rejected for `int`, `float`, `int64` fields and `float32` (B3a–B3e). A captured `N: int = 3` is `int32`. A Python `3` for an `int` parameter is rejected by `itir_python` and accepted by embedded, by accident (A7), and neither converts it. Where only Python numbers are involved, embedded and `roundtrip` give different results today (`1.0 / 0.0`, `~True`, a declared or returned `3.0` divided by `0.0`; issue draft 22). The user guide documents the current rule | P, S |
| 2 | **Integer `/` returns `float64`** for every integer operand dtype. Writing it to an integer field is a type error | **Not implemented.** The static type is the integer type (B8a, B8b, D1b). Embedded and `itir_python` compute a float and truncate it on write, so `(-7 / 2) * 2` gives `-7` (D1c). `gtfn` divides integers with `std::divides` and gives `-6` | P; `gtfn`: S + B |
| 3 | **`//` and `%` follow the floor rule:** the quotient is rounded toward −∞, and the remainder has the sign of the divisor. `%` takes integer operands only | **Partly implemented.** Frontend: yes (float `%` rejected, `type_deduction.py:668`). Embedded NumPy and `itir_python`: conform (D2a, D2b). `gtfn`: `//` has no lowering (XFAIL `uses_floordiv`, #1136) and `%` is C++ truncation (XFAIL `uses_negative_modulo`). DaCe: negative `%` is an XFAIL in the matrix and gives the sign of the dividend; negative `//` conforms on DaCe CPU (phase 1, case `numerics/floordiv_values`) | P, S |
| 4 | **`and` and `or` on scalar `bool`**, short-circuit; `not` on scalar `bool`, giving a Python `bool` | **Not implemented** for `and`/`or` (`func_to_foast.py:464`; B1a, B1b; guide `:190-194`). `not` on scalars works (D6a) | P, S |
| 5 | **Bare declaration `x: T`, with definite-assignment checking:** a name is read only where it is assigned on every path. A declared name keeps its type (§3.4.2) | **Not implemented** (`func_to_foast.py:345-351`; B2). Declared-type stability is not implemented either: `main` accepts rebinding and redeclaring a declared name at another type. Related defect: a path that does not return crashes (`AssertionError`) instead of being rejected (issue draft 03) | P |
| 6 | **Floating point.** Each of `+ - * /` on floats is one IEEE 754 operation in source order. Math builtins are specified up to a stated error. Comparing compiled backends within a tolerance is a test policy, not a relaxation of the rule | **Not implemented as a guarantee.** Embedded NumPy evaluates one operator at a time, but nothing tests it bit-exactly. DaCe compiles with `-O3 -march=native` and explicitly without fast-math, but sets no contraction flag (`runners/dace/workflow/common.py:108-130`). `gtfn` sets no floating-point flags of its own and uses the CMake build type (`otf/compilation/build_systems/cmake_lists.py`). Compiler defaults may then contract `a * b + c` into an FMA (GCC for GNU dialects, nvcc's `--fmad=true`; this is from the compilers' documentation, not checked here). `jax_jit` and `torch_compile` may fuse. `cases.verify` uses `np.allclose` defaults everywhere. No error bounds are stated for math builtins | S |
| 7 | **Scalar-only `if`** and conditional expression: the test is a scalar `bool`, and only the selected branch is evaluated. `match` is excluded | **Implemented** in the frontend (`type_deduction.py:375-395, 514-537`) and on embedded and `itir_python` (A2, A3), and on `gtfn` at the baseline. `jax_jit` and `torch_compile` fail when the condition is a traced scalar argument (XFAIL `uses_scalar_in_control_flow`) | P, S; `gtfn`: B |
| 8 | **Undefined operations** of typed operands: integer overflow, integer `//` and `%` by zero, and an integer `**` with a negative exponent. Float division by zero of typed operands gives the IEEE result (`inf`, `nan`); between known Python numbers Python's result applies, and the definition is rejected where Python raises | **Holds**, since undefined requires nothing. Float division by zero gives `inf`/`-inf`/`nan` on embedded, `itir_python` (D3a) and `gtfn` (B). Integer `//` by zero gives `0` on embedded and `itir_python` | P, B |
| 9 | **C2:** each output of a multi-output call is written on its own domain | **Not implemented.** Embedded intersects the output domains (`embedded/operators.py:103-106`) | S |
| 10 | **C5:** `**` follows the array API standard (version 2025.12: `pow`, `array.__pow__`, "Type Promotion Rules"). Mixed integer and floating-point operands are rejected, because the standard leaves that promotion unspecified. A literal or captured Python number takes the type of the other operand, so `x ** 2` with a float `x` is valid and `i ** 2.0` with an integer `i` is not. An integer base with a negative exponent is undefined for a typed exponent and rejected for a known Python number (`i ** -1`, third round); `**` between Python numbers follows rule 1 | **Not implemented.** The result is the base's type (`type_deduction.py:665`) | S |
| 11 | **C6:** `not` applies to scalar `bool` only. `~` applies to bool fields and GT4Py bool scalars, and a Python `bool` argument is converted before `~` sees it. Inside a body, `~` on a Python `bool` (`~True`, `~(not a)`) is rejected (third round) | **Not implemented.** `not field` is accepted at decoration, raises `TypeError` on embedded and negates on `itir_python` (D6b). `~` on a Python `True` passed for a 0-d field gives `True` on embedded and `False` on `itir_python` (D5) | P |
| 12 | **C9:** typed reduction identities (0 for sum; −∞/+∞ for floating `max_over`/`min_over`; integer extrema for integer ones), the sum keeps its input dtype, and NaN propagates | **Partly implemented.** Embedded `neighbor_sum` keeps the dtype since #2988. Lowering seeds `max_over`/`min_over` with finite extrema (`type_info.arithmetic_bounds`, `foast_to_gtir.py:484-491`), not ±∞. NaN propagation is untested | S |
| 13 | **C14:** `maximum` and `minimum` propagate NaN; the rest of C14 is covered by rows 1–3, 6 and 8 | **Partly implemented.** Embedded NumPy and `itir_python` give NaN with a NaN in either operand. `gtfn` lowers to `std::max`/`std::min` (`codegens/gtfn/codegen.py:51`), which by definition return the first operand when the comparison is false, so a NaN second operand is dropped. DaCe emits `max(a, b)` into tasklets (`gtir_python_codegen.py:49`); not checked | P; `gtfn`, DaCe: S |
| 14 | **C18:** a call with `out` has snapshot semantics, in a program and called directly (D26, D27). A call whose `out` is an input read through a shift is rejected until backends implement snapshots | **Not implemented.** The calls to reject are accepted. With `a(I - 1)`, `gtfn` gives wrong results, and DaCe does too in a program; embedded NumPy and `roundtrip` give the snapshot result (issue draft 31). Exchanging two fields is wrong everywhere except on DaCe in a program | P |

The other 16 conflict-register entries (C1, C3, C4, C7, C8, C10–C13, C15–C17,
C19–C22) have only the snapshot's recommended "Interpretation". They are
adopted as starting text for the chapter that covers each, and reviewed there
(Q11). Two have changed since the baseline:

- **C10:** embedded honours the connectivity's `skip_value` (#2994). Iterator
  embedded and DaCe still assume `-1`.
- **C4:** `offset_provider` is optional in `compile()` for Cartesian programs
  (#3028).

The rest were not re-verified.

E4 (undecorated callees) and E5 (lifting scalar functions over fields) are
**not** among the decisions this plan carries into the DSL. By the author's
decision (Q9c, not yet reviewed by the team), they are deferred, and today's
crashes become `DSLError`s on every backend (issue draft 10). Re-checked at `main`:

- **E4.** An undecorated callee is accepted at decoration and runs on
  embedded. On `itir_python` it fails with `EveValueError: Symbols
  {SymbolRef('helper')} not found` (B4).
- **E5 inside a definition.** Applying a scalar-signature operator to a field
  is already a `DSLError` (B5a).
- **E5 in a direct call.** The failing case is calling the operator directly
  with a field `out`, with a field argument (B5b) or a scalar one (B5c). It
  runs on embedded and fails the `out`-type assertion at
  `foast_to_past.py:115-117` on `itir_python`.

#### 3.4.2 The scalar fragment under its own rules

These follow today's implemented behaviour, now stated as rules. Where the
earlier `core` rejected something only because PurePy does, the DSL accepts it:

- **Rebinding.** A name can be bound again (SSA style; probe B7i), and this
  is implemented.
- **Declared names keep their type.** A name introduced by a declaration
  (`x: T` or `x: T = v`) keeps type `T`. A later assignment of another type
  is rejected, and so is a redeclaration with another type. Redeclaring with
  the same type is valid. An undeclared name takes the type of each binding.
  This reconciles decision 5 with rebinding.
  **Proposed, not implemented:** `main` accepts both `x: float64 = a; x = b`
  and `x: float64 = a; x: int64 = b` with `b: int64`.
- **Unpacking** of tuples is valid (B7j), including one starred target
  (`a, *b = t`, which binds `b` to a tuple). Starred targets are implemented on
  purpose (`foast.Starred`) and tested in `test_tuples.py:257`; phase 1
  found this and states them as part of `stmt-unpack`.
- **Bitwise operators.** `&`, `|`, `^` and `~` are valid on bool scalars and
  bool fields (B1c), with `~` restricted by decision 11.
- **Unannotated locals** are valid, including a name bound in both branches
  and used after the `if` (A8).
- **Keyword arguments** in calls to definitions are valid.
- **Named collections** are `NamedTuple`s and dataclasses (frozen or not)
  defined at module level, with no defaults and no custom `__init__`.
- **Annotations** may be strings (resolved) or PEP 695 `type` aliases.
- **Details decided by the author (Q13; not yet reviewed by the team):**

  | Detail | Rule | At `main` |
  |---|---|---|
  | Statements after a `return` | Reject as unreachable | Not implemented (accepted) |
  | A missing return annotation | Deduce the type | Implemented |
  | Parameter defaults and `*args` (C12) | Reject | Not implemented (accepted) |
  | Rebinding or redeclaring a declared name at another type | Reject (above) | Not implemented (accepted) |

- **Details decided by the author in the second round** (section "Decisions",
  second table; not yet reviewed by the team):

  | Detail | Rule | At `main` |
  |---|---|---|
  | Keyword-only parameters | Reject with a `DSLError` saying they are not supported; accepting them is a separate feature | Crash (issue draft 05) |
  | `str` as a parameter type | Reject | Not implemented (accepted) |
  | A string statement anywhere in a body | Accept, without effect | Implemented at the top level of the body; crash inside a branch (issue draft 04) |
  | Chained assignment `a = b = e` | Accept | Crash (issue draft 07) |
  | Fields inherited by a dataclass named collection | Supported, through `dataclasses.fields` | Crash (issue draft 02) |
  | Two definitions capturing different values under the same name | `DSLError` at decoration on every backend, including embedded execution; per-operator captures later | Accepted; embedded runs it; compiled backends raise `NotImplementedError` (issue draft 09) |

- **Details of the third round** (section "Decisions", third table; not yet
  reviewed by the team). The principle is the author's: where only literals
  or Python's builtin types are involved, the DSL follows Python execution or
  rejects. D3 and D5 were put under it by the author, and D9 and D10 decided
  in the fourth round; the other rows are phase 1's application of it,
  confirmed by the author in the fifth round (D11), which also decided the
  row on Python's `int`, `float` and `bool`.

  | Detail | Rule | At `main` |
  |---|---|---|
  | A negated literal `-1` (D5) | The Python number `-1`, which takes its context; `x + -128` is valid for `int8` | `-1` is `int32` |
  | The return annotation as a context (D3, D9) | Not a context, and a returned Python number is not converted to it; it is rejected (`return int32(1)` instead) | Accepted, typed by the annotation |
  | Operators on known Python numbers (D10) | Evaluated as Python evaluates them; rejected where Python raises or gives another kind (`1.0 / 0.0`, `~True`, `2 ** -1`) | Typed per literal; embedded and compiled differ (issue draft 22) |
  | A name bound to a Python number | A Python number at every use (no longer fixed at its first use) | Typed like its literal |
  | A declared name bound to a Python number; a Python number merged with a typed value | Rejected | Accepted |
  | The result of `not` | A Python `bool`: not returned, no `~` | Accepted |
  | `and`/`or` with a Python `bool` operand and a typed one | Valid as a test or an operand of `and`, `or`, `not`; rejected as a value | `and`/`or` rejected (issue draft 15) |
  | Calls of Python's `int`, `float`, `bool` | Rejected, however the callee is reached (`lit-python-type-call`); `float64(2)` instead, and for `bool`, `bool` of `gt4py.next`, which becomes NumPy's `bool` (D12, ADR `XXXD`) | Accepted with literal arguments, typed `int64`, `float64`, `bool` |
  | An integer base with a negative Python-number exponent | Rejected | Accepted |

### 3.5 The conformance suite

#### 3.5.1 Case format

A case is a module in `tests/next_tests/reference_cases/<chapter>/`. Pytest
does not collect it, because the name does not match `test_*.py`. It holds real
GT4Py code with explicit decorators, the shared test dimensions from
`next_tests.integration_tests.cases_utils`, and a comment header:

```python
# rule: expr-floordiv
# expect: accept
# status: implemented
# markers: uses_floordiv, uses_negative_operands
import gt4py.next as gtx
from next_tests.integration_tests.cases_utils import IDim

IField = gtx.Field[gtx.Dims[IDim], gtx.int64]


@gtx.field_operator
def entry(a: IField, b: IField) -> IField:
    return a // b


EXAMPLES = [((-7, 2), -4), ((7, -2), -4), ((-7, -2), 3), ((7, 2), 3)]
```

The header fields:

- `rule` is the reference rule the case accepts or breaks.
- `expect` is `accept`, `reject` or `undefined`.
- `status` is `implemented` or `proposed`; `proposed` requires a
  `tracking: <issue>` field.
- `tracking` is `#<number>` once the issue is filed, and until then the path
  of its draft, `issue-drafts/NN-<name>.md`. The loader checks that the draft
  exists, so filing an issue means replacing the path with its number in the
  case headers, `tables.toml` and the deviation table.
- `markers` adds feature markers for the exclusion matrix and for
  `pytest -m uses_<feature>`.
- `returns` (optional) is the deduced return type, as the frontend prints it
  (`float64`, `tuple[bool, int64]`). The verdict test checks it for accepted
  cases; this is how the literal-typing rules are tested.
- `EXAMPLES` (value cases only) lists inputs and expected outputs, written by
  hand. The harness turns each list of scalars into a 1-D field, so pointwise
  field operators need no wrapper. A definition that also has scalar
  parameters runs once per example, with fields of one point and the scalars
  as NumPy scalars of the parameter's dtype. A definition with an all-scalar
  signature has no value test in phase 1 (see "Phase 1: state on 2026-12-09",
  departures).

`uses_negative_operands` in the example is a new, index-only marker that the
harness would add. It is not an existing marker, and phase 1 did not add it.

#### 3.5.2 Harness

| Module | What it checks | Backends |
|---|---|---|
| `tests/next_tests/reference_cases/__init__.py` | Loader: header parser, `Case` dataclass, import by file path; deviation table | — |
| `tests/next_tests/unit_tests/ffront_tests/test_reference_verdicts.py` | Importing the case (which decorates the definition) gives the expected verdict. `accept`/`undefined`: no exception. `reject`: a `DSLError`, and its `rule` must equal the header's when the frontend sets one. Any other exception fails, because a crash is not a rejection | none |
| `tests/next_tests/integration_tests/feature_tests/ffront_tests/test_reference_values.py` | `EXAMPLES` reproduced on each backend of `exec_alloc_descriptor`. Comparison policy per backend: bit-exact for integer and bool results on all backends, and for floats on embedded NumPy and `roundtrip`; `rtol`/`atol` from the case for compiled and tracing backends | full matrix |
| `tests/next_tests/unit_tests/ffront_tests/test_reference_tables.py` | Table-driven typing: every operator × operand dtype × (scalar, field) combination in `tables.toml` gets the verdict and result type the table gives. In phase 2, builtin signatures too | none |
| `tests/next_tests/unit_tests/test_reference_consistency.py` | Every rule has ≥1 accepting and ≥1 rejecting case (or a stated exemption). Every case names a known rule. `proposed` rules and cases agree. Generated blocks in the pages are up to date. The reference catalogue and `_UNSUPPORTED_FEATURE_HINTS` cover the same `ast` nodes | none |

- **Integration with the existing infrastructure.**
  - Each value case becomes `pytest.param(case, marks=...)`, and the backend
    loop uses the parameters and the exclusion matrix of
    `exec_alloc_descriptor`.
  - The matrix entries must be applied as declarative strict xfails
    (`request.applymarker(pytest.mark.xfail(strict=True, ...))`), not with
    `pytest.xfail()`. Otherwise a stale entry is never noticed (Part 1,
    conclusion 3). Decided by the author (Q10, not yet reviewed by the
    team): the shared fixture is changed, which PR #3082 does (merged on
    2026-12-19).
  - The `test_next` sessions collect the suite, so `internal`/`dace`, CPU/GPU
    and `nomesh`/`atlas` selection all work as they do today.
  - `xdist` grouping follows the existing `--dist loadgroup`.
- **Pre-commit.** A local hook runs `dsl_reference.py check` when
  `docs/user/next/reference/**` or `tests/next_tests/reference_cases/**`
  change. This covers the `*.md` path-filter gap.
- **Size.** Verdict and table tests are backend-free and fast. Value cases are
  few per rule; table-driven value tests (operators × dtypes on every backend)
  are limited to a representative sample, so that `gtfn` and DaCe compile
  times stay bounded.

#### 3.5.3 Rule attribution

- Add an optional per-instance `rule: str | None` to `DSLError`, next to the
  per-class `code`.
- The renderer (`errors/formatting.py`) adds a note such as
  "See: <reference URL>#rule-expr-binop-dtype".
- Update `docs/development/next/error-messages.md` to say that a new
  diagnostic names its reference rule.
- The verdict test checks attribution only where the frontend sets `rule`.
  The consistency test reports which rules the frontend does not attribute yet,
  so coverage can grow PR by PR.
- This also exposes misattributed diagnostics such as B7e (a nested `def`
  reported as a missing annotation).

### 3.6 Proposed behaviour and known deviations

| Situation | Representation | Detected when it changes? |
|---|---|---|
| A rule the reference states but the frontend does not implement (`status: proposed`) | Row and case carry `status = "proposed"` and a `tracking` issue. The case gets `pytest.mark.xfail(strict=True, reason="proposed: <issue>")` on all paths | Yes: once implemented, the case passes and strict xfail fails it, so the status must be flipped |
| A backend that does not conform to an implemented rule (`gtfn` `//`, negative `%`; DaCe negative `%`; traced scalars in `if`) | Existing feature markers plus `BACKEND_SKIP_TEST_MATRIX` (ADR 15), applied as `request.applymarker(pytest.mark.xfail(strict=True, ...))` instead of `pytest.xfail()`, by the shared fixture (Q10; open PR #3082), or by a reference-specific fixture if #3082 does not merge | Yes; repo-wide once #3082 merges |
| A frontend-wide defect (the crashes of issue drafts 01–08; laxness such as defaults and `*args`) | A deviation table in `reference_cases/__init__.py`: case → issue, applied as strict xfail | Yes |
| An `undefined` execution | `expect: undefined`. Only acceptance is checked; no values are compared | n/a |
| Rendering in the published reference | Rows with `status = "proposed"` are shown in place, with both the current and the proposed behaviour and the issue link (Q2) | n/a |

There is no recorded baseline file: the suite asserts outcomes directly, and
`git log` is the history.

### 3.7 The secondary part: relationship to Python and Python subsets

**Content (informative pages, not normative):**

- **`python.md`, Python and its versions.**
  - Which Python syntax is accepted, per version. The DSL tracks
    `.python-versions`; constructs newer than 3.12 are handled through
    `_NEWER_UNSUPPORTED_FEATURE_HINTS` (t-strings on 3.14).
  - Where DSL semantics agree with Python for scalar code once the decisions
    are implemented: true division, the floor rule, short-circuit
    `and`/`or`, and only the selected branch of an `if` evaluated.
  - Where they differ by design: fixed-width integers with undefined
    overflow; no `int`↔`float` promotion; literal typing, so
    `y: float = 1` is `1.0` in the DSL and `1` in Python; division by zero
    giving IEEE values instead of `ZeroDivisionError`; `~` on bool being
    logical not.
  - What embedded execution means: it runs as Python on arrays, and code it
    happens to accept is not thereby valid.
  - Behaviour under mypy (with `typing_tests/` as the existing check).
- **Array API standard.** How builtins map to array API functions, and which
  reference rules coincide with the standard (`remainder`'s sign, `maximum`'s
  NaN propagation, NEP 50-like weak scalars).
- **`purepy.md`, PurePy and other subsets.**
  - The pinned PurePy version.
  - The **PurePy-compatible profile**: the subset of the scalar fragment that
    is also valid PurePy with the same meaning. It is defined as restrictions
    over the reference's own rule ids: single assignment, every local
    declared, no `& | ^ ~`, no unpacking, no keyword arguments, dataclass
    collections only, and functions in the profile undecorated once E4 is
    decided.
  - A **differences table**: construct, DSL verdict, PurePy verdict, and the
    case that shows it.
  - The three relation properties formerly in the `core` chapter, §1.2,
    restated as claims about the profile.
  - The earlier comparison (`KN:..._purepy-compatibility.md`), updated.

**Checks:**

- **R1, Python.** For every scalar value case not listed as a Python
  difference, plain Python on the undecorated function gives `EXAMPLES`.
- **R2, mypy.** The profile's cases, with decorators stripped, are mypy-clean.
- **R3, PurePy profile.** Every case in the profile, with decorators and
  GT4Py imports stripped, is accepted by `purepy --check` and prints the same
  values as Python. Every row of the differences table gets the PurePy verdict
  it states.
- **R4, PurePy's own suite (informational).** PurePy's conformance tests are
  run through the GT4Py frontend, with every function decorated, like the
  earlier `gt4py_worker.py`. The report lists which PurePy programs the DSL
  accepts and which crash. It does not gate anything.
- **R5, the profile checker.** The earlier reference checker, re-scoped to the
  PurePy profile and keyed on the reference's rule ids, does two things. It
  computes profile membership for the cases, which the mapping file then only
  confirms. Over PurePy's own suite, it must accept nothing that PurePy
  rejects.

**Where the checks live and how they run:**

- `tests/next_relationship_tests/`, a separate suite. `test_next` does not
  collect it, because the session runs `tests/next_tests` only.
- A mapping file `purepy.toml` (case id → profile membership, PurePy verdict)
  lives there. The main corpus is read-only input, and nothing in
  `tests/next_tests` imports from this suite.
- A nox session `test_next_relationship` installs `purepy` from the pinned
  release wheel by URL and sha256. The package named `purepy` on PyPI is
  unrelated, so it must never be added to a dependency group by name.
- The session runs in `daily-ci.yml` or by manual dispatch. It is not a
  required PR check.
- A `requires_purepy` probe in `tests/conftest.py` makes a plain local
  `pytest` skip R3 and R4 when `purepy` is missing.

### 3.8 What moves where

| From the earlier work | To |
|---|---|
| Plan, decisions, E1–E6 | ADR(s) in `docs/development/ADRs/next/`; normative content into `docs/user/next/reference/` |
| `..._core.md` grammar and rules | `syntax.md`, `literals.md`, `expressions.md` and `statements.md`, rewritten with the DSL's own rule ids; the PurePy restrictions become the profile in `purepy.md` |
| `core.toml` | `docs/user/next/reference/tables.toml` without `origin`/`purepy`/`meta.purepy`, extended to all dtypes and to field operands; PurePy data goes to `tests/next_relationship_tests/purepy.toml` |
| `tests/core/*.py` (221) | Cases in `tests/next_tests/reference_cases/`, placed by construct and offence (Appendices B and C): 195 of the 221 have a case, 18 are dropped, 7 wait for phase 2, and 1 for the `lit-host-value` value tests. The 13 module- or scaffold-only tests of Appendix B can serve the PurePy profile in the relationship suite |
| `consistency.py`, `spec.py` | `test_reference_consistency.py` and `scripts/python/dsl_reference.py` |
| `checker.py` and the checker adapter | `tests/next_relationship_tests/`, re-scoped to the PurePy profile over the DSL's rule ids (R5, Q6) |
| `adapters.py`: python, mypy, purepy, purepy-suite | `tests/next_relationship_tests/` (R1–R4) |
| `adapters.py`: gt4py-frontend, `gt4py_worker.py` | Replaced by `test_reference_verdicts.py`; the worker's "decorate everything" mode survives only in R4 |
| `expected-failures/gt4py-frontend.txt` | Deviation table, each entry with a new issue |
| `baselines/` | Dropped |
| `..._probes.md`, probe scripts | Stay in `gt4py_knowledge` as history; each claim the reference relies on becomes a case |
| `next-dsl-documentation` C1–C22 | Resolutions as rules in the chapters; open ones as issues |

### 3.9 Phases

| Phase | Work | Exit criterion |
|---|---|---|
| **0. Decisions** | Author decisions recorded ("Decisions", two rounds, both on 2026-12-09). Drafts written on 2026-12-09: ADRs `XXXA` (reference and suite), `XXXB` (scalar semantics) and `XXXC` (conflict-register resolutions); issue drafts `issue-drafts/01`–`12` (8 decoration-time crash root causes, the same-named-capture and E4/E5 lowering failures, the exclusion matrix, the user guide); Appendix B. Remaining: maintainers review the decisions and the open questions, the ADRs get numbers and merge, the issues are filed | ADRs merged; issues filed |
| **1. Infrastructure + scalar fragment** (**done on this branch**, pending review; see below) | `reference/` pages `index`, `syntax`, `types` (scalar part), `literals`, `expressions`, `statements`, `numerics` (scalar part), `excluded`; `tables.toml` for scalar operators over all dtypes; the generator script and pre-commit hook; corpus port; verdict, value, table and consistency tests. `DSLError.rule` follows as a separate change (seventh round) | Rule coverage holds; every `implemented` case passes on the matrix or is a listed deviation; every `proposed` case is a strict xfail; no unlisted crash |
| **2. Pointwise field operators** | Fields, dimensions (after PR #2899), promotion, builtins table, `where`/`broadcast`/`astype`, named collections, captures (aligned with the closure-variable-resolution proposal), calls of a dimension, also through a module (`dims.E2CDim(0)`, accepted at `main`), C3, C5–C7, C13, C19, C21 | As phase 1 for the new rules; table rows and hand-written cases agree |
| **3. Remapping, reductions, scans, programs** | Shifts, connectivities, reductions (C8–C10), `concat_where` (C16), `scan_operator`, programs and domains (C2, C4, C18, C20, C22) | Rule coverage for all three kinds; every C-entry has a rule or an issue |
| **4. Values and numerics** | Comparison policy per backend; bit-exact checks where the reference requires them; the undefined and IEEE cases on each backend; error bounds for math builtins | Each numerics rule has a value case per backend: pass or listed deviation |
| **5. Relationship part** (parallel from phase 1) | `python.md`, `purepy.md`; `tests/next_relationship_tests/`; nox session; scheduled CI | R1–R3 pass; R4 reports |

Implementing each `proposed` rule (literal typing, integer `/`, `and`/`or`,
bare declarations, C2, C5, C6, C9 and C18, `gtfn` `//`/`%`/`/` and NaN in
`maximum`/`minimum`, DaCe `%`) is
separate work. Each such PR flips the rule's status, removes the xfail and
updates the user guide.

#### Phase 1: state on 2026-12-09

**Done** (commits on `next-dsl-reference-plan`, local only):

| Commit | Content |
|---|---|
| `9d4880aad` | Issue drafts 13–20 for the proposed rules and laxness of the scalar fragment; two new crash variants in drafts 01 and 08 |
| `ab6e4ebc6` | `docs/user/next/reference/tables.toml` (50 rules: 32 implemented, 18 proposed; 22 operators; 31 excluded constructs), `tests/next_tests/reference_cases/` (loader, deviation table, 156 cases in 6 chapter subpackages), `test_reference_verdicts.py` |
| `fff1cbb3d` | `test_reference_tables.py`: 3685 rows (18 binary operators over 121 dtype pairs, 4 unary operators, literals) |
| `414a7ebda` | The 8 pages, a "Language reference" toctree in `docs/user/next/index.md`, `scripts/python/dsl_reference.py` (`generate`, `check`) and its pre-commit hook |
| `5f09369fa` | `test_reference_consistency.py` |
| `7ceedbb4d` | `test_reference_values.py`: 12 value cases on the backend matrix |
| `a24981d7c` | 4 more cases, so that every definition case of Appendix B except `promotion_scaffold_argument` has one (160 in all) |
| `c74d4621e`, `1c507f5b7` | This section and "Decisions needed from the author"; the negated-literal question marked open in `literals.md` |
| `1ee9c5630` | The `for` and `try` cases rewritten so that the construct is their only offence (they were rejected through the captured names `range` and `ValueError`); the verdict test checks that hinted constructs get their hint |
| `4d5b9c865` | Issue draft 21 (misleading diagnostics); the `uint64` promotion of `**` corrected in the prose; the agent footer left out of drafts 13–21 until they are filed |

**Results before the third round of decisions** (`main` code unchanged):

- Verdicts: 124 cases pass, 36 are strict xfails. Of these, 29 are proposed:
  `main` rejects 14 of them, accepts 2 with another type, accepts 10 that the
  reference rejects, and crashes on 3. The other 7 are deviations (crashes of
  issue drafts 01, 03, 04, 05 and 08). Each xfail was checked with
  `--runxfail` to fail for its stated reason, and each passing `reject` case
  was checked for the reason of its rejection. Seven misleading messages are
  recorded in issue draft 21; the cases check only that a `DSLError` is
  raised.
- Operator tables: 3225 rows conform, 460 are strict xfails, each as long as
  `main` does exactly what the table records for it (381 literal rows → draft
  13, 71 `**` rows → draft 17, 8 integer `/` rows → draft 14). The recorded
  behaviour at `main` reproduces all 1078 rows probed independently.
- Values: 72 pass and 12 are xfails on the 7 CPU backends of the matrix
  (embedded NumPy and array-api-strict, `roundtrip`, `gtir`, `gtfn`, DaCe and
  DaCe without optimisations); `jax`, `torch` and GPU backends were not
  available. Run directly, outside the matrix, `gtfn` still fails to compile
  `//` and gives `%` the sign of the dividend, like DaCe; DaCe's `//` conforms.
- Docs: the `gt4py.next` site builds with `-W` (notebook execution and
  intersphinx turned off locally).

**Departures from this plan:**

- *All-scalar definitions are verdict-only.* The value harness gives field
  parameters one point per example and passes scalar parameters as NumPy
  scalars; there is no one-column `scan_operator` wrapper. Scalar semantics
  are checked through pointwise field operators, which apply the same
  operators.
- *The earlier tests are ported by construct, not file by file.* Phase 1
  first wrote 160 new cases against the DSL's own rule ids. Every definition
  case of Appendix B (groups B–F) has a case, except
  `promotion_scaffold_argument`, which needs the `lit-host-value` value
  tests. Appendix C then placed the other 181 tests: 129 are covered by
  existing cases (3 of them in verdict only), and 36 became 32 new cases
  (see "Port of the earlier tests" below).
- *`DSLError.rule` is not added* (§3.5.3, "can follow"); no `src/` code changed
  in phase 1. The author decided in the seventh round that it follows as a
  separate change.
- *`types.md` is `datatypes.md`*, and the case subpackage `datatypes`: a
  subpackage named `types` shadows the standard library's `types` module when
  its parent directory is on `sys.path`.
- *`syntax.md` is the chapter on definitions* (parameters, annotations, return
  type). It opens with the abstract grammar, written in the eighth round for
  field operators in the scalar fragment; scan operators and programs add to
  it in phase 2.
- *Header and table extensions:* the `returns` header; a `semantics` category
  for the `num-*` rules; `no_accept` and `no_reject` reasons in the rule
  index instead of a separate exemption list; and an `at_main` record per
  operator, so that the table test can tell "not implemented yet" from "changed".
- *The table generator lives in the test package*
  (`tests/next_tests/reference_cases/_tables.py`, standard library only), and
  `scripts/python/dsl_reference.py` loads it by path, because the script runs
  without `gt4py` and the consistency test runs without `typer`.
- *The table test covers scalar operands only*; field operands come with the
  field layer (phase 2).
- *`lit-host-value` has no cases yet*: it needs value tests that pass Python
  numbers for scalar parameters, and those depend on the backend (embedded
  accepts them, `itir_python` rejects them).

**Still open in phase 1:** no decision (see "Phase 1: state at the end of the
tenth round" at the end of this section). The exclusion matrix is still applied imperatively, so the value
tests inherit its blind spot for stale entries until PR #3082 merges.
(It merged on 2026-12-19, and the published branches contain it.)

**Not verified in phase 1:** the values on `jax`, `torch` and GPU backends
(not installed); the docs build with notebook execution and intersphinx (run
with both off, to stay offline); the `nox` sessions and Python 3.13 and 3.14
(only `pytest` on 3.12); the promotion table of `**` against the 2025.12 page
of the array API standard (written from the standard's "Type Promotion
Rules", not re-read for this phase); `mdformat` on this plan and on
`issue-drafts/`, which would escape `[next]` in the draft titles and re-pad
this plan's tables.

**Third round of decisions (2026-12-09).** The author decided that where
only literals or Python's builtin types are involved, the DSL follows Python
execution or rejects ("Decisions", third table). Applied in these commits:

| Commit | Content |
|---|---|
| `d528acb74` | The agent footer removed from issue drafts 01–12, and the note about it from the drafts' index |
| `f509b0af8` | ADR `XXXB` rule 1 rewritten around Python numbers (contexts, evaluation of operators on known numbers, rejection where a number would need a dtype of its own); rules 4 and 7 and the consequences adjusted; ADR `XXXC` rules 2 and 3 (`**` and `~` with Python numbers); issue draft 22; drafts 13 and 17 narrowed |
| `63bb94b74` | Rules `lit-fold` and `lit-no-dtype`; `lit-context`, `lit-default`, `lit-weak-name`, `lit-capture`, `expr-pow`, `expr-not` and the two `num-*` rules reworded; 18 new or renamed cases; 5 reject cases that also returned a bare `1.0`, and 2 accept cases that rebound or declared one, rewritten so that each has one offence; the pages |
| `55733091b` | The decisions, Appendix B and §3.4 of this plan |
| `e2df7156f` | Python's `int`, `float`, `bool` applied to literals give Python numbers (not dtype constructors); `and`/`or` with a Python `bool` and a typed operand are valid only where the truth value is used; 4 cases; a consistency check that no case file matches pytest's `python_files` patterns (`boolop_python_bool_test.py` was collected as a test module) |
| `5abcff01c` | Issue draft 22 with a complete reproducer and `gtfn` results, and a sweep of the code the round breaks; draft 15 and ADR `XXXB` on Python booleans |
| `799bdc38b` | This record, D11, and the separation of the author's decisions from phase 1's application of them |

Results after the third round, `main` code still unchanged (all on HEAD):

- Verdicts: 126 pass, 56 strict xfails (182 cases). The 20 new xfails are all
  proposed: 17 tracked by issue draft 22, 1 each by drafts 13, 15 and 17. Two
  more cases, renamed, changed their verdict and stay xfails
  (`literals/return_unannotated`, `literals/declared_python_number`). Each was
  checked with `--runxfail`: the 15 rejecting cases among these 22 are
  accepted at `main` ("DID NOT RAISE"); of the 7 accepting ones, 6 are
  rejected with "Could not promote" and 1 because `and` is unsupported. The
  new implemented reject `literals/boolop_merged_value` is rejected at `main`
  because `and` is unsupported, not for its own reason.
- Operator tables: unchanged (3226 pass, 460 xfails): their literals all meet
  a typed operand.
- Consistency: 121 pass. Values on the 7 CPU backends: 72 pass, 12 xfails,
  108 skipped, as before. Existing `ffront` unit tests: 329 pass, 2 skipped,
  3 xfails. The whole `next` unit tree: 6367 pass, 166 skipped, 529 xfails,
  0 failures. Collection: 16253 tests, no errors. Docs: build with `-W`.
- Probes (scripts outside the repository): draft 22's seven definitions on
  embedded, `roundtrip` and `gtfn`; embedded agrees with neither in six of
  them, and `roundtrip` and `gtfn` agree with each other except for `2 ** -1`.
  Python numbers passed as arguments are not converted on embedded or
  `roundtrip`. The earlier corpus's `assign_parameter` and
  `def_local_shadows_parameter` were read to confirm Appendix B.
- Breakage at `main` (an `ast` sweep of the field and scan operators in
  `tests/next_tests`, `docs/user/next` and `src/gt4py/next`): three scan
  operators returning `1.0` (tests that expect a type error), one
  `return not` on a field (an xfail expecting an error), and three divisions
  of two literals by zero, two of them in `test_infinity` and `test_nan`,
  which already catch embedded's `ZeroDivisionError`. Nothing in the user
  guide.

Not verified in the third round: DaCe was not probed for draft 22; the
frontend's evaluation of operators on Python numbers does not exist yet, so
the accepting `lit-fold` cases check only the verdict and the result type;
`~True` was checked on CPython 3.12, where it is deprecated (Python 3.16 is
to remove it, which the rule's rejection anticipates); the sweep matches
syntax only, so a name bound to a literal and returned later is not counted.

**Fourth round of decisions (2026-12-09).** The author agreed with phase 1's
recommendations for D1–D10, read as the options the reference had taken
meanwhile ("Decisions", fourth table). They were the
reference's choices already, so no rule changed its statement or status and
no case changed its verdict. Applied in these commits:

| Commit | Content |
|---|---|
| `3f5eb5e49` | The `pending` markers of D1, D2, D4, D6, D7, D9 and D10 removed from `tables.toml`, and "pending decision" from the pages, the catalogue's dispositions (D8) included; ADR `XXXB`: the `float32` bound 2\*\*24 (D4), why a returned Python number is not converted (D9), and the alternative of rejecting every operator on Python numbers no longer pending (D10); issue drafts 13, 18 and 22 |
| `351605b83` | This record, the fourth table of "Decisions", and "Decisions needed" reduced to D11 |
| `40e336819` | ADR `XXXB`: the reason given against converting a returned number corrected (a parameter's annotation types a Python number too); the `float32` bound in §3.4.1 row 1 and §2.4; how the author's agreement was read |

Results on HEAD: verdicts 126 pass and 56 strict xfails; consistency 121
pass; operator tables 3226 pass and 460 xfails; values on the 7 CPU backends
72 pass, 12 xfails, 108 skipped; collection 16253 tests without errors; the
docs build with `-W`; `dsl-reference check` and pre-commit on the changed
pages, table and ADR pass. All unchanged from the third round. The whole unit
tree was not re-run: no case, source file or test module changed.

**Fifth round of decisions (2026-12-10).** The author confirmed D11 and chose
to reject calls of Python's `int`, `float` and `bool` in a definition
("Decisions", fifth table), which opened D12. Applied in these commits:

| Commit | Content |
|---|---|
| `117b99f42` | Rule `lit-python-type-call` (proposed, issue draft 22); 4 reject cases that `main` accepts (`float(2)`, `int(2)`, `bool(1)`, and a captured alias `F = float`) and 1 accept case (`float` as an annotation, with `float64(2)`); `literals/fold_builtin_float` and `literals/return_builtin_float` removed; `lit-constructor` marked pending D12; the definition of a Python number on the pages no longer includes these calls |
| `f9ed87c8d` | ADR `XXXB` rule 1: the calls rejected, an alternative recorded, the breaking change listed; issue draft 22: the rule, the sweep, the code to change; the drafts' index |
| `f41e42f29` | This record, the fifth table of "Decisions", D12 |
| `65ee6966f` | Case `literals/return_bool_literal` (proposed reject of `-> bool: return True`, which `main` accepts), the evidence for D12; `lit-bool` and `lit-default` state that a boolean Python number takes the dtype `bool`; issue draft 22's case list |
| `e9653fc8c` | The results below brought up to date |
| `be0f8983a` | D12's recommendation: make `gtx.bool` NumPy's `bool`, with the checks below |

Probes at `main` (scripts outside the repository): `float(2)`, `int(2)`,
`bool(1)` and a captured alias `F(2)` are accepted; `gtx.float(2)` is
rejected because attribute calls are ("Functions can only be called
directly"); `tuple(...)` is rejected ("Unexpected object 'tuple'"); `float(x)`
on a typed `x` is rejected ("only takes literal arguments"); `astype(x, float)`
and a captured `TWO = float(2)` are accepted. Python's `float` and `float64`
get the same `ConstructorType` from `from_value`, so the rejection has to look
at the callee object.

Results on HEAD: verdicts 127 pass and 59 strict xfails (186 cases); with
`--runxfail`, the 5 new xfails fail with "DID NOT RAISE" and the accept case
passes. Consistency 123 pass; operator tables 3226 pass and 460 xfails;
values on the 7 CPU backends 72 pass, 12 xfails, 108 skipped; the existing
`ffront` unit tests 329 pass, 2 skipped, 3 xfails; collection 16259 tests
without errors; the docs build with `-W`; `dsl-reference check` and
pre-commit on the staged cases, pages, table and ADR pass. The whole unit
tree was not re-run; no source file changed.

Checks for D12's recommendation (probes outside the repository, at `main`):
`from_type_hint(np.bool)` is the `bool` dtype; `np.bool` is accepted as a
scalar annotation, inside `Field[...]`, as the dtype of `astype`, and as a call
in a definition, under the name `bool` (then it passes the literal-argument
check, which goes by name) and through a captured alias; a field operator
computing `x & broadcast(np.bool(True), (IDim,))` gives the same result on
embedded execution and `roundtrip`. `np.bool` and Python's `bool` get the same
`ConstructorType`. In plain Python, `np.bool([])` is an empty array,
`isinstance(True, np.bool)` is `False`, and `np.bool(True) + np.bool(True)` is
`np.True_`. An `ast` search of `tests`, `src`, `docs` and `examples` found no
import of `bool` from `gt4py.next` and one use of `gtx.bool`, as an annotation
(`test_scalar_args.py:47`).

Breakage at `main` (an `ast` sweep of the field, scan and program operators in
`tests/next_tests`, `src/gt4py/next`, `docs/user/next` and `examples`,
including calls through an attribute): three `broadcast` arguments in
integration tests (`float(1.0)` in `test_broadcast.py`, `float(-1)` and
`bool(-1)` in `test_math_unary_builtins.py`), and three unit tests in
`test_foast_to_gtir.py` that test the calls themselves. Nothing in the user
guide or `examples`. A captured alias is not found by a syntactic sweep.

**Sixth round of decisions (2026-12-10).** The author took D12 as
recommended: `gt4py.next.bool` becomes NumPy's `bool` ("Decisions", sixth
table). Applied in these commits:

| Commit | Content |
|---|---|
| `6cce49586` | `lit-constructor`: `bool` of `gt4py.next` is the constructor of `bool`, no longer pending; cases `literals/bool_constructor` (accepted, `return bool(True)`) and `literals/bool_constructor_values` (`x ^ ~bool(True)` is `x`); a feature marker `uses_bool_constructor`, registered in `pyproject.toml`, with an expected failure for it in `EMBEDDED_SKIP_LIST` (`tests/next_tests/definitions.py`); `lit-bool`, `lit-python-type-call` and `type-scalar` updated |
| `edc25fd71` | ADR `XXXD`; ADR `XXXB` (the constructor of `bool`, the breaking change, an example in an alternative) and `XXXA` (references); the ADR index; issue draft 23; draft 22 (the order of the two changes); the drafts' index |
| this commit | This record, the sixth table of "Decisions", "Decisions needed" emptied |

`lit-constructor` stays implemented, as `num-floor` does with `gtfn`'s
`//`: the frontend conforms, and the embedded backends' deviation is an entry
of the exclusion matrix. The rule could not be `proposed`: no verdict differs
at `main`, and a proposed value case is a strict expected failure on every
backend, which `roundtrip` and `gtfn` would pass. These are the first changes
this branch makes to shared test infrastructure (`definitions.py`,
`pyproject.toml`).

Checks: without the matrix entry, `literals/bool_constructor_values` fails on
embedded NumPy and array-api-strict (`[False, True]` for `[True, False]`) and
passes on `roundtrip`, `gtir`, `gtfn`, DaCe and DaCe without optimisations;
`--runxfail` does not disarm the fixture's imperative `pytest.xfail()`, so the
entry was taken out for that run and restored. Issue draft 23's reproducer
prints the same split for embedded, `roundtrip` and `gtfn`.

Results on HEAD: verdicts 129 pass and 59 strict xfails (188 cases);
consistency 123 pass; operator tables 3226 pass and 460 xfails; values on the
7 CPU backends 77 pass, 14 xfails (the 2 new ones on the embedded backends),
117 skipped; the existing `ffront` unit tests 329 pass, 2 skipped, 3 xfails;
the whole `next` unit tree (`-m "not requires_gpu"`) 6372 pass, 166 skipped,
532 xfails, no failures; collection 16277 tests without errors; the docs
build with `-W`; `dsl-reference check` and pre-commit pass.

Not verified in the sixth round: the matrix entry is in
`EMBEDDED_SKIP_LIST`, which the JAX, CuPy, torch, `jax_jit` and
`torch_compile` lists extend, but the deviation was shown only on embedded
NumPy and array-api-strict; once the entries are strict (PR #3082), a backend
among those where the case passes turns the entry into a failure. The effect
of `gtx.bool` being NumPy's `bool` on type checking of client code
(`typing_tests` do not use `gtx.bool`); code outside this repository that
uses `gtx.bool` in plain Python.

**Port of the earlier tests (2026-12-10).** Appendix C places each of the
181 earlier tests outside Appendix B, by construct and offence. Applied in
these commits:

| Commit | Content |
|---|---|
| `f81c042ae` | Appendix C; decisions D13–D15 under "Decisions needed from the author" |
| `56328168c` | Issue draft 24 (a name bound on every path that reaches its use is rejected when another branch returns); string values added to draft 18; `literals/return_tuple_element` added to draft 22; the drafts' index |
| `9e620fd29` | 30 cases; the catalogue entries of `assert`, list comprehensions, `raise`, `yield`, `import`, slices and constants linked to cases, and complex values named in the last; three listed deviations; `expr-name` states Python's scoping and capture at decoration; the known defects on `excluded.md` |
| `922abec8e` | 2 more cases, `statements/if_elif` and `datatypes/param_tuple_singleton`, so that no row of Appendix C rests on a case that does not show its construct; `numerics/selected_branch_ifexp` also marked `uses_scalar_in_control_flow`, like the other value cases with a conditional on a scalar |

What the port found at `main`:

- 3 deviations of implemented rules, now listed:
  - `t.count` on a tuple crashes (already in issue draft 01);
  - a string value, `y = "a"`, is accepted, and `return "a"` gives the return
    type `string` (draft 18);
  - a name bound in the one branch that does not return is rejected
    ("Undeclared symbol"), because only names bound in both branches
    survive an `if` (new draft 24).
- 1 more proposed case of `lit-no-dtype`: `return (x, True)` is accepted as
  `tuple[float64, bool]`.
- 2 crashes on constructs that wait for a decision: an expression statement
  (draft 04, D13) and `return ()` (`AssertionError`, D14). No draft lists
  the second yet, which the exit criterion "no unlisted crash" does not
  allow; it gets one with D14.
- Constructing a named collection, `P(a, a)`, is accepted (it gives a
  `NamedTuple` type). Its 6 earlier tests are deferred to phase 2, with the
  named collections.
- The other 28 new cases conform at `main`. Each rejection was checked to
  come from the case's own offence. A bare `raise` is used, because
  `raise ValueError` is rejected for the captured class instead.

Checks: the 2 new value cases (`numerics/floordiv_float_values` and
`numerics/selected_branch_ifexp`) fail to compile on `gtfn` when run directly
outside the matrix, as the `uses_floordiv` entry expects.

Results on HEAD: verdicts 157 pass and 63 strict xfails (220 cases);
consistency 123 pass; values on the 7 CPU backends 89 pass, 16 xfails (the 2
new ones on `gtfn`), 135 skipped; the docs build with `-W`;
`dsl-reference check` and pre-commit pass; the operator tables 3226 pass
and 460 xfails, unchanged. The `ffront` unit tests and the whole unit tree
were not rerun: no `src/` code changed.

Not verified in the port: the 2 new value cases on `jax`, `torch` and GPU
backends (not installed); the new cases on Python 3.13 and 3.14 (only 3.12
was run), where lazy annotations may change how
`datatypes/annotation_type_parameter` is rejected.

**Seventh round of decisions (2026-12-16).** The author took the
recommendation on D13–D16, on `DSLError.rule` and on the update from `main`
("Decisions", seventh table). Applied in these commits:

| Commit | Content |
|---|---|
| `fe753aa6a` | `main` at `a4b2d1f34` merged into the branch (17 commits; no conflicts) |
| `1e7c1549f` | Every issue draft's reproducer re-run at `a4b2d1f34`: the same behaviour in each. Reproduction lines, 14 line citations that moved (most of them in `type_deduction.py`, by about 100 lines, after #3065) and the quoted message of draft 15 (which had quotes where the message has backticks) updated |
| `57db8032c` | Issue draft 25 (the empty tuple); draft 04 decided, with a call statement as a third variant; ADR `XXXB` rule 5 and draft 24 state D16 |
| `6a9155f7b` | 7 cases; `stmt-no-effect` extended; rule `type-tuple-nonempty`; catalogue entry `Starred`; the pages |
| this commit | This record, the seventh table of "Decisions", Appendix C and the counts |

What the seventh round found at `main`:

- The empty tuple fails in more ways than `return ()`: `e = ()` fails the
  completeness check of type deduction (`AssertionError: 'FOAST' expression
  is not fully typed.`), and `return (x, ())` and `() = ()` are accepted.
  Draft 25 lists all four; three of them are cases.
- An expression statement in a `scan_operator` crashes the same way as in a
  field operator (draft 04).
- After the merge, every result is unchanged: verdicts, consistency, tables,
  values, and the docs build. `uv sync` moved `gridtools-cpp` to 2.4.0.

Results on HEAD: verdicts 159 pass and 68 strict xfails (227 cases);
consistency 125 pass; operator tables 3226 pass and 460 xfails; values on the
7 CPU backends 89 pass, 16 xfails, 135 skipped (no value case changed); the
whole `next` unit tree (`-m "not requires_gpu"`) 6522 pass, 166 skipped,
541 xfails, no failures; collection 16593 tests without errors; the docs
build with `-W`; `dsl-reference check` and pre-commit pass.

The drafts' execution claims were re-run on the backends each draft names
(embedded, `itir_python`, `roundtrip`, `gtfn`), and draft 21's seven
messages were re-checked.

Not verified in the seventh round: the new cases on Python 3.13 and 3.14;
the drafts' claims on DaCe, `jax`, `torch` and GPU backends.

**Probe for the abstract grammar (2026-12-16).** Before writing the grammar,
every Python statement and expression node, every operator, the forms of a
signature and the forms of an assignment target were checked against the
rules and the catalogue in `tables.toml`. The forms that neither covers were
then decorated with `field_operator` at `a4b2d1f34`, on Python 3.12:

| Form | At `main` | Where | Decision |
|---|---|---|---|
| `g(**p)`, `p` a named collection or a tuple | Crash: `TypeError: 'Call.kwargs' must be <class 'str'> (got 'None' …)` | `func_to_foast.py:569` builds the keyword map with the key `None`; the error is raised by `eve/type_validation.py:447` | D17 |
| `g(x=a, **{"y": b})` | Rejected, without a hint: "Unsupported Python syntax: 'ast.Dict'." (the dictionary display, not the `**`) | — | D17 |
| `a, (b, c) = t` | Crash: `AttributeError: 'TupleExpr' object has no attribute 'id'` | `func_to_foast.py:314` | D18 |
| `(*t, t[0])` | Rejected, without a hint: "Unsupported Python syntax: 'ast.Starred'." | — | D19 |
| `[a, b] = t`, `p.x = x`, `p.x: float64 = x`, `t[0] = x` | Rejected: "Can only assign to names." | — | D20 |
| `async def` | Rejected, without a hint: "Unsupported Python syntax: 'ast.AsyncFunctionDef'." | — | D21 |
| `type R = float64` in a body | Rejected, without a hint: "Unsupported Python syntax: 'ast.TypeAlias'." | — | D22 |
| `def f[T](x: float64)` | Accepted; the type parameter is ignored | — | D23 |
| `from math import pi` in a body | Rejected, without a hint: "Unsupported Python syntax: 'ast.ImportFrom'." | — | none: the `import` entry's construct, "`import` inside a definition", covers it; only its `node`, `Import`, leaves it out |

`nonlocal`, `break`, `continue`, `await`, `async for` and `async with` in a
plain top-level `def` are Python `SyntaxError`s, before the frontend sees
them. The rest of the nodes have a rule or an entry. The probe scripts are
not cases, and nothing was committed for these forms besides this record and
the questions. (Corrected in the eighth round: `p.x = x` and `t[0] = x`
already had cases of `stmt-assign` from the port, and `stmt-assign` already
said that the target is a name or a tuple of names; only `[a, b] = t` and
`p.x: float64 = x` had none.)

**Eighth round of decisions (2026-12-16).** The author took the
recommendation on D17–D23 ("Decisions", eighth table). Applied in these
commits:

| Commit | Content |
|---|---|
| `ba0cf5c5d` | The probe above, and D17–D23 put to the author |
| `29954f667` | Issue drafts 26 (`**` call arguments crash), 27 (a tuple target whose element is not a name crashes) and 28 (type parameters are accepted and ignored) |
| `f8488943c` | 10 cases; 6 catalogue entries (`keyword`, `Tuple`, `AsyncFunctionDef`, `TypeAlias`, `TypeVar`, `ImportFrom`) and the `Starred` entry widened; `stmt-assign` states its targets; 4 listed deviations; `datatypes/annotation_type_parameter` rewritten with a module-level `TypeVar` |
| `b5dc3fe80` | A consistency test: every node of Python's abstract syntax, on the Python that runs it, is the node of a catalogue entry or is mapped to a rule, to the catalogue entry whose construct covers it, or to a reason it never occurs in a body |
| `8f612f1f7` | The abstract grammar in `syntax.md` |
| `1c28cf687` | This record, the eighth table of "Decisions", D24 and D25 as first put |
| `56a1237af` | Issue draft 29: a module attribute that is not a number crashes the frontend, or is accepted for a string |
| `eee8f5791` | The grammar's tuple target needs a comma; calls through an attribute rejected, with the case `syntax/excluded_module_attribute_call`; only module attribute reads pending; the reason for rejecting attribute targets corrected |

What the eighth round found at `main`:

- Draft 27 is wider than D18: any element of a tuple target that is not a
  name crashes, `a, p.x = t` and `a, s[0] = t` as well as `a, (b, c) = t` and
  `a, *(b, c) = t`. Outside a tuple, attribute and subscript targets are
  rejected properly. The case `statements/unpack_attribute_target` covers the
  attribute form.
- `datatypes/annotation_type_parameter`, ported from `generic_function`, was
  `def entry[T](x: T) -> T`. After D23 it had two offences, the type
  parameter and the annotation, so it now uses a module-level `TypeVar`; it is
  rejected for the annotation, as before. The `def f[T]` form is the case of
  the `TypeVar` entry.
- A module attribute read in a body, `math.pi`, is accepted when the
  attribute is a number: it is typed like a captured Python number. `main`
  supports module attributes on purpose: the frontend wraps a captured module
  in a `NamespaceProxy` (`type_translation.py:286`). A member of an `Enum`
  class whose base is a dtype, as icon4py writes its constants
  (`class ThermodynamicConsts(ta.wpfloat, enum.Enum)`), is accepted and typed
  with that dtype; an attribute of a plain class is rejected. The reference
  as written rejects all of these: the catalogue entry `Attribute` (D8)
  excludes "attributes of values other than named collections", and
  `expr-attribute` reads only a field of a named collection. So this is
  laxness against an implemented rule, met by nobody until now; it is D24.
- When the module attribute is not a value, the frontend crashes:
  `math.factorial` gives `ValueError: Type <class
  'builtin_function_or_method'> not supported` (`type_translation.py:127`),
  and `math.__name__` gives `AttributeError` (`type_translation.py:303`). A
  string, `string.digits`, is accepted. A captured name bound to the same
  function is rejected properly. Issue draft 29; its cases wait for D24, since
  their rule depends on it.
- Calling through a module attribute, `gtx.float64(2.0)`, is rejected
  ("Functions can only be called directly."). The reference already says so:
  the catalogue entry `Attribute` excludes method calls, `literals.md` says
  that a call through a module attribute is rejected, and the grammar's callee
  is a name. It was first put to the author as D25; it is not a decision, and
  it has a case now.
- In icon4py (`60fdcd33a`, 2026-10-23), the bodies of the 459 field and scan
  operators read an attribute of a module or a class about 1,090 times: mostly
  dimensions (`dims.KDim`, field layer), and scalar constants such as
  `ThermodynamicConsts.tmelt`.
- The reason first given for D20 was incomplete. A named collection may be a
  dataclass that is not frozen (`datatypes/named_collection_mutable_dataclass`
  is accepted), and Python then changes the argument instead of raising.
  `statements.md` now gives the reason as: a definition does not change a
  value.
- Each new rejecting case was checked against a twin without its offence,
  which `main` accepts.

Each production of the grammar has an accepting case: `elif`, a starred
target, keyword arguments, a negative index, `not`, `~`, a string statement, a definition without a return annotation, the
conditional expression, a declaration, and `and`/`or` (proposed).

Results on HEAD: verdicts 166 pass and 72 strict xfails (238 cases);
consistency 126 pass; operator tables 3226 pass and 460 xfails; the docs
build with `-W`; `dsl-reference check` and pre-commit pass. The value tests
and the whole unit tree were not rerun for this round: it added no value case
and changed no `src/` code.

Not verified in the eighth round: the new cases and the node test on Python
3.13 and 3.14 (only 3.12 was run). Python 3.14 adds the nodes `TemplateStr`
and `Interpolation`, which the catalogue and the node test already name.

**Ninth round of decisions (2026-12-16).** The author took the
recommendation on D24 ("Decisions", ninth table). Applied in these commits:

| Commit | Content |
|---|---|
| `0f330dd97` | Issue draft 29 follows D24: a module attribute that is a number stays valid; its cases named |
| `6fd2e858c` | 7 cases; `expr-attribute` admits an attribute of a module or an `Enum` class as a captured value; `def-unit` names values of a dtype among the captured values; the catalogue entry `Attribute` narrowed; `lit-capture` covers a number read from a module; 3 listed deviations (draft 29); the grammar's pending paragraph removed |
| `7d75fba2e` | This record as first written, the ninth table of "Decisions", and a closing of phase 1, withdrawn below |
| `05faba2a4` | Issue draft 30 (captured numbers are not lowered on compiled backends); draft 29 adds plain `Enum` members |
| `ed01d822c` | 4 value cases and 2 more cases; marker `uses_captured_scalar`; the call through a module attribute moved to `expr-call`, pending D25 |
| `76dee922c` | This record, ADR `XXXB` (a number read from a module is a Python number), §3.10, D25 reopened |

D24 also settles what `def-unit` did not say: a captured value of a dtype,
such as `SCALE = float32(0.5)`, keeps its dtype. An `Enum` member whose base
is a dtype is such a value, and `main` already types both that way
(`syntax/def_unit_capture_dtype`, `expressions/attribute_enum_member`). The
class `Enum` itself and a module are not values: `y = Consts` is rejected at
`main` with a type error, and stays rejected.

What the ninth round found at `main`, after the first closing record:

- **Captured numbers are not lowered on compiled backends.** The value cases
  added for D24 fail on `roundtrip`, `gtfn` and DaCe: a captured number or
  value of a dtype gives `Symbols {SymbolRef('SCALE')} not found.`, and a
  number read from a module gives `AssertionError: Unreachable`
  (`foast_to_gtir.py:259`). Only `FrozenNamespace` and `Enum` constants are
  folded into constants (`closure_var_folding.py`), and only they lower; GT4Py's
  own `test_closure_vars.py` tests only those. The same holds at the old base
  `11e41f3b7`, and for a captured name inside a function. `def-unit` and
  `expr-attribute` stay implemented, as `lit-constructor` did for draft 23: the
  three value cases are expected failures on those backends, through the new
  marker `uses_captured_scalar` in the exclusion matrix (issue draft 30). The
  verdict cases of captures, such as `syntax/def_unit_capture`, never ran on a
  backend before; they were checked at decoration only.
- **The edges of D24.** A plain `Enum` member, whose class has no number base,
  is accepted (folded to its value), although Python's `t - Constants.TMELT`
  raises; the reference rejects it, as a value that is neither a Python number
  nor a value of a dtype (`expressions/attribute_enum_plain`, a deviation,
  draft 29). An `IntEnum` member or a `(float, Enum)` member is a Python number;
  `main` types the `IntEnum` member `int32`, as any captured `int`
  (`literals/capture_int_enum`, proposed, draft 13). `Constants.X.value` is
  rejected, as an attribute of a scalar. A chained read, `pkg.mod.attr`, is
  accepted, and `expressions.md` now says so.
- **D25 is a question again.** `main` rejects a call through an attribute only
  when the callee is a function ("Functions can only be called directly.",
  `type_deduction.py:915`); a dimension called through a module, as icon4py's
  `dims.E2CDim(0)`, is accepted (field layer). Since D24 made a module attribute
  a captured value, whether a function read that way can be called is open
  again. `expr-call` is marked "pending decision" with the conservative option,
  rejection, which is `main`'s behaviour; the case moved to
  `expressions/call_module_attribute`.
- The collection count of the seventh round, 16593, was stale: `a6fcf65f6`
  collects 16602 tests. The 19 tests added since then (18 verdict cases and
  the node test) account for the 16621 of the first closing record.

**Phase 1: state at the end of the ninth round (2026-12-16).** The first
closing record (`7d75fba2e`) is withdrawn: it predates draft 30 and D25. The
exit criteria hold on HEAD:

- rule coverage: every rule has the cases its `no_accept` and `no_reject`
  reasons do not excuse (consistency test);
- every `implemented` case passes, or is a deviation listed with its issue
  draft (20 cases, of 11 drafts), or, for values, an expected failure of the
  exclusion matrix with its issue draft (drafts 23 and 30);
- every `proposed` case is a strict xfail;
- no unlisted crash: every crash found in phase 1 is in an issue draft
  (drafts 01–10, 25–27, 29 and 30).

D25 is open ("Decisions needed from the author"); the reference states its
conservative option meanwhile. Phase 1 leaves for the team: the review of
decisions D1–D25 and of the four ADR drafts, filing the issue drafts, the
change that adds `DSLError.rule`, and the items of "Open for the team".

Results on HEAD (`ed01d822c` and this commit): verdicts 174 pass and 77
strict xfails (251 cases); consistency 126 pass; operator tables 3226 pass and
460 xfails; values on the 7 CPU backends 102 pass, 31 xfails, 171 skipped
(the 4 new value cases: 13 pass, 15 xfails, 36 skipped; the 15 xfails are the
3 cases with marker `uses_captured_scalar` on the 5 compiled backends); the
whole `next` unit tree (`-m "not requires_gpu"`) 6538 pass, 166 skipped,
550 xfails, no failures; collection 16691 tests without errors (16621 plus 6
verdict cases and 64 value tests); the docs build with `-W`;
`dsl-reference check` and pre-commit pass.

Not verified: Python 3.13 and 3.14; the `nox` sessions; the values on `jax`,
`torch` and GPU backends; the drafts' claims on DaCe, `jax`, `torch` and GPU
backends; whether `jax`'s JIT backend, which is not installed, also fails on
captured numbers (the marker is not applied to it); whether an issue upstream
already reports draft 30 (GitHub was not searched).

**Tenth round of decisions (2026-12-16).** The author took the recommendation
on D25 ("Decisions", tenth table): a function read as an attribute of a
module, `gtx.float64(2.0)`, is not called; the callee of a call is a name.
Applied in these commits:

| Commit | Content |
|---|---|
| `c0c68470d` | `expr-call` no longer pending: `expressions.md` states the rule and how to call such a function (import it by name); `syntax.md` drops "pending a decision"; the generated tables updated |
| this commit | This record, the tenth table of "Decisions", D25 out of "Decisions needed from the author", calls of a dimension in phase 2 |

The case `expressions/call_module_attribute` keeps its verdict, reject. A
dimension called through a module, icon4py's `dims.E2CDim(0)`, is accepted at
`main`; it is left to the field layer, and the phase 2 row of the table of
phases now names it.

**Phase 1: state at the end of the tenth round (2026-12-16).** The exit
criteria hold on HEAD as at the end of the ninth round:

- rule coverage: every rule has the cases its `no_accept` and `no_reject`
  reasons do not excuse (consistency test);
- every `implemented` case passes, or is a deviation listed with its issue
  draft (20 cases, of 11 drafts), or, for values, an expected failure of the
  exclusion matrix with its issue draft (drafts 23 and 30);
- every `proposed` case is a strict xfail;
- no unlisted crash: every crash found in phase 1 is in an issue draft
  (drafts 01–10, 25–27, 29 and 30).

No decision is open: no rule and no catalogue entry of `tables.toml` carries
`pending`, and no page says "pending decision" except `index.md`, which
defines the marker. Phase 1 leaves for the team: the review of decisions
D1–D25 and of the four ADR drafts, filing the issue drafts, the change that
adds `DSLError.rule`, and the items of "Open for the team".

Results on HEAD (`c0c68470d` and this commit), unchanged from the ninth
round: verdicts 174 pass and 77 strict xfails (251 cases); consistency 126
pass; operator tables 3226 pass and 460 xfails; values on the 7 CPU backends
102 pass, 31 xfails, 171 skipped; the whole `next` unit tree
(`-m "not requires_gpu"`) 6538 pass, 166 skipped, 550 xfails, no failures;
collection 16691 tests without errors; the docs build with `-W`;
`dsl-reference check` and pre-commit pass.

Not verified: Python 3.13 and 3.14; the `nox` sessions; the values on `jax`,
`torch` and GPU backends; the expected failures of `uses_captured_scalar` on
`gtfn_gpu` and `dace_gpu`, which share the exclusion lists of their CPU
counterparts and are strict: if either backend lowers a captured number, the
GPU CI fails there; whether `jax`'s JIT backend, which is not installed, also
fails on captured numbers (the marker is not applied to it); whether an issue
upstream already reports draft 30 (GitHub was not searched).

*Correction (2026-12-24):* the expected failures of the exclusion matrix,
those of `uses_captured_scalar` among them, were not strict on the branch of
these records, where the fixture ended the test before its body ran. With the
matrix off, all marked cases failed on the CPU backends. They are strict on
the published branches, which contain PR #3082.

**Eleventh round of decisions (2026-12-24).** The author took the
recommendations on D26 and D27 ("Decisions", eleventh table): calls whose
`out` is also an input. ADR `XXXC` rule 6 states them, with a table of what
the backends do today, and issue draft 31 records the shifted case. The
exchange of two fields is a defect that the definition of GTIR already has a
draft for (`issue-drafts/README.md`). The rules and their cases belong to the
chapter on programs (phase 3).

The same day, the work was divided into the six branches named at the top and
moved to the shared infrastructure. The suite changed in form, not in its
verdicts:

- `scripts/python/dsl_reference.py` became `reference_suite.py`, which finds
  every suite; its command is `./scripts/run reference-suite check`.
- The deviation table moved from Python to
  `tests/next_tests/reference_cases/deviations.toml`.
- A `proposed` case states its symptoms today in a `# symptoms:` header, and
  fails if it fails for another reason.
- `tracking` names a draft as `draft:13-literal-typing`, not by its path.

### 3.10 Interactions with other work

- **PR #2899** (a concrete `Dimension` is a class; its ADR is now `0031`, since `main` has a `0030`) changes dimension
  identity (C15). Write `types.md` against it.
- **Scan redesigns** (#3066, #3067, and the scan-redesign notes in
  `gt4py_knowledge`) replace the scan chapter; that is why it is
  self-contained.
- **The boundary-condition syntax proposal** (`if`/`match` over domain
  conditions) conflicts with decision 7; scalar-only `if` stays until a
  separate decision.
- **Dtype-generic fields** interacts with literal typing (decision 1).
- **#3041** (MLX arrays in embedded) adds another embedded backend that the
  comparison policy has to cover.
- **Captures.** Phase 2 aligns captures with the closure-variable-resolution
  proposal. The scalar fragment already fixes which captured values exist
  (`def-unit`, ninth round: definitions, Python numbers and booleans, values
  of a dtype, and those read as attributes of a module or an `Enum` class) and
  how they are typed (`lit-capture`, `expr-attribute`). That proposal, or the
  fix of issue draft 30 (captured numbers are not lowered on compiled
  backends), should keep these rules or change them explicitly.

______________________________________________________________________

## Appendix A: method and evidence

All runs used CPython 3.12.13 and GT4Py `1.2.6.post21+11e41f3b7` from this
worktree (`uv sync`), under `nice`, with at most 4 jobs. Nothing was written to
the `gt4py_knowledge` checkout; copies were run from a scratch directory.

1. **Probes.** `KN:next-dsl-formal-specification/gt4py_probes.py` was run
   without `--gtfn`: 54 probes, each at decoration, on embedded NumPy and on
   `gtx.itir_python`. All 54 outcomes equal the published record.
2. **Phase-1 suite.** `python -m gt4py_conformance --gt4py-python ... --mypy ...`
   was run from a copy of `conformance/`:
   - consistency: 0 problems;
   - checker: 221 pass;
   - python: 63 pass;
   - mypy: 69 pass;
   - gt4py-frontend: 69 pass, 10 expected failures, and 2 "failures" that are
     the two index-out-of-range tests now rejected properly.

   A baseline recorded at `main` gives 89 accept, 122 reject and 10 crash.
   Joining it with the headers gives the 40 tests of §2.5. PurePy was not
   installed or run.
3. **New probes for C14 and C18**, on embedded NumPy and `itir_python`:
   - `maximum` and `minimum` with NaN as the first operand, the second, or
     both give NaN in every case;
   - a program `shifted(a, out=a, domain={I: (1, 5)})` with
     `shifted(a) = a(I - 1)` and `a = arange(5)` is accepted and gives
     `[0, 0, 1, 2, 3]` (snapshot) on both paths. A forward shift cannot tell
     snapshot from in-place evaluation, so a backward shift was used.
4. **Exclusion-matrix behaviour.** A small pytest module with
   `xfail_strict=true` was run:
   - a fixture calling `pytest.xfail()` on a marked test reports `xfailed`
     without running the body, so the body's side effect never happens;
   - a fixture calling `request.applymarker(pytest.mark.xfail(strict=True))`
     runs the body: a passing body reports `XPASS(strict)` and fails, and a
     failing one reports `xfailed`;
   - a test with a declarative `xfail(strict=True)` mark that passes reports
     `XPASS(strict)` and fails.

   In phase 0 the same check was repeated with the real
   `exec_alloc_descriptor`, from a temporary test module outside the
   repository. A test marked `checks_specific_error`, whose body passes and
   writes a file, reports `XFAIL` on embedded NumPy, and the file is not
   written. On `roundtrip` it passes.
5. **Phase 0 re-checks (2026-12-09)**, each a small standalone script run
   at decoration, on embedded NumPy and on `gtx.itir_python`:
   - The 10 crash reproducers of the earlier tests all still crash, at the
     locations in issue drafts 01–06.
   - Chained assignment and annotated locals still crash (drafts 07, 08).
   - Same-named captures still raise `NotImplementedError` on `itir_python`
     (draft 09).
   - E4 and B5b/B5c still fail on `itir_python` as recorded, and B5a is still
     a `DSLError` (draft 10).
   - New variants:
     - `x.kind` on a scalar (draft 01);
     - a string statement in a branch (draft 04);
     - a declared name rebound or redeclared at another type, which is
       accepted;
     - a Python `int` for a `float64` parameter, which is accepted by
       embedded and rejected by `itir_python` with "Invalid call".
   - In draft 12, the rows under "Statements that change" and the integer `/`
     and `**` rows were confirmed with small definitions. The other rows rest
     on items 1 and 3 or on reading the source.
6. **Not run:** `gtfn`, DaCe, GPU, the tracing backends, PurePy, and the
   GT4Py test suite. Statements about them come from source and from
   `tests/next_tests/definitions.py`, as marked in §3.4.1.

______________________________________________________________________

## Appendix B: the 40 cases of §2.5, re-adjudicated

These are verdicts in the standalone DSL, decided by the author on 2026-12-09
and not yet reviewed by the team. Rule ids are provisional; phase 1 fixed the
final names in `docs/user/next/reference/tables.toml`. Renamed or merged:
`capture-value` is `expr-name` (with `def-unit`), `def-param-name` is part of
`def-param-annotation`, `expr-bitwise-bool` and `expr-invert` are
`expr-bitwise`, `call-keyword` is `expr-call`, `if-branch-types` is part of
`stmt-if`, and `stmt-string` is `stmt-no-effect`.

Columns:

- **Verdict** is the verdict in the DSL.
- **At `main`** is what the frontend does today, and what execution does
  where values matter.
- **Implemented** says whether `main` conforms to the verdict.

All 40 are accepted at decoration on `main`.

**A. Module-level items or the test scaffold only (13): dropped from the
corpus.** The DSL's unit is the decorated definition plus what it captures
(`def-unit`), and module structure is Python's concern. In each of these, the
definition `f` itself is accepted, which `main` implements.

| Test | What it does at module level |
|---|---|
| `import_typing` | `from typing import Callable`, unused |
| `import_library` | `import math`, unused |
| `import_after_statement` | an import after the definition |
| `import_star` | `from dataclasses import *` |
| `module_bare_declaration` | `X: float` then `X = 2.0`, unused |
| `module_duplicate_function` | `f` defined twice; the last one is decorated |
| `module_function_then_constant` | `f: float = 2.0` after `def f`; no definition remains |
| `module_import_twice` | the same import twice; `f(p: P)` reads `p.x`, which the named-collection cases cover |
| `reserved_name_constant` | a module constant named `tuple`, unused |
| `print_two_arguments` | the `print` scaffold with two arguments |
| `assign_module_level` | `X = 1.0`, unused |
| `class_undecorated` | a plain class, unused |
| `class_without_fields` | an empty dataclass, unused; an empty named collection *used* in a definition is a phase-2 rule |

**B. Definition cases found among the module-level tests (3): kept.**

| Test | Content | Verdict | Rule | At `main` | Implemented |
|---|---|---|---|---|---|
| `name_soft_keyword` | `x * case` with a captured constant named `case` | accept | `capture-value` | accepted | yes |
| `promotion_scaffold_argument` | a Python `1` passed for a `float` parameter | accept; the value is `1.0` | `lit-host-value` (decision 1) | embedded accepts it but does not convert it (the body sees the Python `int`); `roundtrip` and `itir_python` raise `DSLError: Invalid call` | **no** (backend-dependent) |
| `class_duplicate_field` | a dataclass with `x: float` twice; `f` reads `p.x` | accept; the collection has the one field `dataclasses.fields` reports | `type-named-collection` | accepted | yes |

**C. Binding (9): 7 accepted and implemented; 2 rejected since the third round.**

| Test | Content | Verdict | Rule |
|---|---|---|---|
| `assign_twice` | `y: float = x`, then `y = x + x` | accept | `stmt-assign` (same type as declared) |
| `assign_undeclared` | `y = x` | accept | `stmt-assign` (the name takes the binding's type) |
| `assign_parameter` | `x = 1.0` for a `float` parameter `x`, then `return x` (checked against the earlier test's source) | reject (third round): `x` is then a Python number, and a returned Python number is rejected; at `main` accepted, so not implemented. The rebinding alone stays valid (`statements/assign_parameter`) | `lit-no-dtype` (`literals/return_assigned_number`) |
| `def_local_redeclared` | `y: float = x`, then `y: float = x + x` | accept (same type) | `stmt-declare` |
| `def_local_shadows_parameter` | `x: float = 1.0` for a `float` parameter `x`, then `return x` (checked against the earlier test's source) | reject (third round): a declaration does not give a Python number a dtype; at `main` accepted, so not implemented. Declaring a parameter with its own type and a typed value stays valid (`statements/declare_shadows_parameter`) | `lit-no-dtype` (`literals/declared_python_number`) |
| `def_declared_in_both_branches` | `y: float` declared in each branch of an `if` | accept | `stmt-declare`, `if-branch-types` |
| `assign_declared_in_other_branch` | declared in one branch, assigned at the same type in the other | accept | `stmt-declare` |
| `unpacking_assignment` | `a, b = t` | accept | `stmt-unpack` |
| `reserved_name_parameter` | a parameter named `float` of type `int` | accept | `def-param-name` (a parameter may shadow a builtin name) |

The declared-type rule that is not implemented (rebinding or redeclaring at
*another* type) has no test among the 40. Phase 1 adds cases for it.

**D. GT4Py constructs (7): all accepted, implemented at decoration.**

| Test | Content | Verdict | Rule | Values |
|---|---|---|---|---|
| `bitwise_and` | `a & b` on scalar `bool` | accept | `expr-bitwise-bool` | not checked |
| `bitwise_invert` | `~a` on scalar `bool` | accept | `expr-invert` (C6) | not guaranteed for a Python `bool` argument: for a 0-d field, embedded gives `True` and `itir_python` `False` (XXXC rule 3, not implemented) |
| `binop_bitwise_or` | `a \| b` on scalar `bool` | accept | `expr-bitwise-bool` | not checked |
| `call_keyword_argument` | `g(y=a, x=1.0)` with `g` a field operator | accept | `call-keyword` | — |
| `class_frozen` | a frozen dataclass parameter | accept | `type-named-collection` | — |
| `type_string_annotation` | `x: "float"` | accept | `type-annotation` (strings are resolved) | — |
| `module_type_alias` | `type F = float` used as an annotation | accept | `type-annotation` | — |

**E. Laxness (3): rejected, not implemented.** These are known deviations, each
needing an issue when its rule is written (phase 1).

| Test | Content | Verdict | Rule | At `main` |
|---|---|---|---|---|
| `default_argument` | `x: float = 1.0` as a parameter | reject | `def-param-kind` (C12) | accepted |
| `parameter_varargs` | `*x: float` | reject | `def-param-kind` (C12) | accepted |
| `type_str` | a parameter `s: str` | reject | `type-param` (`str` is not a parameter type) | accepted. `str` maps to `ScalarKind.STRING` (`type_system/type_translation.py:55`), which exists for string constants in type constructors (`foast_to_gtir.py:507-517`). Decided: `str` is not a parameter type (Decisions, second table, item 2) |

**F. Cases that needed a decision (5): decided by the author.** The decisions
are those of section "Decisions"; `seq_unreachable` and
`def_unannotated_return` are still listed for the team to ratify.

| Test | Content | Verdict | Rule | At `main` | Implemented |
|---|---|---|---|---|---|
| `pow_variable_exponent` | `x ** n`, `x: float`, `n: int` | reject (mixed integer and floating-point operands; the array API standard leaves their promotion unspecified) | `expr-pow` (C5, XXXC rule 2) | accepted, with the base's type | no |
| `binop_pow_float_exponent` | `x ** y`, both `float` | accept | `expr-pow` | accepted, type `float64` | yes |
| `seq_unreachable` | a declaration after `return` | reject | `stmt-reachable` (Q13) | accepted | no |
| `def_unannotated_return` | no return annotation | accept; the return type is deduced | `def-return` (Q13) | accepted | yes |
| `stmt_docstring_not_first` | a string statement after the first statement of the body | accept: a string statement has no effect anywhere in a body | `stmt-string` | accepted at the top level of the body (`RemoveDocstrings` removes it); a string statement inside a branch crashes (issue draft 04) | partly |

On `stmt_docstring_not_first`, the decision follows what phase 0 found:
`main` removes every top-level string statement on purpose. Accepting string
statements everywhere breaks no code and agrees with Python. Removing them
inside branches too fixes the crash of issue draft 04.

______________________________________________________________________

## Appendix C: the other 181 tests of the earlier work, ported

The earlier work has 221 tests (`KN:next-dsl-formal-specification/conformance/tests/core/`).
Appendix B places 40 of them. This appendix places the other 181. Only 3 test
names match a case name, so each test is matched by construct and offence, not
by name. The verdicts come from `tables.toml` and the six rounds of decisions,
not from the earlier headers. Many earlier `accept` tests return a bare literal
or call `float(...)`, which the reference now rejects; such a test counts as
covered by the cases of the rule it exercised, plus the `literals/` case that
rejects the literal. Three rows are covered in verdict only, and say
so.

| Disposition | Tests | Cases |
|---|---|---|
| Covered by an existing case | 129 | — |
| Ported as a new case | 40 | 36 |
| Deferred to phase 2 | 7 | — |
| Dropped: a Python error, or outside the definition | 5 | — |
| **Total** | **181** | |

With Appendix B, 195 of the 221 tests have a case in the corpus. Of the other 26:

- 18 are dropped (13 in Appendix B, 5 here);
- 7 are deferred to phase 2;
- `promotion_scaffold_argument` waits for the `lit-host-value` value tests.

**Ported as new cases.** *At `main`* is what the frontend does at the branch's base.

| Case | Earlier tests | Rule | Verdict | Status | At `main` |
|---|---|---|---|---|---|
| `syntax/excluded_assert` | `assert_statement` | `syntax-excluded` | reject | implemented | rejected with the hint |
| `syntax/excluded_list_comprehension` | `expr_comprehension` | `syntax-excluded` | reject | implemented | rejected with the hint |
| `syntax/excluded_raise` | `raise_statement` | `syntax-excluded` | reject | implemented | rejected with the hint (a bare `raise`: `raise ValueError` is rejected for the captured class instead) |
| `syntax/excluded_yield` | `expr_yield` | `syntax-excluded` | reject | implemented | rejected |
| `syntax/excluded_import` | `import_inside_function` | `syntax-excluded` | reject | implemented | rejected |
| `syntax/excluded_slice` | `slicing` | `syntax-excluded` | reject | implemented | rejected |
| `syntax/excluded_none` | `expr_none` | `syntax-excluded` | reject | implemented | rejected |
| `syntax/excluded_complex_literal` | `complex_literal` | `syntax-excluded` | reject | implemented | rejected ("Constants of type complex are not permitted"); the catalogue entry of `Constant` now names complex values |
| `syntax/excluded_string_value` | `expr_string` | `syntax-excluded` | reject | implemented; deviation, draft 18 | accepted: `y = "a"` binds a string, and `return "a"` returns type `string` |
| `expressions/attribute_of_tuple` | `attribute_of_tuple` | `expr-attribute` | reject | implemented; deviation, draft 01 | crash (`AttributeError`), already listed in draft 01 |
| `expressions/arith_tuple` | `operands_tuple_concatenation` | `expr-arith` | reject | implemented | rejected |
| `expressions/compare_tuple` | `operands_tuple_equality` | `expr-compare` | reject | implemented | rejected |
| `expressions/call_no_arguments` | `call_no_arguments` | `expr-call` | accept | implemented | accepted |
| `expressions/name_bound_after_returning_branch` | `assign_one_branch_returns` | `expr-name` | accept | implemented; deviation, new draft 24 | rejected ("Undeclared symbol"): only names bound in both branches survive an `if`, even when one branch returns |
| `expressions/name_local_shadows_capture` | `var_local_shadows_function` | `expr-name` | accept | implemented | accepted |
| `expressions/name_read_before_local_binding` | `var_callee_hidden_by_later_local`, `var_local_declared_later` | `expr-name` | reject | implemented | rejected ("Undeclared symbol"), as Python raises `UnboundLocalError` |
| `expressions/name_bound_after_decoration` | `order_forward_reference`, `var_constant_bound_later`, `var_constructor_before_definition` | `expr-name` | reject | implemented | rejected ("Undeclared symbol"): values are captured at decoration |
| `expressions/name_recursive_call` | `order_recursion` | `expr-name` | reject | implemented | rejected ("Undeclared symbol"), for the same reason |
| `datatypes/named_collection_nested` | `attr_nested`, `class_fields` | `type-named-collection` | accept | implemented | accepted |
| `datatypes/tuple_index_negative_out_of_range` | `subscript_negative_out_of_range` | `type-tuple-index` | reject | implemented | rejected |
| `datatypes/index_scalar` | `subscript_non_tuple` | `type-tuple-index` | reject | implemented | rejected |
| `datatypes/param_list` | `type_list` | `type-param` | reject | implemented | rejected |
| `datatypes/param_none` | `type_none` | `type-param` | reject | implemented | rejected |
| `datatypes/param_union` | `type_union` | `type-param` | reject | implemented | rejected |
| `datatypes/param_variadic_tuple` | `type_variadic_tuple` | `type-param` | reject | implemented | rejected |
| `datatypes/param_tuple_singleton` | `tuple_singleton` | `type-param` | accept | implemented | accepted |
| `datatypes/annotation_type_parameter` | `generic_function` | `type-annotation` | reject | implemented | rejected (since the eighth round with a module-level `TypeVar`; the `def f[T]` form is `syntax/excluded_type_parameters`, D23) |
| `statements/assign_attribute_target` | `stmt_attribute_assignment` | `stmt-assign` | reject | implemented | rejected |
| `statements/if_elif` | `if_elif_else` | `stmt-if` | accept | implemented | accepted |
| `literals/return_tuple_element` | `return_value` | `lit-no-dtype` | reject | proposed; draft 22 | accepted, as `tuple[float64, bool]` |
| `numerics/selected_branch_ifexp` | `cond_selected_branch_only` | `num-selected-branch` | accept | implemented | accepted; the values pass on 6 CPU backends, and `gtfn` is listed (`uses_floordiv`: it fails to compile `//`) |
| `numerics/floordiv_float_values` | `binop_floor_div_float_negative` | `num-floor` | accept | implemented | accepted; the values pass on 6 CPU backends, and `gtfn` is listed (`uses_floordiv`: it fails to compile `//`) |
| `statements/expression_statement` | `stmt_expression` | `stmt-no-effect` | reject | implemented; deviation, draft 04 | crash (decision D13) |
| `datatypes/tuple_empty_bound` | `expr_empty_tuple` | `type-tuple-nonempty` | reject | proposed; draft 25 | crash (decision D14) |
| `datatypes/tuple_empty_param` | `type_empty_tuple` | `type-tuple-nonempty` | reject | implemented | rejected (decision D14) |
| `syntax/excluded_starred_argument` | `starred_argument` | `syntax-excluded` | reject | implemented | rejected, without a hint (decision D15) |

**Covered by existing cases.**

| Existing case(s) | Earlier tests |
|---|---|
| `datatypes/annotation_unresolved` | `type_class_used_before_definition`, `type_unknown_name` |
| `datatypes/named_collection_default` | `class_field_default` |
| `datatypes/named_collection_inherited` | `class_inheritance` |
| `datatypes/param_tuple` | `tuple_nested` |
| `datatypes/scalar_dtypes`, `datatypes/param_tuple`, `datatypes/named_collection_dataclass` | `types_in_signature` |
| `datatypes/tuple_index` | `subscript_index`, `subscript_last` |
| `datatypes/tuple_index_negative` | `subscript_negative` |
| `datatypes/tuple_index_out_of_range` | `subscript_out_of_range` |
| `datatypes/tuple_index_variable` | `index_variable` |
| `expressions/arith_bool` | `binop_bool_operands` |
| `expressions/arith_float32` | `unop_minus_plus` |
| `expressions/arith_float32`, `expressions/truediv_float`, `expressions/floordiv_float` | `binop_arith_float` |
| `expressions/attribute_named_collection` | `attr_field` |
| `expressions/attribute_of_scalar` | `attribute_of_float`, `attr_of_scalar` |
| `expressions/attribute_unknown_field` | `attr_unknown_field` |
| `expressions/binop_mixed_kind` | `binop_float_bool`, `promotion_int_plus_float` |
| `expressions/binop_same_dtype`, `expressions/floordiv_int`, `expressions/mod_int` | `binop_arith_int` |
| `expressions/boolop_and` (verdict only: short-circuiting is not checked, since `and` and `or` take scalar operands and all-scalar definitions are verdict-only) | `and_short_circuit` |
| `expressions/boolop_and`, `literals/boolop_merged_value` | `and_bool` |
| `expressions/boolop_int` | `and_operand_type`, `or_operand_type` |
| `expressions/boolop_or` | `or_and_precedence`, `or_bool` |
| `expressions/boolop_or` (verdict only: short-circuiting is not checked, since `and` and `or` take scalar operands and all-scalar definitions are verdict-only) | `or_short_circuit` |
| `expressions/call_argument_count` | `call_arity` |
| `expressions/call_argument_type` | `call_argument_type`, `promotion_argument` |
| `expressions/call_positional` | `call_function` |
| `expressions/compare_bool` | `binop_order_bool`, `bool_equality` |
| `expressions/compare_float` | `binop_compare_float`, `tuple_build` |
| `expressions/compare_mixed` | `promotion_compare` |
| `expressions/compare_values` | `binop_compare_int` |
| `expressions/ifexp` | `cond_float` |
| `expressions/ifexp`, `literals/ifexp_python_branches` | `cond_nested` |
| `expressions/ifexp_branch_types` | `cond_branch_types`, `promotion_cond` |
| `expressions/ifexp_test_not_bool` | `cond_test_type` |
| `expressions/mod_float` | `float_modulo` |
| `expressions/name_bound_on_one_path` | `var_declared_in_branch` |
| `expressions/name_capture` | `var_constant` |
| `expressions/name_undefined` | `var_undefined`, `var_undefined_callee` |
| `expressions/not_bool`, `literals/return_not` | `unop_not` |
| `expressions/not_int` | `unop_not_int` |
| `expressions/pow_float_int_literal`, `expressions/pow_float_negative_literal` | `binop_pow_float` |
| `expressions/pow_int` | `binop_pow_int` |
| `expressions/pow_int_negative_literal` | `pow_int_negative_exponent` |
| `expressions/truediv_int` | `binop_true_div_int`, `binop_true_div_int_used` |
| `expressions/unary_minus_bool` | `unop_minus_bool` |
| `literals/call_python_float` | `var_type_name_called` |
| `literals/capture_int` | `var_constant_int` |
| `literals/context_comparison` | `literal_compare_float` |
| `literals/context_float32` | `literal_left_operand` |
| `literals/context_float_with_int` | `promotion_float_literal_int_operand` |
| `literals/context_int64` | `literal_int_operand` |
| `literals/context_int_in_float` | `literal_float_operand` |
| `literals/declared_python_number` | `promotion_literal_bound` |
| `literals/fold_mixed_kinds` | `promotion_literal_expression` |
| `literals/fold_negated_int8` | `literal_negative_operand` |
| `literals/int_in_float_exact` | `literal_exact_limit` |
| `literals/int_in_float_inexact` | `literal_inexact_float` |
| `literals/int_range_inside`, `literals/fold_negated_int8` | `literal_int64_bounds` |
| `literals/int_range_outside` | `literal_out_of_int64` |
| `literals/return_annotated` | `literal_int_only` |
| `numerics/float_division_by_zero` | `undefined_true_div_zero` |
| `numerics/floordiv_values`, `numerics/mod_values` | `binop_floor_mod_negative` |
| `numerics/int_division_by_zero` | `undefined_floor_div_zero`, `undefined_mod_zero` |
| `numerics/int_overflow` | `undefined_int_overflow`, `undefined_pow_overflow` |
| `numerics/int_overflow` (verdict only: `num-undefined` covers the overflow of `-`, but no case negates the minimum) | `undefined_negate_min` |
| `statements/assign_chained` | `chained_assignment` |
| `statements/bare_declaration` | `assign_after_if`, `assign_in_branches`, `declare_then_assign` |
| `statements/bare_declaration`, `statements/assign_rebind` | `assign_possibly_assigned` |
| `statements/bare_declaration_unassigned` | `var_assigned_in_one_branch`, `var_declared_unassigned` |
| `statements/declare` | `seq_statements`, `var_local` |
| `statements/declare` (constructing the named collection: phase 2) | `declare_assign_all_types` |
| `statements/declare`, `datatypes/tuple_index` | `tuple_local` |
| `statements/declare_in_both_branches` | `if_declarations_in_branches` |
| `statements/declare_mismatch` | `declare_assign_type` |
| `statements/declared_rebind_other_type` | `assign_type` |
| `statements/docstring`, `statements/pass_statement` | `def_docstring_and_pass` |
| `statements/if_test_not_bool` | `if_else_test_type`, `if_test_type` |
| `statements/return_in_branches` | `def_all_paths_return`, `if_else_return`, `if_nested`, `if_then_return` |
| `statements/return_missing` | `def_missing_return` |
| `statements/return_no_value` | `return_bare` |
| `syntax/def_param_keyword_only` | `parameter_keyword_only` |
| `syntax/def_param_unannotated` | `def_unannotated_parameter` |
| `syntax/def_params_plain` | `var_param` |
| `syntax/def_return_mismatch` | `promotion_return`, `promotion_tuple_component`, `return_tuple_length`, `return_type`, `tuple_component_type` |
| `syntax/excluded_augassign` | `stmt_augmented_assignment` |
| `syntax/excluded_chained_comparison` | `chained_comparison` |
| `syntax/excluded_del` | `stmt_del` |
| `syntax/excluded_for` | `stmt_for` |
| `syntax/excluded_fstring` | `fstring` |
| `syntax/excluded_global` | `stmt_global` |
| `syntax/excluded_identity` | `expr_in`, `expr_is` |
| `syntax/excluded_lambda` | `expr_lambda` |
| `syntax/excluded_list_display` | `expr_dict`, `expr_list`, `set_display` |
| `syntax/excluded_match` | `match_statement` |
| `syntax/excluded_nested_def` | `stmt_nested_function` |
| `syntax/excluded_python_builtin` | `builtin_len`, `print_in_function`, `round_builtin` |
| `syntax/excluded_try` | `try_statement` |
| `syntax/excluded_walrus` | `expr_walrus` |
| `syntax/excluded_while` | `stmt_while` |

**Deferred to phase 2.**

- Constructing a named collection: `class_printed`, `constr_argument_type`, `constr_arity`, `constr_keyword`, `constr_positional`, `constr_unknown_keyword`.
- Definitions as values (callable types): `first_order_function_as_value`.

The last 4 rows of the table of new cases were first held for decisions
D13–D15, settled in the seventh round.

**Dropped.**

- `class_dataclass_not_imported`: `@dataclass` without its import: Python raises `NameError` at import, before decoration.
- `decorator_on_function`: `field_operator` stacked on another decorator, which is API misuse; its crash is issue draft 06.
- `import_other_module`: a module-level import of another module, which is Python's concern (`def-unit`).
- `syntax_duplicate_parameter`: a duplicate parameter, a Python syntax error.
- `syntax_invalid_python`: invalid Python, a syntax error.

______________________________________________________________________

## Decisions

The author accepted the recommendation of every former open question on
2026-12-09. **These decisions are not yet reviewed by the other
maintainers.** The question ids are kept, so that the "(Qn)" references in the
body still resolve.

| Q | Question | Decision | Reason |
|---|---|---|---|
| Q1 | Where does the normative reference live? | `docs/user/next/reference/`, published with the GT4Py Next docs | Users and diagnostics need a stable URL, and the docs build already gates PRs |
| Q2 | How do `proposed` rules appear in the published reference? | In place, with the current and the proposed behaviour and the issue | A rule read without its pending change misleads in both directions |
| Q3 | What form do tests take? | A corpus of case modules with headers, plus a thin pytest harness | Cases double as reference examples and as input to the relationship checks, and rule coverage becomes mechanical |
| Q4 | Where does the suite go? | Corpus in `tests/next_tests/reference_cases/`; verdict tests in `unit_tests/ffront_tests/`; value tests in `integration_tests/feature_tests/ffront_tests/` | Follows `CODING_GUIDELINES.md` §Testing (backend-free versus matrix) |
| Q5 | How is a rejection tied to a rule? | An optional `rule` attribute on `DSLError`, linked to the reference, adopted incrementally | It tests what users see and gives them a link |
| Q6 | What happens to the reference checker? | It moves to the relationship suite only, re-scoped to the PurePy profile (R5) | In the main suite it would be a second frontend to maintain |
| Q7 | How are the semantic decisions ratified? | Three ADRs: reference and suite (`XXXA`), scalar semantics, rows 1–6 and 8 (`XXXB`), conflict-register resolutions, rows 9–14 (`XXXC`) | Literal typing, integer `/` and the floor rule are one design |
| Q8 | Floating-point source order on compiled backends? | Keep the rule; contraction on compiled and tracing backends is a documented deviation; an opt-in strict mode can come later | This is what "tolerance is a test policy" already assumes |
| Q9 | E4 and E5? | Defer the feature decision; turn today's crashes into `DSLError`s on every backend (issue draft 10) | Lifting deserves its own design, and the crashes are defects either way |
| Q10 | Stale entries in the exclusion matrix? | Apply the matrix as declarative strict xfails in the shared fixture. PR #3082, merged on 2026-12-19, does this; issue draft 11 is not to be filed | The comment in `definitions.py` claims a guarantee that does not hold today |
| Q11 | How much of the conflict register becomes normative now? | The 6 decided entries now (ADR `XXXC`); each of the other 16 with the chapter that covers it | Those 16 are interpretations of a snapshot, and some have changed since |
| Q12 | Where do the relationship checks run? | A separate suite and nox session, scheduled or manual CI, not a required check | Keeps an external, non-PyPI dependency off the PR path |
| Q13 | Details of the scalar fragment | Reject statements after `return`; deduce a missing return annotation; reject defaults and `*args`; reject rebinding or redeclaring a declared name at another type | Keeps today's behaviour where it is coherent, and closes the gaps the reference has to define |

Also accepted with these, from Parts 2 and 3:

- there is no separate `core` kind: the scalar fragment is part of every
  kind's rules;
- rebinding stays legal, and single assignment belongs only to the PurePy
  profile in the informative part;
- the compatibility-motivated decisions of §3.4.1 stay as DSL rules, stated
  without reference to PurePy (ADRs `XXXB`, `XXXC`).

A second round of author decisions, also of 2026-12-09 and also not yet
reviewed by the other maintainers. The numbers are those of the former "Open
for the team" list.

| Item | Question | Decision |
|---|---|---|
| 1 | `x ** n` with a floating-point base and an integer variable exponent | Follow the array API standard (checked against version 2025.12, pages `pow`, `array.__pow__` and "Type Promotion Rules"). The result type comes from the type promotion rules. Those rules define no promotion between an integer and a floating-point type ("mixed-kind promotion is undefined"), so such operands are rejected, under the guiding rule that the DSL accepts only what the standard defines. A literal or a captured Python number takes the type of the other operand, as a Python scalar does in the standard; an `int` literal with a floating-point base is therefore valid, and a `float` literal with an integer base is not. An integer base with a negative integer exponent is undefined ("unspecified and thus implementation-dependent"). `pow_variable_exponent` is therefore `reject` and `binop_pow_float_exponent` is `accept` |
| 6 | Same-named captures | A `DSLError` at decoration now, on every backend including embedded execution, and per-operator captures later |
| 4 | Keyword-only parameters | Reject for now with a `DSLError` saying they are not supported; accepting them is a separate feature request |
| 2 | `str` parameters | Reject `str` as a parameter type; `ScalarKind.STRING` stays only for string constants in type constructors |
| 3 | String statements in a body | Accept them anywhere, as statements without effect. `stmt_docstring_not_first` is therefore `accept` |
| 4 | Chained assignment | Accept |
| 5 | Inherited dataclass fields | Support them through `dataclasses.fields` |
| 7 | Breaking changes | No deprecation period: each change lands directly in one release, with a changelog entry |

A third round of author decisions, also of 2026-12-09 and also not yet
reviewed by the other maintainers. The author's words are in the second
column; the third says how phase 1 applied them. Where the principle allows
both following Python and rejecting, the choice of arm was phase 1's; the
author confirmed it in the fifth round (D11), except for Python's `int`,
`float` and `bool`, whose calls the author chose to reject.

| Item | Author's decision | Applied as |
|---|---|---|
| Principle | For behaviour that cannot be changed in Python execution because builtin types or literals are involved, take the option that agrees with Python execution, or forbid it completely | Where embedded execution runs an operation with no GT4Py or NumPy object among the operands, the DSL follows Python or rejects; where GT4Py code runs (an operator with a typed operand, the call of a definition), GT4Py decides (`lit-context`, `lit-host-value` unchanged) |
| D3 | The return annotation as a context: under the principle | Not a context, since Python ignores it; a returned Python number is rejected (`lit-no-dtype`), and `return int32(1)` is written instead |
| D5 | A negated literal `-1`: under the principle | It is the Python number `-1` and takes its context (`lit-fold`); its range is checked on `-1` |
| `**` | With literals or builtin types: follow Python execution or forbid | `**` between Python numbers is evaluated as Python does, and rejected for `2 ** -1` and `(-8.0) ** 0.5`; an integer base with a negative known exponent (`i ** -1`) is rejected. Typed operands of different widths keep the promotion of the second round |
| Footer | The agent footer is not needed | Removed from all issue drafts |

Further applications of the principle in phase 1 (each a breaking change at
`main`, without a deprecation period; confirmed in the fifth round, D11):

- *Declared types are no longer contexts* (ADR `XXXB` rule 1 named "the
  declared type of the name it is bound to"): `x: float64 = 1.0` is rejected,
  and "`y: float64 = 1` gives `1.0`" is dropped from the ADR's list of
  differences from Python. Python ignores the annotation; following Python
  would make the declaration meaningless, so this rejects.
- *A name bound to a literal is a Python number at every use*, no longer fixed
  at its first use; `y = 1; a + y; b + y` is valid for `a: int32`, `b: int64`.
  First-use fixing typed `y` after its first use while embedded execution kept
  it a Python number.
- *The default `int64`/`float64` applies only to builtins without context*;
  a returned literal (`return 1`) is rejected instead of being `int64`.
- *Operations between known Python numbers* are evaluated as Python does,
  no longer in `int64`/`float64` (decided as D10 in the fourth round). Phase 1
  evaluated Python's `int`, `float` and `bool` applied to them in the same
  way; the fifth round rejects these calls instead.
- *Merging a Python number with a typed value* (`x if c else 0.0`, an `if`
  that binds one on each path, `(not a) and b`) is rejected as a value, and
  valid where only its truth value is used (a test, an operand of `and`, `or`,
  `not`).
- *`not`* gives a Python `bool`, so `return not a` and `~(not a)` are
  rejected; *`~True`* is rejected.
- *`i ** -1` is rejected*, although NumPy, not Python, runs it in embedded
  execution, so it lies outside the zone of the principle as applied; this
  follows the author's answer on `**` ("forbid") and NumPy's error there.

A fourth round of author decisions, also of 2026-12-09 and also not yet
reviewed by the other maintainers: the author agreed with phase 1's
recommendations for D1–D10 (D3 and D5 were settled in the third round).
Phase 1 had argued for no option other than the one the reference took
meanwhile, also on D4, D8 and D9, where it only stated that option; the
agreement is read as adopting it. Except for D10, it is the more conservative
option: it rejects more, and relaxing it later breaks no definition.

| Id | Question | Decision | At `main` |
|---|---|---|---|
| D1 | Are `==` and `!=` valid on `bool` operands? | No (`expr-compare`) | Rejected |
| D2 | Are `&`, `\|`, `^`, `~` and the shifts `<<`, `>>` valid on integers? | No (`expr-bitwise`) | Rejected |
| D4 | The exactness bound of an integer Python number in a `float32` context: 2\*\*24, or 2\*\*53 as for `float64`? | 2\*\*24 (`lit-int-in-float`). NumPy, which runs such an operation in embedded execution, rounds a larger number to `float32` | Rejected for any `int32` literal mixed with `float32` |
| D6 | Are `**kwargs` and positional-only parameters rejected like defaults and `*args`? | Yes (`def-param-kind`) | `**kwargs` accepted; positional-only rejected with a misleading message |
| D7 | Augmented assignment `x += e`: excluded, or valid as `x = x + e`? | Excluded, disposition `not-yet` | Rejected |
| D8 | The dispositions (`excluded` by design, or `not-yet`) of the 31 entries of the catalogue of excluded constructs | As in `tables.toml`: `not-yet` for nested `def`, `+=`, `:=`, chained comparisons and slices; `excluded` for the rest | All rejected, two of them by a crash |
| D9 | Is a returned Python number converted to the dtype of the return annotation, as an argument is converted to its parameter's dtype? | No: it is rejected (`lit-no-dtype`), and `return int32(1)` is written instead. The conversion stays possible as a later extension | Accepted, typed by the annotation |
| D10 | Operators whose operands are all known Python numbers: evaluate them as Python does, or reject them all? | Evaluate them as Python does (`lit-fold`), as for `-1` (D5). Rejecting them all would also reject `x * (1.0 / 3.0)` and `2.0 * PI` | Typed per literal (`int32`, `float64`) |

A fifth round of author decisions, on 2026-12-10, also not yet reviewed by
the other maintainers.

| Item | Author's decision | Applied as |
|---|---|---|
| D11 | "I confirm your rulings": the applications of the third-round principle listed above | Unchanged |
| Python's `int`, `float`, `bool` | "I would forbid the python type calls inside a definition" | Rule `lit-python-type-call`: a call of Python's `int`, `float` or `bool` in a definition is rejected, however the callee is reached (by name, as `gtx.float`, or through a captured alias); `float64(2)` and `int64(2)` are written instead. As annotations and as the dtype argument of `astype` the names keep their meaning. `tuple(...)` is already rejected at `main` |

Asked whether to take the other arm instead, phase 1 recommended keeping the
rejection: the calls add nothing to the literal they apply to, they look like
dtype constructors (`gtx.bool(True)` beside `gtx.int32(1)`) while giving
Python numbers, and following Python would make the frontend reproduce
Python's conversions, of strings included. The author kept it. The question
exposed a gap that exists under either arm, D12.

A sixth round of author decisions, on 2026-12-10, also not yet reviewed by
the other maintainers.

| Item | Author's decision | Applied as |
|---|---|---|
| D12 | A dtype constructor for `bool`: phase 1's recommendation, "proceed" | ADR `XXXD`: `gt4py.next.bool` is NumPy's `bool` (`numpy.bool`, the array API standard's name), the constructor of the `bool` dtype; `gt4py.next.int` and `gt4py.next.float` stay Python's. `lit-constructor` states it, and stays implemented: the frontend already types `bool(True)` as `bool`, and the embedded backends' deviation is an expected failure in the exclusion matrix (marker `uses_bool_constructor`, issue draft 23) |

A seventh round of author decisions, on 2026-12-16, also not yet reviewed by
the other maintainers: "as recommended", for each of the six open questions.

| Item | Decision | Applied as | At `main` |
|---|---|---|---|
| D13 | In a field operator or a scan operator, an expression statement other than a string, such as `x + x` or `g(x)`, is rejected: it has no effect. In a program, a call statement is the form of a statement | `stmt-no-effect` extended; it stays implemented, and its 2 new cases are deviations tracked by issue draft 04 | Crash |
| D14 | The empty tuple, the value `()` and the type `tuple[()]`, is rejected in every position | New rule `type-tuple-nonempty`, proposed, issue draft 25 | `tuple[()]` rejected; `return ()` and `e = ()` crash; `(x, ())` and `() = ()` accepted |
| D15 | Starred call arguments, `g(*t)`, are rejected for now | Catalogue entry `Starred`, disposition `not-yet`, limited to call arguments: starred unpacking targets stay valid (`stmt-unpack`) | Rejected, without a hint |
| D16 | A branch that ends in a `return` does not reach a later read, so a name bound only in the other branch is valid there, as in Python | `expr-name` as phase 1 wrote it; ADR `XXXB` rule 5; issue draft 24 | Rejected ("Undeclared symbol") |
| `DSLError.rule` | Follows as a separate change, after this branch | Phase 1 ends without it; the branch keeps no `src/` change | — |
| Update from `main` | Merge `main` into the branch, so that the commit hashes cited here stay valid | Merge commit `fe753aa6a` | — |

An eighth round of author decisions, on 2026-12-16, also not yet reviewed by
the other maintainers: "as recommended", for D17–D23.

| Item | Decision | Applied as | At `main` |
|---|---|---|---|
| D17 | `**` call arguments, `g(**p)`, are rejected by design | Catalogue entry `keyword`, `excluded`; issue draft 26 | Crash |
| D18 | Nested unpacking targets, `a, (b, c) = t`, are rejected for now | Catalogue entry `Tuple`, `not-yet`; issue draft 27 | Crash |
| D19 | Starred tuple elements, `(*t, x)`, are rejected for now | The `Starred` entry, `not-yet`, now names tuple elements too | Rejected, without a hint |
| D20 | An assignment target, annotated or not, is a name or a tuple of names: attribute, subscript and list targets are rejected | `stmt-assign`, implemented, states it; cases for a list target, an annotated attribute target and an attribute inside a tuple target, besides the attribute and subscript cases of the port | Rejected ("Can only assign to names."); inside a tuple target, a crash (issue draft 27) |
| D21 | `async def` is rejected by design | Catalogue entry `AsyncFunctionDef`, `excluded`; its construct names `async for` and `async with` too | Rejected, without a hint |
| D22 | A `type` statement in a body is rejected by design | Catalogue entry `TypeAlias`, `excluded` | Rejected, without a hint |
| D23 | Type parameters, `def f[T]`, are rejected for now | Catalogue entry `TypeVar`, `not-yet`; issue draft 28 | Accepted; the parameter is ignored |
| `from … import` | Not a decision | A catalogue entry of its own, `ImportFrom`, `excluded`: an entry has one node | Rejected, without a hint |

A ninth round of author decisions, on 2026-12-16, also not yet reviewed by
the other maintainers: "as suggested", for D24.

| Item | Decision | Applied as | At `main` |
|---|---|---|---|
| D24 | An attribute of a captured module or `Enum` class, such as `math.pi`, `dims.KDim` or `ThermodynamicConsts.tmelt`, is a captured value, read at decoration. A Python number read this way is a Python number, and a member of an `Enum` whose base is a dtype has that dtype. An attribute that is not a value is rejected | `expr-attribute` and `def-unit` extended, both implemented; the catalogue entry `Attribute` narrowed to values other than named collections, modules and `Enum` classes; `lit-capture` mentions module attributes; issue draft 29 for the attributes that crash or are accepted | Numbers, `Enum` members and dimensions accepted; a function or a name that starts with `_` crashes; a string is accepted |

A tenth round of author decisions, on 2026-12-16, also not yet reviewed by
the other maintainers: "proceed", for D25.

| Item | Decision | Applied as | At `main` |
|---|---|---|---|
| D25 | A function read as an attribute of a module, `gtx.float64(2.0)` or `gtx.minimum(x, y)`, is not called: the callee of a call is a name. Calling a dimension through a module, `dims.E2CDim(0)`, is left to the field layer (phase 2) | `expr-call`, implemented, no longer pending; the case `expressions/call_module_attribute` | Rejected ("Functions can only be called directly."); a dimension called through a module is accepted |

An eleventh round of author decisions, on 2026-12-24, also not yet reviewed by
the other maintainers: "yes to all", for D26 and D27.

| Item | Decision | Applied as | At `main` |
|---|---|---|---|
| D26 | `swap(a, b, out=(a, b))` in a program is valid and exchanges the two fields: all outputs are computed from the inputs as they were before the call. A backend that gives another result has a defect | ADR `XXXC` rule 6 | Wrong on embedded NumPy, `roundtrip` and `gtfn` (both fields get the values of `b`); right on DaCe |
| D27 | An operator that is called directly with the same field as input and `out` behaves as in a program: snapshot semantics; rejected if the input is read through a shift, until backends handle that; D26 applies. For distinct fields that share memory, the result is undefined | ADR `XXXC` rule 6; issue draft 31 | Accepted. Without a shift, single-output calls are right; exchanging two fields is wrong on every backend; with a shift, `gtfn` is wrong, and DaCe is for some operators |

## Decisions needed from the author

Phase 1 needed decisions D1–D25 and the placement of `DSLError.rule`, and the
publication raised D26 and D27, all settled ("Decisions", third to eleventh
tables). No decision is open.

D25 as it was put to the author, after D24 reopened it (§3.9, ninth round):

| D | Question | Options | Recommendation | At `main` | Why |
|---|---|---|---|---|---|
| D25 | Calling a function read as an attribute of a module, `gtx.float64(2.0)` or `gtx.minimum(x, y)`, now that D24 makes the attribute a captured value | Keep rejecting it: the callee of a call is a name; accept it, as a call of the captured function | Keep rejecting it for now; accepting it later breaks nothing. Calling a dimension through a module, `dims.E2CDim(0)`, is a separate question of the field layer | Rejected ("Functions can only be called directly."), for functions only | `main` rejects it on purpose: the lowering needs the callee's name (`type_deduction.py:905-915`), so no working definition uses it. Accepting it is a frontend change |

D24 as it was put to the author:

| D | Question | Options | Recommendation | At `main` | Why |
|---|---|---|---|---|---|
| D24 | Reading an attribute of a module or of an `Enum` class in a body: `math.pi`, `dims.KDim`, `ThermodynamicConsts.tmelt` | Narrow the catalogue entry `Attribute` (D8): such an attribute is a captured value, read at decoration as a captured name is; keep the entry as it reads, and reject them | Narrow the entry. `def-unit`, `expr-name` and `lit-capture` then name such attributes among the captured values, and `expr-attribute` admits them. An attribute that is not a value is rejected, as a captured name bound to one is (issue draft 29) | Accepted when the attribute is a number, an enumeration member or a dimension (the frontend's `NamespaceProxy`); a crash or an acceptance otherwise (draft 29) | It is a feature of `main`, and icon4py's operators use it about 1,090 times; rejecting it would break them. The value is the one Python reads, as long as the module is not changed after decoration, which is the condition that capture already sets for names. By principle P, a Python number read this way is a Python number, and an enumeration member keeps its dtype |

D24 and D25 as first put, before the correction (the record of `7d75fba2e`
read D25 as settled):

| D | Question | Options | Recommendation | At `main` |
|---|---|---|---|---|
| D24 | Reading a module attribute in a body: `math.pi`, `constants.G` | Accept it as a captured value; reject it | Accept it as a captured value, and an issue draft for the crash | Accepted for a number; a crash for a function or a string |
| D25 | Calling through a module attribute: `gtx.int32(1)`, `gtx.minimum(x, y)` | State in `expr-call` that the callee is a name; accept a dotted callee | The callee is a name, with one rejecting case | Rejected |

The eighth round's questions, as they were put to the author:

| D | Question | Options | Recommendation | At `main` | Why |
|---|---|---|---|---|---|
| D17 | `**` call arguments, `g(**p)` | Reject as `excluded`; reject as `not-yet` | `excluded`: a catalogue entry, and an issue draft for the crash | Crash (`func_to_foast.py:569`) | Python raises `TypeError` ("argument after ** must be a mapping") for a tuple, a `NamedTuple` and a dataclass alike, and no value of the DSL is a mapping. By principle P only rejection agrees with Python |
| D18 | Nested unpacking targets, `a, (b, c) = t` | Accept, as a proposed extension of `stmt-unpack`; reject as `not-yet` | `not-yet`, with an issue draft that turns the crash into a `DSLError` | Crash (`func_to_foast.py:314`) | Python accepts it, so both options satisfy principle P. Like `g(*t)` (D15), no definition needs it today, and accepting it later breaks nothing. The crash is a defect under either option |
| D19 | Starred elements of a tuple display, `(*t, x)` | Accept, as proposed; reject as `not-yet` | `not-yet`, in the `Starred` entry, whose construct then names call arguments and tuple elements | Rejected, without a hint | As D15 and D18 |
| D20 | Assignment targets other than names and tuples of names: `[a, b] = t`, `p.x = e`, `p.x: T = e`, `t[0] = e` | Reject, stated in `stmt-assign`; catalogue entries | Reject, stated in `stmt-assign` ("a target is a name, or a tuple of targets"), implemented; one case for each form | Rejected ("Can only assign to names.") | Values of the DSL are immutable, and Python raises for an element of a tuple and for a field of a `NamedTuple` or of a frozen dataclass. A list target is only another spelling of a tuple target |
| D21 | `async def` (with `await`, `async for` and `async with`, which Python allows only inside it) | Reject as `excluded`; as `not-yet` | `excluded`: a catalogue entry, node `AsyncFunctionDef` | Rejected, without a hint | A definition is not a coroutine, and no backend could run one |
| D22 | A `type` statement in a body, `type R = float64` | Reject as `excluded`; as `not-yet` | `excluded`: a catalogue entry, node `TypeAlias`. A module-level alias stays valid as an annotation (`type-annotation`) | Rejected, without a hint | Like `import`, it belongs at module level; a local alias adds nothing a module-level one does not give |
| D23 | Type parameters, `def f[T](x: float64)` | Reject as `not-yet`; accept and ignore them | `not-yet`: a catalogue entry, node `TypeVar`; main deviates (it accepts), so an issue draft too | Accepted; the parameter is ignored | A type parameter that the frontend ignores misleads the reader. Generic definitions may come later as a feature of their own |

Beyond D17–D23, the `import` entry's `node` would also list `ImportFrom`.
Its construct, "`import` inside a definition", already covers
`from … import`, so this is not a decision. (Applied as an entry of its own,
since an entry has one node.)

The seventh round's questions, as they were put to the author:

| D | Question | Recommendation | At `main` | Why |
|---|---|---|---|---|
| D13 | An expression statement other than a string, such as `x + 1.0` or `g(x)` | Reject with a `DSLError`: "an expression statement has no effect". Issue draft 04 already expects this | Crash: `BlockStmt.stmts` gets an expression (issue draft 04) | In a definition without side effects, such a statement can only be a mistake, such as a forgotten `return` or assignment. Python accepts it. Rejecting it breaks nothing, since it crashes today |
| D14 | The empty tuple: the value `()` and the type `tuple[()]` | Reject both | `tuple[()]` as a parameter type is rejected. `return ()` crashes with an `AssertionError` (`ffront/foast_passes/type_deduction.py:114` at the old base); now issue draft 25 | It has no use in a definition, and no backend lowers it. Accepting it, as Python does, would add a type that every backend must support |
| D15 | Starred call arguments, `g(*t)` | Reject: a `not-yet` entry of the catalogue | Rejected, without a hint ("Unsupported Python syntax: 'ast.Starred'") | No definition needs it today. Accepting it later, as Python does, breaks nothing |

Points that are not decisions but worth a look:

- `expr-name` now states Python's scoping explicitly: a name bound anywhere
  in the body is local to the whole body. Reading it before its binding is
  rejected, even when a captured value has the same name. Python raises
  `UnboundLocalError` there, and `main` rejects it ("Undeclared symbol").
  This is a clarification, not a decision: Python and `main` agree.
- `**` promotes operands of different widths (ADR `XXXC` rule 2), while every
  other binary operator rejects them (`expr-binop-dtype`). The third round
  does not change this, since no Python number is involved.
- Starred unpacking targets are a tested feature at `main`; the reference
  accepts them (§3.4.2).

## Open for the team

These need the wider team, beyond ratifying the decisions above and the four
ADR drafts.

8. **Two cases of Appendix B, group F.** Ratify the recommended verdicts:
   - reject `seq_unreachable`;
   - accept `def_unannotated_return`.
9. **ADR numbers.** Assign the next free numbers when the drafts merge. Open
   PRs claim up to `0031`.
