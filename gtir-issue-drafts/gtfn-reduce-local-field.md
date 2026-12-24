# `gtfn`: reducing a field with a local dimension fails if the connectivity has skip values

```python
@gtx.field_operator
def total(w: gtx.Field[gtx.Dims[V, V2EDim], float]) -> gtx.Field[gtx.Dims[V], float]:
    return neighbor_sum(w, axis=V2EDim)
```

With skip values in the table of `V2E` this fails while compiling: `RuntimeError: generator raised StopIteration`. Without skip values it works. Embedded field execution, `roundtrip`, `gtir` and DaCe compute the right result in both cases.

`UnrollReduce` asks an argument of the form `neighbors(offset, it)` for the iterator on which it tests `can_deref` (`next(_get_neighbors_args(node.args))`, `transforms/unroll_reduce.py:106`). Here the only argument is `·w`, so there is none.

**Expected:** the sum over the neighbours that exist.

The same error occurs for a reduction inside `map_list`, where the argument is a parameter of a lambda.

**Cases:** `semantics/list_field_local_missing`, `semantics/neighbors_of_lists_reduce`.
