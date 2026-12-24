# Scalar operations

This page says what the operations on scalars compute. `⊥` is the undefined value ([undefined results](semantics.md#undefined-results)). `tests/next_tests/gtir_reference/scalar_operations.py` implements the rules.

The rules follow the scalar semantics of the frontend language, with two exceptions: `divides` on integers gives an integer, and `and_` and `or_` evaluate both operands.

<!-- generated: rules-scalars -->

| Rule                                                             | Statement                                                                |
| ---------------------------------------------------------------- | ------------------------------------------------------------------------ |
| [gtir-scalar-literal](scalars.md#rule-gtir-scalar-literal)       | A literal has the value of its type that is nearest to the number        |
| [gtir-scalar-integer](scalars.md#rule-gtir-scalar-integer)       | Integer arithmetic is exact, and undefined outside the range of the type |
| [gtir-scalar-float](scalars.md#rule-gtir-scalar-float)           | Floating-point arithmetic is the one of IEEE 754, operation by operation |
| [gtir-scalar-divides](scalars.md#rule-gtir-scalar-divides)       | `divides` truncates the quotient of integers                             |
| [gtir-scalar-floordiv](scalars.md#rule-gtir-scalar-floordiv)     | `floordiv` rounds the quotient down                                      |
| [gtir-scalar-mod](scalars.md#rule-gtir-scalar-mod)               | `mod` has the sign of the divisor                                        |
| [gtir-scalar-fmod](scalars.md#rule-gtir-scalar-fmod)             | `fmod` has the sign of the dividend                                      |
| [gtir-scalar-infinity](scalars.md#rule-gtir-scalar-infinity)     | `∞` is greater and `-∞` less than every number                           |
| [gtir-scalar-minimum](scalars.md#rule-gtir-scalar-minimum)       | `minimum` and `maximum` give NaN if an operand is NaN                    |
| [gtir-scalar-power](scalars.md#rule-gtir-scalar-power)           | `power` is exact on integers                                             |
| [gtir-scalar-math](scalars.md#rule-gtir-scalar-math)             | Mathematical functions approximate the real function                     |
| [gtir-scalar-rounding](scalars.md#rule-gtir-scalar-rounding)     | `floor`, `ceil` and `trunc` round to an integer value                    |
| [gtir-scalar-predicates](scalars.md#rule-gtir-scalar-predicates) | `isfinite`, `isinf` and `isnan` test for special values                  |
| [gtir-scalar-compare](scalars.md#rule-gtir-scalar-compare)       | A comparison with NaN is false, except `not_eq`                          |
| [gtir-scalar-logic](scalars.md#rule-gtir-scalar-logic)           | Logical operations evaluate both operands                                |
| [gtir-scalar-cast](scalars.md#rule-gtir-scalar-cast)             | `cast_` truncates to integers and rounds to floating-point types         |

<!-- end generated: rules-scalars -->

## Literals and conversions

<a id="rule-gtir-scalar-literal"></a>

**gtir-scalar-literal.** The value of an integer literal is the number, and that of a floating-point literal the value of the type that is nearest to the number. `0.1:f32` and `0.1` are different values.

<a id="rule-gtir-scalar-cast"></a>

**gtir-scalar-cast.** The value of `cast_(x, σ)` depends on the type `σ`:

- `bool`: `True` if `x` is not zero. This includes NaN.
- An integer type: `x` without its fraction, or `⊥` if `σ` does not contain this number. Infinities and NaN give `⊥`. `True` is 1 and `False` is 0.
- A floating-point type: the value of the type that is nearest to `x`.

## Arithmetic

<a id="rule-gtir-scalar-integer"></a>

**gtir-scalar-integer.** `plus`, `minus`, `multiplies`, `neg` and `abs` of integers give the exact result, or `⊥` if the type does not contain it. This holds for each operation: `a + 1 - 1` is `⊥` for the largest `a`.

<a id="rule-gtir-scalar-float"></a>

**gtir-scalar-float.** On floating-point numbers, each of these operations and `divides` is one operation of IEEE 754 in the type of the operands, rounded to the nearest value. The operations are done as the expression nests them, so `(a + 1.0) + 1.0` can differ from `a + 2.0`. Infinities and NaN are ordinary values and not `⊥`.

<a id="rule-gtir-scalar-divides"></a>

**gtir-scalar-divides.** `divides` of integers is the quotient, truncated toward zero: `-7 / 2 = -3`. It is `⊥` if the divisor is zero or the type does not contain the result. Division of floating-point numbers by zero gives an infinity or NaN.

<a id="rule-gtir-scalar-floordiv"></a>

**gtir-scalar-floordiv.** `floordiv(a, b)` is the quotient rounded down to an integer value: `floordiv(-7, 2) = -4`. A zero divisor gives `⊥` for integers and the quotient `a / b` for floating-point numbers.

<a id="rule-gtir-scalar-mod"></a>

**gtir-scalar-mod.** `mod(a, b) = a - floordiv(a, b) × b`, computed exactly and then rounded. A result that is not zero has the sign of `b`: `mod(-7, 2) = 1`. A zero divisor gives `⊥` for integers and NaN for floating-point numbers.

<a id="rule-gtir-scalar-fmod"></a>

**gtir-scalar-fmod.** `fmod(a, b) = a - q × b`, where `q` is the quotient truncated toward zero, computed exactly and then rounded. A result that is not zero has the sign of `a`: `fmod(-7.5, 2.0) = -1.5`. A zero divisor gives NaN.

<a id="rule-gtir-scalar-infinity"></a>

**gtir-scalar-infinity.** `∞` is greater and `-∞` is less than every number. The comparisons, `minimum` and `maximum` of an infinity and a number follow from this, and `plus` of them gives the infinity. Every other operation on an infinity gives `⊥`, and so does assigning one to a field. The passes write such expressions when they compute domains and when they replace `concat_where`.

<a id="rule-gtir-scalar-minimum"></a>

**gtir-scalar-minimum.** `minimum` and `maximum` give the smaller and the larger operand. If an operand is NaN, the result is NaN.

<a id="rule-gtir-scalar-power"></a>

**gtir-scalar-power.** `power(a, b)` of an integer `a` is exact, with `power(0, 0) = 1`. It is `⊥` if `b` is negative or the type does not contain the result. For a floating-point `a` it approximates the real power, as in [gtir-scalar-math](#rule-gtir-scalar-math).

## Functions

<a id="rule-gtir-scalar-math"></a>

**gtir-scalar-math.** The other mathematical functions approximate the real function. The definition does not fix their accuracy, and the cases accept a small relative error. Outside the domain of the real function the result is NaN, and at a pole an infinity, for example `log(0.0) = -∞`. `gamma` of zero or a negative integer is `⊥`.

<a id="rule-gtir-scalar-rounding"></a>

**gtir-scalar-rounding.** `floor` rounds down, `ceil` rounds up and `trunc` rounds toward zero to an integer value. The result is exact and keeps the floating-point type.

<a id="rule-gtir-scalar-predicates"></a>

**gtir-scalar-predicates.** `isnan` is `True` for NaN, `isinf` for both infinities, and `isfinite` for all other values.

## Comparisons and logic

<a id="rule-gtir-scalar-compare"></a>

**gtir-scalar-compare.** Comparisons are those of numbers. If an operand is NaN, `not_eq` is `True` and all others are `False`.

<a id="rule-gtir-scalar-logic"></a>

**gtir-scalar-logic.** `and_`, `or_`, `xor_` and `not_` are the usual logical operations. As for every other operation, the result is `⊥` if an operand is `⊥`: `i > 0 ∧ 10 / i > 4` is `⊥` for `i = 0`. A condition that guards an operation has to use `if_`.
