---
tags: [frontend, semantics, numerics]
---

<!--
Placeholder number "XXXB". It is replaced by the next free ADR number when the
ADR merges.
-->

# Scalar Semantics: Literals, Division, Logical Operators, Declarations and Floating Point

- **Status**: draft, decided by the author and not yet reviewed by the maintainers
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-12-09
- **Updated**: 2026-12-23 (third round: Python numbers; fourth round: the `float32` bound, returns, operators on known Python numbers; fifth round: calls of Python's `int`, `float` and `bool`; sixth round: the constructor of `bool`, ADR XXXD; seventh round: a branch that ends in a `return` does not reach a read; ninth round: a number read from a captured module or `Enum` class is a Python number; integer `/`, `and` and `or` are obligations of the lowering)

In the context of writing a normative reference for `gt4py.next` (ADR XXXA), facing literal, division and floating-point rules that differ between the frontend, the backends and Python, we decided on seven rules for scalar and pointwise computations:

- Python numbers take the dtype of their context, and where only Python numbers are involved, the DSL follows Python or rejects;
- integer `/` returns `float64`;
- `//` and `%` round toward negative infinity;
- `and`/`or` are valid on scalar `bool`;
- bare declarations are valid, with definite-assignment checking;
- floating-point operations are IEEE 754 operations in source order;
- a fixed list of operations is undefined.

The goal is that an accepted computation gives the same value on every backend, and the value Python and the Python array API standard give. We considered keeping today's rules (`int32` literals, integer `/`, C remainder on `gtfn`), and we accept breaking changes for code that relies on them, as well as one documented deviation: compiled backends may contract floating-point operations.

## Context

**Guiding principle.** When the DSL accepts a scalar or pointwise computation, its value agrees with Python's and, where the Python array API standard specifies a result, with the standard's. The DSL may reject more than Python does. In particular, it keeps its rule of no implicit conversion between two typed values of different dtypes.

**Python numbers** (decided by the author on 2026-12-09, third round). Embedded execution runs a definition as Python. There a literal, a captured number, a name bound to one, and the result of `not` are objects of Python's own `int`, `float` and `bool`, and an operation with no GT4Py or NumPy object among its operands is run by Python itself; GT4Py cannot change it. Annotations of local names and return annotations convert nothing. So where only Python numbers are involved, the DSL takes the behaviour of Python execution, or rejects the construct. Where GT4Py code runs, at an operator with a typed operand and at the call of a definition, GT4Py decides.

**Today's situation**, checked at `main` `11e41f3b7` on embedded NumPy and `itir_python`; `gtfn` and DaCe from their source:

- **Literals.** An integer literal is `int32` if it fits, otherwise `int64` (`type_system/type_translation.py`, `from_value`). `a + 1` is rejected for an `int64` field, and `2.0 * a` for a `float32` field, so users write `int64(1)` and `float32(2.0)`. A captured `N: int = 3` is `int32`. A Python `3` passed for an `int64` parameter is accepted by embedded execution and rejected by `itir_python`; where it is accepted, the body sees the Python number unconverted.
- **Integer `/`.** It has the static type of its operands (`int32 / int32` is `int32`). Embedded execution and `itir_python` compute a float and truncate it when writing. `gtfn` uses `std::divides`, which truncates toward zero. `(-7 / 2) * 2` gives `-7` on the first two and `-6` on `gtfn`.
- **`//` and `%`.** The frontend accepts `%` on integers only. Embedded execution and `itir_python` follow the floor rule. `gtfn` has no lowering for `//` (issue #1136) and uses `std::modulus` for `%`, and DaCe's negative `%` is excluded in the test matrix. No test uses a negative operand for `//`.
- **`and`/`or`** are rejected even for scalars (`func_to_foast.py`, `visit_BoolOp`), so scalar conditions have to be written with `&` and `|`.
- **Declarations.** A bare declaration `x: T` is rejected ("Variable declaration without assignment is not allowed"). Rebinding a name is allowed, also at a different type, and so is redeclaring it at a different type.
- **Floating point.**
  - Embedded NumPy evaluates one operator at a time.
  - DaCe compiles with `-O3 -march=native` and without fast-math, but sets no flag on contraction (`runners/dace/workflow/common.py`).
  - `gtfn` uses the CMake build type and no floating-point flags of its own.
  - The C++ and CUDA compilers' defaults may contract `a * b + c` into a fused multiply-add, and `jax.jit` and `torch.compile` may fuse operations.
  - Tests compare with `np.allclose` defaults on every backend.

## Decision

### 1. Python numbers

A *Python number* is an integer, float or boolean literal (a negated literal such as `-1` included), a captured Python `int`, `float` or `bool` (also when read as an attribute of a captured module, or as a member of an `Enum` class whose base is `int` or `float`; ninth round), a name bound to a Python number by an assignment without annotation, the result of an operator or conditional expression on Python numbers, or the result of `not`. It is *known* if its value can be computed when the definition is checked.

**With a typed value**, a Python number takes the dtype its context requires:

- the typed other operand of an operator;
- the parameter it is passed to, in a call from Python or of a definition inside another. GT4Py converts it before the body sees it.

Details:

- **Range.** An integer outside the range of its target dtype is rejected. For a negated literal, the range applies to the negated value.
- **Integer in a float context.** It must be exactly representable: |n| ≤ 2\*\*53 for `float64` and |n| ≤ 2\*\*24 for `float32`. Python compares an `int` with a `float` exactly, and a rounded number would change such comparisons; NumPy, which runs a `float32` operation with a Python `int` in embedded execution, rounds the `int` to `float32`.
- **Float with an integer operand.** It is rejected. The rule of no implicit conversion between typed values stays.
- **Default.** Where a builtin needs a dtype for a Python number and gives no context, it is `int64` (integer) or `float64` (float).

This agrees with the Python array API standard's rule for Python scalars in mixed operations, which NumPy 2 also follows.

**With Python numbers only**, the DSL follows Python execution or rejects:

- **Names.** A name bound to a Python number is a Python number at every use. Each use takes its own context: `y = 1; a + y; b + y` is valid for an `int32` `a` and an `int64` `b`.
- **Operators on known Python numbers** are evaluated as Python evaluates them, when the definition is checked; the rules above apply to the result. `x + -128` is valid for an `int8` `x`, and `x * (1 + 0.5)` for a `float32` `x`. The definition is rejected if Python raises (`1.0 / 0.0`), if the result is not an `int`, `float` or `bool` (`(-8.0) ** 0.5`), if the DSL does not define the operator for the operands' kinds (`True + 1`), or if Python's result has another kind than the DSL operator gives (`~True` is `-2`, `2 ** -1` is `0.5`).
- **No dtype of its own.** A Python number is rejected where Python execution would keep it a Python number but the DSL would need a dtype for it: returned (the return annotation is not a context), bound to a declared name, merged with a typed value in a conditional expression, an `if` statement, `and` or `or` (except where only its truth value is used: a test, or an operand of `and`, `or`, `not`), or an operand of an operator on Python numbers of which one is not known. A dtype constructor gives it a dtype: `return int32(1)`.
- **Python's `int`, `float` and `bool` are not called** in a definition, however the callee is reached (by name, as `gtx.float`, or through a captured alias). Python execution gives Python numbers there, not values of a dtype, so they cannot serve as dtype constructors; following Python instead would make `float(2)` a second spelling of `2.0`. A dtype constructor is written instead: `float64(2)`. As annotations and as the dtype argument of `astype`, the three names still denote `int64`, `float64` and `bool`. The dtype constructor of `bool` is `bool` of `gt4py.next`, NumPy's `bool` (ADR XXXD).

**Status at `main`:** not implemented. Literals are typed on their own, Python's `int`, `float` and `bool` applied to a literal give `int64`, `float64` and `bool`, and embedded execution gives different results from `roundtrip` and `gtfn` where only Python numbers are involved (issue draft 22; DaCe not probed). No backend converts a Python number passed as an argument.

### 2. Integer `/` returns `float64`

`a / b` with integer operands of any dtype has dtype `float64`. Writing it to an integer field is a type error; integer division is written `//`. This agrees with Python 3 and with NumPy's true division. The array API standard leaves integer `divide` implementation-defined.

**Status at `main`:** not implemented. On `gtfn` and DaCe, the GTIR builtin `divides` truncates on integers. The lowering therefore casts integer operands of `/` to `float64`, and `divides` does not change.

### 3. `//` and `%` follow the floor rule

- `a // b` rounds the quotient toward negative infinity.
- `a % b` has the sign of the divisor, and `a == (a // b) * b + a % b`.
- `%` takes integer operands only; `fmod` remains the floating-point remainder.

This agrees with Python and with the array API's `floor_divide` and `remainder`.

**Status at `main`:** partly implemented.

- The frontend, embedded NumPy and `itir_python` conform.
- `gtfn` does not: `//` has no lowering, and `%` truncates.
- DaCe's `%` with negative operands does not conform.

### 4. `and`, `or` and `not` on scalar `bool`

- `and` and `or` are valid on scalar `bool` operands and evaluate the right operand only when needed. As in Python, the result is one of the operands; with a Python `bool` operand and a typed one it is valid only where its truth value is used (rule 1).
- `not` applies to a scalar `bool` and gives a Python `bool`, as in Python (rule 1).
- On fields, `&`, `|`, `^` and `~` remain the operators.

This agrees with Python for scalars.

**Status at `main`:** `not` on scalars is implemented, and `and`/`or` are not.

### 5. Declarations and definite assignment

- **Bare declarations.** `x: T` without a value declares `x` with type `T`. A name may be read only where it is assigned on every path that reaches the read, and a read that is not covered is rejected. A branch that ends in a `return` does not reach the read (seventh round), as in Python.
- **Rebinding** a name stays valid.
- **Declared names.** A name introduced by a declaration (`x: T` or `x: T = v`) keeps type `T`. A later assignment of another type is rejected, and so is a declaration of the same name with another type. Redeclaring it with the same type is valid.
- **Undeclared names** take the type of each binding.

**Status at `main`:**

- Rebinding is implemented.
- Bare declarations are not implemented.
- A name bound only in the branch that does not return is rejected, since only names bound in both branches survive an `if` (issue draft 24).
- The type stability of declared names is not implemented: rebinding and redeclaring a declared name at another type are accepted.

### 6. Floating-point operations are IEEE 754 operations in source order

- **Operators.** Each of `+`, `-`, `*` and `/` on floating-point operands is one IEEE 754 operation in the default rounding mode. The operations are evaluated in the order and grouping of the source.
- **Math builtins** are specified up to an error bound stated per builtin in the reference.
- **Contraction** of operations, such as a fused multiply-add, by a compiled or tracing backend is a documented deviation from this rule. It is not a change of the rule. Tests compare compiled and tracing backends within a per-test tolerance, and embedded NumPy and `roundtrip` exactly. The tolerance is a test policy.
- A strict mode that disables contraction on compiled backends can be added later if reproducibility requires it.

**Status at `main`:** not a guarantee on any backend. No test compares floating-point results exactly, and no error bounds are stated.

### 7. Undefined operations

The following operations of typed operands are undefined: the reference requires nothing of their result, and a definition that may reach them is still valid.

- integer overflow;
- integer `//` and `%` by zero;
- integer `**` with a negative exponent.

Floating-point division by zero of typed operands is defined: it gives the IEEE 754 result (`inf`, `-inf` or `nan`). Between known Python numbers, Python's result applies, and a definition where Python raises is rejected (rule 1). An integer base with a negative exponent that is a known Python number is rejected, because Python execution raises there (ADR XXXC, rule 2).

**Status at `main`:** holds, since an undefined operation requires nothing. Floating-point division by zero gives the IEEE result on embedded execution, `itir_python` and `gtfn`.

### Where the DSL differs from Python on purpose

These are restated in the reference's informative part:

- integers have a fixed width, and overflow is undefined;
- there is no implicit conversion between typed `int` and `float` values;
- division by zero of typed operands gives IEEE values instead of raising `ZeroDivisionError`.

## Consequences

- Most numeric literals no longer need a type constructor: `2.0 * a` works for `float32` fields, and `a + 1` for `int64` fields.
- Embedded execution and the other backends agree where only Python numbers are involved, because the DSL either does what Python does or rejects.
- Integer `/` means the same on every backend.
- Scalar conditions can use `and` and `or`.
- **Breaking changes.**
  - An operation between two literals is evaluated as Python evaluates it, instead of in `int32`.
  - Returning a Python number (`return 1.5`, `return not a`), declaring one (`x: float64 = 1.0`), and merging one with a typed value (`x if c else 0.0`) become errors; `float64(1.0)` is written instead.
  - Calls of Python's `int`, `float` and `bool` become errors; `int64(2)` and `float64(2.0)` are written instead. `bool(...)` becomes `bool` of `gt4py.next` applied to a literal (ADR XXXD).
  - Integer `/` written to an integer field becomes a type error.
  - Rebinding a declared name at another type becomes an error.
  - The PRs that implement these rules need a changelog entry. There is no deprecation period: each change lands directly in one release.
- `gtfn` needs a lowering for `//` and a floor `%`. DaCe needs a floor `%`.
- The lowering of the frontend casts the operands of an integer `/`, and lowers `and` and `or` such that the right operand is evaluated only when needed, for example to `if_`.
- The user guide's statements on literal types and on `and`/`or` change in the PRs that implement rules 1 and 4.
- Floating-point results of compiled backends remain comparable only within a tolerance until a strict mode exists.

## Alternatives considered

### Reject every operator whose operands are all Python numbers

- Good, because the DSL would never need Python's arithmetic at decoration.
- Bad, because `x + -1`, `x * (1.0 / 3.0)` and `2.0 * PI` with a captured `PI` would all be rejected, though Python execution gives them a defined value.

### Treat the return annotation and declared types as contexts

- Good, because `def f() -> int32: return 1` and `x: float64 = 1.0` stay valid. For the return, GT4Py could convert the returned number where the definition returns, as it converts an argument to its parameter's dtype.
- Bad, because Python ignores these annotations: embedded execution keeps the Python number, and a caller or a later operation then sees Python's behaviour, not the declared dtype's (issue draft 22).
- Bad, for a conversion at the return, because rejecting is the more conservative choice: `return int32(1)` already gives a returned number its dtype, and the conversion can still be added later without breaking any definition.

### Treat calls of Python's `int`, `float` and `bool` as Python numbers

- Good, because embedded execution already does so, and `x * float(2)` would be valid for a `float32` `x`, like `x * 2.0`.
- Bad, because these calls add nothing to the literal they are applied to, look like dtype constructors (`gtx.float(2)` beside `gtx.float64(2)`) while giving Python numbers, and would require the frontend to reproduce Python's conversions, including those of strings (`float(".1")`, `bool("False")`).

### Keep integer literals as `int32` if they fit

- Good, because nothing changes.
- Bad, because `a + 1` stays an error for the most common integer dtype, and users keep writing type constructors for literals.

### Truncating integer `/`

- Good, because it is what `gtfn` does today.
- Bad, because it differs from Python and from the array API. Embedded execution and `itir_python` already compute a float, so one of the two groups has to change either way.

### C remainder (`%` with the sign of the dividend)

- Good, because it is what C++ backends produce natively.
- Bad, because it differs from Python and from the array API's `remainder`, and from embedded execution today.

### Enforce source order on compiled backends (`-ffp-contract=off`, `--fmad=false`)

- Good, because results would be reproducible across backends.
- Bad, because it costs performance on every compiled backend. It is left for an opt-in strict mode.

### Allow contraction in the rule itself

- Good, because no backend deviates.
- Bad, because the result of an expression would then depend on the backend by definition, and embedded results could no longer serve as exact reference values.

## References

- [ADR XXXA - Language Reference and Conformance Suite](XXXA-Language_Reference_and_Conformance_Suite.md)
- [ADR XXXC - Resolution of Semantic Conflicts](XXXC-Resolution_of_Semantic_Conflicts.md)
- [ADR XXXD - Boolean Dtype Constructor](XXXD-Boolean_Dtype_Constructor.md)
- [ADR 0013 - Scalar vs 0d-Fields](0013-Scalar_vs_0d_Fields.md)
- Python array API standard: type promotion and mixing arrays with Python scalars; `floor_divide`, `remainder`.
- Issue #1136: floor division in `gtfn`.
