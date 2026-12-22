# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""
Trees of `make_tuple` calls in the iterator IR.

Only `make_tuple` calls are branches. All other expressions are leaves, also other calls.
"""

from __future__ import annotations

from typing import Final

from gt4py.eve import trees
from gt4py.next.iterator import ir as itir
from gt4py.next.iterator.ir_utils import common_pattern_matcher as cpm


#: Trees of nested `make_tuple` calls. The branches of a new tree are Python tuples.
MAKE_TUPLE_TREE: Final = trees.TreeDefinition(
    {
        itir.FunCall: trees.Branch(
            lambda call: call.args if cpm.is_call_to(call, "make_tuple") else None,
            rebuild=lambda _, items: tuple(items),
        )
    }
)


def _is_tuple_expr_of(expr: itir.Node, *types: type[itir.Node]) -> bool:
    """Check the leaves of a `make_tuple` tree. For a `tuple_get`, check what it selects from."""
    return all(
        _is_tuple_expr_of(leaf.args[1], *types)
        if cpm.is_call_to(leaf, "tuple_get") and len(leaf.args) == 2
        else isinstance(leaf, types)
        for leaf in MAKE_TUPLE_TREE.leaves(expr)
    )


def is_literal_tuple_expr(expr: itir.Node) -> bool:
    """Check that `expr` is a `Literal` or a (nested) tuple expression of them."""
    return _is_tuple_expr_of(expr, itir.Literal)


def is_ref_or_literal_tuple_expr(expr: itir.Node) -> bool:
    """Check that `expr` is a `SymRef`, a `Literal` or a (nested) tuple expression of them."""
    return _is_tuple_expr_of(expr, itir.SymRef, itir.Literal)
