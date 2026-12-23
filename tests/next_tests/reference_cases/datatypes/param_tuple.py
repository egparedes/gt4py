# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: type-param
# expect: accept
# status: implemented
# returns: float64

import gt4py.next as gtx
from gt4py.next import float64, int64


@gtx.field_operator
def entry(t: tuple[int64, tuple[float64, bool]]) -> float64:
    return t[1][0]
