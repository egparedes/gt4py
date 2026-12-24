# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: expr-arith
# expect: accept
# status: implemented

import gt4py.next as gtx
from gt4py.next import float64
from next_tests.integration_tests.cases_utils import IDim

FField = gtx.Field[gtx.Dims[IDim], float64]


@gtx.field_operator
def entry(a: FField, b: FField, c: FField) -> FField:
    return -(a * b) + c - +a


EXAMPLES = [((1.5, 2.0, 0.25), -4.25), ((-0.5, 4.0, 1.0), 3.5), ((0.0, 0.0, 0.0), 0.0)]
