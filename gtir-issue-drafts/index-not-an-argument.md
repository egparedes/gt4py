# `index` works only as an argument of a stencil

`out @ c⟨ IDimₕ: [2, 4[ ⟩ ← index(IDimₕ)` is accepted by the type inference. `roundtrip` and `gtir` fail with `NotImplementedError` (`iterator/embedded.py`), and `gtfn` with an `AssertionError` in the lowering. DaCe computes `[2, 3]`. With `as_fieldop(λ(i) → ·i)(index(IDimₕ))` all of them work. The frontend has not been tried.

**Expected:** `index` is a field like the others.

**Case:** `semantics/index_assigned`.
