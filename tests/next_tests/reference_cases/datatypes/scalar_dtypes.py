# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: type-scalar
# expect: accept
# status: implemented
# returns: tuple[bool, int8, int16, int32, int64, uint8, uint16, uint32, uint64, float32, float64]

import gt4py.next as gtx
from gt4py.next import (
    float32,
    float64,
    int8,
    int16,
    int32,
    int64,
    uint8,
    uint16,
    uint32,
    uint64,
)


@gtx.field_operator
def entry(
    a: bool,
    b: int8,
    c: int16,
    d: int32,
    e: int64,
    f: uint8,
    g: uint16,
    h: uint32,
    i: uint64,
    j: float32,
    k: float64,
):
    return a, b, c, d, e, f, g, h, i, j, k
