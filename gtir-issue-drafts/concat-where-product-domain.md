# `concat_where` with a domain of several ranges as condition is not implemented

`concat_where(c⟨ IDimₕ: [0, 1[, KDimᵥ: [1, 2[ ⟩, a, b)` fails on all four backends with a `NotImplementedError` without a message, at `transforms/concat_where/canonicalize_domain_argument.py:124`. The type inference accepts the program.

A comment there says that the frontend cannot produce this form, because its conditions are of the form `IDim < 10`. So this concerns hand-written GTIR. Conditions joined with `∧` work, also on two dimensions (`semantics/domain_set_two_dimensions`).

**Expected:** the complement of a product is a union of products, one or two for each dimension; or an error with a message. The definition lists this form in the profile `iterator`, so a backend for programs of the frontend can reject it.

**Case:** `semantics/concat_where_product`.
