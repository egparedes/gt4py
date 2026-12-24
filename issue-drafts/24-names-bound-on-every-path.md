# fix[next]: a name bound on every path that reaches its use is rejected when another branch returns

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

The reference rule `expr-name` accepts a local name wherever it is bound on
every path that reaches the use; a branch that ends in a `return` does not
reach it (ADR `XXXB` rule 5). The frontend accepts a name after an `if`
statement only when both branches bind it, even when one branch returns.

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def f(x: float64, c: bool) -> float64:
    if c:
        return x
    else:
        y = -x
    return y
```

## Observed

Decoration fails:

```
gt4py.next.errors.exceptions.UndefinedSymbolError: Undeclared symbol 'y'.
    11 |     return y
       |            ^ not defined at this point
```

Python runs `f` for both values of `c`: `return y` is reached only through
`y = -x`.

## Expected

`f` is accepted. After an `if` statement, a name is bound if every branch that
does not end in a `return` binds it.

## Cases

`expressions/name_bound_after_returning_branch` is a strict xfail until this is
fixed. It is a listed deviation of the implemented rule `expr-name`.

## Where

- `src/gt4py/next/ffront/field_operator_ast.py:184-195`
  (`IfStmt._collect_common_symbols`) keeps the names that both branches bind,
  without regard to a branch that returns.
- `src/gt4py/next/ffront/foast_to_gtir.py:192` lowers an `if` statement with
  the same common names, so the fix also touches the lowering.
