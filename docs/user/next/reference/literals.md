# Literals

This chapter defines how GT4Py types *Python numbers*: literals, captured
Python numbers, names bound to them, and values computed only from them.

<!-- generated: rules-literals -->

| Rule                                                    | Statement                                                                                                                                                             | Status                                     |
| ------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------------------------------------ |
| {ref}`lit-bool <rule-lit-bool>`                         | `True` and `False` take only the dtype `bool`                                                                                                                         | implemented                                |
| {ref}`lit-context <rule-lit-context>`                   | A Python number takes the dtype of the other operand or of the parameter; a float has no integer context                                                              | proposed (issue draft `13-literal-typing`) |
| {ref}`lit-default <rule-lit-default>`                   | Where a builtin gives no context, an integer Python number is `int64`, a float `float64` and a boolean `bool`                                                         | proposed (issue draft `13-literal-typing`) |
| {ref}`lit-int-range <rule-lit-int-range>`               | An integer Python number lies within the range of the dtype it takes                                                                                                  | proposed (issue draft `13-literal-typing`) |
| {ref}`lit-int-in-float <rule-lit-int-in-float>`         | An integer Python number in a floating-point context is exactly representable                                                                                         | proposed (issue draft `13-literal-typing`) |
| {ref}`lit-weak-name <rule-lit-weak-name>`               | A name bound to a Python number is a Python number at every use                                                                                                       | proposed (issue draft `22-python-numbers`) |
| {ref}`lit-fold <rule-lit-fold>`                         | An operator on known Python numbers is evaluated as Python evaluates it; `-1` is such an operator                                                                     | proposed (issue draft `22-python-numbers`) |
| {ref}`lit-no-dtype <rule-lit-no-dtype>`                 | A Python number is rejected where it would need a dtype of its own: returned, declared, merged with a typed value, or combined with a Python number that is not known | proposed (issue draft `22-python-numbers`) |
| {ref}`lit-capture <rule-lit-capture>`                   | A captured Python `int`, `float` or `bool` is a Python number, like a literal                                                                                         | proposed (issue draft `13-literal-typing`) |
| {ref}`lit-host-value <rule-lit-host-value>`             | A Python number passed for a scalar parameter takes the parameter's dtype                                                                                             | proposed (issue draft `13-literal-typing`) |
| {ref}`lit-constructor <rule-lit-constructor>`           | A dtype constructor applied to a literal gives a value of that dtype; `bool` of `gt4py.next` is the constructor of `bool`                                             | implemented                                |
| {ref}`lit-python-type-call <rule-lit-python-type-call>` | Python's `int`, `float` and `bool` are not called in a definition                                                                                                     | proposed (issue draft `22-python-numbers`) |

<!-- end generated: rules-literals -->

## Python numbers

In Python execution, which is how embedded GT4Py runs a definition, a Python
number is an object of Python's own `int`, `float` or `bool`. An operation
whose operands are all Python numbers is run by Python itself, and GT4Py
cannot change what it does. GT4Py code sees a Python number only where it
meets a typed value: as an operand of an operator whose other operand is a
field or a GT4Py scalar, or as an argument of a call. Hence the principle of
this chapter:

- where a Python number meets a typed value, it takes that value's dtype
  ({ref}`rule-lit-context`);
- where only Python numbers are involved, the DSL takes the behaviour of Python
  execution or rejects the construct ({ref}`rule-lit-fold`,
  {ref}`rule-lit-no-dtype`).

A Python number is:

- a literal, including a negated literal such as `-1`;
- a captured Python `int`, `float` or `bool` ({ref}`rule-lit-capture`);
- a name bound to a Python number by an assignment without annotation
  ({ref}`rule-lit-weak-name`);
- the result of an operator, or of a conditional expression, whose operands
  are Python numbers;
- the result of `not`, which Python always gives as a Python `bool`
  ({ref}`rule-expr-not`).

A Python number is *known* if its value can be computed when the definition is
checked: the first three, and operators on known numbers. The result of `not`
on a typed value, and a conditional expression with a typed test, are not
known.

The table shows the literals of the operator tables: the dtype GT4Py gives each
of them today, and the dtypes it can take under the rules of this chapter.

<!-- generated: literals -->

