# fix[next]: reading a module attribute that is not a number crashes the frontend, or is accepted

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

A definition can read an attribute of a captured module, as in `math.pi` or
`dims.KDim`: the frontend wraps the module in a `NamespaceProxy` and types the
attribute from its value. The reference rule `expr-attribute` makes this part
of the language: such an attribute is a captured value, and an attribute that
is not one is rejected, as a captured name bound to it is. When the value is
not one the frontend can type, it crashes instead of rejecting the
definition, and a string is accepted. A captured name bound to the same value
is rejected properly.

## Reproducer

Each definition on its own, since the first two stop the module at
decoration:

```python
import enum
import math
import string

import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def function_attribute(x: float64) -> float64:
    y = math.factorial
    return x


@gtx.field_operator
def private_attribute(x: float64) -> float64:
    y = math.__name__
    return x


@gtx.field_operator
def string_attribute(x: float64) -> float64:
    y = string.digits
    return x


F = math.factorial


@gtx.field_operator
def captured_function(x: float64) -> float64:
    y = F
    return x


class Constants(enum.Enum):
    TMELT = 273.15


@gtx.field_operator
def plain_enum_member(t: float64) -> float64:
    return t - Constants.TMELT
```

## Observed

| Definition | At decoration |
|---|---|
| `function_attribute` | `ValueError: Type <class 'builtin_function_or_method'> not supported` (`src/gt4py/next/type_system/type_translation.py:127`, reached from `NamespaceProxy.__getattr__`, line 308) |
| `private_attribute` | `AttributeError: __name__` (`type_translation.py:303`: the proxy refuses every name that starts with `_`) |
| `string_attribute` | accepted |
| `captured_function` | rejected: "Unexpected object 'F' of type '<class 'builtin_function_or_method'>' encountered." |
| `plain_enum_member` | accepted: the member is folded to its value, `273.15` (`closure_var_folding.py:59-60`), although Python's `t - Constants.TMELT` raises `TypeError` |

## Expected

Each of the first three definitions, and `plain_enum_member`, is rejected
with a `DSLError` at the attribute, as `captured_function` is. A module
attribute that is a number, such as `math.pi`, stays valid, as it is today,
and so does a member of an `Enum` whose base is a dtype or a Python number
type. `string_attribute` and `plain_enum_member` are accepted today, so
rejecting them is a breaking change.
It lands in one release with a changelog entry, without a deprecation
period.

## Cases

`expressions/attribute_module_function`, `expressions/attribute_module_private`,
`expressions/attribute_module_string` and `expressions/attribute_enum_plain`
are listed deviations (strict xfails) until this is fixed.

## Where

`src/gt4py/next/ffront/foast_passes/type_deduction.py:543-549`
(`visit_Attribute`) types the attribute as `getattr(new_value.type,
node.attr)`. For a module, that calls `NamespaceProxy.__getattr__`
(`type_translation.py:289-308`), which passes the attribute's value to
`from_value` and lets its `ValueError` escape, and raises `AttributeError` for
a name that starts with `_`. Turning both into a `DSLError` at the attribute
fixes the first two definitions. The string is typed `string`, as a string
literal is; rejecting it is the fix of issue draft 18 for string values.
`ClosureVarFolding.visit_Attribute`
(`src/gt4py/next/ffront/foast_passes/closure_var_folding.py:52-63`) folds
every `Enum` member to its `value`; it would keep only members whose class
derives from a dtype or a Python number type.
