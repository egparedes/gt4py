# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Dimensions and parametrization data shared by the tests of the `common` package."""

from gt4py.next import common
from gt4py.next.common import DimensionKind


IDim = common.DimensionSpec(
    "IDim",
    is_cartesian_axis=True,
    cartesian_role=common.CartesianRole.POINT,
    dual="IHalfDim",
)
JDim = common.DimensionSpec(
    "JDim",
    is_cartesian_axis=True,
    cartesian_role=common.CartesianRole.POINT,
    dual="JHalfDim",
)
KDim = common.DimensionSpec(
    "KDim",
    kind=DimensionKind.VERTICAL,
    is_cartesian_axis=True,
    cartesian_role=common.CartesianRole.POINT,
    dual="KHalfDim",
)
IHalfDim = common.flip_staggered(IDim)


#: `(dim, offset, expected codomain, expected index offset)` of Cartesian shifts.
CARTESIAN_SHIFT_CASES = [
    (IDim, 3, IDim, 3),
    (IDim, 2.0, IDim, 2),
    (IDim, 0.5, IHalfDim, 1),
    (IDim, -0.5, IHalfDim, 0),
    (IDim, 1.5, IHalfDim, 2),
    (IDim, -1.5, IHalfDim, -1),
    (IHalfDim, 0.5, IDim, 0),
    (IHalfDim, -0.5, IDim, -1),
]
