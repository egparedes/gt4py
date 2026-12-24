# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: expr-name
# expect: reject
# status: implemented

import gt4py.next as gtx
from gt4py.next import float64


# Values are captured when the definition is decorated, before `double` exists.
@gtx.field_operator
def entry(x: float64) -> float64:
    return double(x)


@gtx.field_operator
def double(x: float64) -> float64:
    return x + x
