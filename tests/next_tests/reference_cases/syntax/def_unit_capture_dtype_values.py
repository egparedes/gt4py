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
from gt4py.next import float32
from next_tests.integration_tests.cases_utils import IDim

F32Field = gtx.Field[gtx.Dims[IDim], float32]

SCALE = float32(0.5)


@gtx.field_operator
def entry(x: F32Field) -> F32Field:
    return SCALE * x


EXAMPLES = [((4.0,), 2.0), ((-3.0,), -1.5)]
