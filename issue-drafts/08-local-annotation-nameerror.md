# fix[next]: annotated local variables fail with `NameError` unless the annotation only uses names captured elsewhere

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import Dims, Field, float64

I = gtx.Dimension("I")


@gtx.field_operator
def qualified_dtype(a: gtx.float64) -> gtx.float64:
    b: gtx.float64 = a  # NameError: name 'gtx' is not defined
    return b


@gtx.field_operator
def qualified_field(
    a: gtx.Field[gtx.Dims[I], gtx.float64],
) -> gtx.Field[gtx.Dims[I], gtx.float64]:
    b: gtx.Field[gtx.Dims[I], gtx.float64] = a  # NameError: name 'gtx' is not defined
    return b


@gtx.field_operator
def imported_field(a: Field[Dims[I], float64]) -> Field[Dims[I], float64]:
    b: Field[Dims[I], float64] = a  # NameError: name 'Dims' is not defined
    return b
```

## Observed

Each definition fails at decoration with a `NameError`, from
`src/gt4py/next/ffront/func_to_foast.py:360` (`visit_AnnAssign`). The names are
defined in the module, and the same annotations are accepted on the
parameters.

A local annotation that only uses builtin names, such as `b: float64 = a`
without importing `float64`, is accepted. Python never evaluates local
annotations, so that code runs.

## Expected

A local annotation resolves names the same way as a parameter annotation:
module globals, then GT4Py builtins. An unknown name is reported as a
`DSLError` (`undefined-symbol`), not a `NameError`.

A related variant, found in phase 1 (reference case
`datatypes/annotation_unresolved`): a parameter annotation that names an
undefined name, `def f(x: "Undefined") -> float64`, fails with
`NameError: name 'Undefined' is not defined` from
`src/gt4py/next/ffront/func_to_foast.py:74` (`func_to_foast`). It is expected
to be reported as a `DSLError` too.

## Where

`src/gt4py/next/ffront/func_to_foast.py:360`, `visit_AnnAssign`:

```python
eval(node.annotation.value, {**fbuiltins.BUILTINS, **self.closure_vars})
```

`closure_vars` only holds the names that the body reads as values. A name used
only in a local annotation, like `gtx` or `Dims` above, is not there. The
annotation's names need to be collected into the closure as well, or
resolved against the function's globals. The parameter annotations are
resolved through `typing.get_type_hints`, which uses the globals.
