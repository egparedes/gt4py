# fix[next]: `global` and keyword-only parameters crash an AST pass of the frontend

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

```python
import gt4py.next as gtx


@gtx.field_operator
def uses_global(x: gtx.float64) -> gtx.float64:
    global y
    return x


@gtx.field_operator
def keyword_only(*, x: gtx.float64) -> gtx.float64:
    return x
```

## Observed

| Definition | Exception at decoration |
|---|---|
| `global y` | `AttributeError: 'str' object has no attribute '_fields'` |
| `*, x` | `AttributeError: 'NoneType' object has no attribute '_fields'` |

Both come from `src/gt4py/next/ffront/ast_passes/simple_assign.py:31`
(`generic_visit`), called from `simple_assign.py:27` (`visit`).

## Expected

- `global` (and `nonlocal`) has no meaning in a field operator. It should be
  rejected with an `UnsupportedPythonFeatureError`, like `try` or `with`. An
  entry in `_UNSUPPORTED_FEATURE_HINTS` (`src/gt4py/next/ffront/dialect_parser.py`)
  would do it, provided the check runs before this pass.
- A keyword-only parameter is rejected with a `DSLError` saying that
  keyword-only parameters are not supported. Accepting them would be a
  separate feature: the definition parser does not read them, and type
  deduction builds every operator signature with an empty keyword-only set
  (`foast_passes/type_deduction.py:312`).

## Where

`src/gt4py/next/ffront/ast_passes/simple_assign.py:28-34`, `generic_visit`:

```python
for field, old_value in ast.iter_fields(node):
    if isinstance(old_value, list):
        new_values = [i for j in old_value for i in self.visit(j)]
```

It visits every element of every list field, but some `ast` list fields hold
other things than nodes:

- `ast.Global.names` and `ast.Nonlocal.names` hold strings;
- `ast.arguments.kw_defaults` holds `None` for a keyword-only parameter
  without a default.

Only `ast.AST` elements should be visited; others should be kept as they are.
