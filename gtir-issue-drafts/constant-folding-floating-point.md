# Constant folding reorders additions of floating-point literals

`transform_fold_funcall_literal` in `transforms/constant_folding.py` rewrites `(a + 1.0) + 1.0` to `a + 2.0` for every type. With `float32` and `a = 16777216.0` (2²⁴) the program gives `16777218.0` on all four backends. The program as written gives `16777216.0`, because each addition of `1.0` is rounded away.

**Expected:** the fold only for integer types, as floating-point addition is not associative.

**Case:** `scalars/float_order_of_literals`.
