# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import functools

import numpy as np

import gt4py.next as gtx
from gt4py.next import int32
from gt4py.next.program_processors.runners import dace, gtfn, roundtrip


K = gtx.Dimension("K", kind=gtx.DimensionKind.VERTICAL)
KField = gtx.Field[gtx.Dims[K], int32]


@gtx.scan_operator(axis=K, forward=False, init=int32(0))
def back(s: int32, x: int32) -> int32:
    return s + x


@gtx.scan_operator(axis=K, forward=True, init=int32(0))
def fwd(s: int32, x: int32) -> int32:
    return s * 10 + x


@gtx.field_operator
def f(a: KField) -> KField:
    x = back(a)
    return fwd(x(K + 1) + x)


@gtx.program
def p(a: KField, out: KField):
    f(a, out=out, domain={K: (0, 3)})


FUSION = dace.make_dace_toolchain(
    dace.DaCeConfig(auto_optimize=True),
    translation=functools.partial(
        dace.make_dace_translator,
        auto_optimize_args={"fuse_scan_inputs": True, "scan_fusion_scope": "field_operator"},
    ),
)


def run(backend):
    a = gtx.as_field([K], np.array([1, 2, 3, 4, 5], dtype=np.int32))
    out = gtx.as_field([K], np.array([0, 0, 0, 0, 0], dtype=np.int32))
    p.with_backend(backend)(a, out, offset_provider={})
    return out.asnumpy()


BACKENDS = {
    "embedded": None,
    "roundtrip": roundtrip.default,
    "gtir": roundtrip.gtir,
    "gtfn": gtfn.run_gtfn,
    "dace": dace.run_dace_cpu,
    "dace+fusion": FUSION,
}

if __name__ == "__main__":
    print("expected   ", "[19 206 2071 0 0]")
    for name, backend in BACKENDS.items():
        try:
            result = run(backend)
        except Exception as error:
            result = f"{type(error).__name__}: {str(error).strip().splitlines()[:1]}"
        print(f"{name:11}", result)
