# `power` of integers is computed in floating point by the compiled backends

`power(3, 39)` on `int64` gives `4052555153018976256` on `gtfn` and DaCe. The exact value, `4052555153018976267`, fits in an `int64`. `gtfn` generates `std::pow` and DaCe `math.pow`, both of which compute in `float64`, so results above 2⁵³ lose their last digits.

**Expected:** the exact integer.

**Case:** `scalars/power_integer_exact`.
