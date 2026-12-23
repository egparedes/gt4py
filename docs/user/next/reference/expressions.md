# Expressions

This chapter gives the type of each expression of the scalar fragment.

<!-- generated: rules-expressions -->

| Rule                                                | Statement                                                                                                                             | Status                                            |
| --------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------------- |
| {ref}`expr-binop-dtype <rule-expr-binop-dtype>`     | The operands of a binary operator other than `**` have the same dtype                                                                 | implemented                                       |
| {ref}`expr-arith <rule-expr-arith>`                 | `+`, `-`, `*` and unary `+` and `-` apply to numeric dtypes and keep the dtype                                                        | implemented                                       |
| {ref}`expr-truediv-float <rule-expr-truediv-float>` | `/` on a floating-point dtype keeps the dtype                                                                                         | implemented                                       |
| {ref}`expr-truediv-int <rule-expr-truediv-int>`     | `/` on an integer dtype gives `float64`                                                                                               | proposed (issue draft `14-integer-true-division`) |
| {ref}`expr-floordiv <rule-expr-floordiv>`           | `//` applies to numeric dtypes and keeps the dtype                                                                                    | implemented                                       |
| {ref}`expr-mod <rule-expr-mod>`                     | `%` applies to integer dtypes and keeps the dtype                                                                                     | implemented                                       |
| {ref}`expr-pow <rule-expr-pow>`                     | `**` follows the array API standard: numeric operands of one kind, promoted; an integer base takes no negative Python-number exponent | proposed (issue draft `17-power-operand-types`)   |
| {ref}`expr-compare <rule-expr-compare>`             | Comparisons apply to numeric operands of one dtype and give `bool`                                                                    | implemented                                       |
| {ref}`expr-bitwise <rule-expr-bitwise>`             | `&`, `\|`, `^` and `~` apply to `bool` only; there are no shifts                                                                      | implemented                                       |
| {ref}`expr-not <rule-expr-not>`                     | `not` applies to a scalar `bool` and gives a Python `bool`                                                                            | implemented                                       |
| {ref}`expr-boolop <rule-expr-boolop>`               | `and` and `or` apply to scalar `bool` operands and short-circuit                                                                      | proposed (issue draft `15-and-or`)                |
| {ref}`expr-ifexp <rule-expr-ifexp>`                 | A conditional expression has a scalar `bool` test and branches of one type                                                            | implemented                                       |
| {ref}`expr-call <rule-expr-call>`                   | A call to a definition matches its parameters, positionally or by keyword                                                             | implemented                                       |
| {ref}`expr-attribute <rule-expr-attribute>`         | Attribute access reads a field of a named collection, or a captured value through a module or an `Enum` class                         | implemented                                       |
| {ref}`expr-name <rule-expr-name>`                   | A name is a parameter, a local bound on every path to the use, or a captured value                                                    | implemented                                       |

<!-- end generated: rules-expressions -->

## Operators

Each operator applies to operands of the kinds the table gives, both of one
dtype unless the operator's rule says otherwise. Any other operand types are
rejected.

<!-- generated: operators -->

