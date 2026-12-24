# Numerics

This chapter gives the values of the scalar operations whose result is not
evident from their types: division and remainder, floating-point arithmetic,
and the operations that the reference leaves undefined.

<!-- generated: rules-numerics -->

| Rule                                                        | Statement                                                                                                  | Status                                                |
| ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------- | ----------------------------------------------------- |
| {ref}`num-floor <rule-num-floor>`                           | `//` rounds the quotient toward negative infinity; `%` has the sign of the divisor                         | implemented                                           |
| {ref}`num-float-div-zero <rule-num-float-div-zero>`         | Floating-point division by zero of typed operands gives the IEEE 754 result                                | implemented                                           |
| {ref}`num-float-source-order <rule-num-float-source-order>` | Each floating-point `+`, `-`, `*` and `/` is one IEEE 754 operation, in source order                       | proposed (issue draft `20-floating-point-evaluation`) |
| {ref}`num-undefined <rule-num-undefined>`                   | Integer overflow, integer division by zero and a negative integer exponent of typed operands are undefined | implemented                                           |
| {ref}`num-selected-branch <rule-num-selected-branch>`       | Only the selected branch of an `if` or a conditional expression is evaluated                               | implemented                                           |

<!-- end generated: rules-numerics -->

(rule-num-floor)=

## `num-floor`: floor division and remainder

`a // b` is the quotient of `a` and `b` rounded toward negative infinity.
`a % b` is `a - (a // b) * b`; it is zero or has the sign of `b`.

```{literalinclude} ../../../../tests/next_tests/reference_cases/numerics/mod_values.py
---
start-at: import
caption: Values (`numerics/mod_values`)
---
```

**Backends.** `gtfn` does not implement `//` yet and computes `%` with the sign
of `a`, and DaCe's `%` with negative operands does not conform; the tests list
these as known deviations.

(rule-num-float-div-zero)=

## `num-float-div-zero`: floating-point division by zero

A floating-point division by zero with a typed operand gives the IEEE 754
result: an infinity with the sign of the quotient when the dividend is not
zero, and NaN when it is. A division of two Python numbers by zero, such as
`1.0 / 0.0`, raises `ZeroDivisionError` in Python and is rejected
({ref}`rule-lit-fold`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/numerics/float_division_by_zero.py
---
start-at: import
caption: Values (`numerics/float_division_by_zero`)
---
```

(rule-num-float-source-order)=

## `num-float-source-order`: floating-point evaluation

Each floating-point `+`, `-`, `*` and `/` is one IEEE 754 operation, rounded to
the dtype of its result, and operations are evaluated in the order of the
source. In particular, `a * b + c` is not contracted into a fused
multiply-add. Comparing the results of compiled backends within a tolerance
is a test policy, not a relaxation of this rule.

**Proposed.** The compiled and tracing backends set no flags that prevent
contraction (issue draft 20).

(rule-num-undefined)=

## `num-undefined`: undefined operations

These operations of typed operands are undefined: an execution that reaches
one has no specified result.

- integer overflow, in any arithmetic operator;
- integer `//` and `%` with a zero divisor;
- an integer `**` with a negative exponent.

A definition that contains such an operation is still valid. Where all
operands are Python numbers known when the definition is checked, Python's
result applies instead, and the definition is rejected if Python raises
({ref}`rule-lit-fold`); an integer base with a negative Python-number exponent
is rejected ({ref}`rule-expr-pow`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/numerics/int_overflow.py
---
start-at: import
caption: Valid, undefined when the sum overflows (`numerics/int_overflow`)
---
```

(rule-num-selected-branch)=

## `num-selected-branch`: only the selected branch is evaluated

Only the selected branch of an `if` statement or a conditional expression is
evaluated. An undefined operation in the other branch does not make the
execution undefined.

```{literalinclude} ../../../../tests/next_tests/reference_cases/numerics/selected_branch.py
---
start-at: import
caption: Values (`numerics/selected_branch`)
---
```
