# GTIR type inference finds no type for some `as_fieldop` without a domain

If the stencil uses a name from outside, `visit_FunCall` does not trace its shifts, and the result is a `DeferredType`: `as_fieldop(λ(i) → ·i + x)(f)` with a parameter `x`. In the integration tests of the frontend this happens for 11 programs. In 9 of them a `scan` calls a function definition, as when a field operator calls a scan operator; in the other 2, a stencil uses a scalar parameter. The missing type also disables the checks of `SetAt`.

**Expected:** the type `Field[[IDim], float64]`. The names of values are not relevant for the shifts, and those of functions can be resolved.

**Case:** `types/as_fieldop_domain_free_name`.
