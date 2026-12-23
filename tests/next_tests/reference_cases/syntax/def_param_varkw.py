# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: def-param-kind
# expect: reject
# status: proposed
# tracking: draft:18-parameter-kinds-and-str
# symptoms: accepted

import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def entry(y: float64, **x: float64) -> float64:
    return y
