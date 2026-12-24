# fix[next]: type parameters of a definition, `def f[T]`, are accepted and ignored

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

The reference rejects type parameters on a definition (Python 3.12 syntax,
PEP 695): the catalogue of excluded constructs lists them, as `not-yet`.
The DSL has no generic definitions, and a type parameter that the frontend
ignores misleads the reader. The frontend accepts them.

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def entry[T](x: float64) -> float64:
    return x
```

## Observed

Accepted: the field operator takes `x: float64` and returns `float64`, and
`T` is ignored. A type
parameter used in an annotation, `def entry[T](x: T) -> T`, is rejected, but
for the annotation: "Invalid return type annotation: 'T'."

## Expected

A `DSLError` at the type parameter list that says type parameters are not
supported. The definition above is accepted today, so rejecting it is a
breaking change. It lands in one release with a changelog entry, without a
deprecation period.

## Cases

`syntax/excluded_type_parameters` is a listed deviation (a strict xfail)
until this is fixed.

## Where

`src/gt4py/next/ffront/func_to_foast.py:232` (`visit_FunctionDef`) does not
read `node.type_params`. A check there rejects a non-empty list.
