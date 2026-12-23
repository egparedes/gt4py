# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-fold
# expect: accept
# status: proposed
# tracking: draft:22-python-numbers
# symptoms: DSLError: Could not promote 'int64' and 'int32' to common type in call to '\+'
# returns: int64

import gt4py.next as gtx
from gt4py.next import int64


@gtx.field_operator
def entry(i: int64) -> int64:
    return i + 2**40
