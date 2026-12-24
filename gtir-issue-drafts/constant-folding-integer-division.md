# `/` on `int32`: a constant and a field give different results on `gtfn` and DaCe

`astype(a / b, float64)` in a field operator, with 7 in `a` and 2 in `b`:

|                                      | embedded, `roundtrip`, `gtir` | `gtfn`, DaCe |
| ------------------------------------ | ----------------------------- | ------------ |
| `a` and `b` are `int32` fields       | 3.5                           | 3.0          |
| `int32(7) / int32(2)`, two constants | 3.5                           | 3.5          |

There is no error. The constant folding computes `3.5` and keeps it, although the type of the expression is `int32`. If the quotient is assigned to an `int32` field, all give 3. In GTIR `·i + 7 / 2` on an `int32` field fails. `7 // 2` in the frontend gives the right result.

**Expected:** folding does not change the value. By the definition of GTIR (decision D5) both are 3. If `/` on integers should be a floating-point division in the frontend, the frontend has to insert casts. The difference between the backends for fields is `embedded-integer-division`.

**Case:** `scalars/divides_integer_constants`.
