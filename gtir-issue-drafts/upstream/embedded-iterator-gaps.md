# [next] Iterator embedded: `concat_where` on `roundtrip.gtir`, and single elements of neighbor lists

Three gaps in the embedded execution of GTIR. They only concern the backends for tests.

**1. `concat_where(K < 2, a, b)` fails on `roundtrip.gtir`:**

```text
expected    [1 2 6]
embedded    [1 2 6]
roundtrip   [1 2 6]
gtir        NameError: ["name 'InfinityLiteral' is not defined"]
gtfn        [1 2 6]
dace        [1 2 6]
```

`EmbeddedDSL` in `runners/roundtrip.py` has no visitor for `InfinityLiteral`. `tests/next_tests/definitions.py` expects this failure.

**2. A missing neighbor moves the ones after it, and 3. `list_get` fails on a constant list.** The first result is `e(V2E)[V2EDim(1)]`, the second one `(e(V2E) + 1.0)[V2EDim(1)]`:

```text
expected    [[2.0, 3.0, 3.0], [3.0, 4.0, 4.0]]
embedded    [[2.0, 3.0, 3.0], [3.0, 4.0, 4.0]]
roundtrip   [[2.0, 3.0, 3.0], "AttributeError: '_ConstList' object has no attribute 'values'"]
gtir        ["TypeError: Cannot assign an object of type 'gt4py.next.iterator.embedded.Undefined' to a '", "TypeError: Cannot assign an object of type 'gt4py.next.iterato …
gtfn        [[2.0, 3.0, 3.0], [3.0, 4.0, 4.0]]
dace        ['ValueError: Can only remove Map-Scopes on the top level.', 'ValueError: Can only remove Map-Scopes on the top level.']
```

- `neighbors` in `iterator/embedded.py` builds the list from the valid neighbors only. If neighbor 0 is missing, neighbor 1 is at position 0.
- `_ConstList` has no `values`.

The error on DaCe is a different one, which concerns its optimization.

**Expected:** a list keeps a place for every column of the table, and an element of a constant list is the constant.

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
from gt4py.next.ffront.experimental import concat_where
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


K = gtx.Dimension("K", kind=gtx.DimensionKind.VERTICAL)
KField = gtx.Field[gtx.Dims[K], int32]


@gtx.field_operator
def f(a: KField, b: KField) -> KField:
    return concat_where(K < 2, a, b)


def run(backend):
    a = gtx.as_field([K], np.array([1, 2, 3], dtype=np.int32))
    b = gtx.as_field([K], np.array([4, 5, 6], dtype=np.int32))
    out = gtx.as_field([K], np.array([0, 0, 0], dtype=np.int32))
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
    print("expected   ", "[1 2 6]")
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
from gt4py.next import float64
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


V = gtx.Dimension("V")
E = gtx.Dimension("E")
V2EDim = gtx.Dimension("V2E", kind=gtx.DimensionKind.LOCAL)
V2E = gtx.FieldOffset("V2E", source=E, target=(V, V2EDim))
EField = gtx.Field[gtx.Dims[E], float64]
VField = gtx.Field[gtx.Dims[V], float64]


@gtx.field_operator
def second(e: EField) -> VField:
    return e(V2E)[V2EDim(1)]


@gtx.field_operator
def second_plus_one(e: EField) -> VField:
    return (e(V2E) + 1.0)[V2EDim(1)]


V2E_TABLE = gtx.as_connectivity(
    [V, V2EDim],
    codomain=E,
    data=np.array([[0, 1], [-1, 2], [-1, 2]], dtype=np.int32),
    skip_value=-1,
)


def run(backend):
    results = []
    for operator in (second, second_plus_one):
        out = gtx.as_field([V], np.array([0, 0, 0], dtype=np.float64))
        try:
            operator.with_backend(backend)(
                gtx.as_field([E], np.array([1, 2, 3], dtype=np.float64)),
                out=out,
                offset_provider={"V2E": V2E_TABLE},
            )
            results.append(out.asnumpy().tolist())
        except Exception as error:
            results.append(f"{type(error).__name__}: {error}"[:90])
    return results


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
}

if __name__ == "__main__":
    print("expected   ", "[[2.0, 3.0, 3.0], [3.0, 4.0, 4.0]]")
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
