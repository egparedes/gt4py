# fix[next]: a `**` call argument crashes the frontend

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

The reference rejects `**` call arguments, `g(**p)`: the catalogue of
excluded constructs lists them, as `excluded`. Python raises `TypeError` for
`**` on every value of the DSL ("argument after ** must be a mapping"): a
tuple, a `NamedTuple` and a dataclass are not mappings. The frontend crashes
on them instead of rejecting them.

## Reproducer

```python
import dataclasses

import gt4py.next as gtx
from gt4py.next import float64


@dataclasses.dataclass(frozen=True)
class Pair:
    x: float64
    y: float64


@gtx.field_operator
def difference(x: float64, y: float64) -> float64:
    return x - y


@gtx.field_operator
def entry(p: Pair) -> float64:
    return difference(**p)
```

## Observed

At decoration:

```text
TypeError: 'Call.kwargs' must be <class 'str'> (got 'None' which is a <class 'NoneType'>).
```

The error comes from the type validation of `foast.Call`
(`src/gt4py/eve/type_validation.py:447`), not from a check of the
frontend. A tuple operand, `difference(**t)`, crashes the same way. With a
dictionary display, `difference(x=p.x, **{"y": p.y})`, the definition is
rejected, but for the dictionary: "Unsupported Python syntax: 'ast.Dict'."

## Expected

A `DSLError` at the `**` argument that says `**` arguments are not
supported.

## Cases

`syntax/excluded_double_starred_argument` is a listed deviation (a strict
xfail) until this is fixed.

## Where

`src/gt4py/next/ffront/func_to_foast.py:566-571` (`visit_Call`) builds
`kwargs={keyword.arg: …}` from `node.keywords`. A `**` argument is an
`ast.keyword` whose `arg` is `None`. A check there, before `foast.Call` is
built, rejects it.
