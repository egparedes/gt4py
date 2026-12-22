# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

from __future__ import annotations

import itertools
import sys
from typing import Any, Dict, List, Optional, Union

import pytest

from gt4py import eve


class SampleTree(eve.concepts.Node):
    children: List[Union[SampleTree, int]]


def _make_tree(values_list):
    children = [_make_tree(item) if isinstance(item, list) else item for item in values_list]
    SampleTree.update_forward_refs()
    return SampleTree(children=children)


def _collect_shallow_tree_nodes(nodes_list):
    # Collect lower levels of the tree
    collected = []
    for item in nodes_list:
        if isinstance(item, eve.Node) and any(isinstance(c, eve.Node) for c in item.children):
            continue
        if isinstance(item, list) and any(isinstance(c, eve.Node) for c in item):
            continue
        collected.append(item)
    return collected


@pytest.fixture
def dfs_ordered_tree():
    dfs_ordered_values = [
        [[1, 2, 3], [4, 5, 6]],
        [7, [8, 9], 10],
        [11, 12, [13, [14, [15, [16, 17]]], 18]],
    ]
    yield _make_tree(dfs_ordered_values)


@pytest.fixture
def bfs_ordered_tree():
    bfs_ordered_values = [[[1], [2], [3], [4, 5]], [[6, 7], [8]], [[9], [10, 11], [12]]]
    yield _make_tree(bfs_ordered_values)


def test_iter_tree_pre(dfs_ordered_tree):
    values = [
        value for value in eve.trees.pre_walk_values(dfs_ordered_tree) if isinstance(value, int)
    ]
    assert values == list(sorted(values))

    # Test if collected values and nodes are sorted in the right order
    simple_levels = _collect_shallow_tree_nodes(values)
    for i, item in enumerate(simple_levels):
        if isinstance(item, eve.Node):
            assert item.children == simple_levels[i + 1]
        elif isinstance(item, list):
            assert item == simple_levels[i + 1 : i + 1 + len(item)]


def test_iter_tree_post(dfs_ordered_tree):
    values = [
        value for value in eve.trees.post_walk_values(dfs_ordered_tree) if isinstance(value, int)
    ]
    assert values == list(range(1, 19))


def test_iter_tree_levels(bfs_ordered_tree):
    values = [
        value for value in eve.trees.bfs_walk_values(bfs_ordered_tree) if isinstance(value, int)
    ]
    assert values == list(range(1, 13))


def test_walk_items_order():
    tree = _make_tree([[1], 2])
    subtree = tree.children[0]
    pre_order = [
        (None, tree),
        ("children", tree.children),
        (0, subtree),
        ("children", subtree.children),
        (0, 1),
        (1, 2),
    ]
    post_order = [
        (0, 1),
        ("children", subtree.children),
        (0, subtree),
        (1, 2),
        ("children", tree.children),
        (None, tree),
    ]

    assert list(eve.trees.pre_walk_items(tree)) == pre_order
    assert list(eve.trees.pre_walk_values(tree)) == [value for _, value in pre_order]
    assert list(eve.trees.post_walk_items(tree)) == post_order


class Mixed(eve.concepts.Node):
    items: List[Any]
    mapping: Dict[str, Any]
    tail: Optional[Any] = None


@pytest.fixture
def mixed_tree():
    """A tree with lists, dicts, nested nodes, a `str` leaf and a `None` leaf.

    The root has `items=[1, inner]`, `mapping={"k": [3]}` and `tail="s"`,
    and `inner` has `items=[2]`, `mapping={}` and `tail=None`.
    """
    inner = Mixed(items=[2], mapping={})
    return Mixed(items=[1, inner], mapping={"k": [3]}, tail="s")


def _expected_items(tree, order):
    inner = tree.items[1]
    by_name = {
        "root": (None, tree),
        "items": ("items", tree.items),
        "one": (0, 1),
        "inner": (1, inner),
        "inner_items": ("items", inner.items),
        "two": (0, 2),
        "inner_mapping": ("mapping", inner.mapping),
        "inner_tail": ("tail", None),
        "mapping": ("mapping", tree.mapping),
        "k": ("k", tree.mapping["k"]),
        "three": (0, 3),
        "tail": ("tail", "s"),
    }
    names = {
        "pre": "root items one inner inner_items two inner_mapping inner_tail mapping k three tail",
        "post": "one two inner_items inner_mapping inner_tail inner items three k mapping tail root",
        "bfs": "root items mapping tail one inner k inner_items inner_mapping inner_tail three two",
    }[order]
    return [by_name[name] for name in names.split()]


@pytest.mark.parametrize(
    "walk, order",
    [
        (eve.trees.pre_walk_items, eve.trees.TraversalOrder.PRE_ORDER),
        (eve.trees.post_walk_items, eve.trees.TraversalOrder.POST_ORDER),
        (eve.trees.bfs_walk_items, eve.trees.TraversalOrder.BFS_ORDER),
    ],
)
def test_walk_items_on_lists_and_dicts(mixed_tree, walk, order):
    expected = _expected_items(mixed_tree, order.value)

    assert list(walk(mixed_tree)) == expected
    assert list(eve.trees.walk_items(mixed_tree, order)) == expected


@pytest.mark.parametrize(
    "walk, order",
    [
        (eve.trees.pre_walk_values, eve.trees.TraversalOrder.PRE_ORDER),
        (eve.trees.post_walk_values, eve.trees.TraversalOrder.POST_ORDER),
        (eve.trees.bfs_walk_values, eve.trees.TraversalOrder.BFS_ORDER),
    ],
)
def test_walk_values_on_lists_and_dicts(mixed_tree, walk, order):
    expected = [value for _, value in _expected_items(mixed_tree, order.value)]

    assert list(walk(mixed_tree)) == expected
    assert list(eve.trees.walk_values(mixed_tree, order)) == expected


