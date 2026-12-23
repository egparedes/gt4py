# `divides` on integers gives a floating-point value in embedded execution

`iterator/embedded.py` maps `divides` to `operator.truediv`, so `(a / b) × b` on `int32` with `a = 7`, `b = 2` gives `7`. `gtfn` and DaCe divide integers and give `6`, which is also what the type `int32` of `a / b` says.

The difference is only visible when the quotient is used in the same stencil. A quotient that is written directly is converted to an integer by the assignment.

**Expected:** the quotient truncated toward zero, of the type of the operands (decision D5 of the definition). Not `floordiv`, which rounds down.

**Case:** `scalars/divides_integer_intermediate`.
