# Excluded constructs

Python constructs that are not part of the language are rejected wherever they
appear in a definition. The catalogue lists them with their disposition:
**excluded** constructs are left out by design, and **not-yet** constructs may
become part of the language later. Both are rejected.

<!-- generated: rules-excluded -->

| Rule                                          | Statement                                                       | Status      |
| --------------------------------------------- | --------------------------------------------------------------- | ----------- |
| {ref}`syntax-excluded <rule-syntax-excluded>` | Constructs of the catalogue of excluded constructs are rejected | implemented |

<!-- end generated: rules-excluded -->

(rule-syntax-excluded)=

## `syntax-excluded`: the catalogue

A definition that contains a construct of this catalogue is rejected. Where
a node also serves a valid construct, the catalogue entry covers only what its
construct column says. A starred target in tuple unpacking, `a, *b = t`, is
valid ({ref}`rule-stmt-unpack`); only starred call arguments and starred
tuple elements are excluded. A keyword argument, `g(x=e)`, is valid
({ref}`rule-expr-call`); only `**` is excluded. A tuple, as a value or as an
unpacking target, is valid; only a tuple nested in a target is excluded.

<!-- generated: excluded -->

| Construct                                                                                       | Node                   | Disposition | At `main`                                              | Case                                      |
| ----------------------------------------------------------------------------------------------- | ---------------------- | ----------- | ------------------------------------------------------ | ----------------------------------------- |
| `for` loop                                                                                      | `ast.For`              | excluded    | rejected, with a hint                                  | `syntax/excluded_for`                     |
| `while` loop                                                                                    | `ast.While`            | excluded    | rejected, with a hint                                  | `syntax/excluded_while`                   |
| list comprehension                                                                              | `ast.ListComp`         | excluded    | rejected, with a hint                                  | `syntax/excluded_list_comprehension`      |
| set comprehension                                                                               | `ast.SetComp`          | excluded    | rejected, with a hint                                  |                                           |
| dictionary comprehension                                                                        | `ast.DictComp`         | excluded    | rejected, with a hint                                  |                                           |
| generator expression                                                                            | `ast.GeneratorExp`     | excluded    | rejected, with a hint                                  |                                           |
| `lambda`                                                                                        | `ast.Lambda`           | excluded    | rejected, with a hint                                  | `syntax/excluded_lambda`                  |
| `try` statement                                                                                 | `ast.Try`              | excluded    | rejected, with a hint                                  | `syntax/excluded_try`                     |
| `try` statement with `except*`                                                                  | `ast.TryStar`          | excluded    | rejected, with a hint                                  |                                           |
| `raise` statement                                                                               | `ast.Raise`            | excluded    | rejected, with a hint                                  | `syntax/excluded_raise`                   |
| `with` statement                                                                                | `ast.With`             | excluded    | rejected, with a hint                                  |                                           |
| `assert` statement                                                                              | `ast.Assert`           | excluded    | rejected, with a hint                                  | `syntax/excluded_assert`                  |
| class definition                                                                                | `ast.ClassDef`         | excluded    | rejected, with a hint                                  |                                           |
| f-string                                                                                        | `ast.JoinedStr`        | excluded    | rejected, with a hint                                  | `syntax/excluded_fstring`                 |
| t-string (Python 3.14)                                                                          | `ast.TemplateStr`      | excluded    | rejected, with a hint                                  |                                           |
| `match` statement                                                                               | `ast.Match`            | excluded    | rejected, with a hint                                  | `syntax/excluded_match`                   |
| nested function definition                                                                      | `ast.FunctionDef`      | not-yet     | rejected                                               | `syntax/excluded_nested_def`              |
| `async def`, `async for` and `async with`                                                       | `ast.AsyncFunctionDef` | excluded    | rejected                                               | `syntax/excluded_async_def`               |
| type parameters `def f[T]`                                                                      | `ast.TypeVar`          | not-yet     | accepted (issue draft `28-type-parameters-ignored`)    | `syntax/excluded_type_parameters`         |
| `type` statement inside a definition                                                            | `ast.TypeAlias`        | excluded    | rejected                                               | `syntax/excluded_type_statement`          |
| augmented assignment `x += e`                                                                   | `ast.AugAssign`        | not-yet     | rejected                                               | `syntax/excluded_augassign`               |
| `global` and `nonlocal`                                                                         | `ast.Global`           | excluded    | crash (issue draft `05-global-and-keyword-only-crash`) | `syntax/excluded_global`                  |
| `del` statement                                                                                 | `ast.Delete`           | excluded    | rejected                                               | `syntax/excluded_del`                     |
| `yield`, `yield from` and `await`                                                               | `ast.Yield`            | excluded    | rejected                                               | `syntax/excluded_yield`                   |
| `import` inside a definition                                                                    | `ast.Import`           | excluded    | rejected                                               | `syntax/excluded_import`                  |
| `from … import` inside a definition                                                             | `ast.ImportFrom`       | excluded    | rejected                                               | `syntax/excluded_import_from`             |
| list, set and dictionary displays                                                               | `ast.List`             | excluded    | rejected                                               | `syntax/excluded_list_display`            |
| assignment expression `:=`                                                                      | `ast.NamedExpr`        | not-yet     | rejected                                               | `syntax/excluded_walrus`                  |
| `is`, `is not`, `in` and `not in`                                                               | `ast.Is`               | excluded    | rejected                                               | `syntax/excluded_identity`                |
| chained comparison `a < b < c`                                                                  | `ast.Compare`          | not-yet     | rejected                                               | `syntax/excluded_chained_comparison`      |
| slices                                                                                          | `ast.Slice`            | not-yet     | rejected                                               | `syntax/excluded_slice`                   |
| starred call arguments `g(*t)` and tuple elements `(*t, x)`                                     | `ast.Starred`          | not-yet     | rejected                                               | `syntax/excluded_starred_argument`        |
| `**` call arguments `g(**p)`                                                                    | `ast.keyword`          | excluded    | crash (issue draft `26-double-starred-argument-crash`) | `syntax/excluded_double_starred_argument` |
| nested unpacking targets `a, (b, c) = t`                                                        | `ast.Tuple`            | not-yet     | crash (issue draft `27-unpacking-target-crash`)        | `syntax/excluded_nested_unpacking`        |
| matrix multiplication `@`                                                                       | `ast.MatMult`          | excluded    | rejected                                               |                                           |
| `None`, `...`, bytes, string and complex values                                                 | `ast.Constant`         | excluded    | rejected                                               | `syntax/excluded_none`                    |
| calls of Python functions other than definitions and GT4Py builtins                             | `ast.Call`             | excluded    | rejected                                               | `syntax/excluded_python_builtin`          |
| method calls, and attributes of values other than named collections, modules and `Enum` classes | `ast.Attribute`        | excluded    | crash (issue draft `01-attribute-access-crash`)        | `syntax/excluded_method_call`             |

<!-- end generated: excluded -->

```{literalinclude} ../../../../tests/next_tests/reference_cases/syntax/excluded_for.py
---
start-at: import
caption: Rejected (`syntax/excluded_for`)
---
```

**Known defects.** `global` and `nonlocal`, method calls or attributes of
scalars and tuples, `**` call arguments and nested unpacking targets crash the
frontend instead of being rejected (issue drafts 05, 01, 26 and 27). A string
value, as in `y = "a"`, is accepted, although `None` and complex values are
rejected (`syntax/excluded_string_value`, issue draft 18). Type parameters,
`def f[T]`, are accepted and ignored (`syntax/excluded_type_parameters`,
issue draft 28).
