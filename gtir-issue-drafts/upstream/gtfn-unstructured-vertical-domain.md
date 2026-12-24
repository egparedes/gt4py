# [next] gtfn: a field with only a vertical dimension fails in a program with a mesh

```python
@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def sc(s: int32, x: int32) -> int32:
    return s + x


@gtx.field_operator
def f(e: EKField, b: KField) -> VKField:
    return neighbor_sum(e(V2E), axis=V2EDim) + sc(b)
```

```text
expected    [[14, 36], [18, 40]]
embedded    [[14, 36], [18, 40]]
roundtrip   [[14, 36], [18, 40]]
gtir        [[14, 36], [18, 40]]
gtfn        AssertionError: []
dace        [[14, 36], [18, 40]]
```

**Cause.** `codegens/gtfn/itir_to_gtfn_ir.py` expects a horizontal dimension in every unstructured domain. The scan on `b` has only `K`.

Related: #2403 is about operators that return a field on `K` only, and #1645 about programs without a mesh that are compiled as unstructured.

**Expected:** a result, or an error that says what is not supported.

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
from gt4py.next import int32, neighbor_sum
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


V = gtx.Dimension("V")
E = gtx.Dimension("E")
V2EDim = gtx.Dimension("V2E", kind=gtx.DimensionKind.LOCAL)
V2E = gtx.FieldOffset("V2E", source=E, target=(V, V2EDim))
K = gtx.Dimension("K", kind=gtx.DimensionKind.VERTICAL)
EKField = gtx.Field[gtx.Dims[E, K], int32]
VKField = gtx.Field[gtx.Dims[V, K], int32]
KField = gtx.Field[gtx.Dims[K], int32]


@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def sc(s: int32, x: int32) -> int32:
    return s + x


@gtx.field_operator
def f(e: EKField, b: KField) -> VKField:
    return neighbor_sum(e(V2E), axis=V2EDim) + sc(b)


V2E_TABLE = gtx.as_connectivity(
    [V, V2EDim], codomain=E, data=np.array([[0, 1], [1, 2]], dtype=np.int32)
)


def run(backend):
    e = gtx.as_field([E, K], np.array([[1, 2], [3, 4], [5, 6]], dtype=np.int32))
    b = gtx.as_field([K], np.array([10, 20], dtype=np.int32))
    out = gtx.as_field([V, K], np.zeros((2, 2), dtype=np.int32))
    f.with_backend(backend)(e, b, out=out, offset_provider={"V2E": V2E_TABLE})
    return out.asnumpy().tolist()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[[14, 36], [18, 40]]")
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
