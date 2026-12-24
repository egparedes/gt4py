# `maximum(a, a + b)` fails if `a` is not an `int32`

```python
@gtx.field_operator
def f(a: Float64Field, b: Float64Field) -> Float64Field:
    return maximum(a, a + b)
```

This fails with an `AssertionError` in the type inference (`type_system/type_synthesizer.py`) on `gtfn` and `roundtrip`; `gtir` and DaCe compute it. If the same expression is written in one GTIR stencil, all four backends fail. `int64` fails like `float64`, and so does `minimum`.

**Cause.** `transform_fold_min_max_plus` in `transforms/constant_folding.py` rewrites the expression to `a + maximum(b, 0)`, and the new `0` is always an `int32`.

**Expected:** the zero has the type of `a`. For floating-point numbers the rewrite can also change the rounding, see `constant-folding-floating-point`.

**Case:** `scalars/maximum_plus`.
