# GTIR type inference finds no type for a scan without arguments and without a domain

In `as_fieldop` of `type_synthesizer.py`, the domain is only deduced in a loop over the arguments. For `as_fieldop(scan(λ(s) → s + 1.0, True, 0.0, KDimᵥ))()` there are none, and the result is a `DeferredType`, although the axis of the scan is known. In the integration tests of the frontend this happens for the 2 programs of `test_scan_nested_tuple_output`.

**Expected:** the type `Field[[KDim], float64]`.

**Case:** `types/as_fieldop_domain_scan_no_argument`.
