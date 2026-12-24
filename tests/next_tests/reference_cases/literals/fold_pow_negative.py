# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: lit-fold
# expect: reject
# status: proposed
# tracking: draft:22-python-numbers
# symptoms: accepted

import gt4py.next as gtx
from gt4py.next import int32


@gtx.field_operator
def entry(i: int32) -> int32:
    return i + 2**-1


# Python gives the `float` `0.5`; `**` on integers gives an integer.
