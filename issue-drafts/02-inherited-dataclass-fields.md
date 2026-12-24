# fix[next]: fields inherited by a dataclass named collection are missing

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

```python
import dataclasses

import gt4py.next as gtx


@dataclasses.dataclass
class P:
    x: gtx.float64


@dataclasses.dataclass
class Q(P):
    y: gtx.float64


@gtx.field_operator
def f(q: Q) -> gtx.float64:
    return q.x + q.y
```

## Observed

The decorator fails with
`AttributeError: 'NamedCollectionType' object has no attribute 'x'`. The last
frames are `ffront/foast_passes/type_deduction.py:549` (`visit_Attribute`) and
`type_system/type_specifications.py:188` (`__getattr__`).

`q.x` is a field of `Q`: `dataclasses.fields(Q)` lists `x` and `y`. GT4Py's
named-collection type for `Q` only has `y`.

## Expected

`Q` is a named collection with the fields `x` and `y`, in the order
`dataclasses.fields(Q)` gives, and `f` is accepted.

The user guide (`docs/user/next/dsl/field-operators.md`, "Named collections")
does not mention inheritance either way. It should say that inherited fields
are fields of the collection.

## Where

The fields are read from the class's own `__annotations__`, which does not
include inherited fields.

- `src/gt4py/next/named_collections.py:84-93`, `elements_keys`. Using
  `dataclasses.fields(class_)` for dataclasses would include inherited fields.
- The crash itself comes from the attribute lookup that
  `01-attribute-access-crash.md` covers. Fixing that alone would turn this into
  a misleading "no field `x`" error, so this needs its own fix.
