# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""The definition of GTIR agrees with its cases, its pages and the node classes."""

import ast
import inspect
import pathlib

import pytest

from gt4py import eve
from gt4py.next.iterator import builtins, ir, pretty_printer

from next_tests import gtir_reference, reference_suite as core
from next_tests.gtir_reference import backends, interpreter, profiles, programs, undefined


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


def test_every_builtin_has_a_rule_on_its_value():
    names = [name for entry in TABLES["meaning"] for name in entry["names"]]
    assert sorted(names) == sorted(builtins.BUILTINS - interpreter.DEFERRED)


def test_interpreter_implements_every_rule_on_values():
    suite = gtir_reference.SUITE
    assert undefined.IMPLEMENTED == {
        rule_id for rule_id, rule in suite.rules.items() if rule["chapter"] in suite.value_chapters
    }


@pytest.mark.parametrize(
    "module", ["data", "interpreter", "notation", "scalar_operations", "type_checker", "undefined"]
)
def test_interpreter_is_independent_of_the_implementations(module):
    path = pathlib.Path(gtir_reference.__file__).parent / f"{module}.py"
    imported = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and not node.level:
            imported |= {f"{node.module}.{alias.name}" for alias in node.names}
    assert {name for name in imported if name.startswith("gt4py")} <= {
        "gt4py.next.common",
        "gt4py.next.iterator.builtins",
        "gt4py.next.iterator.ir",
        "gt4py.next.iterator.pretty_printer",
        "gt4py.next.type_system.type_specifications",
    }


def test_profiles():
    listed = [construct for profile in TABLES["profile"] for construct in profile["constructs"]]
    assert len(set(listed)) == len(listed)
    names = {profile["name"] for profile in TABLES["profile"]}
    assert all(set(entry["profiles"]) <= names for entry in TABLES["implementation"])
    assert [entry["name"] for entry in TABLES["implementation"]] == [*backends.BACKENDS]
    used = set()
    for case in gtir_reference.SUITE.cases.values():
        if case.chapter in gtir_reference.SUITE.value_chapters:
            used |= profiles.constructs(programs.load_program(case)[0])
    # The semantics of `lift` is not written yet.
    assert used == {*listed} - {"`lift`"}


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
