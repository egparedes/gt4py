# fix[next]: a field operator with a path that does not return fails an internal assertion

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

```python
import gt4py.next as gtx


@gtx.field_operator
def f(x: gtx.float64) -> gtx.float64:
    if x < 0.0:
        return -x
```

## Observed

The decorator fails with:

```
AssertionError: Malformed block statement: expected a return statement in this
context, but none was found. Please submit a bug report.
```

The last frames are `ffront/foast_passes/type_deduction.py:303`
(`visit_FunctionDefinition`) and `type_deduction.py:123`
(`deduce_stmt_return_type`).

## Expected

A `DSLError` at decoration, pointing at the `if` statement (or the end of the
function), saying that not every path returns a value. The message's request
for a bug report shows the code assumes that earlier passes rule this case out,
and they do not.

## Where

- `src/gt4py/next/ffront/foast_passes/type_deduction.py:123`,
  `deduce_stmt_return_type`. The check belongs before this point, as a
  diagnostic on user code.
- Tests: `tests/next_tests/unit_tests/ffront_tests/test_type_deduction.py`
  for the rejection, and `test_diagnostic_messages.py` for the message.
