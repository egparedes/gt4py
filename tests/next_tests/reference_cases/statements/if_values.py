# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: stmt-if
# expect: accept
# status: implemented
# markers: uses_scalar_in_control_flow

import gt4py.next as gtx
from gt4py.next import int64
from next_tests.integration_tests.cases_utils import IDim

IField = gtx.Field[gtx.Dims[IDim], int64]


@gtx.field_operator
def entry(a: IField, c: bool) -> IField:
    if c:
        y = a
    else:
        y = -a
    return y


EXAMPLES = [((5, True), 5), ((5, False), -5)]
