# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: stmt-assign-chained
# expect: accept
# status: proposed
# tracking: draft:07-chained-assignment-assertion
# symptoms: AssertionError
# returns: float64

import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def entry(x: float64) -> float64:
    a = b = x
    return a + b
