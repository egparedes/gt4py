# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""The parts of GTIR that an implementation can claim to support, see `tables.toml`."""

from __future__ import annotations

from gt4py.next.iterator import ir

from ._suite import SUITE


_NAMES = {"lift", "can_deref", "index", "map_tuple", "tree_map_tuple"}


def _is_call(node: ir.Node, name: str) -> bool:
    return isinstance(node, ir.FunCall) and node.fun == ir.SymRef(id=name)


def _is_shifted(node: ir.Node) -> bool:
    return isinstance(node, ir.FunCall) and _is_call(node.fun, "shift")


def _is_moved(node: ir.Node) -> bool:
    return _is_shifted(node) or _is_call(node, "neighbors")


def _is_product(node: ir.Node) -> bool:
    is_domain = _is_call(node, "cartesian_domain") or _is_call(node, "unstructured_domain")
    return is_domain and len(node.args) > 1


def constructs(program: ir.Program) -> set[str]:
    """The constructs in a program that the profile `field` does not have."""
    found = set()
    for node in program.walk_values():
        match node:
            case ir.Temporary() | ir.IfStmt():
                found.add(f"`{type(node).__name__}`")
            case ir.SymRef(id=name) if name in _NAMES:
                found.add(f"`{name}`")
            case ir.SetAt():
                if _is_call(node.target, "make_tuple") and not _is_call(node.domain, "make_tuple"):
                    found.add("one domain for a tuple target")
            case ir.FunCall():
                if _is_shifted(node) and (len(node.fun.args) > 2 or _is_shifted(node.args[0])):
                    found.add("several shifts of one iterator")
                if _is_call(node, "neighbors") and _is_shifted(node.args[1]):
                    found.add("several shifts of one iterator")
                if _is_call(node, "reduce") and not isinstance(node.args[0], ir.SymRef):
                    found.add("`reduce` with a lambda")
                if _is_call(node, "scan") and any(map(_is_moved, node.args[0].walk_values())):
                    found.add("shifts in a `scan`")
                if _is_call(node, "concat_where") and _is_product(node.args[0]):
                    found.add("a `concat_where` on a product of ranges")
                if (_is_shifted(node) or _is_call(node, "deref")) and _is_call(node.args[0], "if_"):
                    found.add("`if_` between iterators")
    return found


def unclaimed_constructs(program: ir.Program, implementation: str) -> set[str]:
    """The constructs in a program that are in no profile that an implementation claims."""
    (entry,) = (e for e in SUITE.tables["implementation"] if e["name"] == implementation)
    claimed = {
        construct
        for profile in SUITE.tables["profile"]
        if profile["name"] in entry["profiles"]
        for construct in profile["constructs"]
    }
    return constructs(program) - claimed
