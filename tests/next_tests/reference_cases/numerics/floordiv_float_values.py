# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: num-floor
# expect: accept
# status: implemented
# markers: uses_floordiv

import gt4py.next as gtx
from gt4py.next import float64
from next_tests.integration_tests.cases_utils import IDim

FField = gtx.Field[gtx.Dims[IDim], float64]


@gtx.field_operator
def entry(a: FField, b: FField) -> FField:
    return a // b


EXAMPLES = [((7.5, 2.0), 3.0), ((-7.5, 2.0), -4.0), ((7.5, -2.0), -4.0), ((-7.5, -2.0), 3.0)]
