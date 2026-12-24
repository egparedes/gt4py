# fix[next]: `field_operator` applied to something other than a plain function fails an `assert`

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

```python
import gt4py.next as gtx


@gtx.field_operator
@staticmethod
def f(x: gtx.float64) -> gtx.float64:
    return x
```

The same happens for `gtx.field_operator(staticmethod(f))`, for example in a
class body. The case first came up in a test harness that stacked
`field_operator` on another decorator.

## Observed

A bare `AssertionError` with no message, from
`src/gt4py/next/ffront/decorator.py:664` (`field_operator_inner`), called from
`decorator.py:674` (`field_operator`).

## Expected

An error that says what was passed and what is expected, for example
`TypeError: field_operator expects a Python function, got 'staticmethod'`.
The same applies to `scan_operator` and `program` if they share the check.
Since this is a misuse of the Python API rather than invalid DSL code, a
`TypeError` fits as well as a `DSLError`. An `assert` is the wrong tool for
it: it disappears under `python -O`, and then the failure happens later and
somewhere else.

## Where

`src/gt4py/next/ffront/decorator.py:664`:

```python
assert isinstance(definition, types.FunctionType)
```