| Operator | Operand dtypes                                   | Result                                                                                    | Rule                                                                                                 | At `main`, where different                                         |
| -------- | ------------------------------------------------ | ----------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------ |
| `a + b`  | signed integer, unsigned integer, floating-point | the operand dtype                                                                         | {ref}`expr-arith <rule-expr-arith>`                                                                  |                                                                    |
| `a - b`  | signed integer, unsigned integer, floating-point | the operand dtype                                                                         | {ref}`expr-arith <rule-expr-arith>`                                                                  |                                                                    |
| `a * b`  | signed integer, unsigned integer, floating-point | the operand dtype                                                                         | {ref}`expr-arith <rule-expr-arith>`                                                                  |                                                                    |
| `a / b`  | signed integer, unsigned integer, floating-point | signed integer: `float64`; unsigned integer: `float64`; floating-point: the operand dtype | {ref}`expr-truediv-float <rule-expr-truediv-float>`, {ref}`expr-truediv-int <rule-expr-truediv-int>` | the operand dtype for every kind                                   |
| `a // b` | signed integer, unsigned integer, floating-point | the operand dtype                                                                         | {ref}`expr-floordiv <rule-expr-floordiv>`                                                            |                                                                    |
| `a % b`  | signed integer, unsigned integer                 | the operand dtype                                                                         | {ref}`expr-mod <rule-expr-mod>`                                                                      |                                                                    |
| `a ** b` | signed integer, unsigned integer, floating-point | the operand dtype                                                                         | {ref}`expr-pow <rule-expr-pow>`                                                                      | any two non-`bool` dtypes; the result has the left operand's dtype |
| `a < b`  | signed integer, unsigned integer, floating-point | `bool`                                                                                    | {ref}`expr-compare <rule-expr-compare>`                                                              |                                                                    |
| `a <= b` | signed integer, unsigned integer, floating-point | `bool`                                                                                    | {ref}`expr-compare <rule-expr-compare>`                                                              |                                                                    |
| `a > b`  | signed integer, unsigned integer, floating-point | `bool`                                                                                    | {ref}`expr-compare <rule-expr-compare>`                                                              |                                                                    |
| `a >= b` | signed integer, unsigned integer, floating-point | `bool`                                                                                    | {ref}`expr-compare <rule-expr-compare>`                                                              |                                                                    |
| `a == b` | signed integer, unsigned integer, floating-point | `bool`                                                                                    | {ref}`expr-compare <rule-expr-compare>`                                                              |                                                                    |
| `a != b` | signed integer, unsigned integer, floating-point | `bool`                                                                                    | {ref}`expr-compare <rule-expr-compare>`                                                              |                                                                    |
| `a & b`  | `bool`                                           | the operand dtype                                                                         | {ref}`expr-bitwise <rule-expr-bitwise>`                                                              |                                                                    |
| `a \| b` | `bool`                                           | the operand dtype                                                                         | {ref}`expr-bitwise <rule-expr-bitwise>`                                                              |                                                                    |
| `a ^ b`  | `bool`                                           | the operand dtype                                                                         | {ref}`expr-bitwise <rule-expr-bitwise>`                                                              |                                                                    |
| `a << b` | none                                             | the operand dtype                                                                         | {ref}`expr-bitwise <rule-expr-bitwise>`                                                              |                                                                    |
| `a >> b` | none                                             | the operand dtype                                                                         | {ref}`expr-bitwise <rule-expr-bitwise>`                                                              |                                                                    |
| `-a`     | signed integer, unsigned integer, floating-point | the operand dtype                                                                         | {ref}`expr-arith <rule-expr-arith>`                                                                  |                                                                    |
| `+a`     | signed integer, unsigned integer, floating-point | the operand dtype                                                                         | {ref}`expr-arith <rule-expr-arith>`                                                                  |                                                                    |
| `~a`     | `bool`                                           | the operand dtype                                                                         | {ref}`expr-bitwise <rule-expr-bitwise>`                                                              |                                                                    |
| `not a`  | `bool`                                           | the operand dtype                                                                         | {ref}`expr-not <rule-expr-not>`                                                                      |                                                                    |

<!-- end generated: operators -->

(rule-expr-binop-dtype)=

### `expr-binop-dtype`: operands of one dtype

The two operands of a binary operator other than `**` have the same dtype.
Operands of different dtypes are rejected, also when one dtype could represent
every value of the other.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/binop_mixed_width.py
:start-at: import
:caption: Rejected: `int32` and `int64` (`expressions/binop_mixed_width`)
```

(rule-expr-arith)=

### `expr-arith`: arithmetic

`a + b`, `a - b` and `a * b`, and the unary `+a` and `-a`, apply to numeric
operands and have their dtype. They do not apply to `bool`.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/arith_float32.py
---
start-at: import
caption: Accepted (`expressions/arith_float32`)
---
```

(rule-expr-truediv-float)=

### `expr-truediv-float`: true division of floating-point values

`a / b` on floating-point operands has their dtype.

(rule-expr-truediv-int)=

### `expr-truediv-int`: true division of integers

`a / b` on integer operands has type `float64`, for every integer dtype.

**Proposed.** GT4Py gives `a / b` the integer dtype of its operands today
(issue draft 14).

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/truediv_int.py
:start-at: import
:caption: Accepted, proposed: the result is `float64` (`expressions/truediv_int`)
```

(rule-expr-floordiv)=

### `expr-floordiv`: floor division

`a // b` applies to numeric operands and has their dtype. Its value is given in
{ref}`rule-num-floor`.

(rule-expr-mod)=

### `expr-mod`: remainder

