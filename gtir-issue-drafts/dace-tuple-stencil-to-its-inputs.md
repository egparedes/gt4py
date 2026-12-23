# Optimized DaCe backend: a stencil that exchanges two fields gives wrong results

```
{a, b} @ {c⟨ IDimₕ: [0, 2[ ⟩, c⟨ IDimₕ: [0, 2[ ⟩} ← as_fieldop(λ(i, j) → {·j, ·i}, c⟨ IDimₕ: [0, 2[ ⟩)(a, b);
```

With `a = [1, 2]` and `b = [3, 4]`, `run_dace_cpu` gives `[1, 2]` for both. `run_dace_cpu_noopt` gives the right result, so one of the SDFG transformations is the cause; which one has not been determined. The swap in `tuple-assignment-to-its-inputs`, written in the frontend, is right on both.

**Expected:** `a = [3, 4]`, `b = [1, 2]`.

**Case:** `semantics/set_at_overlap_swap_in_stencil`.
