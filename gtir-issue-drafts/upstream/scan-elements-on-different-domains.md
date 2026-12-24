# [next] gtfn and DaCe: a scan with two outputs on different domains writes wrong elements

```python
@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def sc2(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] * 10 + x, s[1] * 10 + x


@gtx.program
def two(a: KField, b: KField, c: KField):
    sc2(a, out=(b, c), domain=({K: (0, 3)}, {K: (1, 3)}))
```

`c` is assigned on the levels 1 and 2 only. `gtfn` also writes level 0, which is outside of this domain. On DaCe the values are shifted by one level. There is no error on either:

```text
expected    b = [1 12 123], c = [0 12 123]
embedded    EmbeddedExecutionError: ["Scan axis 'K[vertical]' has no range, or ranges that differ, in the output domain."]
roundtrip   (array([  1,  12, 123], dtype=int32), array([  0,  12, 123], dtype=int32))
gtir        (array([  1,  12, 123], dtype=int32), array([  0,  12, 123], dtype=int32))
gtfn        (array([  1,  12, 123], dtype=int32), array([  1,  12, 123], dtype=int32))
dace        (array([  1,  12, 123], dtype=int32), array([ 0,  1, 12], dtype=int32))
```

If `c` has no element at level 0, `gtfn` can be expected to write outside of its memory. I did not try this.

**Cause on `gtfn`.** `create_global_tmps` replaces the domain of each output by the domain that is inferred for the scan, `{b, c} @ {[0, 3[, [1, 3[}` becomes `{b, c} @ [0, 3[`.

With the vertical range for scans of #3129, DaCe is right, but `gtfn` still writes level 0 of `c`. #2987 corrects the same kind of error for conditions, but not this program.

**Expected:** each output is written on its own domain only, or the program is rejected.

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
    return s[0] * 10 + x, s[1] * 10 + x


@gtx.program
def two(a: KField, b: KField, c: KField):
    sc2(a, out=(b, c), domain=({K: (0, 3)}, {K: (1, 3)}))


def run(backend):
    a = gtx.as_field([K], np.array([1, 2, 3], dtype=np.int32))
    b = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
    c = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
    two.with_backend(backend)(a, b, c, offset_provider={})
    return b.asnumpy(), c.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "b = [1 12 123], c = [0 12 123]")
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
