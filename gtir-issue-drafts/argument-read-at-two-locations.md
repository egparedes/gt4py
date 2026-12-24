# An argument that one stencil reads at two horizontal locations fails

```text
as_fieldop(λ(i, j) → ·i + ·j + ·⟪V2Eₒ, 0⟫(j))(a, b)
```

Here `a` is a field on vertices and `K`, and `b` only on `K`. So `j` can be read on a vertex and, after the shift, on an edge. All four backends fail with an `AssertionError` in `iterator/ir_utils/domain_utils.py`, where the domains of the two accesses are combined.

The one field operator that I tried, `neighbor_sum((e * b * n)(V2E), axis=V2EDim) + b * n`, works.

**Expected:** only the `K` range of `b` matters; its union is well defined.

**Case:** `semantics/as_fieldop_two_locations`.
