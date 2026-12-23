# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: expr-name
# expect: accept
# status: implemented
# returns: float64

import gt4py.next as gtx
from gt4py.next import float64


# Every path that reaches `return y` passes through `y = -x`.
@gtx.field_operator
def entry(x: float64, c: bool) -> float64:
    if c:
        return x
    else:
        y = -x
    return y
