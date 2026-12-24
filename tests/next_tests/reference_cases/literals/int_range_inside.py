# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-int-range
# expect: accept
# status: proposed
# tracking: draft:13-literal-typing
# symptoms: DSLError: Could not promote 'int8' and 'int32' to common type in call to '\+'
# returns: int8

import gt4py.next as gtx
from gt4py.next import int8


@gtx.field_operator
def entry(i: int8) -> int8:
    return i + 127
