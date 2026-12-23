# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-boolop
# expect: accept
# status: proposed
# tracking: draft:15-and-or
# symptoms: UnsupportedPythonFeatureError: logical operators
# returns: float64

import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def entry(x: float64, a: bool, b: bool) -> float64:
    return x if (not a and b) else -x
