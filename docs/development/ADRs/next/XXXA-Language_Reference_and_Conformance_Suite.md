---
tags: [frontend, testing, documentation]
---

<!--
Placeholder number "XXXA". It is replaced by the next free ADR number when the
ADR merges.
-->

# Language Reference and Conformance Suite for `gt4py.next`

- **Status**: draft, decided by the author and not yet reviewed by the maintainers
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-12-09
- **Updated**: 2026-12-23

In the context of the `gt4py.next` DSL being defined only by its frontend, its user guide and its tests, facing backends that compute different results for the same accepted definition and a frontend that fails with internal exceptions on some invalid definitions, we decided to write a normative language reference in the user documentation together with a conformance suite that checks every rule on the full backend matrix. This gives the frontend, the backends, the documentation and the diagnostics one definition to agree on. We considered describing the language only in the user guide, and checking it against a second implementation of the type rules, and we accept maintaining the reference alongside the frontend, as well as a gradual adoption of rule attribution in diagnostics.

## Context

Which definitions are valid, and what they compute, is today the sum of the frontend code, the user guide (`docs/user/next/dsl/`), the feature tests and a few ADRs about single features. Nothing states it in one place, and the pieces disagree:

- **Backends compute different values for accepted code.**
  - Integer `/` has an integer static type. Embedded execution computes a float and truncates it when writing, while `gtfn` divides with `std::divides`. As a result, `(-7 / 2) * 2` gives `-7` on one and `-6` on the other.
  - `gtfn` has no lowering for `//`, and its `%` follows C++ truncation.
  - `gtfn`'s `maximum` drops a NaN second operand.
- **The frontend fails with internal exceptions on invalid input.** Examples are an attribute that does not exist, a `global` statement, an expression statement, or a path that does not return. A user gets an `AttributeError` or an `AssertionError` instead of a diagnostic.
- **Some programs run on embedded execution and crash in lowering.** Two examples:
  - a plain, undecorated Python function called from a field operator;
  - a field operator with a scalar return type, called directly with a field as `out`.
- **The user guide describes current behaviour.** It cannot say which behaviour is intended and which is an accident of the implementation.
- **Exclusions do not expire.** The per-backend exclusion matrix (ADR 0015) was applied with `pytest.xfail()` inside a fixture, so a test whose exclusion was no longer needed never ran and never reported the change. PR #3082 fixed this while the reference was being written.

The frontend already has pieces that a reference can build on:

- a catalogue of rejected Python constructs (`_UNSUPPORTED_FEATURE_HINTS` in `ffront/dialect_parser.py`);
- a structured diagnostic with a stable `code` meant for tooling (`docs/development/next/error-messages.md`);
- a test layout that separates backend-free tests from tests run on the backend matrix (`CODING_GUIDELINES.md`, Testing).

## Decision

### What the reference defines

- **Unit.** A *definition*: one function decorated with `field_operator`, `scan_operator` or `program`, together with the module-level values it captures. The structure of the surrounding module (imports, other module items) is Python's concern and is not specified.

- **Kinds.** The three existing kinds: field operator, scan operator, program. There is no separate kind for scalar code. The rules that do not involve fields (scalar types, literals, expressions, binding, `if`, tuples, named collections, calls) form a *scalar fragment*, which is part of every kind's rules.

- **Syntax.** DSL source is Python source parsed with `ast` on the supported Python versions. The reference defines an abstract grammar over that concrete syntax. It cites Python's lexical grammar and operator precedence normatively, which is its only normative dependency on another language.

- **Semantics** are stated in the reference itself, for example "integer `//` rounds the quotient toward negative infinity", and not as "as in Python" or "as in NumPy".

- **Rules.** Each rule has:

  - a stable identifier, such as `expr-floordiv`, with a link target in the published page;
  - a category: `syntax` or `typing`;
  - a status: `implemented`, or `proposed` with a tracking issue.

  A proposed rule is shown in place, with the current and the proposed behaviour and the issue.

- **Verdicts.**

  - `accept`: the definition is valid. Decorating it raises nothing.
  - `reject`: the definition is invalid. Decorating it raises a `DSLError`, and the reference names the rule. Any other exception is a defect, never a valid rejection.
  - `undefined`: the definition is valid, but an execution reaches an operation the reference leaves undefined, such as integer overflow. Nothing is required of the result.

- **Excluded constructs** are listed in a catalogue that marks each as excluded by design or not yet supported. Both must be rejected; the mark is information for users.

### Where it lives

- **Pages.** `docs/user/next/reference/`, a "Language reference" section of the published GT4Py Next documentation, in MyST Markdown. The pages are not executable notebooks, so they can show rejected and proposed code without failing the documentation build.
- **Tables.** Operator, builtin, dtype, excluded-construct and rule tables come from one TOML source in the same directory. A script (`./scripts/run reference-suite generate`) writes them into marked blocks of the pages, and a pre-commit hook checks that the blocks are up to date. The `test_next` CI sessions do not run for Markdown-only changes, which is why the check also runs in pre-commit.
- **User guide.** It stays a tutorial that describes implemented behaviour and links to rules. The PR that implements a proposed rule updates the guide.

### The conformance suite

What does not depend on the DSL (reading the headers and tables, rendering the rule index, the consistency checks, and the handling of known deviations) is in `tests/next_tests/reference_suite.py`, so that other language references can use it.

