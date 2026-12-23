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


case = 2.0  # a soft keyword of Python is an ordinary name


@gtx.field_operator
def entry(x: float64) -> float64:
    return x * case
