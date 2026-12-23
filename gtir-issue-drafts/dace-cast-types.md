# DaCe backend: `cast_` to a type other than five fails with an assertion

`cast_(·a, int8)` ends in an `AssertionError` without a message at `gtir_to_sdfg_lambda.py:1912` (`param in gtir_python_codegen.MATH_BUILTINS_MAPPING`). The mapping has no entry for `int8`. `gtfn` compiles the program.

**Expected:** all scalar types of the language.

**Case:** `scalars/cast_between_integers`.
