# fix[next]: the empty tuple `()` crashes the frontend, or is accepted inside a tuple

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

The reference rule `type-tuple-nonempty` rejects the empty tuple, both the
value `()` and the type `tuple[()]`: it has no use in a definition, and no
backend lowers it. The frontend rejects `tuple[()]` as a parameter type, but
crashes on `()` as a value, or accepts it inside another tuple.

## Reproducer

Each definition on its own, since the first two stop the module at
decoration:

```python
import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def returned(x: float64):
    return ()


@gtx.field_operator
def bound(x: float64) -> float64:
    e = ()
    return x


@gtx.field_operator
def element(x: float64):
    return (x, ())


@gtx.field_operator
def target(x: float64) -> float64:
    () = ()
    return x
```

## Observed

| Definition | At decoration |
|---|---|
| `returned` | `AssertionError` with no message, from the bare `assert return_type` in `deduce_stmt_return_type` (`src/gt4py/next/ffront/foast_passes/type_deduction.py:115`) |
| `bound` | `AssertionError: 'FOAST' expression is not fully typed.` (`type_deduction.py:140`) |
| `element` | accepted, with the return type `tuple[float64, tuple[]]` |
| `target` | accepted |

A parameter `e: tuple[()]` is rejected properly:
`InvalidAnnotationError: Invalid type annotation for parameter 'e': 'tuple[()]'.`

## Expected

Each definition is rejected with a `DSLError` that names the empty tuple.
`element` and `target` are accepted today, so rejecting them is a breaking
change. It lands in one release with a changelog entry, without a deprecation
period.

## Cases

`datatypes/tuple_empty_return`, `datatypes/tuple_empty_bound` and
`datatypes/tuple_empty_element` are strict xfails until this is fixed.
`datatypes/tuple_empty_param` passes today.

## Where

`src/gt4py/next/ffront/func_to_foast.py:390-393` (`visit_Tuple`) builds a
`foast.TupleExpr` without checking the number of elements. A check there
rejects the empty tuple in every position.
