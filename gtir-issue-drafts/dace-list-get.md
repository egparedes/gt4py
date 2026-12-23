# DaCe backend: taking one element of a neighbour list fails

```python
@gtx.field_operator
def pick(e: EField) -> VField:
    return e(V2E)[V2EDim(1)]
```

- **With optimizations** (`run_dace_cpu`) this fails with `ValueError: Can only remove Map-Scopes on the top level`, raised in `transformations/dead_dataflow_elimination.py:179`. `(e(V2E) + 1.0)[V2EDim(1)]` fails in the same way, both with and without skip values. `run_dace_cpu_noopt` computes the right result, and so do embedded field execution and `gtfn`.
- **With an index that is computed**, `list_get(·j, neighbors(V2Eₒ, i))`, the lowering fails: `TypeError: Unexpected value MemletExpr(…)` (`gtir_to_sdfg_lambda.py:1250`). The frontend has not been tried.
- **For a constant list**, `list_get(5, make_const_list(x))` fails with `InvalidSDFGEdgeError: Memlet subset out-of-bounds`: the list is stored as one element, and the index is used on it. The frontend has not been tried.

**Expected:** the first is a defect of the optimization. The other two should work, or be rejected with an error that names the construct.

**Cases:** `semantics/list_get_neighbors`, `semantics/list_get_after_missing`, `semantics/list_get_map_constant`, `semantics/map_list_element` (optimizations); `semantics/list_get_computed_index`; `semantics/list_get_constant`.
