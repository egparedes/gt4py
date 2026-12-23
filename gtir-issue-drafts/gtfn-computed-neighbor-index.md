# `gtfn` does not compile a neighbour index that is computed

`·⟪V2Eₒ, ·j⟫(i)`, where `j` is an iterator over a field of indices, fails to compile: `gridtools/fn/unstructured.hpp:88: error: 'value' is not a member of 'int'`. GridTools expects the index as an integral constant. `roundtrip`, `gtir` and DaCe compute the right result.

**Expected:** either `gtfn` supports it, or the lowering to `gtfn` rejects it with an error that names the construct.

**Case:** `semantics/shift_neighbor_computed_index`.
