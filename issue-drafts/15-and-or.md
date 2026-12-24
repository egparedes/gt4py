# feat[next]: `and` and `or` on scalar `bool`

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

Implements rule 4 of ADR `XXXB`, stated in the reference as `expr-boolop`.

## Reproducer

```python
import gt4py.next as gtx


@gtx.field_operator
def both(a: bool, b: bool) -> bool:
    return a and b
```

## Observed

``UnsupportedPythonFeatureError: Unsupported Python syntax: logical operators `and`, `or`.``
(`src/gt4py/next/ffront/func_to_foast.py:464`). The user guide documents this
(`docs/user/next/dsl/field-operators.md:190-194`).

## Expected

`and` and `or` apply to scalar `bool` operands, give `bool`, and short-circuit:
the right operand is evaluated only if the left one does not decide the
result. Other operand types, fields included, are rejected.

As in Python, the result is one of the operands. With a Python `bool` operand,
such as `not a`, and a typed one, the result is valid as the test of an `if`
or a conditional expression and as an operand of `and`, `or` and `not`, and
rejected as a value (issue draft 22).

## Cases

`expressions/boolop_and`, `expressions/boolop_or` and
`expressions/boolop_python_bool_condition` are strict xfails until this is
implemented.
