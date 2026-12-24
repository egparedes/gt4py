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
