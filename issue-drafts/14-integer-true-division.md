# feat[next]: `/` on integers gives `float64`

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

Implements rule 2 of ADR `XXXB`, stated in the reference as `expr-truediv-int`.

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import int64


@gtx.field_operator
def half(i: int64, j: int64):
    return i / j
```

## Observed

The deduced return type is `int64`. Embedded execution and `itir_python`
compute a float and truncate it on write, so `(-7 / 2) * 2` gives `-7`;
`gtfn` divides integers with `std::divides` and gives `-6`.

## Expected

`i / j` on any integer dtype has type `float64`. Writing it to an integer
field, or returning it under an integer annotation, is a type error.

## Cases

`expressions/truediv_int`, `expressions/truediv_int_to_int` and the value case
`expressions/truediv_int_values` are strict xfails until this is implemented,
and so are 8 rows of the operator tables.

## Where

`src/gt4py/next/ffront/foast_passes/type_deduction.py`, `_deduce_binop_type`,
and the lowering of `/` in each backend.
