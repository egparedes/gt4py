# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause


# rule: syntax-excluded
# expect: reject
# status: implemented

import dataclasses

import gt4py.next as gtx
from gt4py.next import float64


@dataclasses.dataclass(frozen=True)
class Pair:
    x: float64
    y: float64


@gtx.field_operator
def difference(x: float64, y: float64) -> float64:
    return x - y


@gtx.field_operator
def entry(p: Pair) -> float64:
    return difference(**p)
