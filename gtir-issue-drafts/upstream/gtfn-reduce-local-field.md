# [next] gtfn: reducing a field with a local dimension fails if the mesh has missing neighbors

```python
@gtx.field_operator
def total(w: VEField) -> VField:
    return neighbor_sum(w, axis=V2EDim)


V2E_TABLE = gtx.as_connectivity(
    [V, V2EDim], codomain=E, data=np.array([[0, 1], [2, -1]], dtype=np.int32), skip_value=-1
)
```

```text
expected    [3. 3.]
embedded    [3. 3.]
roundtrip   [3. 3.]
gtir        [3. 3.]
gtfn        RuntimeError: ['generator raised StopIteration']
dace        [3. 3.]
```

Without skip values in the table it works.

**Cause.** `UnrollReduce` takes the iterator for its `can_deref` test from an argument of the form `neighbors(offset, it)` (`next(_get_neighbors_args(node.args))` in `transforms/unroll_reduce.py`). Here the only argument is the field itself, so there is none.

**Expected:** the sum over the neighbors that exist.

<details>
<summary>Complete script</summary>

```python
# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import numpy as np

import gt4py.next as gtx
from gt4py.next import float64, neighbor_sum
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


V = gtx.Dimension("V")
E = gtx.Dimension("E")
V2EDim = gtx.Dimension("V2E", kind=gtx.DimensionKind.LOCAL)
V2E = gtx.FieldOffset("V2E", source=E, target=(V, V2EDim))
VEField = gtx.Field[gtx.Dims[V, V2EDim], float64]
VField = gtx.Field[gtx.Dims[V], float64]


@gtx.field_operator
def total(w: VEField) -> VField:
    return neighbor_sum(w, axis=V2EDim)


V2E_TABLE = gtx.as_connectivity(
    [V, V2EDim], codomain=E, data=np.array([[0, 1], [2, -1]], dtype=np.int32), skip_value=-1
)


def run(backend):
    w = gtx.as_field([V, V2EDim], np.array([[1.0, 2.0], [3.0, 0.0]]))
    out = gtx.as_field([V], np.array([0, 0], dtype=np.float64))
    total.with_backend(backend)(w, out=out, offset_provider={"V2E": V2E_TABLE})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[3. 3.]")
    for name, backend in BACKENDS.items():
        try:
            result = run(backend)
        except Exception as error:
            result = f"{type(error).__name__}: {str(error).strip().splitlines()[:1]}"
        print(f"{name:11}", result)
```

</details>

Reproduced on `main` at `bef1a72e6`, on CPU.

🤖 Written by an agent on my behalf.
