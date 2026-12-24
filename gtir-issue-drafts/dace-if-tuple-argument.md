# DaCe: a condition that selects a tuple of fields as an argument fails

`as_fieldop(λ(t) → (·t)[0] + (·t)[1])(if c then a else b)`, with two tuples of fields `a` and `b`, fails with `InvalidSDFGNodeError: Isolated node`. The other backends compute it. The equivalent field operator, `t = (a, b) if c else (b, b)` followed by a scan of `t`, works.

**Expected:** the result of the selected tuple.

**Case:** `semantics/if_fields_tuple_argument`.
