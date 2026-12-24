# fix[next]: an expression statement in a field operator crashes the frontend

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

```python
import gt4py.next as gtx


@gtx.field_operator
def f(x: gtx.float64) -> gtx.float64:
    x + 1.0
    return x


@gtx.field_operator
def g(x: gtx.float64, c: bool) -> gtx.float64:
    if c:
        """A note inside a branch."""
        y = x
    else:
        y = -x
    return y


@gtx.field_operator
def double(x: gtx.float64) -> gtx.float64:
    return x + x


@gtx.field_operator
def h(x: gtx.float64) -> gtx.float64:
    double(x)
    return x
```

## Observed

`f`, `g` and `h` fail at decoration with a validation error from the AST
data model, not a `DSLError`:

```
TypeError: 'BlockStmt.stmts' must be <class 'gt4py.next.ffront.field_operator_ast.Stmt'>
(got 'xᐞ0 + 1.0' which is a <class 'gt4py.next.ffront.field_operator_ast.BinOp'>).
```

For `g`, the error names the string `'A note inside a branch.'`, and for `h`
the call `doubleᐞ0(xᐞ0)`. The last frame is
`src/gt4py/eve/type_validation.py:447`, `_is_instance_of`. An expression
statement in a `scan_operator` fails the same way.

A string statement directly in the function body, not only as the first
statement, is accepted, because `ast_passes/remove_docstrings.py` removes every
string statement at the top level of the body. The same string inside an `if`
branch is not removed and crashes as shown.

## Expected

- In a field operator or a scan operator, an expression statement other than
  a string, such as `x + 1.0` or `double(x)`, has no effect, since these
  definitions have no side effects. It is rejected with a `DSLError`
  ("an expression statement has no effect"). In a program, a call statement
  such as `fop(x, out=y)` is the normal form of a statement and stays valid.
- A string statement is accepted anywhere in a body and has no effect, at
  every nesting level. Today, only the ones at the top level of the body are
  removed.

## Cases

`statements/expression_statement`, `statements/expression_statement_call` and
`statements/string_in_branch` are strict xfails until this is fixed. They are
listed deviations of the implemented rule `stmt-no-effect`.

## Where

- `src/gt4py/next/ffront/func_to_foast.py:401-402`: `visit_Expr` returns the
  expression itself (`return self.visit(node.value)`). `_visit_stmts` (line 499)
  then puts that expression into `BlockStmt.stmts`, where the data model
  rejects it. `visit_Expr` should drop a string and raise a `DSLError` for
  anything else.
- `src/gt4py/next/ffront/ast_passes/remove_docstrings.py:47-49`
  (`visit_FunctionDef`) filters only `node.body`, not nested blocks.
