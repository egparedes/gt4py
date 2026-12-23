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


@gtx.field_operator
def entry(b: bool) -> bool:
    return b & ~True


# Python gives `~True == -2`, not `False`.
