# `gtfn` and `roundtrip`: fusing into a scan can declare a name twice

```text
as_fieldop(scan(λ(s, i) → s × 10 + ·i, True, 0, KDimᵥ))(as_fieldop(λ(i, j) → ·i + ·j)(a, s))
```

Here `s` is also a scalar parameter of the program. The fusion makes it an argument of the scan under its own name, next to the state: `EveValueError: Multiple definitions of symbol 's'` (`fuse_as_fieldop` in `transforms/fuse_as_fieldop.py`). `gtir` and DaCe compute it, but DaCe with the option `fuse_scan_inputs` runs the same fusion and fails too.

The same program works from the frontend, with a scalar and with a field named `s`.

**Expected:** the fusion renames one of the two.

**Case:** `semantics/scan_state_named_like_scalar`.
