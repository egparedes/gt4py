# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-context
# expect: accept
# status: proposed
# tracking: draft:13-literal-typing
# symptoms: DSLError: Incompatible datatypes in operator '<': 'float64' and 'int32'
# returns: bool

import gt4py.next as gtx
from gt4py.next import float64


@gtx.field_operator
def entry(x: float64) -> bool:
    return x < 1
