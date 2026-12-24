<!-- comment on PR #2926 -->

This also corrects wrong values on `gtfn` that `main` gives without an error, for a chain of two such reductions:

```python
@gtx.field_operator
def f(a: EField) -> VField:
    v = neighbor_sum(a(V2E), axis=V2EDim)
    w = v * v
    e = neighbor_sum(w(E2V), axis=E2VDim)
    x = e * e
    return neighbor_sum(x(V2E), axis=V2EDim)


@gtx.program
def pf(a: EField, out: VField):
    f(a, out=out, domain={V: (0, 3)})
```

On `main` at `bef1a72e6`:

```text
expected    [4850 9604 12968]
embedded    [ 4850  9604 12968]
roundtrip   TypeError: ["Cannot assign an object of type 'gt4py.next.iterator.embedded.Undefined' to a 'Field': assign a 'Field' or a scalar, or write the buffer with 'fi …
gtir        TypeError: ["Cannot assign an object of type 'gt4py.next.iterator.embedded.Undefined' to a 'Field': assign a 'Field' or a scalar, or write the buffer with 'fi …
gtfn        [ 3490  9604 16328]
dace        InvalidSDFGNodeError: ['Node validation failed: Subscript expression "__tlet_field[__tlet_index - 2]" contains an invalid number of dimensions. Expected 0 non …
```

With this PR all backends give the expected values. `ndarray[-1:stop]` keeps only the last row, so the temporary for `w` is computed on one vertex, and the other elements are read without having been written. This may be worth a test in addition to the one for DaCe.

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
E2VDim = gtx.Dimension("E2V", kind=gtx.DimensionKind.LOCAL)
E2V = gtx.FieldOffset("E2V", source=V, target=(E, E2VDim))
EField = gtx.Field[gtx.Dims[E], int32]
VField = gtx.Field[gtx.Dims[V], int32]


@gtx.field_operator
def f(a: EField) -> VField:
    v = neighbor_sum(a(V2E), axis=V2EDim)
    w = v * v
    e = neighbor_sum(w(E2V), axis=E2VDim)
    x = e * e
    return neighbor_sum(x(V2E), axis=V2EDim)


@gtx.program
def pf(a: EField, out: VField):
    f(a, out=out, domain={V: (0, 3)})


V2E_TABLE = gtx.as_connectivity(
    [V, V2EDim], codomain=E, data=np.array([[0, 1], [3, -1], [2, 3]], dtype=np.int32), skip_value=-1
)
E2V_TABLE = gtx.as_connectivity(
    [E, E2VDim], codomain=V, data=np.array([[0, 1], [1, 2], [2, 0], [2, 2]], dtype=np.int32)
)


def run(backend):
    a = gtx.as_field([E], np.array([1, 2, 3, 4], dtype=np.int32))
    out = gtx.as_field([V], np.array([0, 0, 0], dtype=np.int32))
    pf.with_backend(backend)(a, out, offset_provider={"V2E": V2E_TABLE, "E2V": E2V_TABLE})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[4850 9604 12968]")
    for name, backend in BACKENDS.items():
        try:
            result = run(backend)
        except Exception as error:
            result = f"{type(error).__name__}: {str(error).strip().splitlines()[:1]}"
        print(f"{name:11}", result)
```

</details>

🤖 Written by an agent on my behalf.