`a % b` applies to integer operands and has their dtype. It does not apply to
floating-point operands. Its value is given in {ref}`rule-num-floor`.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/mod_float.py
---
start-at: import
caption: Rejected (`expressions/mod_float`)
---
```

(rule-expr-pow)=

### `expr-pow`: power

`a ** b` applies to numeric operands of one kind, where integer is one kind
for signed and unsigned dtypes. The result type comes from the type promotion
rules of the Python array API standard (version 2025.12): operands of one
signedness promote to the wider dtype, and signed and unsigned integers as in
this table.

<!-- generated: promotion -->

| Signed  | Unsigned | Result  |
| ------- | -------- | ------- |
| `int8`  | `uint8`  | `int16` |
| `int16` | `uint8`  | `int16` |
| `int32` | `uint8`  | `int32` |
| `int64` | `uint8`  | `int64` |
| `int8`  | `uint16` | `int32` |
| `int16` | `uint16` | `int32` |
| `int32` | `uint16` | `int32` |
| `int64` | `uint16` | `int64` |
| `int8`  | `uint32` | `int64` |
| `int16` | `uint32` | `int64` |
| `int32` | `uint32` | `int64` |
| `int64` | `uint32` | `int64` |

<!-- end generated: promotion -->

Operands without a promotion are rejected: an integer with a floating-point
operand, and a signed integer with `uint64`. A Python number as exponent takes
the dtype of the base ({ref}`rule-lit-context`), so `x ** 2` is valid for a
floating-point `x`, and `i ** 2.0` is not valid for an integer `i`.

An integer base with a negative exponent that is a known Python number, as in
`i ** -1`, is rejected: Python execution raises an error there. With a
negative exponent of a typed operand, the result is undefined
({ref}`rule-num-undefined`). Between two Python numbers, `**` is evaluated as
Python evaluates it ({ref}`rule-lit-fold`).

**Proposed.** GT4Py accepts any two non-`bool` operands today and gives the
result the dtype of the base (issue draft 17).

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/pow_float_int_variable.py
:start-at: import
:caption: Rejected, proposed: a floating-point base and an integer exponent (`expressions/pow_float_int_variable`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/pow_int_negative_literal.py
---
start-at: import
caption: Rejected, proposed: an integer base and a negative Python-number exponent (`expressions/pow_int_negative_literal`)
---
```

(rule-expr-compare)=

### `expr-compare`: comparisons

`<`, `<=`, `>`, `>=`, `==` and `!=` apply to numeric operands of one dtype and
have type `bool`. Comparing two `bool` values with `==` or `!=` is rejected.
A chained comparison such as
`a < b < c` is an excluded construct.

(rule-expr-bitwise)=

### `expr-bitwise`: bitwise operators

`a & b`, `a | b`, `a ^ b` and `~a` apply to `bool` operands only and have type
`bool`; `~a` is the logical negation of a typed `bool`. `~` on a Python `bool`,
such as `~True` or `~(not a)`, is rejected, because Python gives an integer
there (`~True == -2`; {ref}`rule-lit-fold`, {ref}`rule-lit-no-dtype`). There
are no shift operators. The bitwise operators on integers are rejected.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/bitwise_bool.py
---
start-at: import
caption: Accepted (`expressions/bitwise_bool`)
---
```

(rule-expr-not)=

### `expr-not`: `not`

`not a` applies to a scalar `bool`. Its result is a Python `bool`, as in
Python execution, where `not` always gives one: it can be the test of an `if`,
or the operand of an operator with a typed `bool`, but not a returned value
({ref}`rule-lit-no-dtype`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/not_bool.py
---
start-at: import
caption: Accepted (`expressions/not_bool`)
---
```

(rule-expr-boolop)=

### `expr-boolop`: `and` and `or`

