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
# returns: float32

import gt4py.next as gtx
from gt4py.next import float32


SCALE = float32(0.5)


@gtx.field_operator
def entry(x: float32) -> float32:
    return SCALE * x
