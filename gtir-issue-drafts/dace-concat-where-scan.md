# DaCe backend: `concat_where` on two dimensions with a scan on one of them fails

```text
concat_where(IDimₕ < 1 ∧ KDimᵥ < 2, 0, as_fieldop(scan(λ(s, i) → s × 10 + ·i, True, 0, KDimᵥ))(a))
```

`a` has only the dimension `KDim`, and the result has both. The compilation fails: `InvalidSDFGEdgeError: Memlet other_subset does not match node dimension (expected 2, got 1)`. `roundtrip` and `gtfn` compute the right result.

A similar program of the frontend, with a field on both dimensions in the place of `0`, works on DaCe. I did not find out which of the differences matters.

**Case:** `semantics/demand_concat_where_two_dimensions`.