`a and b` and `a or b` apply to scalar `bool` operands and have type `bool`.
They short-circuit: `b` is evaluated only if `a` does not decide the result.
As in Python, the result is one of the operands. With a Python `bool`
operand, such as `not a`, and a typed one, the result is valid as a test or
as an operand of `and`, `or` and `not`, and rejected as a value
({ref}`rule-lit-no-dtype`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/boolop_python_bool_condition.py
---
start-at: import
caption: 'Accepted, proposed: a Python `bool` operand in a test (`expressions/boolop_python_bool_condition`)'
---
```

**Proposed.** GT4Py rejects `and` and `or` today (issue draft 15).

## Other expressions

(rule-expr-ifexp)=

### `expr-ifexp`: conditional expressions

In `x if c else y`, the test `c` is a scalar `bool`, and `x` and `y` have the
same type, which is the type of the expression. Two Python numbers of one kind
give a Python number; a Python number and a typed value are rejected
({ref}`rule-lit-no-dtype`). Only the selected branch is evaluated
({ref}`rule-num-selected-branch`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/ifexp_branch_types.py
:start-at: import
:caption: Rejected: branches of different types (`expressions/ifexp_branch_types`)
```

(rule-expr-call)=

### `expr-call`: calls

A call to a definition passes one argument per parameter, positionally or by
keyword, each of the parameter's type. The call has the definition's return
type.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/call_keyword.py
:start-at: import
:caption: Accepted: keyword arguments (`expressions/call_keyword`)
```

The callee is a name. A function read as an attribute of a module, as in
`gtx.float64(2.0)` or `gtx.minimum(x, y)`, is not called, although the
attribute itself is a captured value ({ref}`rule-expr-attribute`): import the
function by name instead, as in `from gt4py.next import float64`. Calling a
dimension, as in `dims.E2CDim(0)`, belongs to the field layer.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/call_module_attribute.py
:start-at: import
:caption: Rejected: a call through a module attribute (`expressions/call_module_attribute`)
```

(rule-expr-attribute)=

### `expr-attribute`: attributes

`p.f` reads the field `f` of a named collection `p`. `m.a` reads the
attribute `a` of a captured module or `Enum` class `m`: the attribute is a
captured value ({ref}`rule-def-unit`), read when the definition is decorated,
and typed as one. A Python number read this way is a Python number
({ref}`rule-lit-capture`), and a member of an `Enum` class whose base is a
dtype has that dtype. An attribute can itself be a module, as in
`pkg.mod.attr`. A dimension read this way, as in `dims.KDim`, belongs to the
field layer. The module or class itself is not a value, so it can only be
read through its attributes, and a member of an `Enum` class whose base is
neither a dtype nor a Python number type is not a value either: Python's
`t - Constants.TMELT` raises for a plain `Enum` member.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/attribute_module_number.py
:start-at: import
:caption: Accepted: a number read from a module (`expressions/attribute_module_number`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/attribute_enum_member.py
:start-at: import
:caption: Accepted: a member of an `Enum` of `float32` (`expressions/attribute_enum_member`)
```

Any other attribute access is rejected: an unknown field; an attribute of a
scalar or a tuple; an attribute of a module that is not a captured value,
such as a function or a string; and an attribute of a class that is neither a
named collection nor an `Enum` class.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/attribute_plain_class.py
:start-at: import
:caption: Rejected: an attribute of a plain class (`expressions/attribute_plain_class`)
```

**Known defect.** GT4Py crashes on an unknown field and on an attribute of a
scalar or a tuple (issue draft 01). It crashes on a module attribute that is a
function or whose name starts with `_`, and accepts one that is a string or
a member of a plain `Enum` class (issue draft 29). A number read from a
module fails to lower on the compiled backends (issue draft 30); the value
case `expressions/attribute_module_values` is an expected failure there
(marker `uses_captured_scalar`).

(rule-expr-name)=

### `expr-name`: names

A name is a parameter, a local name bound on every path that reaches the use
({ref}`rule-stmt-if`), or a captured value ({ref}`rule-def-unit`). Any other
name is rejected.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/name_bound_on_one_path.py
:start-at: import
:caption: Rejected: bound on one path only (`expressions/name_bound_on_one_path`)
```

A branch that ends in a `return` does not reach the use, so a name bound in
the other branch only is bound on every path that reaches it.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/name_bound_after_returning_branch.py
:start-at: import
:caption: Accepted: the other branch returns (`expressions/name_bound_after_returning_branch`)
```

**Known defect.** `main` rejects this case: it keeps a name after an `if`
statement only when both branches bind it (issue draft 24).

As in Python, a name bound anywhere in the body is a local name in the whole
body. Reading it before its binding is rejected, even when a captured value
has the same name. Python raises `UnboundLocalError` there.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/name_read_before_local_binding.py
:start-at: import
:caption: Rejected: read before its binding (`expressions/name_read_before_local_binding`)
```

Values are captured when the definition is decorated. A module-level name
bound after the decoration is therefore not a captured value. Neither is the
definition's own name, so a definition cannot call itself.

```{literalinclude} ../../../../tests/next_tests/reference_cases/expressions/name_bound_after_decoration.py
:start-at: import
:caption: Rejected: bound after the decoration (`expressions/name_bound_after_decoration`)
```
