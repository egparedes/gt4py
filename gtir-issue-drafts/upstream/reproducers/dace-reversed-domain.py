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
def copy(a: IField) -> IField:
    return a


@gtx.program
def p(a: IField, out: IField, s: int32, e: int32):
    copy(a, out=out, domain={I: (s, e)})


def run(backend):
    a = gtx.as_field([I], np.arange(1, 6, dtype=np.int32))
    out = gtx.as_field([I], np.zeros(5, dtype=np.int32))
    p.with_backend(backend)(a, out, 3, 1, offset_provider={})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
    "dace_noopt": dace.run_dace_cpu_noopt,
}

if __name__ == "__main__":
    print("expected   ", "[0 0 0 0 0]")
    for name, backend in BACKENDS.items():
        try:
            result = run(backend)
        except Exception as error:
            result = f"{type(error).__name__}: {str(error).strip().splitlines()[:1]}"
        print(f"{name:11}", result)
