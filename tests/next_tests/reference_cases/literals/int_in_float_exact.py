# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-int-in-float
# expect: accept
# status: proposed
# tracking: draft:13-literal-typing
# symptoms: DSLError: Could not promote 'float64' and 'int64' to common type in call to '\+'
# returns: float64

import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def entry(x: float64) -> float64:
    return x + 9007199254740992
