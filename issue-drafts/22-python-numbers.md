# fix[next]: Python numbers in a definition behave differently on embedded and compiled backends

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
NumPy 2.5.1, CPython 3.12.13, Linux.

Implements rule 1 of ADR `XXXB` (scalar semantics) where only Python numbers
are involved. The reference states it in the rules `lit-weak-name`,
`lit-fold`, `lit-no-dtype` and `lit-python-type-call`
(`docs/user/next/reference/literals.md`), and in
the parts of `expr-pow`, `expr-not` and `expr-bitwise` that concern Python
numbers. Issue draft 13 covers a Python number that meets a typed value.

## Reproducer

Run with `cmake` on `PATH` for `gtfn`:

```python
import numpy as np
import gt4py.next as gtx
from gt4py.next import Field, float64, int32
from gt4py.next.program_processors.runners import gtfn, roundtrip

IDim = gtx.Dimension("IDim")


@gtx.field_operator
def three() -> float64:
    return 3.0


def definitions(backend):
    @gtx.field_operator(backend=backend)
    def literal_div(x: Field[[IDim], float64]) -> Field[[IDim], float64]:
        return x + 1.0 / 0.0

    @gtx.field_operator(backend=backend)
    def declared_div(x: Field[[IDim], float64]) -> Field[[IDim], float64]:
        a: float64 = 3.0
        return x + a / 0.0

    @gtx.field_operator(backend=backend)
    def returned_div(x: Field[[IDim], float64]) -> Field[[IDim], float64]:
        return x + three() / 0.0

    @gtx.field_operator(backend=backend)
    def invert_true(x: Field[[IDim], bool]) -> Field[[IDim], bool]:
        return x & ~True

    @gtx.field_operator(backend=backend)
    def invert_not(x: Field[[IDim], bool], a: bool) -> Field[[IDim], bool]:
        return x & ~(not a)

    @gtx.field_operator(backend=backend)
    def pow_complex(x: Field[[IDim], float64]) -> Field[[IDim], float64]:
        return x + (-8.0) ** 0.5

    @gtx.field_operator(backend=backend)
    def pow_negative(x: Field[[IDim], int32]) -> Field[[IDim], int32]:
        return x + 2**-1

    def field(value, dtype):
        return gtx.as_field([IDim], np.array([value], dtype=dtype))

    return [
        ("literal_div", literal_div, [field(0.0, np.float64)], np.float64),
        ("declared_div", declared_div, [field(0.0, np.float64)], np.float64),
        ("returned_div", returned_div, [field(0.0, np.float64)], np.float64),
        ("invert_true", invert_true, [field(True, np.bool_)], np.bool_),
        ("invert_not", invert_not, [field(True, np.bool_), np.bool_(False)], np.bool_),
        ("pow_complex", pow_complex, [field(0.0, np.float64)], np.float64),
        ("pow_negative", pow_negative, [field(1, np.int32)], np.int32),
    ]


def main():
    for name, backend in [("embedded", None), ("roundtrip", roundtrip.default), ("gtfn", gtfn.run_gtfn)]:
        for label, fo, args, dtype in definitions(backend):
            out = gtx.as_field([IDim], np.zeros(1, dtype=dtype))
            try:
                fo(*args, out=out, offset_provider={})
                result = repr(out.asnumpy()[0])
            except Exception as e:
                result = f"{type(e).__name__}: {(str(e).splitlines() or [''])[0][:80]}"
            print(f"{label:13s} {name:9s} {result}")


if __name__ == "__main__":
    main()
```

## Observed

Every definition is accepted at decoration, and embedded execution disagrees
with `roundtrip` and `gtfn` (DaCe was not run):

