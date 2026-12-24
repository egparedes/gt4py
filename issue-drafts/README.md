# Issue drafts (phase 0 of `DSL_REFERENCE_PLAN.md`)

Drafts only: nothing here has been filed. Each file is one issue. The first
heading is the title, and the rest is the body. All reproducers were run at
`main` `11e41f3b7` (gt4py `1.2.6.post21+11e41f3b7`) and again, on 2026-12-16,
at `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`), CPython 3.12.13,
Linux, on embedded NumPy and `gtx.itir_python` where execution matters. Line
numbers refer to `a4b2d1f34`.

The crash drafts are grouped by root cause, not by test. Several of the
earlier work's tests can share one issue.

| File | Kind | Crash at | Earlier tests or probes it covers |
|---|---|---|---|
| `01-attribute-access-crash.md` | frontend crash | decoration | `attr_of_scalar`, `attribute_of_float`, `attribute_of_tuple`, `attr_unknown_field` |
| `02-inherited-dataclass-fields.md` | frontend crash | decoration | `class_inheritance` |
| `03-missing-return-assertion.md` | frontend crash | decoration | `def_missing_return` |
| `04-expression-statement-crash.md` | frontend crash | decoration | `stmt_expression`; also a string statement inside an `if` branch and a call statement (new variants) |
| `05-global-and-keyword-only-crash.md` | frontend crash | decoration | `stmt_global`, `parameter_keyword_only` |
| `06-decorating-a-non-function.md` | frontend crash (API misuse) | decoration | `decorator_on_function` (the earlier harness stacked `field_operator` on another decorator) |
| `07-chained-assignment-assertion.md` | frontend crash | decoration | probe C1 |
| `08-local-annotation-nameerror.md` | frontend crash | decoration | probes C2a, C2b |
| `09-same-named-captures-lowering.md` | lowering limitation (`NotImplementedError`) | compiled backends | probe C3 |
| `10-lowering-crashes-undecorated-callee-and-scalar-out.md` | lowering crash | compiled backends | probes B4 (E4), B5b, B5c (E5) |
| `11-exclusion-matrix-stale-entries.md` | test infrastructure | — | fixed by PR #3082, merged on 2026-12-19: not to be filed |
| `12-user-guide-statements-to-revise.md` | documentation tracking | — | file once ADRs XXXB and XXXC are accepted |

The 10 tests of the earlier work that crash at `main` map onto drafts 01–06,
which are 6 root causes. Drafts 07 and 08 add 2 more decoration-time root
causes from the earlier probes. Drafts 09 and 10 are failures after
decoration, on compiled backends only.

Phase 1 added drafts 13–30 (22 after the author's third round of decisions, 23
after the sixth, 24 when porting the earlier tests, 25 after the seventh, 26–28
after the eighth, 29 while writing the grammar, 30 after the ninth). Each tracks a `proposed` rule of the reference, misleading diagnostics (21),
or a laxness or strictness of the frontend against a rule. The headers of the reference
cases, `tables.toml` and `deviations.toml` point at these files by name
(`tracking: draft:13-literal-typing`); when an issue is filed, replace the
name with its number (`tracking: #1234`). Draft 31 was added on 2026-12-24,
with the author's decision on aliasing.

