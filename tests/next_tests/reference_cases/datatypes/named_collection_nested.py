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
from gt4py.next import float64, int64


@dataclasses.dataclass(frozen=True)
class Point:
    x: float64
    y: float64


@dataclasses.dataclass(frozen=True)
class Particle:
    position: Point
    velocity: tuple[float64, float64]
    charge: int64
    active: bool


@gtx.field_operator
def entry(p: Particle) -> float64:
    return p.position.x + p.velocity[0]
