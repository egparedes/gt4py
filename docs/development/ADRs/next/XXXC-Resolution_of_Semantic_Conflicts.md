---
tags: [frontend, semantics, programs, reductions]
---

<!--
Placeholder number "XXXC". It is replaced by the next free ADR number when the
ADR merges.
-->

# Resolution of Semantic Conflicts: Output Domains, `**`, Negation, Reductions, NaN and Aliasing

- **Status**: draft, decided by the author and not yet reviewed by the maintainers
- **Authors**: Enrique González Paredes (@egparedes)
- **Created**: 2026-12-09
- **Updated**: 2026-12-24 (exchanged outputs and direct calls in rule 6; in-place calls checked on `gtfn` and DaCe)

In the context of writing a normative reference for `gt4py.next` (ADR XXXA), facing six places where the frontend, embedded execution, compiled backends and documentation give different answers, we decided on one rule for each:

- per-output default domains;
- `**` following the array API standard;
- `not` for scalars and `~` for fields;
- typed reduction identities with NaN propagation;
- NaN-propagating `maximum` and `minimum`;
- snapshot semantics for calls with `out`.

The goal is that every backend gives the same result, and the result Python and the Python array API standard give where they specify one. We considered keeping each current behaviour as documented backend-specific behaviour, and we accept work on embedded execution, on `gtfn` and on the frontend, plus one breaking change for `**`.

## Context

Each conflict was found by reading the sources and running small definitions at `main` `11e41f3b7` on embedded NumPy and `itir_python`. `gtfn` and DaCe were read from source.

1. **Default domains of multiple outputs.** A field operator returns a tuple, and a program writes it to a tuple `out` without a `domain`.

   - Program lowering derives each output's domain from its own field.
   - Embedded execution intersects all output domains (`embedded/operators.py`, `_get_out_domain`).
   - When the output fields differ in size, the two write different points.

2. **`**`.** The frontend gives `a ** b` the type of `a` (`foast_passes/type_deduction.py`), whatever `b` is:

   - `int32_field ** 2.0` has type `int32`;
   - `float64[I] ** int32[J]` loses the dimension `J`.

   The builtin `power` follows the ordinary rules: same dtype, dimensions promoted.

3. **Negation.**

   - `not field` is accepted by the frontend. It raises `TypeError` on embedded execution and negates on `itir_python`. `test_unary_not` (`test_math_unary_builtins.py`) is an xfail that says the support is accidental and should raise an error.
   - `~` on a Python `True` passed for a 0-d `bool` field gives `True` on embedded execution and `False` on `itir_python`, because Python's `~True` is `-2`.

4. **Reductions.**

   - Lowering seeds `max_over` and `min_over` with the finite extrema of the dtype (`type_info.arithmetic_bounds`), not with ±infinity.
   - An all-`-inf` maximum therefore depends on the backend, and so does a neighbourhood whose neighbours are all missing.
   - Embedded `neighbor_sum` keeps its input dtype since #2988.
   - NaN handling is not tested.

5. **NaN in `maximum` and `minimum`.**

   - Embedded NumPy and `itir_python` return NaN when either operand is NaN.
   - `gtfn` lowers to `std::max`/`std::min`, which return the first operand when the comparison is false. A NaN second operand is therefore dropped.
   - DaCe emits `max(a, b)` and `min(a, b)` into tasklets. On CPU, a NaN first operand is dropped (checked at `main` `a4b2d1f34`).

