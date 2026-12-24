# fix[next]: reject statements after a `return`

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

The reference rule `stmt-reachable` (decision Q13 of the plan) rejects a
statement that follows a `return` on the same path.

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def unreachable(x: float64) -> float64:
    return x
    y: float64 = x
```

## Observed

Accepted at decoration; the statement after `return` is dropped.

## Expected

A `DSLError` at the first unreachable statement. This is a breaking change
for code that has such statements. It lands in one release with a changelog
entry, without a deprecation period.

## Cases

`statements/unreachable` is a strict xfail until this is fixed.
