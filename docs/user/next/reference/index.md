# Language reference

```{note}
This reference is a draft. Its rules follow decisions of the GT4Py authors that
the maintainers have not reviewed yet (ADR drafts `XXXA`, `XXXB` and `XXXC` in
`docs/development/ADRs/next/`). This first part covers the scalar fragment of
the language.
```

The reference defines the language of GT4Py Next definitions: which
definitions are valid, and what a valid definition computes. It is written in
its own terms. Where a rule happens to agree with Python or with the Python
array API standard, the rule is still stated in full here.

## Scope

The unit of the reference is a **definition**: one function decorated with
`gtx.field_operator`, `gtx.scan_operator` or `gtx.program`, together with the
module-level values it captures ({ref}`rule-def-unit`). How modules are
structured, imported or executed is Python's concern.

The rules come in layers. The **scalar fragment**, described in these pages,
is the part of every kind of definition that does not involve fields: scalar
types and literals, operators, local names, `if` and the conditional
expression, tuples, named collections and calls between definitions. The
field layer (dimensions, fields, builtins, remapping and reductions), scan
operators and programs build on it and will be added as further chapters.

The source of a definition is Python source, parsed by Python's `ast` module
on the supported Python versions. The reference uses Python's lexical grammar
and operator precedence; everything else is defined here.

## Verdicts

For every definition, the reference gives one of three verdicts:

- **accept**: the definition is valid for its kind;
- **reject**: it is not, and the reference names the rule it breaks. An
  implementation reports a rejection as a `DSLError` when the definition is
  decorated. Any other exception is a defect of the implementation, not a
  rejection;
- **undefined**: the definition is valid, but an execution reaches an
  operation that the reference leaves undefined, such as an integer overflow.
  Nothing is required of the result of such an execution.

## Rules and their status

Each rule has a stable id, such as `expr-pow` or `stmt-declare`. The prefix
names its chapter (`def`, `type`, `lit`, `expr`, `stmt`, `num`; `syntax` for the
catalogue of excluded constructs). Each rule constrains one judgement: the
checking of a definition, of a statement or of a call, the typing of an
expression, or the evaluation of a valid definition.

A rule's status is **implemented** when the GT4Py frontend and the reference
backends conform to it, and **proposed** when the reference states a behaviour
that GT4Py does not implement yet. A proposed rule names the issue that tracks
its implementation, or the draft of an issue that is not filed yet, and its
section says what GT4Py does today. A rule or a
catalogue entry marked **pending decision** states the more conservative of
the options while the GT4Py authors decide between them.

The tables of these pages are generated from `tables.toml` in this directory
(`./scripts/run reference-suite generate`).

## The conformance suite

Each rule is backed by cases in `tests/next_tests/reference_cases/`: small
modules with a definition named `entry` and a comment header that gives the
rule, the expected verdict and the status:

```{literalinclude} ../../../../tests/next_tests/reference_cases/numerics/floordiv_values.py
---
caption: The case `numerics/floordiv_values`
lines: 9-
---
```

`EXAMPLES` lists inputs and expected outputs for the cases whose values are
checked on every backend. The tests that read the cases are:

- `tests/next_tests/unit_tests/ffront_tests/test_reference_verdicts.py`: the
  verdict of every case, without a backend;
- `tests/next_tests/unit_tests/ffront_tests/test_reference_tables.py`: every
  row of the operator tables;
- `tests/next_tests/integration_tests/feature_tests/ffront_tests/test_reference_values.py`:
  the values of the cases with `EXAMPLES`, on every backend;
- `tests/next_tests/unit_tests/test_reference_consistency.py`: every rule has
  cases, every case names a rule, and the generated tables are up to date.

A case of a proposed rule is an expected failure until the rule is
implemented; so is a case that shows a known defect of the frontend
(`deviations.toml`). Both record the symptom of the failure, and a failure with
another symptom is not expected.

## All rules

<!-- generated: rules-all -->