| Definition | Embedded | `roundtrip` | `gtfn` |
|---|---|---|---|
| `literal_div` | `ZeroDivisionError` | `inf` | `inf` |
| `declared_div` | `ZeroDivisionError` | `inf` | `inf` |
| `returned_div` | `ZeroDivisionError` | `inf` | `inf` |
| `invert_true`, `x = [True]` | `True` | `False` | `False` |
| `invert_not`, `x = [True]`, `a = False` | `True` | `False` | `False` |
| `pow_complex` | `AssertionError` in `nd_array_field._builtin_op` (a `complex` operand) | `nan` | `nan` |
| `pow_negative`, `x = [1]` | `1` | `ValueError: Integers to negative integer powers are not allowed.` | `1` |

The same holds for Python's `float` applied to a literal: `x + float(1) / 0.0`
raises `ZeroDivisionError` on embedded execution and gives `inf` on
`roundtrip` and `gtfn`. Two existing tests work around this:
`test_infinity` and `test_nan` in
`tests/next_tests/integration_tests/feature_tests/ffront_tests/test_basic.py`
compute `broadcast(1.0 / 0.0, (IDim,))` and `broadcast(0.0 / 0.0, (IDim,))`
and catch `ZeroDivisionError` ("This would then also not raise a
ZeroDivisionError error in embedded and roundtrip").

The cause is the same in each row. In Python execution, which is what
embedded execution is, a literal, a captured number, a name bound to one, a
value returned by a nested definition, the result of Python's `int`, `float`
and `bool`, and the result of `not` are objects of
Python's own `int`, `float` and `bool`. An operation between them is run by
Python, with Python's rules: `1.0 / 0.0` raises, `~True` is `-2`,
`(-8.0) ** 0.5` is `complex`, `2 ** -1` is `0.5`. GT4Py cannot change that.
The frontend instead types each literal on its own (`int32` or `int64`,
`float64`), and treats a declaration or a return annotation as if it
converted the value, which Python does not do. The compiled backends follow
the frontend's types.

A Python number passed as an argument is not converted either (issue draft
13): `callee(3.0)` with `callee(a: float64) -> float64: return a / 0.0` raises
`ZeroDivisionError` on embedded and gives `inf` on `roundtrip`.

## Expected

The author decided on 2026-12-09: where only Python numbers are involved, the
DSL takes the behaviour of Python execution or rejects the construct.

- **Names.** A name bound to a Python number by an assignment without
  annotation is a Python number wherever it is used; each use takes its own
  context (`lit-weak-name`). Today such a name is typed like its literal.
- **Operators on known Python numbers** are evaluated as Python evaluates
  them when the definition is checked, and the result is a Python number to
  which context, range and exactness apply (`lit-fold`). A negated literal
  `-1` is such an operator: `x + -128` is valid for an `int8` `x`. The
  definition is rejected if Python raises (`1.0 / 0.0`), if the result is not
  an `int`, `float` or `bool` (`(-8.0) ** 0.5`), if the DSL does not define
  the operator for the operands' kinds (`True + 1`), or if Python's result has
  another kind than the DSL operator gives (`~True`, `2 ** -1`). Evaluating
  them, rather than rejecting them all, is decision D10 of the plan.
- **A Python number without a dtype is rejected** (`lit-no-dtype`) when it is:
  - returned, or an element of a returned tuple (`def f() -> int32: return
    1`): the return annotation is not a context, and a returned Python
    number reaches the caller unconverted. Converting it where the
    definition returns, as an argument is converted, is not done (decision
    D9 of the plan);
  - the value of a declared name (`a: float64 = 3.0`), or bound to a name
    declared without a value;
  - merged with a typed value in a conditional expression, an `if`
    statement, `and` or `or` (`x if c else 0.0`, `(not a) and b`), except
    where only its truth value is used: a test, or an operand of `and`, `or`
    and `not`;
  - an operand of an operator whose operands are all Python numbers, when one
    of them is not known when the definition is checked (`~(not a)`,
    `(1.0 if c else 2.0) / 3.0`).

  The way out is a dtype constructor: `return int32(1)`,
  `a: float64 = float64(3.0)`.
- **Python's `int`, `float` and `bool` are not called** in a definition
  (`lit-python-type-call`, decided by the author on 2026-12-10), however the
  callee is reached: by name, as `gtx.float` (already rejected, since
  attribute calls are), or through a captured alias such as `F = float`
  (accepted today). In Python execution they give Python numbers, so they
  cannot be dtype constructors; `float64(2)` and `int64(2)` are written
  instead. As annotations and as the dtype argument of `astype` they keep
  their meaning. The dtype constructor of `bool` is `bool` of `gt4py.next`,
  which becomes NumPy's `bool` (issue draft 23, ADR `XXXD`). That change has
  to land first or together with this one: at `main` the two are one object,
  and rejecting calls of Python's `bool` alone would leave `bool` without a
  constructor.
- **`not`** gives a Python `bool`, as in Python.
- **`**`:** an integer base with a negative exponent that is a known Python
  number (`i ** -1`) is rejected, because Python execution raises there.

Breaking changes, without a deprecation period: `return 1.5`,
`x: float64 = 1.0`, `return not a`, `x if c else 0.0` and calls such as
`float(2)` become errors. A
sweep of the field and scan operators in `tests/next_tests`, `docs/user/next`
and `src/gt4py/next` (Python's `ast`, reference cases excluded) found few
uses: three scan operators returning `1.0` in `test_scan.py`, all in tests
that expect a type error anyway; `return not inp1` on a field in
`test_math_unary_builtins.py`, an xfail that expects an error; and three
operators on two literals, all divisions by zero (`1.0 / 0.0` in
`test_basic.py` and `test_embedded.py`, `0.0 / 0.0` in `test_basic.py`). No
declared constant, conditional expression with one constant branch, `~True`,
or negative literal exponent was found. Calls of `int`, `float` and `bool`
(by name or as an attribute) were found in three field operators, all as
the argument of `broadcast`: `float(1.0)` in `test_broadcast.py`, and
`float(-1)` and `bool(-1)` in `test_math_unary_builtins.py`; `float64(1.0)`
and `True` replace them. Three frontend unit tests in `test_foast_to_gtir.py`
test the calls themselves (`test_unary_op_type_conversion`,
`test_builtin_float_constructors`, `test_builtin_bool_constructors`) and
become tests of the rejection. A captured alias is not found by a syntactic
sweep.

## Cases

The reference cases `literals/fold_*` (except `fold_negated_out_of_range`),
`literals/return_annotated`, `literals/return_unannotated`,
`literals/return_assigned_number`, `literals/return_bool_literal`,
`literals/return_tuple_element`, `literals/return_not`,
`literals/declared_python_number`, `literals/ifexp_mixed_branches`,
`literals/if_merge_mixed`, `literals/unknown_operand`, `literals/invert_not`,
`literals/weak_name_each_use` and `literals/call_python_*` are strict xfails
until this is implemented; `expressions/pow_int_negative_literal` is tracked
by issue draft 17.

## Where

- `src/gt4py/next/ffront/foast_passes/type_deduction.py` (`visit_Constant`,
  `visit_BinOp`, `visit_UnaryOp`, `visit_TernaryExpr`, `visit_Assign`,
  `visit_IfStmt`, and the return type deduced in `visit_FunctionDefinition`):
  a type for Python numbers that are not known, values for known ones, and the
  rejections above.
- `src/gt4py/next/type_system/type_translation.py:314-353` (`from_value`).
- `src/gt4py/next/ffront/func_to_foast.py:544-565`
  (`_verify_builtin_type_constructor`, `visit_Call`): the calls are checked by
  name today, and only for literal arguments. The rejection has to look at the
  callee object, because `from_value` gives Python's `float` the same
  `ConstructorType` as `float64` (through `from_type_hint`, `type_translation.py:269-273`), so a
  captured alias cannot be told apart once it is typed.
