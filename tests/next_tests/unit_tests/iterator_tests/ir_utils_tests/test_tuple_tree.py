# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import pytest

from gt4py.next.iterator.ir_utils import ir_makers as im, tuple_tree


a, b, c = im.ref("a"), im.ref("b"), im.ref("c")
lit = im.literal_from_value(1)
unrelated_call = im.call("plus")(a, b)


@pytest.mark.parametrize(
    "expr, expected",
    [
        (a, "a"),
        (im.make_tuple(), ()),
        (im.make_tuple(a, im.make_tuple(b, im.make_tuple()), c), ("a", ("b", ()), "c")),
    ],
)
def test_map_make_tuple_tree(expr, expected):
    assert tuple_tree.MAKE_TUPLE_TREE.map(str)(expr) == expected


@pytest.mark.parametrize("leaf_expr", [unrelated_call, im.tuple_get(0, im.make_tuple(a))])
def test_map_only_make_tuple_is_a_container(leaf_expr):
    (result,) = tuple_tree.MAKE_TUPLE_TREE.map(lambda e: e)(im.make_tuple(leaf_expr))
    assert result is leaf_expr


@pytest.mark.parametrize(
    "expr, only_literals, only_refs_or_literals",
    [
        (lit, True, True),
        (a, False, True),
        (im.make_tuple(), True, True),
        (im.make_tuple(lit, im.make_tuple(lit, im.make_tuple())), True, True),
        (im.make_tuple(lit, im.make_tuple(lit, a)), False, True),
        (im.make_tuple(lit, unrelated_call), False, False),
        # `tuple_get` of two arguments: only the tuple is checked
        (im.tuple_get(0, im.make_tuple(lit, lit)), True, True),
        (im.tuple_get(0, im.make_tuple(lit, a)), False, True),
        (im.make_tuple(lit, im.tuple_get(1, im.tuple_get(0, a))), False, True),
        # `tuple_get` of any other arity is a leaf
        (im.call("tuple_get")(lit), False, False),
        (im.call("tuple_get")(lit, lit, lit), False, False),
    ],
)
def test_all_tuple_expr(expr, only_literals, only_refs_or_literals):
    assert tuple_tree.is_literal_tuple_expr(expr) is only_literals
    assert tuple_tree.is_ref_or_literal_tuple_expr(expr) is only_refs_or_literals
