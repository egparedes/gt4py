# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-python-type-call
# expect: reject
# status: proposed
# tracking: draft:22-python-numbers
# symptoms: accepted

import gt4py.next as gtx
from gt4py.next import float64


F = float


@gtx.field_operator
def entry(x: float64) -> float64:
    return x * F(2)
