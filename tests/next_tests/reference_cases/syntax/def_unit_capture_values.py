# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: def-unit
# expect: accept
# status: implemented
# markers: uses_captured_scalar

import gt4py.next as gtx
from gt4py.next import float64
from next_tests.integration_tests.cases_utils import IDim

FField = gtx.Field[gtx.Dims[IDim], float64]

SCALE = 0.5


@gtx.field_operator
def entry(x: FField) -> FField:
    return SCALE * x


EXAMPLES = [((4.0,), 2.0), ((-3.0,), -1.5)]
