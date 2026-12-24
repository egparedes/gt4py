# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-capture
# expect: reject
# status: implemented

import gt4py.next as gtx
from gt4py.next import int64


F = 2.5


@gtx.field_operator
def entry(i: int64) -> int64:
    return i + F
