# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-bitwise
# expect: accept
# status: implemented

import gt4py.next as gtx
from next_tests.integration_tests.cases_utils import IDim

BField = gtx.Field[gtx.Dims[IDim], bool]


@gtx.field_operator
def entry(a: BField, b: BField) -> BField:
    return ~(a & b) | (a ^ b)


EXAMPLES = [
    ((True, True), False),
    ((True, False), True),
    ((False, True), True),
    ((False, False), True),
]
