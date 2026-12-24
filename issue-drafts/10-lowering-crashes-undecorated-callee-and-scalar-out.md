# fix[next]: programs that embedded runs crash in lowering (undecorated callee; scalar result written to a field)

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

In both cases, decoration succeeds and embedded execution gives a result. The
compiled path (`gtx.itir_python` below; it shares the lowering with the other
compiled backends) fails with an internal exception. Whether these programs
should be valid is a language decision. Until it is made, they should be
rejected with a `DSLError` on every backend, embedded included.

## Case 1: a plain Python function called from a field operator

```python
import gt4py.next as gtx

I = gtx.Dimension("I")
IField = gtx.Field[gtx.Dims[I], gtx.float64]


def helper(x: gtx.float64) -> gtx.float64:  # no decorator
    return x + 1.0


@gtx.field_operator
def use(a: IField, x: gtx.float64) -> IField:
    return a + helper(x)


if __name__ == "__main__":
    for backend in (None, gtx.itir_python):
        out = gtx.zeros({I: 3})
        use.with_backend(backend)(gtx.ones({I: 3}), 2.0, out=out)
        print(out.asnumpy())
```

**Observed:**

- Embedded prints `[4. 4. 4.]`.
- `gtx.itir_python` raises `gt4py.eve.exceptions.EveValueError: Symbols
  {SymbolRef('helper')} not found.` It comes from
  `src/gt4py/eve/traits.py:106` (`_validate_symbol_refs`), while building the
  `itir.Program` in `src/gt4py/next/ffront/past_to_itir.py:269`
  (`visit_Program`).

**Expected:** a `DSLError` at decoration, "`helper` is not a field operator or
a GT4Py builtin". If the call is later made valid, it should then work on
every backend.

**Where:** type deduction gives `helper` a plain function type built from its
annotations (printed as `FunctionType (float64) -> float64`), so the call is
accepted. `foast_to_gtir` emits a call to a symbol that
only operators and builtins provide (`function_definitions` in
`past_to_itir.py`). The check belongs in
`src/gt4py/next/ffront/foast_passes/type_deduction.py` (`visit_Call`). It
should reject callees that are neither GT4Py callables nor builtins.

## Case 2: a scalar-returning field operator called with a field `out`

```python
import numpy as np

import gt4py.next as gtx

I = gtx.Dimension("I")


@gtx.field_operator
def double(x: gtx.float64) -> gtx.float64:  # scalar signature
    return 2.0 * x


if __name__ == "__main__":
    for backend in (None, gtx.itir_python):
        out = gtx.zeros({I: 3})
        double.with_backend(backend)(gtx.as_field([I], np.array([1.0, 2.0, 3.0])), out=out)
        print(out.asnumpy())
        out = gtx.zeros({I: 3})
        double.with_backend(backend)(3.0, out=out)
        print(out.asnumpy())
```

**Observed:**

- Embedded prints `[2. 4. 6.]` for the field argument and `[6. 6. 6.]` for
  the scalar argument.
- `gtx.itir_python` raises a bare `AssertionError` for both, from
  `src/gt4py/next/ffront/foast_to_past.py:115-117` (`__call__`):

  ```python
  assert arg_types[-1] == type_info.return_type(
      type_, with_args=list(arg_types), with_kwargs=kwarg_types
  )
  ```

  `out` is a field, and the operator returns a scalar.

Inside a field operator, the same call is already rejected properly:
`return double(a)` with a field `a` raises
`DSLError: Invalid argument types in call to 'double'`.

**Expected:** the direct call checks `out` against the return type, as a
program does ("The type of `out` must be the type returned by the operator",
`docs/user/next/dsl/programs.md`). A mismatch raises a `DSLError` on every
backend, before embedded execution starts.
