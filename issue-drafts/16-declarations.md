# feat[next]: bare declarations, and declared names that keep their type

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

Implements rule 5 of ADR `XXXB` and the declared-type rule of the reference
(`stmt-declare-bare`, `stmt-declared-type`).

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import float64, int64


@gtx.field_operator
def bare(x: float64, c: bool) -> float64:
    y: float64  # rejected: "Variable declaration without assignment is not allowed."
    if c:
        y = x
    else:
        y = x + x
    return y


@gtx.field_operator
def rebind(x: float64, i: int64) -> int64:
    y: float64 = x
    y = i  # accepted
    return y


@gtx.field_operator
def redeclare(x: float64, i: int64) -> int64:
    y: float64 = x
    y: int64 = i  # accepted
    return y
```

## Observed

`bare` is rejected (`src/gt4py/next/ffront/func_to_foast.py:345-351`); `rebind`
and `redeclare` are accepted.

## Expected

- `x: T` declares `x` with type `T`. A declared name may be read only where it
  is assigned on every path to the read.
- A declared name keeps type `T`: assigning a value of another type, or
  redeclaring it with another type, is rejected. Redeclaring it with the same
  type is valid. An undeclared name still takes the type of each binding.

`rebind` and `redeclare` are accepted today, so rejecting them is a breaking
change. It lands in one release with a changelog entry, without a deprecation
period.

## Cases

`statements/bare_declaration`, `statements/declared_rebind_other_type` and
`statements/declared_redeclare_other_type` are strict xfails until this is
implemented.
