# [next] `maximum(a, a + b)` fails if the fields are not `int32`

```python
@gtx.field_operator
def f(a: FField, b: FField) -> FField:
    return maximum(a, a + b)
```

```text
expected    [2. 2.]
embedded    [2. 2.]
roundtrip   AssertionError: []
gtir        [2. 2.]
gtfn        AssertionError: []
dace        [2. 2.]
```

`minimum` and `int64` fail in the same way.

**Cause.** `transform_fold_min_max_plus` in `transforms/constant_folding.py` rewrites the expression to `a + maximum(b, 0)`. The new `0` is always an `int32`, and the type inference then fails.

**Expected:** the zero has the type of `a`. For floating-point numbers it may be better not to rewrite at all: if `a` is infinite, the two expressions can differ.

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
from gt4py.next import float64, maximum
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


I = gtx.Dimension("I")  # noqa: E741
FField = gtx.Field[gtx.Dims[I], float64]


@gtx.field_operator
def f(a: FField, b: FField) -> FField:
    return maximum(a, a + b)


def run(backend):
    a = gtx.as_field([I], np.array([1.0, 2.0], dtype=np.float64))
    b = gtx.as_field([I], np.array([1.0, -1.0], dtype=np.float64))
    out = gtx.as_field([I], np.array([0, 0], dtype=np.float64))
    f.with_backend(backend)(a, b, out=out, offset_provider={})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[2. 2.]")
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
