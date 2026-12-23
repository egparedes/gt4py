# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Consistency of the GT4Py Next language reference: its tables, pages and cases."""

import _ast
import ast
import re
from typing import Final

import pytest

from gt4py.next.ffront import dialect_parser

from next_tests import reference_cases, reference_suite
from next_tests.reference_cases import _tables


SUITE = reference_cases.SUITE
TABLES = SUITE.tables
CASES = SUITE.cases.values()


def _markers(case: reference_suite.Case) -> set[str]:
    return {m.strip() for m in case.extra.get("markers", "").split(",") if m.strip()}


def test_suite() -> None:
    assert reference_suite.check_suite(SUITE) == []


def test_rule_status_agrees_with_cases_and_operator_tables() -> None:
    drafts = {row.tracking for row in _tables.table_rows(TABLES) if row.tracking}
    shown = {rule_id for rule_id, rule in SUITE.rules.items() if rule.get("tracking") in drafts}
    assert reference_suite.check_status(SUITE, other_evidence=shown) == []


def test_case_markers_are_registered(pytestconfig: pytest.Config) -> None:
    registered = {line.split(":")[0].strip() for line in pytestconfig.getini("markers")}
    assert sorted({m for c in CASES for m in _markers(c)} - registered) == []


def test_case_files_are_not_collected_as_tests(pytestconfig: pytest.Config) -> None:
    # A case module named like a test module would be imported by pytest's
    # collection, which fails at decoration for every rejected case.
    patterns = pytestconfig.getini("python_files")
    assert [c.id for c in CASES if any(c.path.match(p) for p in patterns)] == []


def test_value_cases_are_accepted() -> None:
    assert [c.id for c in CASES if reference_cases.has_examples(c) and c.expect != "accept"] == []


def test_excluded_catalogue_covers_the_feature_hints() -> None:
    hinted = {node.__name__ for node in dialect_parser._UNSUPPORTED_FEATURE_HINTS}
    hinted |= set(dialect_parser._NEWER_UNSUPPORTED_FEATURE_HINTS)
    catalogue = {e["node"]: e for e in TABLES["excluded"]}
    assert {n for n, e in catalogue.items() if e["at_main"] == "hint"} == hinted
    assert [n for n in catalogue if not hasattr(ast, n) and n not in hinted] == []


def test_excluded_catalogue_cases() -> None:
    by_id = {c.id: c for c in CASES}
    for entry in TABLES["excluded"]:
        if "case" in entry:
            case = by_id[entry["case"]]
            assert (case.rule, case.expect) == ("syntax-excluded", "reject"), entry["case"]
        if entry["at_main"] == "crash":
            assert SUITE.deviations[entry["case"], "frontend"].tracking == entry["tracking"]


#: Where the reference settles each node of Python's abstract syntax that is not the node of a
#: catalogue entry: a rule, the catalogue entry whose construct covers the node (`excluded:<node>`),
#: or why the node is never part of a body (`outside a body`, `expression context`).
_AST_NODES: Final[dict[str, str]] = {
    "Module": "outside a body",
    "Interactive": "outside a body",
    "Expression": "outside a body",
    "FunctionType": "outside a body",
    "TypeIgnore": "outside a body",
    "Load": "expression context",
    "Store": "expression context",
    "Del": "expression context",
    "arguments": "def-param-kind",
    "arg": "def-param-annotation",
    "Return": "stmt-return",
    "Assign": "stmt-assign",
    "AnnAssign": "stmt-declare",
    "If": "stmt-if",
    "Pass": "stmt-no-effect",
    "Expr": "stmt-no-effect",
    "BoolOp": "expr-boolop",
    "And": "expr-boolop",
    "Or": "expr-boolop",
    "BinOp": "expr-arith",
    "UnaryOp": "expr-arith",
    "Add": "expr-arith",
    "Sub": "expr-arith",
    "Mult": "expr-arith",
    "UAdd": "expr-arith",
    "USub": "expr-arith",
    "Div": "expr-truediv-float",
    "FloorDiv": "expr-floordiv",
    "Mod": "expr-mod",
    "Pow": "expr-pow",
    "BitAnd": "expr-bitwise",
    "BitOr": "expr-bitwise",
    "BitXor": "expr-bitwise",
    "Invert": "expr-bitwise",
    "LShift": "expr-bitwise",
    "RShift": "expr-bitwise",
    "Not": "expr-not",
    "Eq": "expr-compare",
    "NotEq": "expr-compare",
    "Lt": "expr-compare",
    "LtE": "expr-compare",
    "Gt": "expr-compare",
    "GtE": "expr-compare",
    "IsNot": "excluded:Is",
    "In": "excluded:Is",
    "NotIn": "excluded:Is",
    "IfExp": "expr-ifexp",
    "Name": "expr-name",
    "Subscript": "type-tuple-index",
    "Dict": "excluded:List",
    "Set": "excluded:List",
    "YieldFrom": "excluded:Yield",
    "Await": "excluded:Yield",
    "FormattedValue": "excluded:JoinedStr",
    "Interpolation": "excluded:TemplateStr",
    "comprehension": "excluded:ListComp",
    "ExceptHandler": "excluded:Try",
    "withitem": "excluded:With",
    "match_case": "excluded:Match",
    "MatchValue": "excluded:Match",
    "MatchSingleton": "excluded:Match",
    "MatchSequence": "excluded:Match",
    "MatchMapping": "excluded:Match",
    "MatchClass": "excluded:Match",
    "MatchStar": "excluded:Match",
    "MatchAs": "excluded:Match",
    "MatchOr": "excluded:Match",
    "alias": "excluded:Import",
    "ParamSpec": "excluded:TypeVar",
    "TypeVarTuple": "excluded:TypeVar",
    "Nonlocal": "excluded:Global",
    "AsyncFor": "excluded:AsyncFunctionDef",
    "AsyncWith": "excluded:AsyncFunctionDef",
    "Break": "excluded:For",
    "Continue": "excluded:For",
}

#: Nodes of `_AST_NODES` that only newer supported Python versions have.
_NEWER_AST_NODES: Final = frozenset({"Interpolation"})


def test_every_python_syntax_node_is_settled() -> None:
    nodes = {n for n, c in vars(_ast).items() if isinstance(c, type) and issubclass(c, ast.AST)}
    bases = {getattr(_ast, n).__base__.__name__ for n in nodes}
    catalogue = {e["node"] for e in TABLES["excluded"]}
    reasons = {"outside a body", "expression context"}
    assert sorted(nodes - bases - catalogue - _AST_NODES.keys()) == []
    assert sorted(n for n in _AST_NODES if n not in nodes | _NEWER_AST_NODES) == []
    assert [
        (node, where)
        for node, where in _AST_NODES.items()
        if not (
            where in SUITE.rules
            or where in reasons
            or (where.startswith("excluded:") and where.removeprefix("excluded:") in catalogue)
        )
    ] == []
