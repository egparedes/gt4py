# feat[next]: `gt4py.next.bool` as NumPy's `bool`, the dtype constructor of `bool`

**Reproduced at:** `main` `a4b2d1f34` (no `src/` change on this branch),
NumPy 2.5.1, CPython 3.12.13, Linux.

Implements ADR `XXXD`. The reference states it in the rule `lit-constructor`
(`docs/user/next/reference/literals.md`): `bool` of `gt4py.next` applied to a
literal gives a value of dtype `bool`.

## Reproducer

Run with `cmake` on `PATH` for `gtfn`:

```python
import numpy as np
import gt4py.next as gtx
from gt4py.next import Dimension, Field, bool
from gt4py.next.program_processors.runners import gtfn, roundtrip

IDim = Dimension("IDim")


@gtx.field_operator
def xor_not(x: Field[[IDim], bool]) -> Field[[IDim], bool]:
    return x ^ ~bool(True)


if __name__ == "__main__":
    for name, backend in [("embedded", None), ("roundtrip", roundtrip.default), ("gtfn", gtfn.run_gtfn)]:
        x = gtx.as_field([IDim], np.array([True, False]))
        out = gtx.as_field([IDim], np.array([False, False]))
        (xor_not.with_backend(backend) if backend else xor_not)(x, out=out, offset_provider={})
        print(name, out.asnumpy().tolist())
```

| Backend | `out` for `x = [True, False]` |
|---|---|
| embedded NumPy | `[False, True]`, with `DeprecationWarning: Bitwise inversion '~' on bool is deprecated` |
| `roundtrip` | `[True, False]` |
| `gtfn` | `[True, False]` |

The reference case `literals/bool_constructor_values` gives the same split
across the CPU backends of the test matrix: embedded NumPy and
array-api-strict fail with `[False, True]`; `roundtrip`, `gtir`, `gtfn`,
DaCe and DaCe without optimisations give `[True, False]`.

`gt4py.next.bool` is Python's own `bool` (`src/gt4py/next/__init__.py:58`,
from `src/gt4py/next/ffront/fbuiltins.py:11`). The frontend types
`bool(True)` as `bool`, and the compiled backends follow it; embedded
execution runs the call, gets Python's `True`, and Python's `~True` is `-2`.

## Expected

The author decided on 2026-12-10 (ADR `XXXD`):

- `gt4py.next.bool` is `numpy.bool`, the name of the boolean dtype in the
  array API standard and in NumPy 2. `bool(True)` after
  `from gt4py.next import bool` is a value of dtype `bool` on every backend,
  and `x ^ ~bool(True)` is `x`.
- Python's `bool` keeps its meaning as an annotation; its calls in a
  definition are rejected (issue draft 22).
- `gt4py.next.int` and `gt4py.next.float` stay Python's.

This change has to land before, or together with, the rejection of calls of
Python's `bool` (issue draft 22): at `main` the two are one object.

Breaking change, without a deprecation period: plain Python code in a module
that imports `bool` from `gt4py.next` gets NumPy's `bool`: `bool([])` is an
empty array, `isinstance(True, bool)` is `False`, `bool(1) + bool(1)` is
`True`. An `ast` search of `tests`, `src`, `docs` and `examples` found no
import of `bool` from `gt4py.next`, and one use of `gtx.bool`, as an
annotation (`test_scalar_args.py:47`). `typing_tests` do not use `gtx.bool`;
the effect on type checking of client code that annotates with it was not
checked.

## Cases

`literals/bool_constructor` (accepted, conforms at `main`) and
`literals/bool_constructor_values` (values; marker `uses_bool_constructor`,
an expected failure on the embedded backends in
`tests/next_tests/definitions.py`). Remove that entry of `EMBEDDED_SKIP_LIST`
when this is implemented: the fixture applies it imperatively, so it does not
turn into a failure by itself (PR #3082). The entry also applies to the JAX,
CuPy and torch embedded backends, which extend `EMBEDDED_SKIP_LIST`; the
deviation was shown on embedded NumPy and array-api-strict only.

## Where

- `src/gt4py/next/__init__.py:58` and `src/gt4py/next/ffront/fbuiltins.py`
  (`__all__`, `TYPE_BUILTINS`): export `numpy.bool` as `bool`; keep Python's
  `bool` for `fbuiltins`' own code and in `PYTHON_TYPE_BUILTINS`.
- `src/gt4py/next/ffront/func_to_foast.py:544-565`: the check of calls of type
  builtins goes by name; the rejection of Python's `bool` (issue draft 22) has
  to go by object, since `type_translation.from_value` gives both the same
  `ConstructorType`.
