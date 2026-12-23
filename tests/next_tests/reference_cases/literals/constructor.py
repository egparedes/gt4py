# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-constructor
# expect: accept
# status: implemented
# returns: float32

import gt4py.next as gtx
from gt4py.next import float32, int64


@gtx.field_operator
def entry(x: float32, i: int64) -> float32:
    j = i + int64(1)
    return float32(2.0) * x
