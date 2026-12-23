# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""The type inference of GTIR conforms to the types chapter of its definition."""

import sys

import pytest

from gt4py.next.iterator import ir
from gt4py.next.iterator.type_system import inference

from next_tests import gtir_reference, reference_suite as core
from next_tests.gtir_reference import programs, type_checker


@pytest.fixture(autouse=True)
def restore_recursion_limit():
    # `TraceShifts.trace_stencil` leaves the limit at 100000000 if it raises, and then a deep
    # recursion in a later test of the same process uses up the memory of the machine.
    limit = sys.getrecursionlimit()
    yield
    sys.setrecursionlimit(limit)


@pytest.mark.parametrize(
    "case, implementation, deviation", gtir_reference.case_params("types", ["checker"])
)
def test_checker(case, implementation, deviation):
    program, offsets = programs.load_program(case)
    if case.expect == "reject":
        with pytest.raises(type_checker.IllTyped) as exc_info:
            type_checker.check_program(program, offsets)
        assert exc_info.value.rule == case.rule
    else:
        type_checker.check_program(program, offsets)


@pytest.mark.parametrize(
    "case, implementation, deviation", gtir_reference.case_params("types", ["inference"])
)
def test_inference(case, implementation, deviation):
    program, offsets = programs.load_program(case)
    with core.known_deviation(deviation):
        if case.expect == "reject":
            with pytest.raises(Exception):  # the inference has no exception type for this
                inference.infer(program, offset_provider_type=offsets)
        else:
            inferred = inference.infer(program, offset_provider_type=offsets)
            types = [stmt.expr.type for stmt in inferred.walk_values().if_isinstance(ir.SetAt)]
            assert types == type_checker.check_program(program, offsets)
