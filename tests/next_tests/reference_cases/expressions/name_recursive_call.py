# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: expr-name
# expect: reject
# status: implemented

import gt4py.next as gtx
from gt4py.next import int64


# Values are captured when the definition is decorated, before `entry` is bound.
@gtx.field_operator
def entry(n: int64) -> int64:
    return entry(n - int64(1)) if n > int64(0) else n
