# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-no-dtype
# expect: reject
# status: proposed
# tracking: draft:22-python-numbers
# symptoms: accepted

import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def entry(x: float64, c: bool) -> float64:
    if c:
        y = x
    else:
        y = 0.0
    return y
