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
# returns: float32

import enum

import gt4py.next as gtx
from gt4py.next import float32


class Constants(float32, enum.Enum):
    TMELT = 273.15


@gtx.field_operator
def entry(t: float32) -> float32:
    return t - Constants.TMELT
