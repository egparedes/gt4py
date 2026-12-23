# GTIR type inference finds no type for some `as_fieldop` without a domain

If the stencil uses a name from outside, `visit_FunCall` does not trace its shifts, and the result is a `DeferredType`: `as_fieldop(λ(i) → ·i + x)(f)` with a parameter `x`. In the integration tests of the frontend this happens for 13 programs, among them the ones that call a scan operator in a field operator. The missing type also disables the checks of `SetAt`.

**Expected:** the type `Field[[IDim], float64]`. The names of values are not relevant for the shifts, and those of functions can be resolved.

**Case:** `types/as_fieldop_domain_free_name`.
