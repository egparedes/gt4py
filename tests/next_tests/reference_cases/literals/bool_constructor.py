# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-constructor
# expect: accept
# status: implemented
# returns: bool

import gt4py.next as gtx
from gt4py.next import bool  # noqa: A004 [builtin-import-shadowing]: the dtype constructor


@gtx.field_operator
def entry() -> bool:
    return bool(True)
