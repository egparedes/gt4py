# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""The parser and the printer of GTIR conform to the syntax chapter of its definition."""

import pytest

from gt4py.next.iterator import ir
from gt4py.next.iterator.pretty_parser import pparse
from gt4py.next.iterator.pretty_printer import pformat

from next_tests import gtir_reference, reference_suite as core


OPERATORS = gtir_reference.SUITE.tables["operator"]
BINARY = [op for op in OPERATORS if op["arity"] == 2]
UNARY = [op for op in OPERATORS if op["arity"] == 1]


@pytest.mark.parametrize(
    "case, implementation, deviation", gtir_reference.case_params("syntax", ["parser"])
)
def test_parser(case, implementation, deviation):
    with core.known_deviation(deviation):
        if case.expect == "reject":
            with pytest.raises(Exception):  # GTIR has no exception type for invalid text
                pparse(case.source)
        else:
            node = pparse(case.source)
            assert isinstance(node, ir.Node)
            if "same" in case.extra:
                assert node == pparse(case.extra["same"])


@pytest.mark.parametrize(
    "case, implementation, deviation",
    gtir_reference.case_params("syntax", ["printer"], expects=["accept"]),
)
def test_printer(case, implementation, deviation):
    with core.known_deviation(deviation):
        node = pparse(case.source)
        assert pparse(pformat(node)) == node


def _parse_all(texts):
    """Parse several expressions at once, because every call of the parser is slow."""
    return pparse("{" + ", ".join(texts) + "}").args


@pytest.mark.parametrize("first", BINARY, ids=lambda op: op["builtin"])
def test_binary_operators_nest_by_precedence(first):
    f = first["builtin"]
    texts = [f"a {first['symbol']} b {second['symbol']} c" for second in BINARY]
    calls = [
        f"{second['builtin']}({f}(a, b), c)"
        if first["precedence"] >= second["precedence"]
        else f"{f}(a, {second['builtin']}(b, c))"
        for second in BINARY
    ]
    assert _parse_all(texts) == _parse_all(calls)


@pytest.mark.parametrize("unary", UNARY, ids=lambda op: op["builtin"])
def test_unary_operators_bind_tighter_than_binary_ones(unary):
    texts = [f"{unary['symbol']}a {binary['symbol']} b" for binary in BINARY]
    calls = [f"{binary['builtin']}({unary['builtin']}(a), b)" for binary in BINARY]
    assert _parse_all(texts) == _parse_all(calls)
