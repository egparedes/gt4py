# fix[next]: a captured number, or a number read from a module, fails to lower on compiled backends

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`), and at
`11e41f3b7`, CPython 3.12.13, Linux.

A field operator that reads a captured number by name, or a number that is an
attribute of a captured module, is accepted at decoration and computes the
right values in embedded execution. On `roundtrip`, `gtfn` and DaCe it fails
before running. Numbers read through a `FrozenNamespace` or an `Enum` class
work on every backend (`test_closure_vars.py` tests them).

The reference rules `def-unit` and `expr-attribute` make all of these values
part of the language: a captured Python number, a captured value of a dtype,
and a number read as an attribute of a captured module.

## Reproducer

```python
import math

import numpy as np

import gt4py.next as gtx
from gt4py.next import float32, float64

IDim = gtx.Dimension("IDim")
F64 = gtx.Field[gtx.Dims[IDim], float64]
F32 = gtx.Field[gtx.Dims[IDim], float32]

PY_FLOAT = 0.5
NP_F32 = float32(0.5)


@gtx.field_operator
def python_number(x: F64) -> F64:
    return PY_FLOAT * x


@gtx.field_operator
def dtype_value(x: F32) -> F32:
    return NP_F32 * x


@gtx.field_operator
def module_attribute(x: F64) -> F64:
    return math.pi * x


if __name__ == "__main__":
    for backend in (None, gtx.itir_python, gtx.gtfn_cpu):
        for op, dtype in ((python_number, np.float64), (dtype_value, np.float32), (module_attribute, np.float64)):
            x = gtx.as_field([IDim], np.array([2.0, 4.0], dtype=dtype))
            out = gtx.as_field([IDim], np.zeros(2, dtype=dtype))
            try:
                op.with_backend(backend)(x, out=out, offset_provider={})
                print(op.definition_stage.definition.__name__, out.asnumpy())
            except Exception as e:
                print(op.definition_stage.definition.__name__, type(e).__name__, e)
```

## Observed

| Definition | Embedded | `gtx.itir_python`, `gtx.gtfn_cpu` |
|---|---|---|
| `python_number` | `[1. 2.]` | `EveValueError: Symbols {SymbolRef('PY_FLOAT')} not found.` |
| `dtype_value` | `[1. 2.]` | `EveValueError: Symbols {SymbolRef('NP_F32')} not found.` |
| `module_attribute` | `[6.28318531 12.56637061]` | `AssertionError: Unreachable` (`src/gt4py/next/ffront/foast_to_gtir.py:259`) |

The same happens when the operator is called from a `gtx.program`; there,
`module_attribute` fails already when the program is decorated. A captured
name inside a function (a closure variable) fails the same way as a
module-level one. The DaCe CPU backends fail on the same definitions.

## Expected

The three definitions give the embedded results on every backend.

## Where

- `src/gt4py/next/ffront/foast_passes/closure_var_folding.py:37-50`
  (`ClosureVarFolding.visit_Name`) replaces a captured name by a constant only
  when its value is a `FrozenNamespace` or an `Enum` class
  (`ConstantPythonNamespaceObject`, `type_translation.py:282`), and then
  folds the attributes read from it. A captured number or value of a dtype
  stays a `Name`.
- `src/gt4py/next/ffront/past_to_itir.py:72-95` passes only the captured
  dimensions, offsets and GT4Py callables on to the lowered program, so the
  name of a captured number has no definition there.
- `src/gt4py/next/ffront/foast_to_gtir.py:250-259` (`visit_Attribute`) lowers
  only a dimension or a field of a named collection; a module is not folded,
  since `types.ModuleType` is not a `ConstantPythonNamespaceObject`.

Folding captured numbers, values of a dtype and module attributes that are
numbers into constants in `ClosureVarFolding`, as it already does for
namespaces and enumerations, would fix all three.
