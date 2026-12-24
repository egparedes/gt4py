# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-arith
# expect: accept
# status: implemented
# returns: float32

import gt4py.next as gtx
from gt4py.next import float32


@gtx.field_operator
def entry(a: float32, b: float32, c: float32) -> float32:
    return -(a * b) + c - +a
