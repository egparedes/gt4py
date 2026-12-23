# GTIR type inference misses errors in scans, reductions and neighbors

- A `scan` or `reduce` can change the type of its state: `scan(λ(s, i) → ·i, True, 0, KDim)` on a `float64` field starts with an `int32`.
- The axis of a `scan` does not have to be in the domain.
- A `scan` can be applied to iterators inside a stencil, although it only has a meaning as the first argument of `as_fieldop`.
- `neighbors(V2E, it)` does not check that the field of `it` is defined on the neighbors, while `deref` does check it.
- `lift` can be applied to no argument; the result has no position.

**Expected:** an error. **Cases:** the 6 of `draft:inference-stencils`.