6. **Output aliasing.** The same field can be an input and an `out` of one call. The frontend accepts this in a program, and embedded execution and the backends accept it when an operator is called directly. Results of such calls (checked at `main` `5eb3fdc19` on CPU, with one thread; "correct" is the result of reading the inputs as they were before the call):

   | Call                                     | Embedded NumPy, `roundtrip` | `gtfn`  | DaCe                                                     |
   | ---------------------------------------- | --------------------------- | ------- | -------------------------------------------------------- |
   | `inc(a, out=a)`, returns `a + 1.0`       | correct                     | correct | correct                                                  |
   | `shifted(a, out=a)`, returns `a(I - 1)`  | correct                     | wrong   | called directly: correct; in a program: `a` is unchanged |
   | the same, returns `a(I - 1) + 1.0`       | correct                     | wrong   | wrong                                                    |
   | `swap(a, b, out=(a, b))`, returns `b, a` | wrong                       | wrong   | called directly: wrong; in a program: correct            |

   - No backend reports an error.
   - The wrong results of `shifted` on `gtfn` depend on the order in which the points are computed: with `a(I + 1)` they are correct.
   - The tests of `gt4py.next` contain in-place calls without a shift, in programs and called directly.

## Decision

### 1. Each output is written on its own domain

Without an explicit `domain`, each output of a multi-output call is computed on the domain of its own `out` field. With an explicit `domain`, the given domain applies as today.

**Status at `main`:** not implemented. Embedded execution has to stop intersecting.

### 2. `**` follows the array API standard

`a ** b` follows the Python array API standard, checked against version 2025.12 (the pages `pow`, `array.__pow__` and "Type Promotion Rules"):

