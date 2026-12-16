# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Printing and parsing dimensions: the header of short names and the full spelling."""

import pytest

from gt4py.next import common
from gt4py.next.iterator import ir, pretty_printer
from gt4py.next.iterator.ir_utils import ir_makers as im
from gt4py.next.iterator.pretty_parser import pparse
from gt4py.next.iterator.pretty_printer import pformat


HORIZONTAL = common.DimensionKind.HORIZONTAL
VERTICAL = common.DimensionKind.VERTICAL


def _dim(module: str, value: str, kind: common.DimensionKind = HORIZONTAL) -> common.DimensionSpec:
    return common.DimensionSpec(value, kind, module=module)


IDim = common.DimensionSpec("IDim", module="my.model.dims", is_cartesian_axis=True)
KDim = common.DimensionSpec(
    "KDim",
    VERTICAL,
    module="my.model.dims",
    is_cartesian_axis=True,
    cartesian_role=common.CartesianRole.POINT,
    dual="KHalfDim",
)
KHalfDim = common.flip_staggered(KDim)


def _tuple_of_axes(*dims: common.DimensionSpec) -> ir.FunCall:
    return im.make_tuple(*(ir.AxisLiteral(dim=dim) for dim in dims))


def test_header_declares_the_full_spelling():
    testee = im.domain(common.GridType.CARTESIAN, {IDim: (0, 10), KHalfDim: (0, 81)})
    assert pformat(testee) == (
        "dim IDim = my.model.dims:IDimₕᵃ;\n"
        "dim KHalfDim = my.model.dims:KHalfDimᵥᵃᵉ⇄KDim;\n"
        "c⟨ IDimₕ: [0, 10[, KHalfDimᵥ: [0, 81[ ⟩"
    )
    assert str(testee) == "c⟨ IDimₕ: [0, 10[, KHalfDimᵥ: [0, 81[ ⟩"


def test_colliding_short_names_get_the_shortest_distinguishing_module_suffix():
    dims = [_dim("pkg.x.dims", "Vertex"), _dim("pkg.y.dims", "Vertex"), _dim("dims", "Vertex")]
    names = pretty_printer.short_dimension_names(dims)
    assert names == {
        _dim("dims", "Vertex"): "dims.Vertex",
        _dim("pkg.x.dims", "Vertex"): "x.dims.Vertex",
        _dim("pkg.y.dims", "Vertex"): "y.dims.Vertex",
    }
    # deterministic: independent of the order the dimensions are met in
    assert pretty_printer.short_dimension_names(reversed(dims)) == names


def test_a_dimension_without_module_is_printed_like_any_other():
    # its tag has an empty module part: it keeps the qualname as short name
    testee = _tuple_of_axes(_dim("", "Vertex"), _dim("pkg", "Vertex"))
    assert pformat(testee) == (
        "dim Vertex = :Vertexₕ;\ndim pkg.Vertex = pkg:Vertexₕ;\n{Vertexₕ, pkg.Vertexₕ}"
    )
    assert pparse(pformat(testee)) == testee


def test_dimensions_sharing_their_tag_are_printed_in_full():
    testee = _tuple_of_axes(_dim("pkg", "X"), _dim("pkg", "X", VERTICAL))
    assert pformat(testee) == "{pkg:Xₕ, pkg:Xᵥ}"


@pytest.mark.parametrize(
    "dims",
    [
        [IDim],
        [KDim, KHalfDim],
        [common.DimensionSpec("KDim", VERTICAL, is_cartesian_axis=True)],
        [_dim("pkg.one", "Vertex"), _dim("pkg.two", "Vertex")],
        [_dim("", "Vertex"), _dim("pkg", "Vertex")],
        [_dim("pkg", "X"), _dim("pkg", "X", VERTICAL)],
        [_dim("pkg.mod", "make.<locals>.Cell"), _dim("pkg.mod", "V2E", common.DimensionKind.LOCAL)],
    ],
)
def test_roundtrip(dims):
    testee = _tuple_of_axes(*dims)
    assert pparse(pformat(testee)) == testee


def test_dimension_spelled_in_full_in_place():
    assert pparse("my.model.dims:KDimᵥᵃᵖ⇄KHalfDim") == ir.AxisLiteral(dim=KDim)


def test_short_name_contradicting_its_declaration_is_rejected():
    with pytest.raises(ValueError, match="does not match the declaration"):
        pparse("dim IDim = my.model.dims:IDimₕᵃ;\nIDimᵥ")


def test_a_short_name_not_in_the_header_is_rejected():
    with pytest.raises(ValueError, match="Dimension 'IDim' is not declared"):
        pparse("IDimₕ")


def test_a_dimension_without_module_is_spelled_with_an_empty_module_part():
    assert pparse(":IDimₕ") == ir.AxisLiteral(dim=common.DimensionSpec("IDim"))


@pytest.mark.parametrize(
    "testee, message",
    [
        ("dim pkg:I = pkg:Iₕ;\nIₕ", "has a module part"),
        ("dim I = Iₕ;\nIₕ", "must spell the full tag"),
        ("dim I = pkg:Iₕ;\ndim I = pkg:Iₕ;\nIₕ", "declared twice"),
    ],
)
def test_malformed_dimension_header_is_rejected(testee, message):
    with pytest.raises(ValueError, match=message):
        pparse(testee)
