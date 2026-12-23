# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-truediv-int
# expect: accept
# status: proposed
# tracking: draft:14-integer-true-division
# symptoms: AssertionError: 'int64' == 'float64'
# returns: float64

import gt4py.next as gtx
from gt4py.next import int64


@gtx.field_operator
def entry(i: int64, j: int64):
    return i / j
