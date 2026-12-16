# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Two different dimensions with one tag cannot be used in one program."""

import dataclasses

import pytest

import gt4py.next as gtx
from gt4py.next import common, errors


class IDim(gtx.CartesianDimension): ...


# the same tag as `IDim`, but another kind: what a re-run notebook cell declares after changing it
IDimVertical = common.as_dimension_class(
    dataclasses.replace(IDim.spec, kind=common.DimensionKind.VERTICAL)
)


@gtx.field_operator
def copy(x: gtx.Field[gtx.Dims[IDim], gtx.float64]) -> gtx.Field[gtx.Dims[IDim], gtx.float64]:
    return x


@gtx.field_operator
def copy_vertical(
    x: gtx.Field[gtx.Dims[IDimVertical], gtx.float64],
) -> gtx.Field[gtx.Dims[IDimVertical], gtx.float64]:
    return x


@gtx.program
def one_dimension(x: gtx.Field[gtx.Dims[IDim], gtx.float64]):
    copy(x, out=x)


@gtx.program
def both_in_the_parameters(
    x: gtx.Field[gtx.Dims[IDim], gtx.float64], y: gtx.Field[gtx.Dims[IDimVertical], gtx.float64]
):
    copy(x, out=x)


@gtx.program
def both_in_the_parameters_and_the_calls(
    x: gtx.Field[gtx.Dims[IDim], gtx.float64], y: gtx.Field[gtx.Dims[IDimVertical], gtx.float64]
):
    copy(x, out=x)
    copy_vertical(y, out=y)


def test_the_dimensions_are_different():
    assert IDim != IDimVertical
    assert IDim.tag == IDimVertical.tag


def test_a_program_on_one_of_them_is_lowered():
    assert one_dimension.gtir.id == "one_dimension"


@pytest.mark.parametrize(
    "program",
    [both_in_the_parameters, both_in_the_parameters_and_the_calls],
    ids=lambda p: p.__name__,
)
def test_a_program_on_both_cannot_be_lowered(program):
    with pytest.raises(ValueError, match=f"share the tag '{IDim.tag}'"):
        program.gtir


class P(gtx.CartesianAxisPoint["E"]): ...


# does not match `P`, which names it as its dual: `P + 0.5` shifts to the dual `P` expects
class E(gtx.CartesianDimension): ...


def test_a_half_shift_to_a_dual_that_does_not_match_its_declaration_is_rejected():
    with pytest.raises(
        errors.DSLError, match=f"share the tag '{E.tag}'.*edge of the dual pair with 'P'"
    ):

        @gtx.field_operator
        def to_points(
            a: gtx.Field[gtx.Dims[E], gtx.float64],
        ) -> gtx.Field[gtx.Dims[P], gtx.float64]:
            return a(P + 0.5)
