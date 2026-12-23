# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-no-dtype
# expect: accept
# status: implemented
# returns: int32

import gt4py.next as gtx
from gt4py.next import int32


@gtx.field_operator
def entry() -> int32:
    return int32(1)