| File | Kind | Reference rules | Cases that are strict xfails until it is done |
|---|---|---|---|
| `13-literal-typing.md` | proposed rule (ADR `XXXB` rule 1, typed contexts) | `lit-context`, `lit-default`, `lit-int-range`, `lit-int-in-float`, `lit-capture`, `lit-host-value` | 9 cases in `literals/`; 381 rows of the operator tables |
| `14-integer-true-division.md` | proposed rule (`XXXB` rule 2) | `expr-truediv-int` | 3 cases; 8 table rows |
| `15-and-or.md` | proposed rule (`XXXB` rule 4) | `expr-boolop` | 3 cases |
| `16-declarations.md` | proposed rule (`XXXB` rule 5) | `stmt-declare-bare`, `stmt-declared-type` | 3 cases |
| `17-power-operand-types.md` | proposed rule (`XXXC` rule 2, C5) | `expr-pow` | 4 cases; 71 table rows |
| `18-parameter-kinds-and-str.md` | frontend laxness | `def-param-kind`, `type-param`, `syntax-excluded` (string values) | 4 cases; `syntax/excluded_string_value`, a listed deviation |
| `19-unreachable-statements.md` | frontend laxness | `stmt-reachable` | 1 case |
| `20-floating-point-evaluation.md` | backend conformance (`XXXB` rule 6) | `num-float-source-order` | none yet (phase 4) |
| `21-misleading-diagnostics.md` | diagnostics | the rejections of 6 cases and 3 excluded constructs | none: the cases check only that a `DSLError` is raised |
| `22-python-numbers.md` | proposed rule (ADR `XXXB` rule 1, Python numbers only); embedded execution disagrees with `roundtrip` and `gtfn` today | `lit-weak-name`, `lit-fold`, `lit-no-dtype`, `lit-python-type-call` | 23 cases in `literals/` |
| `23-bool-dtype-constructor.md` | API change (ADR `XXXD`); embedded execution computes with a Python `bool` today | `lit-constructor` (its `bool` part) | 2 cases in `literals/`; the value case is an expected failure on embedded backends (marker `uses_bool_constructor`) |
| `24-names-bound-on-every-path.md` | frontend strictness | `expr-name` | `expressions/name_bound_after_returning_branch`, a listed deviation |
| `25-empty-tuple.md` | frontend crash and laxness | `type-tuple-nonempty` | 3 cases in `datatypes/` |
| `26-double-starred-argument-crash.md` | frontend crash | `syntax-excluded` (`**` call arguments) | `syntax/excluded_double_starred_argument`, a listed deviation |
| `27-unpacking-target-crash.md` | frontend crash | `syntax-excluded` (nested unpacking targets), `stmt-assign` | `syntax/excluded_nested_unpacking` and `statements/unpack_attribute_target`, listed deviations |
| `28-type-parameters-ignored.md` | frontend laxness | `syntax-excluded` (type parameters) | `syntax/excluded_type_parameters`, a listed deviation |
| `29-module-attribute-crash.md` | frontend crash and laxness | `expr-attribute` | `expressions/attribute_module_function`, `expressions/attribute_module_private`, `expressions/attribute_module_string` and `expressions/attribute_enum_plain`, listed deviations |
| `30-captured-scalar-lowering.md` | lowering failure on compiled backends | `def-unit`, `expr-attribute` | the value cases `syntax/def_unit_capture_values`, `syntax/def_unit_capture_dtype_values` and `expressions/attribute_module_values` on `roundtrip`, `gtfn` and DaCe (marker `uses_captured_scalar`) |
| `31-in-place-shifted-reads.md` | wrong results on `gtfn` and DaCe | ADR `XXXC` rule 6; its rule belongs to the chapter on programs | none yet |

The definition of GTIR has issue drafts of its own, in `gtir-issue-drafts/` on
the branch `formalise-gtir-semantics-test-suite`. These describe defects that
also break a rule of this reference. They are filed once, from there:

| Draft of the GTIR definition | Rule here |
|---|---|
| `tuple-assignment-to-its-inputs` | ADR `XXXC` rule 6: `swap(a, b, out=(a, b))` is valid, in a program and called directly, and has to exchange the fields |
| `minimum-maximum-nan` | ADR `XXXC` rule 5: `maximum` and `minimum` propagate NaN |
| `power-of-integers` | `num-undefined`: only overflow of an integer `**` is undefined, so a result that fits the dtype is exact |
| `mod-of-negative-numbers` | ADR `XXXB` rule 3, `%` with negative operands |

Phase 1 also found two new variants of known crashes, added to their drafts:
`x.conjugate()` on a scalar (draft 01), and an undefined name in a parameter
annotation (draft 08). Porting the earlier tests added a string value in a
body to draft 18, and gave `t.count` (draft 01) a case.