@pytest.mark.parametrize(
    "walk, expected",
    [
        (eve.trees.pre_walk_items, [("r", [1, [2]]), (0, 1), (1, [2]), (0, 2)]),
        (eve.trees.post_walk_items, [(0, 1), (0, 2), (1, [2]), ("r", [1, [2]])]),
        (eve.trees.bfs_walk_items, [("r", [1, [2]]), (0, 1), (1, [2]), (0, 2)]),
    ],
)
def test_walk_items_starts_with_given_key(walk, expected):
    assert list(walk([1, [2]], __key__="r")) == expected


_CHILDREN_OF_OBJECTS = {
    "list": ([1, [2]], [(0, 1), (1, [2])]),
    "tuple": ((1, [2]), [(0, 1), (1, [2])]),
    "frozenset": (frozenset({1}), [(0, 1)]),
    "dict": ({"a": 1, "b": [2]}, [("a", 1), ("b", [2])]),
    "node": (Mixed(items=[1], mapping={}), [("items", [1]), ("mapping", {}), ("tail", None)]),
    "str": ("abc", []),
    "bytes": (b"abc", []),
    "int": (3, []),
    "none": (None, []),
    "class": (object, []),
}


@pytest.mark.parametrize("obj, children", _CHILDREN_OF_OBJECTS.values(), ids=_CHILDREN_OF_OBJECTS)
def test_children_of_objects(obj, children):
    assert list(eve.trees.iter_children_items(obj)) == children
    assert list(eve.trees.iter_children_values(obj)) == [value for _, value in children]


def test_children_of_sets():
    assert sorted(eve.trees.iter_children_values({3, 1, 2})) == [1, 2, 3]
    assert sorted(value for _, value in eve.trees.iter_children_items({3, 1, 2})) == [1, 2, 3]
    assert [key for key, _ in eve.trees.iter_children_items({3, 1, 2})] == [0, 1, 2]


@pytest.mark.parametrize("leaf", ["abc", b"abc", 3, None], ids=type)
@pytest.mark.parametrize("walk", [eve.trees.pre_walk_values, eve.trees.post_walk_values])
def test_leaf_root_is_its_only_item(walk, leaf):
    assert list(walk(leaf)) == [leaf]


class Chain(eve.concepts.Node):
    value: int
    next: Optional[Chain] = None


@pytest.fixture
def deep_chain():
    depth = 5 * sys.getrecursionlimit()
    chain = Chain(value=depth - 1)
    for i in reversed(range(depth - 1)):
        chain = Chain(value=i, next=chain)
    Chain.update_forward_refs()
    yield depth, chain


@pytest.mark.parametrize(
    "walk, reverse",
    [
        (eve.trees.pre_walk_values, False),
        (lambda tree: (value for _, value in eve.trees.pre_walk_items(tree)), False),
        (eve.trees.post_walk_values, True),
        (lambda tree: (value for _, value in eve.trees.post_walk_items(tree)), True),
        (eve.trees.bfs_walk_values, False),
        (lambda tree: (value for _, value in eve.trees.bfs_walk_items(tree)), False),
    ],
)
def test_walk_deep_tree(deep_chain, walk, reverse):
    depth, chain = deep_chain
    values = [value.value for value in walk(chain) if isinstance(value, Chain)]

    assert values == (list(reversed(range(depth))) if reverse else list(range(depth)))


@pytest.mark.parametrize(
    "walk",
    [
        eve.trees.pre_walk_values,
        eve.trees.post_walk_values,
        eve.trees.bfs_walk_values,
        lambda tree: (value for _, value in eve.trees.pre_walk_items(tree)),
        lambda tree: (value for _, value in eve.trees.post_walk_items(tree)),
        lambda tree: (value for _, value in eve.trees.bfs_walk_items(tree)),
    ],
)
def test_walk_wide_tree(walk):
    width = 5 * sys.getrecursionlimit()
    tree = Mixed(items=list(range(width)), mapping={})

    assert sum(isinstance(value, int) for value in walk(tree)) == width


class LazyTree:
    def __init__(self, children):
        self.children = children


eve.trees.register_tree_like(
    LazyTree,
    iter_values_fn=lambda tree: tree.children,
    iter_items_fn=lambda tree: enumerate(tree.children),
)


@pytest.mark.parametrize(
    "walk, n_items",
    [(eve.trees.pre_walk_values, 2), (eve.trees.pre_walk_items, 2), (eve.trees.post_walk_items, 1)],
)
def test_walk_pulls_children_lazily(walk, n_items):
    def children():
        yield LazyTree([])
        raise AssertionError("second child requested")

    tree = LazyTree(children())

    assert len(list(itertools.islice(walk(tree), n_items))) == n_items


@pytest.mark.parametrize(
    "walk",
    [
        eve.trees.pre_walk_values,
        eve.trees.post_walk_values,
        eve.trees.bfs_walk_values,
        lambda node: (value for _, value in eve.trees.pre_walk_items(node)),
        lambda node: (value for _, value in eve.trees.post_walk_items(node)),
        lambda node: (value for _, value in eve.trees.bfs_walk_items(node)),
    ],
)
def test_walk_treats_none_children_method_as_leaf(walk):
    class NoChildren:
        iter_children_values = None
        iter_children_items = None

    leaf = NoChildren()
    assert list(walk(leaf)) == [leaf]
    assert sorted(walk([leaf]), key=lambda value: value is leaf) == [[leaf], leaf]
