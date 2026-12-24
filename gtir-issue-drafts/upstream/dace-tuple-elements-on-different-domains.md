# [next] DaCe backend: wrong values if two results of a scan are read at different levels

```python
@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def sc2(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] + x, s[1] + 2 * x


@gtx.field_operator
def shifted(a: KField) -> KField:
    p, q = sc2(a)
    return p(K + 1) + q
```

With `a = [1, 2, 3, 4]` DaCe loses the shift of `p`. There is no error:

```text
expected    [5 12 22]
embedded    IndexOutOfBounds: ['Out of bounds: slicing Domain(K[vertical]=(0:2)) with index `Domain(K[vertical]=(0:3))`, `K[vertical]=(0:3)` is out of bounds in dimension …
roundtrip   [ 5 12 22]
gtir        [ 5 12 22]
gtfn        [ 5 12 22]
dace        [ 3  9 18]
```

The error of embedded execution is another matter: it computes the scan only on the levels of `out`. Backward scans, `p - q(K - 1)` and fields with a horizontal dimension also give wrong values on DaCe.

**Probable cause**, from reading the code: `_create_field_operator_impl` in `lowering/gtir_to_sdfg_fieldop.py` allocates each result on the union of the domains of all results, but returns it with the origin of its own domain. If the two starts differ, the readers access the wrong level.

With the vertical range for scans of #3129, this program gives the right values on all backends.

**Expected:** each result is read at the level where it was written.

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
from gt4py.next import int32
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


K = gtx.Dimension("K", kind=gtx.DimensionKind.VERTICAL)
KField = gtx.Field[gtx.Dims[K], int32]


@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def sc2(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] + x, s[1] + 2 * x


@gtx.field_operator
def shifted(a: KField) -> KField:
    p, q = sc2(a)
    return p(K + 1) + q


@gtx.program
def prog(a: KField, out: KField):
    shifted(a, out=out, domain={K: (0, 3)})


def run(backend):
    a = gtx.as_field([K], np.array([1, 2, 3, 4], dtype=np.int32))
    out = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
    prog.with_backend(backend)(a, out, offset_provider={})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[5 12 22]")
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
