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


@gtx.field_operator
def double(x: float64) -> float64:
    return x + x


# `double` is bound in the body, so it is a local name in the whole body, as in
# Python, which raises `UnboundLocalError` at its first use.
@gtx.field_operator
def entry(x: float64) -> float64:
    y = double(x)
    double = y
    return double
