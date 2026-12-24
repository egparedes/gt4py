# Domain inference takes the skip value as a position; wrong values on `gtfn`

```python
@gtx.field_operator
def f(a: EdgeField) -> VertexField:
    v = neighbor_sum(a(V2E), axis=V2EDim)
    w = v * v
    e = neighbor_sum(w(E2V), axis=E2VDim)
    x = e * e
    return neighbor_sum(x(V2E), axis=V2EDim)


@gtx.program
def pf(a: EdgeField, out: VertexField):
    f(a, out=out, domain={Vertex: (0, 3)})
```

With `V2E = [[0, 1], [3, -1], [2, 3]]` (`-1` is a missing neighbour), `E2V = [[0, 1], [1, 2], [2, 0], [2, 2]]` and `a = [1, 2, 3, 4]`, the result is `[4850, 9604, 12968]`.

| Backend             | Result                                                   |
| ------------------- | -------------------------------------------------------- |
| `gtfn`              | `[3490, 9604, 16328]`, without an error                  |
| `roundtrip`, `gtir` | `TypeError: Cannot assign an object of type 'Undefined'` |
| DaCe                | `InvalidSDFGNodeError`                                   |

If the domain is not given as numbers but comes from `out`, all backends return the right values, because the inference then uses the sizes of the whole mesh.

**Cause.** `_unstructured_translate_range_statically` in `iterator/ir_utils/domain_utils.py` computes the range that a shift accesses as `accessed.min(), accessed.max() + 1`. If a neighbour is missing, `accessed` contains `-1`, and the range starts at `-1`. The next table is then sliced with `ndarray[-1:4]`, which counts from the end and gives only the last row. In the example the temporary for `w` is computed only on vertex 2, and the other elements are read without having been written.

If the slice is empty, the inference fails with `ValueError: zero-size array to reduction operation minimum which has no identity`, for example for `neighbors(E2Vₒ, ⟪V2Eₒ, 1⟫(i))` with `V2E = [[1, 0], [0, -1]]`.

A comment there says that the frontend never emits such IR. It belongs to a warning that is given only for a shift to one neighbour. The program above reads all neighbours, so it gets no warning.

**Expected:** missing neighbours are left out of the minimum and the maximum, and an access with no neighbour at all gives an empty range.

**After this is corrected**, `semantics/neighbors_invalid_position` still fails on `gtfn`, with `[3.0, inf]` instead of `[3.0, 5.0]` (seen with the changes of #2926). For `reduce(plus, 5.0)(neighbors(E2Vₒ, ⟪V2Eₒ, 1⟫(i)))`, `UnrollReduce` adds no `can_deref`, because `E2V` has no missing neighbours. But `i` is shifted to a missing one first, so the table is read at row `-1`. The reduction of a reduction in the frontend has the right values. A fixed neighbour in the frontend, `e(V2E[1])`, has not been tried.

**Cases:** `semantics/neighbors_missing_repeated`, `semantics/neighbors_invalid_position`.
