# [next] A computed argument that a scan does not read makes the domain inference fail

```python
@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def sc(s: int32, x: int32, y: int32) -> int32:
    return s + x


@gtx.field_operator
def unread(a: KField, b: KField) -> KField:
    return sc(a, b * 2)
```

```text
expected    [1 3 6]
embedded    [1 3 6]
roundtrip   ValueError: ["'target_domain' cannot be 'NEVER' unless `allow_uninferred=True`."]
gtir        ValueError: ["'target_domain' cannot be 'NEVER' unless `allow_uninferred=True`."]
gtfn        ValueError: ["'target_domain' cannot be 'NEVER' unless `allow_uninferred=True`."]
dace        ValueError: ["'target_domain' cannot be 'NEVER' unless `allow_uninferred=True`."]
```

`sc(a, b)` works, so only an argument that is computed fails. It also fails for one element of a tuple argument that the scan does not read.

**Cause.** Nothing of the argument is needed, so its domain is `NEVER`. `transforms/infer_domain.py` accepts this for a name, but not for an `as_fieldop`.

**Expected:** the argument is not computed.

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
def sc(s: int32, x: int32, y: int32) -> int32:
    return s + x


@gtx.field_operator
def unread(a: KField, b: KField) -> KField:
    return sc(a, b * 2)


def run(backend):
    a = gtx.as_field([K], np.array([1, 2, 3], dtype=np.int32))
    b = gtx.as_field([K], np.array([4, 5, 6], dtype=np.int32))
    out = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
    unread.with_backend(backend)(a, b, out=out, offset_provider={})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[1 3 6]")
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
