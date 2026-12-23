# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-compare
# expect: accept
# status: implemented

import gt4py.next as gtx
from gt4py.next import int32
from next_tests.integration_tests.cases_utils import IDim

IField = gtx.Field[gtx.Dims[IDim], int32]
BField = gtx.Field[gtx.Dims[IDim], bool]


@gtx.field_operator
def entry(a: IField, b: IField) -> BField:
    return a < b


EXAMPLES = [((1, 2), True), ((2, 1), False), ((-3, -3), False)]
