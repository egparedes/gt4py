# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-pow
# expect: accept
# status: proposed
# tracking: draft:17-power-operand-types
# symptoms: DSLError: annotation is 'int16', got 'int8'
# returns: int16

import gt4py.next as gtx
from gt4py.next import int8, int16


@gtx.field_operator
def entry(a: int8, b: int16) -> int16:
    return a**b
