# [next] gtfn and DaCe: `**` on `int64` loses the last digits

```python
@gtx.field_operator
def f(a: LField) -> LField:
    return a**39
```

With `a = 3` the exact value, 4052555153018976267, fits in an `int64`:

```text
expected    [4052555153018976267]
embedded    [4052555153018976267]
roundtrip   [4052555153018976267]
gtir        [4052555153018976267]
gtfn        [4052555153018976256]
dace        [4052555153018976256]
```

**Cause.** `gtfn` generates `std::pow` and DaCe `math.pow`. Both compute in `float64`, so results above 2⁵³ are rounded. #3112 asks to replace small constant exponents by multiplications, which would correct these cases but not larger exponents.

**Expected:** the exact integer.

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
from gt4py.next import int64
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


I = gtx.Dimension("I")  # noqa: E741
LField = gtx.Field[gtx.Dims[I], int64]


@gtx.field_operator
def f(a: LField) -> LField:
    return a**39


def run(backend):
    a = gtx.as_field([I], np.array([3], dtype=np.int64))
    out = gtx.as_field([I], np.array([0], dtype=np.int64))
    f.with_backend(backend)(a, out=out, offset_provider={})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[4052555153018976267]")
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
