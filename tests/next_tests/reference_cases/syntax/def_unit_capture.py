# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: def-unit
# expect: accept
# status: implemented
# returns: float64

import gt4py.next as gtx
from gt4py.next import float64


SCALE = 2.0


@gtx.field_operator
def entry(x: float64) -> float64:
    return SCALE * x
