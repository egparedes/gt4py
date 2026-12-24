# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: expr-attribute
# expect: reject
# status: implemented

import enum

import gt4py.next as gtx
from gt4py.next import float64


class Constants(enum.Enum):
    TMELT = 273.15


@gtx.field_operator
def entry(t: float64) -> float64:
    return t - Constants.TMELT
