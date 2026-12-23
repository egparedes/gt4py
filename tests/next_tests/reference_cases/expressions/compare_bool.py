# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-compare
# expect: reject
# status: implemented

import gt4py.next as gtx


@gtx.field_operator
def entry(a: bool, b: bool) -> bool:
    return a == b
