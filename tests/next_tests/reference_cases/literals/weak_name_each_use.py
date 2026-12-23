# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-weak-name
# expect: accept
# status: proposed
# tracking: draft:22-python-numbers
# symptoms: DSLError: Could not promote 'int64' and 'int32' to common type in call to '\+'
# returns: int64

import gt4py.next as gtx
from gt4py.next import int32, int64


@gtx.field_operator
def entry(a: int32, b: int64) -> int64:
    y = 1
    z = a + y
    return b + y
