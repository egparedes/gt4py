# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: type-scalar
# expect: accept
# status: implemented
# returns: tuple[bool, int64, float64]

import gt4py.next as gtx


@gtx.field_operator
def entry(b: bool, i: int, x: float):
    return b, i, x
