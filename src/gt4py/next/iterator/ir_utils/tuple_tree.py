# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""
Helpers for trees of `make_tuple` calls in the iterator IR.

Only `make_tuple` calls are containers. This is different from `gt4py.next.utils.tree_map`,
which works on Python collections: a `make_tuple` call is a `FunCall`, like any other call.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from gt4py.next.iterator import ir as itir
from gt4py.next.iterator.ir_utils import common_pattern_matcher as cpm


def map_make_tuple_tree(expr: itir.Node, leaf: Callable[[Any], Any]) -> Any:
    """
    Map `leaf` over the leaves of a (possibly nested) `make_tuple` expression.

    The result is a tuple with the structure of the `make_tuple` calls. Any other expression,
    including a `tuple_get`, is a leaf.

    Examples:
        >>> from gt4py.next.iterator.ir_utils import ir_makers as im
        >>> map_make_tuple_tree(im.make_tuple("a", im.make_tuple("b", "c")), str)
        ('a', ('b', 'c'))

        >>> map_make_tuple_tree(im.ref("a"), str)
        'a'
    """
    if cpm.is_call_to(expr, "make_tuple"):
        return tuple(map_make_tuple_tree(arg, leaf) for arg in expr.args)
    return leaf(expr)


def all_tuple_expr(predicate: Callable[[itir.Node], bool], expr: itir.Node) -> bool:
    """
    Check that `predicate` holds for all leaves of a (possibly nested) `make_tuple` expression.

    For a `tuple_get` call with two arguments, the expression it selects from is checked.

    Examples:
        >>> from gt4py.next.iterator.ir_utils import ir_makers as im
        >>> is_ref = lambda e: isinstance(e, itir.SymRef)
        >>> all_tuple_expr(is_ref, im.make_tuple("a", im.tuple_get(0, "b")))
        True

        >>> all_tuple_expr(is_ref, im.make_tuple("a", im.plus("b", "c")))
        False
    """
    if cpm.is_call_to(expr, "make_tuple"):
        return all(all_tuple_expr(predicate, arg) for arg in expr.args)
    if cpm.is_call_to(expr, "tuple_get") and len(expr.args) == 2:
        return all_tuple_expr(predicate, expr.args[1])
    return predicate(expr)


def is_literal_tuple_expr(expr: itir.Node) -> bool:
    """Check that `expr` is a `Literal` or a tuple expression of them, see `all_tuple_expr`."""
    return all_tuple_expr(lambda e: isinstance(e, itir.Literal), expr)


def is_ref_or_literal_tuple_expr(expr: itir.Node) -> bool:
    """Check that `expr` is a `SymRef`, a `Literal` or a tuple expression of them, see `all_tuple_expr`."""
    return all_tuple_expr(lambda e: isinstance(e, (itir.SymRef, itir.Literal)), expr)
