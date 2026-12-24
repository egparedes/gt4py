# [next] A condition between two scans with tuple results fails if the first one takes a tuple

```python
@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def of_tuple(s: tuple[int32, int32], t: tuple[int32, int32]) -> tuple[int32, int32]:
    return s[0] + t[0], s[1] + t[1]


@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def of_field(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] + x, s[1] + 2 * x


@gtx.field_operator
def f(t: tuple[KField, KField], b: KField, c: bool) -> KField:
    x, y = of_tuple(t) if c else of_field(b)
    return x * y
```

```text
expected    [4 27 90]
embedded    [ 4 27 90]
roundtrip   AttributeError: ["'DeferredType' object has no attribute 'types'"]
gtir        AttributeError: ["'DeferredType' object has no attribute 'types'"]
gtfn        AttributeError: ["'DeferredType' object has no attribute 'types'"]
dace        AttributeError: ["'DeferredType' object has no attribute 'types'"]
```

It works if the tuple is returned directly, and if the operators are not scans.

**Cause.** `transform_propagate_to_if_on_tuples_cps` in `transforms/collapse_tuple.py` checks that one of the branches has a tuple type, but then takes the type of the first one. Here this is still a `DeferredType`. With #3129 this program works. I have not checked if the pass can still meet such a type.

**Expected:** the pass takes the type of the branch that has one.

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
def of_tuple(s: tuple[int32, int32], t: tuple[int32, int32]) -> tuple[int32, int32]:
    return s[0] + t[0], s[1] + t[1]


@gtx.scan_operator(axis=K, forward=True, init=(int32(0), int32(0)))
def of_field(s: tuple[int32, int32], x: int32) -> tuple[int32, int32]:
    return s[0] + x, s[1] + 2 * x


@gtx.field_operator
def f(t: tuple[KField, KField], b: KField, c: bool) -> KField:
    x, y = of_tuple(t) if c else of_field(b)
    return x * y


def run(backend):
    a = gtx.as_field([K], np.array([1, 2, 3], dtype=np.int32))
    b = gtx.as_field([K], np.array([4, 5, 6], dtype=np.int32))
    out = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
    f.with_backend(backend)((a, b), b, True, out=out, offset_provider={})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[4 27 90]")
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
