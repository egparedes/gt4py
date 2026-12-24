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
from gt4py.next import int64
from next_tests.integration_tests.cases_utils import IDim

IField = gtx.Field[gtx.Dims[IDim], int64]


@gtx.field_operator
def entry(a: IField, b: IField) -> IField:
    return a // b


EXAMPLES = [((7, 2), 3), ((-7, 2), -4), ((7, -2), -4), ((-7, -2), 3), ((-8, 2), -4)]
