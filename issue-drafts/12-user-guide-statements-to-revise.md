# docs[next]: user-guide statements that the planned language rules change

> **Status of this draft:** a tracking issue, to file once the decisions below
> are accepted by the maintainers. The decisions are drafts in ADR XXXB
> (scalar semantics) and XXXC (output domains, `**`, negation, reductions, NaN,
> aliasing). Nothing in the guide is wrong today: it describes what `main`
> does. Each statement has to change in the PR that implements the
> corresponding rule, not before.

**Checked at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13.

- **Confirmed by decorating a small field operator at `main`:** every row
  under "Statements that change", and the integer `/` and `**` rows under
  "Statements to add".
- **Probed at `main` earlier, on embedded NumPy and `itir_python`:** the
  bare-declaration, `maximum`/`minimum` NaN and aliasing rows.
- **From reading the source, not executed:** the reduction and output-domain
  rows, and everything said about `gtfn`.

## Statements that change

| Location | Statement today | Behaviour at `main` | Planned rule |
|---|---|---|---|
| `docs/user/next/dsl/field-operators.md:98-99` | "A floating-point number written in the code has type `float64`. An integer has type `int32`, or `int64` if it does not fit." | `a + 1` with an `int64` field: `DSLError: Could not promote 'Field[[I], int64]' and 'int32'`. `a + 1` with an `int32` field is accepted | A literal takes the dtype of the operand, parameter or declaration it meets, and is `int64`/`float64` only without context |
| `field-operators.md:101-112` ("No implicit conversions") | "With `float64` fields, write `2.0 * a`, not `2 * a`. With `float32` fields, write `float32(2.0) * a`. With `int64` values [...] write `int64(1)`." | `2.0 * a` with a `float32` field: `DSLError: Could not promote 'float64' and 'Field[[I], float32]'`. `2 * a` with a `float64` field: rejected likewise | `2.0 * a`, `2 * a` (float field) and `a + 1` (`int64`) are valid. A float literal with an integer operand stays an error. "No implicit conversions" between values stays |
| `field-operators.md:190-194` | "The Python keywords `and` and `or` [...] are not supported, not even for scalars." | `p and q` on scalar `bool`: ``UnsupportedPythonFeatureError: Unsupported Python syntax: logical operators `and`, `or`.`` | `and`/`or` are valid on scalar `bool`, with short-circuit evaluation; on fields they stay errors (use `&`, `\|`). Chained comparisons are unaffected |
| `field-operators.md:393` (table "Not supported") | Row "`and`, `or`, chained comparisons" | as above | The row narrows to "`and`/`or` on fields, chained comparisons" |
| `field-operators.md:396` (same table) | Row "Mixing data types, `2 * a`", use "Literals of the right type (`2.0 * a`)" | as above | The example goes; mixing two typed values (`a + b` with different dtypes) stays the example |

## Statements to add

These rules have no statement in the guide today:

| Where | Statement to add | Behaviour at `main` |
|---|---|---|
| `field-operators.md`, "Expressions" | Integer `/` gives `float64`; use `//` for integer division | `a / b` on `int32` fields has type `int32` (an annotation `-> float64` is rejected). Embedded and `itir_python` compute a float and truncate it on write |
| `field-operators.md`, "Expressions" | `**` follows the array API standard: an integer and a floating-point operand are rejected, a Python number takes the type of the other operand (so `a ** 2` with a float field works, and `i ** 2.0` with an integer `i` does not), and an integer base with a negative integer exponent is undefined. `a ** n` with an integer `n` needs a cast | `a ** n` is accepted with the base's type; `i ** 2.0` on an `int32` field has type `int32` |
| `field-operators.md`, "Local variables" or "Expressions" | `x: T` without a value declares `x`; a name must be assigned on every path before it is read | `x: float64` alone: `DSLError: Variable declaration without assignment is not allowed.` |
| `field-operators.md`, "Built-in functions" | `maximum` and `minimum` return NaN if either operand is NaN | Embedded NumPy and `itir_python` do; `gtfn` uses `std::max`/`std::min` |
| `premap.md`, reductions | The empty-neighbourhood result and dtype of `neighbor_sum`, `max_over`, `min_over` | Not specified; lowering seeds `max_over`/`min_over` with finite extrema |
| `programs.md`, "Destination of the results" | Each output of a tuple `out` is computed on its own field's domain when `domain` is not given | Embedded intersects the output domains |
| `programs.md`, "Rules" | An `out` field must not be an input that is read through a shift in the same call | Accepted; embedded and `itir_python` give the before-the-call (snapshot) result in the case checked |

## Statements that stay

- `field-operators.md:188`, "`%` is only defined for integers; use `fmod` for
  floating point values": unchanged.
- `field-operators.md:59-61`, "The annotation of the return value is
  optional": unchanged.
- `field-operators.md:194`, "Use `~` instead of `not` for fields": unchanged.
  It becomes a rule (`not` applies to scalar `bool` only).