- **Result type.** It comes from the standard's type promotion rules. Dimensions are promoted like for every other binary operator.
- **Mixed operands.** The standard defines no promotion between an integer and a floating-point type ("mixed-kind promotion is undefined"). Such operands are rejected, under the guiding rule that the DSL accepts only what the standard defines.
- **Python numbers.** A literal or a captured Python number takes the type of the other operand, as a Python scalar does in the standard (ADR XXXB, rule 1). `x ** 2` with a floating-point `x` is therefore valid, and `i ** 2.0` with an integer `i` is not.
- **Negative exponents.** An integer base with a negative exponent of a typed operand is undefined. The standard calls the result "unspecified and thus implementation-dependent" (ADR XXXB, rule 7). With a negative exponent that is a known Python number, as in `i ** -1`, the definition is rejected: Python execution raises there (decided by the author on 2026-12-09, third round: where literals or Python's builtin types are involved, follow Python execution or reject).
- **Two Python numbers.** `**` between Python numbers is evaluated as Python evaluates it, or rejected (ADR XXXB, rule 1): `2 ** 40` is valid, `2 ** -1` and `(-8.0) ** 0.5` are not.
- **Operands of different widths** keep the promotion above; the third round does not change it, since no Python number is involved.

**Status at `main`:** not implemented (the base's type is returned).

**This rule depends on literal typing** (ADR XXXB, rule 1).

- `float_field ** 2` is accepted today only because the exponent is ignored. Under this rule it stays valid only because the literal `2` takes the dtype `float64`.
- So this rule must not be implemented before literal typing.
- A floating-point base with an integer *variable* exponent, valid today, becomes a type error; users write `astype(n, float64)`. There is no special case for integer exponents.

### 3. `not` for scalars, `~` for fields and GT4Py scalars

- `not` applies to scalar `bool` only. `not` on a field is rejected.
- `~` applies to `bool` fields and to `bool` scalars and is logical negation.
- A Python `bool` argument is converted to the parameter's type before the body sees it, so `~a` for an argument `True` is `False` and never `-2`.
- Inside a body, `~` on a Python `bool` (the literal `True`, a captured `bool`, or the result of `not`, which is a Python `bool`) is rejected, because Python execution gives an integer there (ADR XXXB, rule 1).

**Status at `main`:** not implemented. `not` on a field is accepted, and `~` on a Python `True` passed for a 0-d field gives different results on embedded execution and `itir_python`.

### 4. Typed reduction identities

- `neighbor_sum` starts from zero and keeps its input dtype.
- On floating-point dtypes, `max_over` and `min_over` start from `-inf` and `+inf`; on integer dtypes, from the dtype's minimum and maximum.
- A neighbourhood without valid neighbours gives the identity.
- A NaN among the neighbours makes the result NaN.

**Status at `main`:** partly implemented. Embedded `neighbor_sum` keeps the dtype. Lowering seeds with finite extrema (`foast_to_gtir.py`, using `type_info.arithmetic_bounds`), and NaN propagation is not tested.

### 5. `maximum` and `minimum` propagate NaN

`maximum(a, b)` and `minimum(a, b)` are NaN if either operand is NaN, as the array API standard specifies.

**Status at `main`:** partly implemented. Embedded NumPy and `itir_python` conform. `gtfn` (`std::max`/`std::min`) and DaCe do not: each drops a NaN in one of the operands.

### 6. Calls with `out` have snapshot semantics

- A call with `out` reads its inputs as they were before the call, even if one of them is also an `out` of the call. This holds for a call in a program and for an operator that is called directly.
- All outputs are computed from these inputs. `swap(a, b, out=(a, b))` is therefore valid and exchanges the two fields.
- Until backends guarantee the rule, a call whose `out` is an input that the operator reads through a shift is rejected with a `DSLError`.
- In-place calls without a shifted read stay valid. A backend that gives a wrong result for one of them, as for `swap`, has a defect.
- The rule is about the same field given as input and as `out`, including a slice of it, as in `out=a[1:]`. If two distinct fields share memory, and a call writes one and reads the other, the result is undefined.

**Status at `main`:** not implemented. The calls that have to be rejected are accepted, and `swap` gives wrong results (see the table in the context).

### Not decided here

Other conflicts between the frontend, the backends and the documentation will be decided in the reference chapter that covers them, each with its own rule or issue. Examples are dtype promotion in `where`, skip values in connectivities, and dimension identity.

## Consequences

- The six cases give one result across backends, or a `DSLError`, and each has a rule and conformance cases in the reference.

- Embedded execution changes its default domains for multiple outputs.

- `gtfn` and DaCe need NaN-propagating `maximum`/`minimum`, and lowering needs typed identities for reductions. Both may cost some performance in tight loops.

- **Breaking changes.**

  - A floating-point field raised to an integer variable is rejected.
  - `not` on a field is rejected.
  - A call that writes to an input it reads through a shift is rejected, in a program and when called directly.

  Each lands directly in one release with a changelog entry, without a deprecation period.

- The backends and embedded execution have to evaluate all outputs of a call before they write the first one, or prove that the order does not matter.

- The rule for `**` has to be implemented after literal typing.

## Alternatives considered

### Document each current behaviour as backend-specific

- Good, because no code changes.
- Bad, because the same accepted program then means different things on different backends, which a language reference cannot state as a rule.

### Intersect the output domains everywhere

- Good, because it is what embedded execution does today.
- Bad, because it ignores the size of each `out` field and contradicts what compiled backends and the multiple-output tests do.

### Keep `**` typed by its base, and special-case integer scalar exponents

- Good, because no existing code breaks.
- Bad, because it keeps an operator with typing rules of its own, which the array API standard does not define. Literal typing already covers the common case `a ** 2`. Rejected: `**` follows the standard, with no special case for integer variables.

### Define snapshot semantics without the interim rejection

- Good, because no program is rejected.
- Bad, because `gtfn` and DaCe silently compute something else today, which is worse than an error.

### Reject every call with an input that is an `out` of another output

- Good, because `swap` could not give a wrong result.
- Bad, because it also rejects in-place calls with several outputs, as scans in existing tests use them.

## References

- [ADR XXXA - Language Reference and Conformance Suite](XXXA-Language_Reference_and_Conformance_Suite.md)
- [ADR XXXB - Scalar Semantics](XXXB-Scalar_Semantics.md)
- [ADR 0010 - Domain in Field View](0010-Domain_in_Field_View.md)
- Python array API standard, version 2025.12: "Type Promotion Rules", `pow`, `array.__pow__`, `maximum`, `minimum`.
- PR #2988: dtype of embedded `neighbor_sum`.
