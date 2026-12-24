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
