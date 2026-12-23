# `gtfn` does not compile `can_deref` on a Cartesian domain

`can_deref(⟪IDimₕ→IDimₕ, 10⟫(i))` fails to compile with `no matching function for call to 'can_deref(gridtools::fn::cartesian_impl_::iterator<...>&)'`. GridTools has `can_deref` only for unstructured iterators. `roundtrip` and `gtir` answer that the position can be read if the shift is Cartesian.

**Expected:** the lowering to `gtfn` rejects it with an error that names the construct, or gives `true`.

**Case:** `semantics/can_deref_outside_field`.
