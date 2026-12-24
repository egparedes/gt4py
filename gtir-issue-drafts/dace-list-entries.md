# DaCe backend: neighbour lists with lists or tuples as entries do not work

`neighbors(o, x)` can have entries that are not scalars: lists if `x` points into a field with a local dimension, and tuples if it points into a tuple of fields. `roundtrip` and `gtir` compute these, and `gtfn` does except for a nested reduction. DaCe fails with three different errors:

- `list_get(1, list_get(0, neighbors(V2Vₒ, w)))`: `ValueError: zip() argument 2 is longer than argument 1`
- a reduction inside `map_list`: `NotImplementedError: Unexpected 'FunCall' node`
- a reduction of `neighbors(V2Eₒ, i)` for a tuple of fields: an `AssertionError` without a message (`gtir_to_sdfg_lambda.py:1436`)

The first form is known: the tests with `uses_sparse_fields` are expected to fail on DaCe.

**Expected:** an error that names the construct, unless it is implemented.

**Cases:** `semantics/neighbors_of_lists`, `semantics/neighbors_of_lists_reduce`, `semantics/neighbors_of_tuples`.
