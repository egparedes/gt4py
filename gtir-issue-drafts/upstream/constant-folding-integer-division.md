# [next] `/` of `int32` values: constants and fields give different results on gtfn and DaCe

```python
@gtx.field_operator
def fields(a: IField, b: IField) -> FField:
    return astype(a / b, float64)


@gtx.field_operator
def constants(a: IField) -> FField:
    return broadcast(astype(int32(7) / int32(2), float64), (I,)) + astype(a - a, float64)
```

With 7 in `a` and 2 in `b`, `gtfn` and DaCe give 3.0 for the fields, but 3.5 for the same values as constants. There is no error:

```text
expected    the same value for fields and constants
embedded    ('fields', array([3.5]), 'constants', array([3.5]))
roundtrip   ('fields', array([3.5]), 'constants', array([3.5]))
gtir        ('fields', array([3.5]), 'constants', array([3.5]))
gtfn        ('fields', array([3.]), 'constants', array([3.5]))
dace        ('fields', array([3.]), 'constants', array([3.5]))
```

**Cause.** The type of `a / b` is `int32`, and the compiled backends divide integers. The constant folding computes 3.5 in Python and keeps it. Embedded execution and `roundtrip` also divide in Python.

**Expected:** one result. Two rules are possible, and both need a change:

- `/` on integers gives an integer, as its type says. Then the constant folding and the embedded execution are wrong.
- `/` on integers is a true division, as in Python and NumPy. Then the type is wrong, and the frontend has to insert casts.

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
from gt4py.next import astype, broadcast, float64, int32
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


I = gtx.Dimension("I")  # noqa: E741
IField = gtx.Field[gtx.Dims[I], int32]
FField = gtx.Field[gtx.Dims[I], float64]


@gtx.field_operator
def fields(a: IField, b: IField) -> FField:
    return astype(a / b, float64)


@gtx.field_operator
def constants(a: IField) -> FField:
    return broadcast(astype(int32(7) / int32(2), float64), (I,)) + astype(a - a, float64)


def run(backend):
    a = gtx.as_field([I], np.array([7], dtype=np.int32))
    b = gtx.as_field([I], np.array([2], dtype=np.int32))
    x = gtx.as_field([I], np.array([0], dtype=np.float64))
    y = gtx.as_field([I], np.array([0], dtype=np.float64))
    fields.with_backend(backend)(a, b, out=x, offset_provider={})
    constants.with_backend(backend)(a, out=y, offset_provider={})
    return "fields", x.asnumpy(), "constants", y.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "the same value for fields and constants")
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
