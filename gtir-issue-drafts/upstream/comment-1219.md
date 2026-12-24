<!-- comment on issue #1219 -->

On `main` at `bef1a72e6`, for `a % b` with `a = [-7, 7]` and `b = [2, -2]`. DaCe agrees with `gtfn`:

```text
expected    [1 -1]
embedded    [ 1 -1]
roundtrip   [ 1 -1]
gtir        [ 1 -1]
gtfn        [-1  1]
dace        [-1  1]
```

In GTIR, `mod` of two `float64` values does not compile on `gtfn`, because it generates `std::modulus`. DaCe gives `-1.5` for `-7.5 % 2.0`, and `roundtrip` gives `0.5`.

NumPy and the array API standard take the sign of the divisor, like Python. The remainder of C++ would still be available as `fmod`.

🤖 Written by an agent on my behalf.
