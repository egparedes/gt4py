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
# symptoms: DSLError: Could not promote 'int8' and 'int32' to common type in call to '\+'
# returns: int8

import gt4py.next as gtx
from gt4py.next import int8


@gtx.field_operator
def entry(x: int8) -> int8:
    return x + -128
