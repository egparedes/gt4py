# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""The definition of GTIR agrees with its cases, its pages and the node classes."""

import inspect

from gt4py import eve
from gt4py.next.iterator import builtins, ir, pretty_printer

from next_tests import gtir_reference, reference_suite as core


TABLES = gtir_reference.SUITE.tables


def test_suite_is_consistent():
    assert core.check_suite(gtir_reference.SUITE) == []


def test_every_node_has_a_rule():
    classes = {
        name: cls
        for name, cls in vars(ir).items()
        if inspect.isclass(cls) and issubclass(cls, eve.Node) and cls.__module__ == ir.__name__
    }
    abstract = {"Node", "Expr", "Stmt"}
    rules = {node["name"]: node["rule"] for node in TABLES["node"]}
    assert rules.keys() == classes.keys() - abstract
    assert set(rules.values()) <= gtir_reference.SUITE.rules.keys()


def test_every_builtin_has_a_typing_rule():
    names = [name for entry in TABLES["builtin"] for name in entry["names"]]
    assert sorted(names) == sorted(builtins.BUILTINS)


def test_operator_table():
    operators = {op["builtin"]: (op["symbol"], op["precedence"]) for op in TABLES["operator"]}
    printed = pretty_printer.BINARY_OPS | pretty_printer.UNARY_OPS
    assert operators == {
        name: (symbol, pretty_printer.PRECEDENCE[name]) for name, symbol in printed.items()
    }


def test_scalar_table():
    scalars = {scalar["name"]: scalar["suffix"] for scalar in TABLES["scalar"]}
    assert scalars.keys() == builtins.TYPE_BUILTINS
    assert scalars == {
        kind.name.lower(): name for kind, name in pretty_printer.SCALAR_TYPE_NAMES.items()
    }
