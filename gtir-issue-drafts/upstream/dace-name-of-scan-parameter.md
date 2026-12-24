# [next] DaCe backend: a scalar in a domain can't have the name of a scan parameter

```python
@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def fwd(s: int32, x: int32) -> int32:
    return s * 10 + x


@gtx.field_operator
def plain(a: KField) -> KField:
    return fwd(a)


@gtx.program
def dom(a: KField, out: KField, s: int32):
    plain(a, out=out, domain={K: (0, s)})
```

`s` is the state of the scan and also the end of the domain:

```text
expected    [1 12 0]
embedded    [ 1 12  0]
roundtrip   [ 1 12  0]
gtir        [ 1 12  0]
gtfn        [ 1 12  0]
dace        FileExistsError: ['Cannot create symbol "s", the name is used by a data descriptor.']
```

**Expected:** the names in a scan are independent of the names in the program.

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


@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def fwd(s: int32, x: int32) -> int32:
    return s * 10 + x


@gtx.field_operator
def plain(a: KField) -> KField:
    return fwd(a)


@gtx.program
def dom(a: KField, out: KField, s: int32):
    plain(a, out=out, domain={K: (0, s)})


def run(backend):
    a = gtx.as_field([K], np.array([1, 2, 3], dtype=np.int32))
    out = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
    dom.with_backend(backend)(a, out, 2, offset_provider={})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[1 12 0]")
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
