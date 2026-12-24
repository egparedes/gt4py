# fix[next]: reject parameter defaults, `*args`, `**kwargs`, `str` parameters and string values

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

The reference rules `def-param-kind` (C12) and `type-param` reject these
parameters, and the catalogue of excluded constructs (`syntax-excluded`)
rejects string values; the frontend accepts them.

## Reproducer

```python
import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def default(x: float64 = 1.0) -> float64:
    return x


@gtx.field_operator
def varargs(*x: float64) -> float64:
    return 1.0


@gtx.field_operator
def varkw(**x: float64) -> float64:
    return 1.0


@gtx.field_operator
def text(s: str, x: float64) -> float64:
    return x


@gtx.field_operator
def text_value(x: float64) -> float64:
    y = "a"
    return x
```

## Observed

All five are accepted at decoration; `return "a"` is accepted too, with the
return type `string`. A positional-only parameter
(`def f(x: float64, /)`) is rejected, but with a misleading message,
`Undeclared symbol 'x'.`

## Expected

Each is rejected with a `DSLError` that names the construct:

- a parameter default, `*args`, `**kwargs` and positional-only parameters
  (decisions Q13 and D6 of the plan);
- a parameter of type `str`: `ScalarKind.STRING` stays only for string
  constants in type constructors (`foast_to_gtir.py:548-557`);
- a string value anywhere else in a body, as in `y = "a"` (found in phase 1,
  when porting the earlier test `expr_string`).

Keyword-only parameters crash today (issue draft 05); they are rejected the
same way. Rejecting what is accepted today is a breaking change. It lands in
one release with a changelog entry, without a deprecation period.

## Cases

`syntax/def_param_default`, `syntax/def_param_varargs`,
`syntax/def_param_varkw` and `datatypes/param_str` are strict xfails until this
is fixed. So is `syntax/excluded_string_value`, as a listed deviation of the
implemented rule `syntax-excluded`.

## Where

`src/gt4py/next/ffront/func_to_foast.py` (the definition's `ast.arguments`)
and `src/gt4py/next/type_system/type_translation.py:55` (`str`). String
constants get their type in `func_to_foast.py:573-582` (`visit_Constant`),
through the same translation.
