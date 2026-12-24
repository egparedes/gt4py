# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: num-undefined
# expect: undefined
# status: implemented
# returns: int8

import gt4py.next as gtx
from gt4py.next import int8


@gtx.field_operator
def entry(a: int8, b: int8) -> int8:
    return a + b
