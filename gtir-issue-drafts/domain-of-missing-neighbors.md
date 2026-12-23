# Domain inference: the skip value is taken as a position

`_unstructured_translate_range_statically` in `iterator/ir_utils/domain_utils.py` computes the range that a shift accesses as `accessed.min(), accessed.max() + 1`. If a neighbour is missing, `accessed` contains the skip value `-1`, and the range starts at `-1`. With a second shift the next slice is `ndarray[-1:…]`, which counts from the end and can be empty:

```text
as_fieldop(λ(i) → reduce(plus, 5.0)(neighbors(E2Vₒ, ⟪V2Eₒ, 1⟫(i))), u⟨ Vertexₕ: [0, 2[ ⟩)(a)
```

With `V2E = [[1, 0], [0, -1]]` this fails on all four backends with `ValueError: zero-size array to reduction operation minimum which has no identity`. With other tables the slice is not empty but wrong; from the code, the inferred domain would then be wrong without an error. I have not tried that.

A comment there says that the frontend never emits such IR, because the inference runs before reductions become `can_deref`. I have not tried to reach it from the frontend.

**Expected:** missing neighbours are left out of the minimum and the maximum, and an access with no neighbour at all gives an empty range.

**Case:** `semantics/neighbors_invalid_position`.
