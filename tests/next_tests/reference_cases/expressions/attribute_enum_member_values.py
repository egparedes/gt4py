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

import enum

import gt4py.next as gtx
from gt4py.next import float64
from next_tests.integration_tests.cases_utils import IDim

FField = gtx.Field[gtx.Dims[IDim], float64]


class Constants(float64, enum.Enum):
    TMELT = 273.15


@gtx.field_operator
def entry(t: FField) -> FField:
    return t - Constants.TMELT


EXAMPLES = [((300.0,), 300.0 - 273.15), ((273.15,), 0.0)]
