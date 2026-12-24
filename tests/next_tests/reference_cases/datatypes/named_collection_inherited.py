# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# rule: type-named-collection-inherited
# expect: accept
# status: proposed
# tracking: draft:02-inherited-dataclass-fields
# symptoms: AttributeError: object has no attribute 'x'
# returns: float64

import dataclasses

import gt4py.next as gtx
from gt4py.next import float64


@dataclasses.dataclass(frozen=True)
class Base:
    x: float64


@dataclasses.dataclass(frozen=True)
class Point(Base):
    y: float64


@gtx.field_operator
def entry(p: Point) -> float64:
    return p.x + p.y
