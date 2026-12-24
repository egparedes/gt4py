# DaCe: shifting a scalar argument fails

`as_fieldop(λ(i, s) → ·i + ·⟪IDimₕ→IDimₕ, 1⟫(s))(a, n)` with a scalar `n` fails with an `AssertionError` in the lowering. The same happens for a field that does not have the shifted dimension. The other backends ignore the shift. The frontend has not been tried.

**Expected:** a shift in a dimension that the argument does not have changes nothing.

**Case:** `semantics/shift_scalar_argument`.
