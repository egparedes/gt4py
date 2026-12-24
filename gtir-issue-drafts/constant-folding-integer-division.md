# Constant folding of an integer division gives a floating-point value

`divides` of two integers is an integer division: `7 / 2` is 3, also if the operands come from fields. If both are literals, the constant folding computes `3.5` and keeps it.

```python
@gtx.field_operator
def div(a: Float64Field) -> Float64Field:
    return a + astype(int32(7) / int32(2), float64)
```

With `a = [1, 2, 3]` all four backends return `[4.5, 5.5, 6.5]` instead of `[4, 5, 6]`, without an error. In GTIR `·i + 7 / 2` on an `int32` field fails. `7 // 2` in the frontend gives the right result.

**Expected:** the folded value is the one that the program computes without folding.

**Case:** `scalars/divides_integer_constants`.
