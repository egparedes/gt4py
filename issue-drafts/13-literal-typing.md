# feat[next]: numeric literals take the dtype of their context

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

Implements rule 1 of ADR `XXXB` (scalar semantics), where a Python number
meets a typed value. The reference states it in the rules `lit-context`,
`lit-default`, `lit-int-range`, `lit-int-in-float`, `lit-capture` and
`lit-host-value` (`docs/user/next/reference/literals.md`). Where only Python
numbers are involved (`lit-weak-name`, `lit-fold`, `lit-no-dtype`), see issue
draft 22.

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import float32, float64, int8, int64

N = 3


@gtx.field_operator
def add_one(i: int64) -> int64:
    return i + 1  # rejected: 'int64' and 'int32'


@gtx.field_operator
def scale(x: float32) -> float32:
    return 2.0 * x  # rejected: 'float64' and 'float32'


@gtx.field_operator
def compare(x: float64) -> bool:
    return x < 1  # rejected: 'float64' and 'int32'


@gtx.field_operator
def captured(i: int64) -> int64:
    return i + N  # rejected: a captured 3 is 'int32'


@gtx.field_operator
def narrow(i: int8) -> int8:
    return i + 127  # rejected: 'int8' and 'int32'
```

## Observed

An integer literal is `int32` if it fits and `int64` otherwise, and a float
literal is `float64` (`src/gt4py/next/type_system/type_translation.py:314-353`).
Every definition above is rejected at decoration. A literal without context,
`return 1`, is `int32`.

## Expected

- A numeric literal, a captured Python number and a Python number passed for
  a scalar parameter take the dtype their context requires: the typed other
  operand of an operator, or the parameter. The declared type of a name and
  the return annotation are not contexts (issue draft 22).
- A Python number passed for a scalar parameter is converted to the
  parameter's dtype before the body sees it, in a call from Python and in a
  call of a definition inside another. Today no backend converts it: the body
  sees the Python number, and embedded execution accepts it for any
  parameter, while `roundtrip` accepts it only where its own type (`int32` if
  it fits, else `int64`; `float64`) equals the parameter's.
- Where a builtin needs a dtype for a Python number and gives no context, an
  integer is `int64` and a float `float64`.
- An integer literal outside the range of the dtype it takes is rejected.
  An integer literal in a floating-point context must be exactly
  representable: |n| ≤ 2\*\*53 for `float64` and |n| ≤ 2\*\*24 for
  `float32` (decision D4 of the plan).
- A float literal has no integer context: `i + 1.0` stays rejected.

This rule has to land before the `**` rule (issue draft 17).

## Cases

The reference cases `literals/context_*`, `literals/ifexp_python_branches`,
`literals/int_range_inside`, `literals/int_in_float_exact`,
`literals/weak_name` and `literals/capture_int` are strict xfails until this is
implemented, and so are the 381 literal rows of the operator tables
(`test_reference_tables.py`) that differ at `main`.

## Where

`src/gt4py/next/type_system/type_translation.py:314-353` (`from_value`) and
`src/gt4py/next/ffront/foast_passes/type_deduction.py` (`visit_Constant`,
`_deduce_binop_type`).
