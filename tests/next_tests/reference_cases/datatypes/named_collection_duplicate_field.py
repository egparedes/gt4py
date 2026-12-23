# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: type-named-collection
# expect: accept
# status: implemented
# returns: float64

import dataclasses

import gt4py.next as gtx
from gt4py.next import float64


@dataclasses.dataclass(frozen=True)
class Point:
    x: float64
    x: float64  # one field, as `dataclasses.fields` reports


@gtx.field_operator
def entry(p: Point) -> float64:
    return p.x
