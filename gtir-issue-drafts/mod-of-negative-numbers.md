# `mod` of negative numbers depends on the backend

| `mod(a, b)`     | `roundtrip`, `gtir` | `gtfn`           | DaCe   |
| --------------- | ------------------- | ---------------- | ------ |
| `-7, 2` (`i32`) | `1`                 | `-1`             | `-1`   |
| `7, -2` (`i32`) | `-1`                | `1`              | `1`    |
| `-7.5, 2.0`     | `0.5`               | does not compile | `-1.5` |

Embedded execution uses the `%` of Python, which has the sign of the divisor. The compiled backends use the `%` of C++, which has the sign of the dividend. On floating-point operands `gtfn` generates `std::modulus`, which C++ does not define for them.

A `%` in a field operator becomes `mod`, so its result differs between the embedded execution of the frontend and the compiled backends.

**Expected:** the result of Python and of the array API standard, with the sign of the divisor. The C++ remainder is available as `fmod`.

**Cases:** `scalars/mod_negative`, `scalars/mod_float`.
