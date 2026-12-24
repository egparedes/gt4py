# fix[next]: a tuple target whose element is not a name crashes the frontend

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

In tuple unpacking, the reference allows one name per element and one
starred name (rules `stmt-unpack` and `stmt-assign`). Nested unpacking,
`a, (b, c) = t`, is in the catalogue of excluded constructs, as `not-yet`;
an attribute or a subscript as an element is rejected by `stmt-assign`, as
it is outside a tuple. The frontend crashes on all of them.

## Reproducer

Each definition on its own, since each stops the module at decoration:

```python
import dataclasses

import gt4py.next as gtx
from gt4py.next import float64


@dataclasses.dataclass
class Point:
    x: float64
    y: float64


@gtx.field_operator
def nested(t: tuple[float64, tuple[float64, float64]]) -> float64:
    a, (b, c) = t
    return a + b + c


@gtx.field_operator
def starred_nested(t: tuple[float64, float64, float64]) -> float64:
    a, *(b, c) = t
    return a


@gtx.field_operator
def attribute(p: Point, t: tuple[float64, float64]) -> float64:
    a, p.x = t
    return a


@gtx.field_operator
def subscript(s: tuple[float64, float64], t: tuple[float64, float64]) -> float64:
    a, s[0] = t
    return a
```

## Observed

| Definition | At decoration |
|---|---|
| `nested` | `AttributeError: 'TupleExpr' object has no attribute 'id'` (`src/gt4py/next/ffront/func_to_foast.py:314`) |
| `starred_nested` | `AttributeError: 'TupleExpr' object has no attribute 'id'` (`func_to_foast.py:303`) |
| `attribute` | `AttributeError: 'Attribute' object has no attribute 'id'` (`func_to_foast.py:314`) |
| `subscript` | `AttributeError: 'Subscript' object has no attribute 'id'` (`func_to_foast.py:314`) |

Outside a tuple, an attribute or a subscript target is rejected properly:
`p.x = e` and `s[0] = e` give "Can only assign to names." A list inside a
tuple target, `a, [b, c] = t`, is rejected as well ("Unsupported Python
syntax: 'ast.List'.").

## Expected

A `DSLError` at the element. For a nested tuple it says that nested
unpacking is not supported. For an attribute or a subscript it says, as
outside a tuple, that only names can be assigned.

## Cases

`syntax/excluded_nested_unpacking` and `statements/unpack_attribute_target`
are listed deviations (strict xfails) until this is fixed.

## Where

`src/gt4py/next/ffront/func_to_foast.py:298-316` (`visit_Assign`) takes the
`id` of every element of a tuple target, and of the operand of a starred
element, without checking that it is an `ast.Name`. A check there rejects
the other elements.
