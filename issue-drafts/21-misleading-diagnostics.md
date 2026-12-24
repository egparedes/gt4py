# fix[next]: misleading `DSLError` messages for invalid definitions

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

Found while writing the reference cases of phase 1. Each definition below is
rejected with a `DSLError`, as it should be, but the message is wrong or
misleading. The reference case that shows each one is given in parentheses
(`tests/next_tests/reference_cases/`).

## Messages

| Definition | Message | Problem | Where |
|---|---|---|---|
| `if c: return x` then `return i`, with `x: float64`, `i: int64` (`statements/return_types_differ`) | `If statement contains return statements with inconsistent types:float64 != float64` | Prints the same type twice, and no space after the colon | `ffront/foast_passes/type_deduction.py:108-112` formats `conditional_return_type` twice; line 92 has the same missing space |
| `y = x` in one branch and `y = i` in the other (`statements/if_branch_types`) | `Inconsistent types between two branches for variable 'yᐞ0': got types 'float64' and 'int64.` | Shows the internal renamed symbol `yᐞ0` instead of `y`, and the closing quote after `int64` is missing | `ffront/foast_passes/type_deduction.py:511-514` |
| `i, x, y = t` with `t` a pair (`statements/unpack_count`) | `Too many values to unpack (expected 3).` | There are too few values, not too many | `ffront/foast_passes/type_deduction.py:441-444` |
| `def entry(x: float64, /)` (`syntax/def_param_positional_only`) | `Undeclared symbol 'x'.` | Should say that positional-only parameters are not supported | the definition parser reads only `args.args` |
| A nested `def g(y: float64) -> float64` (`syntax/excluded_nested_def`) | `Parameter 'y' is missing type annotations.` | `y` is annotated; should say that nested function definitions are not supported | `errors/exceptions.py:175`, raised for the inner function |
| `x < y < z` (`syntax/excluded_chained_comparison`) | starts with an empty line, then `Comparison chains are not allowed. …` | The first line of the message, which tools and summaries show, is empty | `ffront/func_to_foast.py:510-515` |
| `for i in range(3): …`; `try: … except ValueError: …`; `raise ValueError()` | `Unexpected object 'range' of type '<class 'type'>' encountered.` (`ValueError` for the others) | The hint for the construct (`'for' loop`, `'try' statement`, `'raise' statement` in `_UNSUPPORTED_FEATURE_HINTS`) is never reached: typing the captured names fails first, with a message about the name | `ffront/func_to_foast.py:250-257` runs before the check at `ffront/dialect_parser.py:106` |

## Expected

Each message names the construct or the types involved as the user wrote
them. A test for each belongs in
`tests/next_tests/unit_tests/ffront_tests/test_diagnostic_messages.py`. The
reference cases check only that a `DSLError` is raised.
