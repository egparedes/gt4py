# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: stmt-assign
# expect: accept
# status: implemented
# returns: int64

import gt4py.next as gtx
from gt4py.next import float64, int64


@gtx.field_operator
def entry(x: float64, i: int64) -> int64:
    y = x
    y = i
    return y
