# fix[next]: chained assignment `b = c = a` fails an internal assertion

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

```python
import gt4py.next as gtx


@gtx.field_operator
def f(a: gtx.float64) -> gtx.float64:
    b = c = a
    return b + c
```

## Observed

A bare `AssertionError` at decoration. The last frames are
`src/gt4py/next/ffront/func_to_foast.py:405` (`visit_Name`) and
`src/gt4py/next/ffront/dialect_parser.py:238` (`get_location`), where
`assert hasattr(node, "lineno")` fails.

The frontend already means to support this. `SingleAssignTargetPass` splits
`b = c = a` into `__sat_tmp0 = a; b = __sat_tmp0; c = __sat_tmp0`, and its
docstring shows that. The `ast.Name` nodes it creates for the right-hand sides
have no source location.

## Expected

The definition is accepted, and `f(1.0)` returns `2.0`, as the pass intends.
`b = c = a` binds both names to the value of `a`.

## Where

- `src/gt4py/next/ffront/ast_passes/simple_assign.py:89`, in
  `SingleAssignTargetPass.visit_Assign`:

  ```python
  new_assign.value = ast.Name(id=synthetic_target.id, ctx=ast.Load())
  ```

  The new `ast.Name` needs `ast.copy_location(..., node)`, as the synthetic
  target gets at line 81.
- `FixMissingLocations` runs at `src/gt4py/next/ffront/dialect_parser.py:184`,
  before the preprocessing passes at line 190, so it cannot cover nodes those
  passes create.
- The assertion that fails is in `dialect_parser.py:238`, `get_location`.
