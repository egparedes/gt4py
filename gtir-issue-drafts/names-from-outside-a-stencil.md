# A stencil that uses a name from outside does not compile

`as_fieldop(λ(i) → ·i + x, domain)(a)` with a scalar parameter `x` of the program fails on all four backends with `ValueError: Undefined symbol x`, raised by `TraceShifts.visit_SymRef` (`transforms/trace_shifts.py:295`). It knows the parameters of the stencil and the builtins, but not the names around it. The type inference accepts the program when the domain is explicit. Names in the `init` of a scan have the same problem.

The frontend avoids it by passing scalars as arguments of `as_fieldop`, so this concerns hand-written GTIR and passes that inline scalars.

**Expected:** the names around the stencil are in scope. They have no influence on the shifts.

**Cases:** `semantics/name_free_in_stencil`, `semantics/scan_init_parameter` (the `init` of a scan is a scalar parameter). **Related:** `inference-domain-of-stencil-with-free-names`, the same gap in the type inference.
