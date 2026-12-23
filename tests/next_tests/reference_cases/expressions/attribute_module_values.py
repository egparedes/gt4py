# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: expr-attribute
# expect: accept
# status: implemented
# markers: uses_captured_scalar

import math

import gt4py.next as gtx
from gt4py.next import float64
from next_tests.integration_tests.cases_utils import IDim

FField = gtx.Field[gtx.Dims[IDim], float64]


@gtx.field_operator
def entry(r: FField) -> FField:
    return math.pi * r * r


EXAMPLES = [((2.0,), math.pi * 4.0), ((0.5,), math.pi * 0.25)]
