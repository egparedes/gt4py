# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-mod
# expect: accept
# status: implemented
# returns: uint16

import gt4py.next as gtx
from gt4py.next import uint16


@gtx.field_operator
def entry(i: uint16, j: uint16) -> uint16:
    return i % j