| Literal            | Dtype at `main` | Dtypes it can take (reference)                                                                 |
| ------------------ | --------------- | ---------------------------------------------------------------------------------------------- |
| `1`                | `int32`         | `int8`, `int16`, `int32`, `int64`, `uint8`, `uint16`, `uint32`, `uint64`, `float32`, `float64` |
| `300`              | `int32`         | `int16`, `int32`, `int64`, `uint16`, `uint32`, `uint64`, `float32`, `float64`                  |
| `16777217`         | `int32`         | `int32`, `int64`, `uint32`, `uint64`, `float64`                                                |
| `3000000000`       | `int64`         | `int64`, `uint32`, `uint64`, `float64`                                                         |
| `9007199254740993` | `int64`         | `int64`, `uint64`                                                                              |
| `1.0`              | `float64`       | `float32`, `float64`                                                                           |
| `True`             | `bool`          | `bool`                                                                                         |

<!-- end generated: literals -->

(rule-lit-bool)=

## `lit-bool`: boolean literals

`True` and `False` are Python numbers whose only dtype is `bool`: wherever
they take a dtype, from a context or as the default, it is `bool`. Like any
Python number, they are rejected where they would need a dtype of their own
({ref}`rule-lit-no-dtype`), as in `return True`; the dtype constructor `bool`
of `gt4py.next` gives them one ({ref}`rule-lit-constructor`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/bool_literal_arithmetic.py
:start-at: import
:caption: Rejected: a boolean in integer arithmetic (`literals/bool_literal_arithmetic`)
```

(rule-lit-context)=

## `lit-context`: the context of a Python number

A Python number takes the dtype required by its context:

- the other operand of an operator, when that operand is typed;
- the parameter it is passed to, in a call of a definition.

An integer can take any numeric dtype, within the limits of
{ref}`rule-lit-int-range` and {ref}`rule-lit-int-in-float`. A float can
take only a floating-point dtype: a float whose context is an integer is
rejected. The declared type of a name and the return annotation are not
contexts: Python ignores both ({ref}`rule-lit-no-dtype`).

**Proposed.** GT4Py types an integer literal as `int32` if it fits and `int64`
otherwise, and a float literal as `float64`, whatever the context. So
`i + 1` is rejected for an `int64` `i`, and `2.0 * x` for a `float32` `x`
(issue draft 13).

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/context_float32.py
:start-at: import
:caption: Accepted, proposed: a float literal in a `float32` context (`literals/context_float32`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/context_float_with_int.py
:start-at: import
:caption: Rejected: a float literal in an integer context (`literals/context_float_with_int`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/ifexp_python_branches.py
---
start-at: import
caption: 'Accepted, proposed: a Python number that is not known takes its context
  too (`literals/ifexp_python_branches`)'
---
```

(rule-lit-default)=

## `lit-default`: Python numbers without a context

Where a builtin needs a dtype for a Python number and gives it no context, an
integer is `int64`, a float is `float64` and a boolean is `bool`. The builtins are specified in
their own chapter. Every other position without a context rejects the number
({ref}`rule-lit-no-dtype`).

**Proposed.** GT4Py gives `int32` to an integer literal that fits in it
(issue draft 13).

(rule-lit-int-range)=

## `lit-int-range`: range of integers

An integer Python number that takes an integer dtype lies in the range of that
dtype; otherwise it is rejected. For a negated literal, the range applies to
the negated value: `-128` fits `int8`.

**Proposed** as part of literal typing (issue draft 13). The rejection holds
today, for another reason: the literal does not have the operand's dtype.

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/int_range_outside.py
:start-at: import
:caption: Rejected: `128` is outside the range of `int8` (`literals/int_range_outside`)
```

(rule-lit-int-in-float)=

## `lit-int-in-float`: integers in a floating-point context

An integer Python number that takes a floating-point dtype is exactly
representable in it: its absolute value is at most 2\*\*53 for `float64` and
at most 2\*\*24 for `float32`.

**Proposed** as part of literal typing (issue draft 13).

(rule-lit-weak-name)=

## `lit-weak-name`: names bound to a Python number

A name bound to a Python number, as in `y = 1`, is a Python number wherever it
is used, as it is in Python execution. Each use takes the context of that
use, so one name can meet operands of different dtypes.

**Proposed.** GT4Py types such a name like its literal (issue draft 22).

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/weak_name_each_use.py
---
start-at: import
caption: Accepted, proposed (`literals/weak_name_each_use`)
---
```

(rule-lit-fold)=

## `lit-fold`: operators on known Python numbers

An operator whose operands are known Python numbers is evaluated as Python
evaluates it, when the definition is checked. The result is a known Python
number, and the rules of this chapter apply to it: its context, its range and
its exactness are those of the result, not of the operands. A negated literal
such as `-1` is the simplest case: it is the Python number `-1`.

The definition is rejected if:

- Python's evaluation raises, as for `1.0 / 0.0` or `2.0 ** 10000`;
- the result is not an `int`, `float` or `bool`, as for `(-8.0) ** 0.5`;
- the DSL does not define the operator for the operands' kinds, as for
  `True + 1` or `5.0 % 2.0`;
- Python's result has another kind than the DSL operator gives: `~True` is
  `-2`, and `2 ** -1` is `0.5`.

An integer operand with a float operand is converted to `float` as Python
converts it, and must be exactly representable ({ref}`rule-lit-int-in-float`).

**Proposed.** GT4Py types each literal on its own and evaluates the operator
on those types; embedded execution then gives different results from
`roundtrip` and `gtfn`, for example for `1.0 / 0.0` and `~True` (issue
draft 22).

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/fold_negated_int8.py
---
start-at: import
caption: 'Accepted, proposed: `-128` fits `int8` (`literals/fold_negated_int8`)'
---
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/fold_float_div_zero.py
:start-at: import
:caption: Rejected, proposed: Python raises `ZeroDivisionError` (`literals/fold_float_div_zero`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/fold_invert_true.py
:start-at: import
:caption: Rejected, proposed: Python gives `-2` (`literals/fold_invert_true`)
```

(rule-lit-no-dtype)=

## `lit-no-dtype`: Python numbers without a dtype

A Python number is rejected where it would need a dtype of its own, because
Python execution keeps it a Python number there:

- as a returned value, or an element of one; the return annotation is not a
  context;
- as the value of a declared name, `x: T = 1`, or bound to a name declared
  without a value;
- merged with a typed value: one branch of a conditional expression or of an
  `if` statement, or one operand of `and` or `or`, gives a Python number and
  the other a typed value. As the test of an `if` statement or of a
  conditional expression, and as an operand of `and`, `or` or `not`, such a
  value is valid: Python uses only its truth value there;
- as an operand of an operator whose operands are all Python numbers, when one
  of them is not known, as in `~(not a)`.

A dtype constructor gives a Python number a dtype ({ref}`rule-lit-constructor`):
`return int32(1)`. Python's `int`, `float` and `bool` cannot be called
({ref}`rule-lit-python-type-call`). Arguments of calls are not in this list: they take the
dtype of their parameter ({ref}`rule-lit-context`). A returned Python number
is not converted to the dtype of the return annotation, as an argument is
converted to that of its parameter: it is rejected.

**Proposed.** GT4Py types such numbers as their literals today. Embedded
execution keeps them Python numbers, so a definition that returns `3.0` gives
its caller a Python `float`, and the caller's `/ 0.0` raises
`ZeroDivisionError` there and gives `inf` on `roundtrip` and `gtfn` (issue
draft 22).

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/return_annotated.py
---
start-at: import
caption: 'Rejected, proposed: a returned literal (`literals/return_annotated`)'
---
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/declared_python_number.py
:start-at: import
:caption: Rejected, proposed: a declared Python number (`literals/declared_python_number`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/return_bool_literal.py
:start-at: import
:caption: Rejected, proposed: a returned boolean literal (`literals/return_bool_literal`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/ifexp_mixed_branches.py
:start-at: import
:caption: Rejected, proposed: a Python number and a typed value merged (`literals/ifexp_mixed_branches`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/return_constructor.py
---
start-at: import
caption: Accepted (`literals/return_constructor`)
---
```

(rule-lit-capture)=

## `lit-capture`: captured numbers

A captured Python `int`, `float` or `bool` is a Python number, like a literal
of the same value. This holds as well for one read as an attribute of a
module, such as `math.pi` ({ref}`rule-expr-attribute`).

**Proposed.** GT4Py types a captured `3` as `int32` (issue draft 13).

(rule-lit-host-value)=

## `lit-host-value`: numbers passed as arguments

A Python number passed for a scalar parameter takes the parameter's dtype,
under the limits of {ref}`rule-lit-int-range` and {ref}`rule-lit-int-in-float`.
This holds for a call from Python and for a call of a definition inside
another.

**Proposed.** No backend converts such a number today: the body sees the
Python number. Embedded execution accepts it for any parameter; `roundtrip`
accepts it only where its own type (`int32` if it fits, else `int64`;
`float64`) equals the parameter's, and rejects it otherwise (issue draft 13). The value tests for this rule come with the
chapters on calls.

(rule-lit-constructor)=

## `lit-constructor`: dtype constructors

A dtype applied to a literal, such as `int64(1)` or `float32(2.0)`, gives a
value of that dtype. This is how a Python number gets a dtype that its context
does not give it. Python's `int`, `float` and `bool` are not dtype
constructors ({ref}`rule-lit-python-type-call`).

The constructor of `bool` is `bool` of `gt4py.next`, imported with
`from gt4py.next import bool`: `return bool(True)` returns a typed `bool`. It
is not Python's `bool`, whose calls are rejected
({ref}`rule-lit-python-type-call`); importing it replaces Python's `bool` in
the importing module.

**Deviation.** `gt4py.next.bool` is still Python's `bool` today (issue draft
23). The frontend already types `bool(True)` as `bool`, so verdicts conform,
but embedded execution computes with a Python `bool`: `~bool(True)` is `-2`
there, so `x ^ ~bool(True)` gives `not x` instead of `x`. `roundtrip`,
`gtfn` and DaCe conform. The value case below is an expected failure on the
embedded backends (marker `uses_bool_constructor`).

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/constructor.py
---
start-at: import
caption: Accepted (`literals/constructor`)
---
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/bool_constructor.py
:start-at: import
:caption: Accepted: the constructor of `bool` (`literals/bool_constructor`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/bool_constructor_values.py
:start-at: import
:caption: Values: an expected failure on embedded backends today (`literals/bool_constructor_values`)
```

(rule-lit-python-type-call)=

## `lit-python-type-call`: Python's `int`, `float` and `bool`

Python's `int`, `float` and `bool` are not called in a definition, however the
callee is reached: by its name, as `gtx.float`, or through a captured alias.
In Python execution they give Python numbers, not values of a dtype; a dtype
constructor is written instead: `float64(2)`, `int64(2)`. As annotations, and
as the dtype argument of `astype`, the three names still denote `int64`,
`float64` and `bool` ({ref}`rule-type-scalar`). The rule concerns calls inside
a definition only: a captured `TWO = float(2)`, computed outside, is a Python
number ({ref}`rule-lit-capture`). `bool` imported from `gt4py.next` is not
Python's `bool` but the dtype constructor of `bool` ({ref}`rule-lit-constructor`).
Python's `tuple` cannot be called either; GT4Py already rejects it.

**Proposed.** GT4Py accepts these calls today when the argument is a literal,
and types the result `int64`, `float64` or `bool`; embedded execution gives a
Python number, so `x + float(1) / 0.0` raises `ZeroDivisionError` there and
gives `inf` on `roundtrip` and `gtfn` (issue draft 22). A call through a
module attribute (`gtx.float(2)`) is already rejected, because attribute calls
are; a captured alias is accepted.

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/python_type_annotation.py
:start-at: import
:caption: Accepted: `float` as an annotation, and a dtype constructor (`literals/python_type_annotation`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/call_python_float.py
:start-at: import
:caption: Rejected, proposed: a call of Python's `float` (`literals/call_python_float`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/call_python_int.py
:start-at: import
:caption: Rejected, proposed: a call of Python's `int` (`literals/call_python_int`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/call_python_bool.py
:start-at: import
:caption: Rejected, proposed: a call of Python's `bool` (`literals/call_python_bool`)
```

```{literalinclude} ../../../../tests/next_tests/reference_cases/literals/call_python_type_alias.py
:start-at: import
:caption: Rejected, proposed: a call through a captured alias of `float` (`literals/call_python_type_alias`)
```