| Part                                                                                                                                                                               | Location                                                                                 | Backends    |
| ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- | ----------- |
| Corpus: one case module per example, real GT4Py code with a header (`rule`, `expect`, `status`, `markers`, hand-written `EXAMPLES`)                                                | `tests/next_tests/reference_cases/`                                                      | —           |
| Verdict tests: importing a case gives its verdict; a crash fails the test                                                                                                          | `tests/next_tests/unit_tests/ffront_tests/test_reference_verdicts.py`                    | none        |
| Value tests: `EXAMPLES` reproduced on every backend of `exec_alloc_descriptor`                                                                                                     | `tests/next_tests/integration_tests/feature_tests/ffront_tests/test_reference_values.py` | full matrix |
| Table tests: every operator × dtype × operand kind in the table source gets the stated verdict and result type                                                                     | `tests/next_tests/unit_tests/ffront_tests/test_reference_tables.py`                      | none        |
| Consistency: every rule has an accepting and a rejecting case, every case names a known rule, generated blocks are current, and the catalogue matches `_UNSUPPORTED_FEATURE_HINTS` | `tests/next_tests/unit_tests/test_reference_consistency.py`                              | none        |

- **Proposed rules.** A case for a proposed rule is a strict expected failure (`xfail(strict=True)`) that cites its issue and records its symptom: the exception that the case raises today, or that an invalid case is accepted. A failure with another symptom is not expected. When the rule is implemented, the case starts to pass and the test fails until the status is updated.
- **Backends that do not conform** to an implemented rule are marked with the existing feature markers and the exclusion matrix. The marks are applied declaratively and strictly, so that an exclusion that is no longer needed fails.
- **Frontend defects**, such as crashes, are listed in `deviations.toml` in the corpus package, each with an issue and its symptom.
- **Comparing values.** Integer and boolean results are compared exactly on every backend. Floating-point results are compared exactly on embedded NumPy and `roundtrip`, and within a per-case tolerance on compiled and tracing backends. The tolerance is a test policy, not part of the semantics.
- **Diagnostics.** `DSLError` gains an optional `rule` attribute, and the error renderer turns it into a link to the reference. Verdict tests check it where it is set. Diagnostics adopt it gradually.

### Informative part

The relationship of the DSL to Python (per version), to the Python array API standard, to mypy and to Python subsets is described in pages marked as informative. Their checks live in a separate suite, `tests/next_relationship_tests/`, with its own nox session, `test_next_relationship`. That session runs on a schedule or on demand, not as a required PR check. The checks cover four things:

- a plain Python run of the scalar cases;
- mypy on them;
- agreement with the subsets the pages describe;
- an earlier independent checker of the scalar typing rules, kept there as an executable description of the subset it models.

The main suite never imports from this suite. External tools that are not on PyPI are installed from a pinned URL with a hash.

### Not decided here

- **Plain Python functions as callees** of a definition, and **applying a definition with a scalar signature to fields**, are left for a separate decision. Today they behave as follows:

  - A plain function as callee is accepted, runs on embedded execution, and fails with an internal exception in lowering.
  - Applying a scalar-signature field operator to a field inside another definition is already rejected with a `DSLError`.
  - Calling a scalar-signature field operator directly with a field `out` runs on embedded execution and fails an internal assertion in lowering.

  The two failing cases are fixed now by rejecting them with a `DSLError` on every backend.

- **Scalar semantics** (literals, division, logical operators, declarations, floating point) and **six existing semantic conflicts** between frontend, backends and documentation are decided in ADRs XXXB and XXXC; the constructor of the `bool` dtype in ADR XXXD.

## Consequences

- One place answers "is this valid, and what does it compute", and diagnostics can link to it.
- A backend that diverges from a rule shows up as a failing or excluded case, and a stale exclusion fails.
- A crash on invalid input is always a test failure.
- Rules can be written before they are implemented, so a language change can be reviewed in the reference before the code exists.
- Each language change now touches the reference, its cases and the user guide, in addition to the frontend.
- The table source adds a small generator script and a pre-commit hook.
- Value cases run on every backend. Their number has to stay small per rule to keep compiled-backend test time bounded.

## Alternatives considered

### Describe the language only in the user guide

- Good, because there is one document fewer to maintain.
- Bad, because a tutorial cannot be complete or state intended behaviour that differs from today's, and executable tutorial pages cannot show rejected code.

### Check verdicts against a second implementation of the type rules

- Good, because it gives an oracle independent of the frontend.
- Bad, because it duplicates the frontend's typing and has to grow with every field, scan and program rule. Hand-written verdicts already provide the ground truth, and the frontend's own diagnostics are what users see. An independent checker is kept only in the informative suite, where it is limited to scalar code.

### Plain pytest functions tagged with a rule marker instead of a case corpus

- Good, because there is no header parser.
- Bad, because cases also serve as the reference's examples (`literalinclude`) and as input to the informative checks, and rule coverage is easier to check over files with headers.

### Run the informative checks in the main test sessions

- Good, because there is one session fewer.
- Bad, because it puts external, non-PyPI dependencies on the required PR path for claims that are not part of the language.

### Keep the reference in `docs/development/`, unpublished

- Good, because it is easier to change.
- Bad, because users and diagnostics need a stable published URL.

## References

- [ADR 0015 - Test Exclusion Matrices](0015-Test_Exclusion_Matrices.md)
- [ADR XXXB - Scalar Semantics](XXXB-Scalar_Semantics.md)
- [ADR XXXC - Resolution of Semantic Conflicts](XXXC-Resolution_of_Semantic_Conflicts.md)
- [ADR XXXD - Boolean Dtype Constructor](XXXD-Boolean_Dtype_Constructor.md)
- `docs/development/next/error-messages.md`: structured diagnostics.
- PR #3082: applies exclusion-matrix xfails as strict markers.
- Related work: an earlier exploration of a formal definition of the scalar part of the DSL, compared with the Python subset PurePy (`GridTools/gt4py_knowledge`, PRs #45 and #48). The method of stable rule ids, hand-written verdicts and one table source comes from there. The comparison with PurePy belongs to the informative part.
