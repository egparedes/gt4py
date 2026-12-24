# [next] An operator with two results that writes to its own inputs gives wrong values

Both programs below read and write each field only at the same point. For global fields in the SDFGs of DaCe, rule 3 of ADR 18 allows this. With two results the backends give different values, without an error.

**1. An exchange in a program**, wrong everywhere except on DaCe:

```python
@gtx.field_operator
def swap(a: IField, b: IField) -> tuple[IField, IField]:
    return b, a


@gtx.program
def p(a: IField, b: IField):
    swap(a, b, out=(a, b))
```

```text
expected    a = [3 4], b = [1 2]
embedded    (array([3, 4], dtype=int32), array([3, 4], dtype=int32))
roundtrip   (array([3, 4], dtype=int32), array([3, 4], dtype=int32))
gtir        (array([3, 4], dtype=int32), array([3, 4], dtype=int32))
gtfn        (array([3, 4], dtype=int32), array([3, 4], dtype=int32))
dace        (array([3, 4], dtype=int32), array([1, 2], dtype=int32))
```

The two results are assigned one after the other, so the first assignment overwrites `a` before the second one reads it. In embedded execution this is `_tuple_assign_field` in `embedded/operators.py`, where `source[domain]` is a view. With arithmetic in the operator the results are right.

**2. A direct call of an operator**, wrong only on DaCe:

```python
@gtx.field_operator
def exchange(a: IField, b: IField) -> tuple[IField, IField]:
    return b + 1, a + 1
```

```text
expected    a = [4 5], b = [2 3]
embedded    (array([4, 5], dtype=int32), array([2, 3], dtype=int32))
roundtrip   (array([4, 5], dtype=int32), array([2, 3], dtype=int32))
gtir        (array([4, 5], dtype=int32), array([2, 3], dtype=int32))
gtfn        (array([4, 5], dtype=int32), array([2, 3], dtype=int32))
dace        (array([4, 5], dtype=int32), array([5, 6], dtype=int32))
dace_noopt  (array([4, 5], dtype=int32), array([5, 6], dtype=int32))
```

Here `a` and `b` are the arguments and also `out`, so the program has two parameters for each field. DaCe takes them as different fields.

**Expected:** one of these:

- All results are computed before the first one is written.
- The programs are rejected. #3045 does this for reads at an offset, and #2182 lists fields that are passed twice as open. Neither covers these two programs.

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


I = gtx.Dimension("I")  # noqa: E741
IField = gtx.Field[gtx.Dims[I], int32]


@gtx.field_operator
def swap(a: IField, b: IField) -> tuple[IField, IField]:
    return b, a


@gtx.program
def p(a: IField, b: IField):
    swap(a, b, out=(a, b))


def run(backend):
    a = gtx.as_field([I], np.array([1, 2], dtype=np.int32))
    b = gtx.as_field([I], np.array([3, 4], dtype=np.int32))
    p.with_backend(backend)(a, b, offset_provider={})
    return a.asnumpy(), b.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "a = [3 4], b = [1 2]")
    for name, backend in BACKENDS.items():
        try:
            result = run(backend)
        except Exception as error:
            result = f"{type(error).__name__}: {str(error).strip().splitlines()[:1]}"
        print(f"{name:11}", result)
```

</details>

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


I = gtx.Dimension("I")  # noqa: E741
IField = gtx.Field[gtx.Dims[I], int32]


@gtx.field_operator
def exchange(a: IField, b: IField) -> tuple[IField, IField]:
    return b + 1, a + 1


def run(backend):
    a = gtx.as_field([I], np.array([1, 2], dtype=np.int32))
    b = gtx.as_field([I], np.array([3, 4], dtype=np.int32))
    exchange.with_backend(backend)(a, b, out=(a, b), offset_provider={})
    return a.asnumpy(), b.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
    "dace_noopt": dace.run_dace_cpu_noopt,
}

if __name__ == "__main__":
    print("expected   ", "a = [4 5], b = [2 3]")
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
