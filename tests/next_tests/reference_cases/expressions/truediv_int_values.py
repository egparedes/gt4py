# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-truediv-int
# expect: accept
# status: proposed
# tracking: draft:14-integer-true-division
# symptoms: DSLError: annotation is 'Field\[\[IDim\], float64\]', got 'Field\[\[IDim\], int64\]'

import gt4py.next as gtx
from gt4py.next import float64, int64
from next_tests.integration_tests.cases_utils import IDim

IField = gtx.Field[gtx.Dims[IDim], int64]
FField = gtx.Field[gtx.Dims[IDim], float64]


@gtx.field_operator
def entry(a: IField, b: IField) -> FField:
    return a / b


EXAMPLES = [((7, 2), 3.5), ((-7, 2), -3.5), ((6, 3), 2.0)]
