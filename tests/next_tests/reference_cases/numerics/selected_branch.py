# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: num-selected-branch
# expect: accept
# status: implemented
# markers: uses_floordiv, uses_scalar_in_control_flow

import gt4py.next as gtx
from gt4py.next import int64
from next_tests.integration_tests.cases_utils import IDim

IField = gtx.Field[gtx.Dims[IDim], int64]


@gtx.field_operator
def entry(a: IField, b: IField, c: bool) -> IField:
    if c:
        return a // b
    return a


# The third input is `c`. With `c` false, the integer division by zero, which
# is undefined, is not evaluated, so the result is defined.
EXAMPLES = [((7, 2, True), 3), ((7, 0, False), 7)]
