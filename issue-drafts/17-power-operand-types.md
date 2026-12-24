# feat[next]: `**` follows the array API standard for its operand and result types

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

Implements rule 2 of ADR `XXXC` (C5), stated in the reference as `expr-pow`.
Depends on literal typing (issue draft 13), which has to land first.

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import float64, int8, int16, int64


@gtx.field_operator
def mixed(x: float64, n: int64):
    return x**n  # accepted, type 'float64'


@gtx.field_operator
def float_exponent(i: int64):
    return i**2.0  # accepted, type 'int64'


@gtx.field_operator
def widths(a: int8, b: int16):
    return a**b  # accepted, type 'int8'
```

## Observed

`**` accepts any two non-`bool` operands and gives the type of the base
(`src/gt4py/next/ffront/foast_passes/type_deduction.py:772`). Of the 90
ordered pairs of distinct non-`bool` dtypes, 32 mix integer and floating-point
operands.

## Expected

Following the array API standard, version 2025.12 (`pow`, `array.__pow__`,
"Type Promotion Rules"):

- The result type comes from the type promotion rules: `int8 ** int16` is
  `int16`, `int16 ** uint8` is `int16`, `float32 ** float64` is `float64`.
- Operands without a promotion are rejected: an integer with a
  floating-point operand, and a signed integer with `uint64`.
- A literal exponent takes the base's dtype (issue draft 13), so `x ** 2` stays
  valid for a floating-point `x`, and `i ** 2.0` is rejected.
- An integer base with a negative exponent that is a known Python number,
  `i ** -1`, is rejected: Python execution raises there (NumPy: "Integers to
  negative integer powers are not allowed"). With a negative exponent of a
  typed operand, the result is undefined.
- Between two Python numbers, `**` is evaluated as Python evaluates it, or
  rejected (issue draft 22): `2 ** 40` is a Python `int`, and `2 ** -1` and
  `(-8.0) ** 0.5` are rejected.

Rejecting mixed operands is a breaking change. It lands in one release with a
changelog entry, without a deprecation period.

## Cases

`expressions/pow_float_int_variable`, `expressions/pow_int_float_literal`,
`expressions/pow_int_negative_literal` and `expressions/pow_widths` are strict
xfails until this is implemented, and so are 71 non-literal rows of the
operator tables.
