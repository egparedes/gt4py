# `minimum` and `maximum` of a NaN depend on the backend and the order of the operands

| operands   | `roundtrip`, `gtir` | `gtfn` | DaCe  |
| ---------- | ------------------- | ------ | ----- |
| `nan, 1.0` | `nan`               | `nan`  | `1.0` |
| `1.0, nan` | `nan`               | `1.0`  | `nan` |

`gtfn` generates `std::min` and `std::max`, which give the first operand if the comparison is false. DaCe gives the second one.

**Expected:** `nan` if one operand is a NaN, as NumPy and the array API standard have it. If the check is too expensive for the compiled backends, the alternative is to leave the result undefined, and then the definition should say so.

**Cases:** `scalars/minimum_first_nan`, `scalars/minimum_second_nan`.
