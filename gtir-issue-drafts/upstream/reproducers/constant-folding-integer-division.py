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
