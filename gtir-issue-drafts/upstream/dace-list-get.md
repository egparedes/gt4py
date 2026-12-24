# [next] DaCe backend: taking one neighbor out of a list fails with optimizations

```python
@gtx.field_operator
def pick(e: EField) -> VField:
    return e(V2E)[V2EDim(1)]
```

```text
expected    [2. 3.]
embedded    [2. 3.]
roundtrip   [2. 3.]
gtir        [2. 3.]
gtfn        [2. 3.]
dace        ValueError: ['Can only remove Map-Scopes on the top level.']
dace_noopt  [2. 3.]
```

`(e(V2E) + 1.0)[V2EDim(1)]` fails in the same way. The error comes from `transformations/dead_dataflow_elimination.py`.

**Expected:** the result that `run_dace_cpu_noopt` gives.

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
from gt4py.next import float64
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


V = gtx.Dimension("V")
E = gtx.Dimension("E")
V2EDim = gtx.Dimension("V2E", kind=gtx.DimensionKind.LOCAL)
V2E = gtx.FieldOffset("V2E", source=E, target=(V, V2EDim))
EField = gtx.Field[gtx.Dims[E], float64]
VField = gtx.Field[gtx.Dims[V], float64]


@gtx.field_operator
def pick(e: EField) -> VField:
    return e(V2E)[V2EDim(1)]


V2E_TABLE = gtx.as_connectivity(
    [V, V2EDim], codomain=E, data=np.array([[0, 1], [1, 2]], dtype=np.int32)
)


def run(backend):
    e = gtx.as_field([E], np.array([1, 2, 3], dtype=np.float64))
    out = gtx.as_field([V], np.array([0, 0], dtype=np.float64))
    pick.with_backend(backend)(e, out=out, offset_provider={"V2E": V2E_TABLE})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
    "dace_noopt": dace.run_dace_cpu_noopt,
}

if __name__ == "__main__":
    print("expected   ", "[2. 3.]")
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