| Rule                                                                          | Chapter     | Status                                                   |
| ----------------------------------------------------------------------------- | ----------- | -------------------------------------------------------- |
| {ref}`def-unit <rule-def-unit>`                                               | syntax      | implemented                                              |
| {ref}`def-param-annotation <rule-def-param-annotation>`                       | syntax      | implemented                                              |
| {ref}`def-param-kind <rule-def-param-kind>`                                   | syntax      | proposed (issue draft `18-parameter-kinds-and-str`)      |
| {ref}`def-return <rule-def-return>`                                           | syntax      | implemented                                              |
| {ref}`syntax-excluded <rule-syntax-excluded>`                                 | excluded    | implemented                                              |
| {ref}`type-scalar <rule-type-scalar>`                                         | datatypes   | implemented                                              |
| {ref}`type-param <rule-type-param>`                                           | datatypes   | proposed (issue draft `18-parameter-kinds-and-str`)      |
| {ref}`type-annotation <rule-type-annotation>`                                 | datatypes   | implemented                                              |
| {ref}`type-tuple-index <rule-type-tuple-index>`                               | datatypes   | implemented                                              |
| {ref}`type-tuple-nonempty <rule-type-tuple-nonempty>`                         | datatypes   | proposed (issue draft `25-empty-tuple`)                  |
| {ref}`type-named-collection <rule-type-named-collection>`                     | datatypes   | implemented                                              |
| {ref}`type-named-collection-inherited <rule-type-named-collection-inherited>` | datatypes   | proposed (issue draft `02-inherited-dataclass-fields`)   |
| {ref}`lit-bool <rule-lit-bool>`                                               | literals    | implemented                                              |
| {ref}`lit-context <rule-lit-context>`                                         | literals    | proposed (issue draft `13-literal-typing`)               |
| {ref}`lit-default <rule-lit-default>`                                         | literals    | proposed (issue draft `13-literal-typing`)               |
| {ref}`lit-int-range <rule-lit-int-range>`                                     | literals    | proposed (issue draft `13-literal-typing`)               |
| {ref}`lit-int-in-float <rule-lit-int-in-float>`                               | literals    | proposed (issue draft `13-literal-typing`)               |
| {ref}`lit-weak-name <rule-lit-weak-name>`                                     | literals    | proposed (issue draft `22-python-numbers`)               |
| {ref}`lit-fold <rule-lit-fold>`                                               | literals    | proposed (issue draft `22-python-numbers`)               |
| {ref}`lit-no-dtype <rule-lit-no-dtype>`                                       | literals    | proposed (issue draft `22-python-numbers`)               |
| {ref}`lit-capture <rule-lit-capture>`                                         | literals    | proposed (issue draft `13-literal-typing`)               |
| {ref}`lit-host-value <rule-lit-host-value>`                                   | literals    | proposed (issue draft `13-literal-typing`)               |
| {ref}`lit-constructor <rule-lit-constructor>`                                 | literals    | implemented                                              |
| {ref}`lit-python-type-call <rule-lit-python-type-call>`                       | literals    | proposed (issue draft `22-python-numbers`)               |
| {ref}`expr-binop-dtype <rule-expr-binop-dtype>`                               | expressions | implemented                                              |
| {ref}`expr-arith <rule-expr-arith>`                                           | expressions | implemented                                              |
| {ref}`expr-truediv-float <rule-expr-truediv-float>`                           | expressions | implemented                                              |
| {ref}`expr-truediv-int <rule-expr-truediv-int>`                               | expressions | proposed (issue draft `14-integer-true-division`)        |
| {ref}`expr-floordiv <rule-expr-floordiv>`                                     | expressions | implemented                                              |
| {ref}`expr-mod <rule-expr-mod>`                                               | expressions | implemented                                              |
| {ref}`expr-pow <rule-expr-pow>`                                               | expressions | proposed (issue draft `17-power-operand-types`)          |
| {ref}`expr-compare <rule-expr-compare>`                                       | expressions | implemented                                              |
| {ref}`expr-bitwise <rule-expr-bitwise>`                                       | expressions | implemented                                              |
| {ref}`expr-not <rule-expr-not>`                                               | expressions | implemented                                              |
| {ref}`expr-boolop <rule-expr-boolop>`                                         | expressions | proposed (issue draft `15-and-or`)                       |
| {ref}`expr-ifexp <rule-expr-ifexp>`                                           | expressions | implemented                                              |
| {ref}`expr-call <rule-expr-call>`                                             | expressions | implemented                                              |
| {ref}`expr-attribute <rule-expr-attribute>`                                   | expressions | implemented                                              |
| {ref}`expr-name <rule-expr-name>`                                             | expressions | implemented                                              |
| {ref}`stmt-assign <rule-stmt-assign>`                                         | statements  | implemented                                              |
| {ref}`stmt-assign-chained <rule-stmt-assign-chained>`                         | statements  | proposed (issue draft `07-chained-assignment-assertion`) |
| {ref}`stmt-declare <rule-stmt-declare>`                                       | statements  | implemented                                              |
| {ref}`stmt-declare-bare <rule-stmt-declare-bare>`                             | statements  | proposed (issue draft `16-declarations`)                 |
| {ref}`stmt-declared-type <rule-stmt-declared-type>`                           | statements  | proposed (issue draft `16-declarations`)                 |
| {ref}`stmt-unpack <rule-stmt-unpack>`                                         | statements  | implemented                                              |
| {ref}`stmt-if <rule-stmt-if>`                                                 | statements  | implemented                                              |
| {ref}`stmt-return <rule-stmt-return>`                                         | statements  | implemented                                              |
| {ref}`stmt-reachable <rule-stmt-reachable>`                                   | statements  | proposed (issue draft `19-unreachable-statements`)       |
| {ref}`stmt-no-effect <rule-stmt-no-effect>`                                   | statements  | implemented                                              |
| {ref}`num-floor <rule-num-floor>`                                             | numerics    | implemented                                              |
| {ref}`num-float-div-zero <rule-num-float-div-zero>`                           | numerics    | implemented                                              |
| {ref}`num-float-source-order <rule-num-float-source-order>`                   | numerics    | proposed (issue draft `20-floating-point-evaluation`)    |
| {ref}`num-undefined <rule-num-undefined>`                                     | numerics    | implemented                                              |
| {ref}`num-selected-branch <rule-num-selected-branch>`                         | numerics    | implemented                                              |

<!-- end generated: rules-all -->
