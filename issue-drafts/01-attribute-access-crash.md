# fix[next]: attribute access on a scalar, a tuple or an unknown field crashes the frontend

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

Each snippet fails while the decorator runs.

```python
import dataclasses

import gt4py.next as gtx


@gtx.field_operator
def on_scalar(x: gtx.float64) -> gtx.float64:
    return x.foo  # also `x.real`


@gtx.field_operator
def on_tuple(t: tuple[gtx.float64, gtx.float64]) -> gtx.float64:
    return t.count


@dataclasses.dataclass
class P:
    x: gtx.float64


@gtx.field_operator
def unknown_field(p: P) -> gtx.float64:
    return p.z
```

## Observed

An internal exception, not a `DSLError`:

| Definition | Exception | Last frame |
|---|---|---|
| `x.foo`, `x.real` on a `float64` | `AttributeError: 'ScalarType' object has no attribute 'foo'` | `ffront/foast_passes/type_deduction.py:549`, `visit_Attribute` |
| `x.conjugate()` on a `float64` (found in phase 1) | `AttributeError: 'ScalarType' object has no attribute 'conjugate'` | same |
| `t.count` on a tuple | `AttributeError: 'TupleType' object has no attribute 'count'` | same |
| `p.z` on a dataclass without `z` | `AttributeError: 'NamedCollectionType' object has no attribute 'z'` | `type_system/type_specifications.py:188`, `__getattr__` |

The lookup also finds attributes of the type-specification object itself.
`x.kind` on a `float64` and `t.types` on a tuple get past the lookup and then
fail with `TypeError: 'Expr.type' must be <class '...TypeSpec'> (got '11' which
is a <enum 'ScalarKind'>)`.

## Expected

A `DSLError` at decoration that points at the attribute and names the type,
for example "`float64` has no attribute `foo`" or "`P` has no field `z`".
Attribute access is valid only for the fields of a named collection.

## Where

`src/gt4py/next/ffront/foast_passes/type_deduction.py:543-549`:

```python
def visit_Attribute(self, node: foast.Attribute, **kwargs: Any) -> foast.Attribute:
    new_value = self.visit(node.value, **kwargs)
    return foast.Attribute(
        value=new_value, attr=node.attr, location=node.location,
        type=getattr(new_value.type, node.attr),
    )
```

`getattr` on the type specification treats any of its Python attributes as a
field. The fix needs to:

- check that `new_value.type` is a `NamedCollectionType`;
- check that `node.attr` is one of its keys;
- otherwise raise a `DSLError`.

A test belongs in `tests/next_tests/unit_tests/ffront_tests/test_type_deduction.py`,
and one for the message in `test_diagnostic_messages.py`.
