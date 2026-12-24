# `gtfn` and DaCe: taking one element of a stencil result and assigning it fails

`out ← as_fieldop(λ(i) → {·i, ·i × 2})(a)[1]` fails with an `AssertionError` in the lowering of `gtfn` (`itir_to_gtfn_ir.py`) and of DaCe. `roundtrip` and `gtir` compute it. The equivalent field operator, `return two(a)[0]`, works on all backends.

**Expected:** the element is assigned.

**Case:** `semantics/tuple_get_stencil`.
