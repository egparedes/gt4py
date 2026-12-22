# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

from __future__ import annotations

import collections
import itertools
import sys
from typing import Any, Dict, List, Optional

import pytest

from gt4py import eve
from gt4py.eve.trees import CONTAINER_TREE, LEAF, TUPLE_TREE, Branch, TreeDefinition


class Mixed(eve.Node):
    items: List[Any]
    mapping: Dict[str, Any]
    tail: Optional[Any] = None


class Chain(eve.Node):
    value: int
    next: Optional[Chain] = None


Chain.update_forward_refs()

DEPTH = 5 * sys.getrecursionlimit()


class Box:
    def __init__(self, items):
        self.items = items


BOX = Branch(lambda box: box.items, rebuild=lambda _, items: Box(items))


class TestDefinition:
    CHILDREN = {
        "list": ([1, [2]], [(0, 1), (1, [2])]),
        "tuple": ((1, [2]), [(0, 1), (1, [2])]),
        "frozenset": (frozenset({1}), [(0, 1)]),
        "dict": ({"a": 1, "b": [2]}, [("a", 1), ("b", [2])]),
        "node": (Mixed(items=[1], mapping={}), [("items", [1]), ("mapping", {}), ("tail", None)]),
        "empty": ([], []),
    }

    @pytest.mark.parametrize("obj, items", CHILDREN.values(), ids=CHILDREN)
    def test_children(self, obj, items):
        assert eve.NODE_TREE.child_items(obj) == items
        assert list(eve.NODE_TREE.children(obj)) == [child for _, child in items]

    @pytest.mark.parametrize("leaf", ["abc", b"abc", 3, None, object], ids=str)
    def test_children_of_leaves(self, leaf):
        assert eve.NODE_TREE.children(leaf) is None
        assert eve.NODE_TREE.child_items(leaf) is None

    def test_nodes_are_leaves_of_container_trees(self):
        assert CONTAINER_TREE.children(Mixed(items=[], mapping={})) is None

    def test_extended_does_not_change_the_original(self):
        box = Box([1])
        assert TUPLE_TREE.children(box) is None
        assert TUPLE_TREE.extended({Box: BOX}).children(box) == [1]
        assert TUPLE_TREE.children(box) is None

    def test_rule_can_be_replaced_by_leaf(self):
        assert CONTAINER_TREE.extended({list: LEAF}).leaves(([1, 2], 3)) == [[1, 2], 3]

    def test_rule_of_base_class_precedes_rule_of_abstract_class(self):
        class MyTuple(tuple):
            pass

        by_class = {collections.abc.Sequence: LEAF, tuple: Branch(lambda t: t)}
        assert TreeDefinition(by_class).children(MyTuple([1])) == (1,)

    @pytest.mark.parametrize("order", [1, -1])
    def test_most_specific_abstract_class_is_used(self, order):
        reverse = Branch(lambda obj: tuple(obj)[::-1])
        rules = [(collections.abc.Sequence, reverse), (collections.abc.Iterable, LEAF)]
        assert TreeDefinition(dict(rules[::order])).children([1, 2]) == (2, 1)

    def test_extended_precedes_rules_for_unrelated_abstract_classes(self):
        definition = TreeDefinition({collections.abc.Sized: Branch(list)})
        assert definition.extended({collections.abc.Iterable: LEAF}).children([1]) is None

    def test_equivalent_abstract_classes(self):
        class HasLenMeta(type):
            def __subclasscheck__(cls, subclass):
                return issubclass(subclass, collections.abc.Sized) or subclass in (First, Second)

        class First(metaclass=HasLenMeta): ...

        class Second(metaclass=HasLenMeta): ...

        rules = {First: Branch(tuple), Second: LEAF}
        assert TreeDefinition(rules).children([1, 2]) == (1, 2)

    def test_rule_with_wrong_result(self):
        with pytest.raises(TypeError, match="Expected a `Branch` or `LEAF` for 'Box'"):
            TreeDefinition({Box: lambda cls: cls.__name__}).children(Box([]))

    def test_factory_is_called_once_per_class(self):
        calls = []

        class SubBox(Box):
            pass

        def rule(cls):
            calls.append(cls)
            return BOX

        TreeDefinition({Box: rule, tuple: BOX}).leaves(Box([Box([]), SubBox([]), SubBox([1])]))
        assert calls == [Box, SubBox]


PRE_ORDER, POST_ORDER, BFS_ORDER = eve.TraversalOrder


class TestWalk:
    WALKS = {
        "pre": (PRE_ORDER, eve.pre_walk_values, eve.pre_walk_items),
        "post": (POST_ORDER, eve.post_walk_values, eve.post_walk_items),
        "bfs": (BFS_ORDER, eve.bfs_walk_values, eve.bfs_walk_items),
    }

    @pytest.fixture
    def mixed(self):
        inner = Mixed(items=[2], mapping={})
        return Mixed(items=[1, inner], mapping={"k": [3]}, tail="s")

    @pytest.fixture(params=WALKS)
    def expected_items(self, request, mixed):
        inner = mixed.items[1]
        items = {
            "root": (None, mixed),
            "items": ("items", mixed.items),
            "one": (0, 1),
            "inner": (1, inner),
            "inner_items": ("items", inner.items),
            "two": (0, 2),
            "inner_mapping": ("mapping", {}),
            "inner_tail": ("tail", None),
            "mapping": ("mapping", mixed.mapping),
            "k": ("k", [3]),
            "three": (0, 3),
            "tail": ("tail", "s"),
        }
        names = {
            "pre": "root items one inner inner_items two inner_mapping inner_tail mapping k three tail",
            "post": "one two inner_items inner_mapping inner_tail inner items three k mapping tail root",
            "bfs": "root items mapping tail one inner k inner_items inner_mapping inner_tail three two",
        }
        return request.param, [items[name] for name in names[request.param].split()]

    def test_order(self, mixed, expected_items):
        name, items = expected_items
        values = [value for _, value in items]
        order, walk_values, walk_items = self.WALKS[name]

        assert list(eve.NODE_TREE.walk_values(mixed, order)) == values
        assert list(eve.NODE_TREE.walk_items(mixed, order)) == items
        assert list(walk_values(mixed)) == values
        assert list(walk_items(mixed)) == items
        assert list(getattr(mixed, f"{name}_walk_values")()) == values
        assert list(getattr(mixed, f"{name}_walk_items")()) == items

    def test_default_order(self, mixed):
        items = list(eve.pre_walk_items(mixed))
        values = [value for _, value in items]

        assert list(eve.walk_items(mixed)) == list(mixed.walk_items()) == items
        assert list(eve.walk_values(mixed)) == list(mixed.walk_values()) == values

    def test_invalid_order(self):
        with pytest.raises(ValueError, match="traversal order"):
            list(TUPLE_TREE.walk_values((1,), "pre"))

    @pytest.mark.parametrize("order", eve.TraversalOrder)
    @pytest.mark.parametrize("leaf", ["abc", b"abc", 3, None], ids=type)
    def test_leaf_is_its_only_object(self, leaf, order):
        assert list(eve.walk_values(leaf, order)) == [leaf]
        assert list(eve.walk_items(leaf, order)) == [(None, leaf)]

    @pytest.mark.parametrize("order", eve.TraversalOrder)
    def test_deep_tree(self, order):
        chain = None
        for i in reversed(range(DEPTH)):
            chain = Chain(value=i, next=chain)
        expected = list(range(DEPTH))[:: -1 if order is POST_ORDER else 1]
        chains = [obj for _, obj in chain.walk_items(order) if isinstance(obj, Chain)]

        assert [obj.value for obj in chains] == expected
        assert chain.walk_values(order).if_isinstance(Chain).getattr("value").to_list() == expected

    @pytest.mark.parametrize("order", eve.TraversalOrder)
    def test_wide_tree(self, order):
        assert eve.walk_values(range(DEPTH), order).if_isinstance(int).to_list() == [*range(DEPTH)]

    @pytest.mark.parametrize("order", eve.TraversalOrder)
    def test_children_can_be_any_sequence(self, order):
        definition = TUPLE_TREE.extended({Box: BOX})
        tree = Box(collections.deque([1, (2, 3)]))
        same_tree = Box((1, (2, 3)))
        assert (
            definition.walk_values(tree, order).to_list()[1:-1]
            == definition.walk_values(same_tree, order).to_list()[1:-1]
        )

    @pytest.mark.parametrize("order", [PRE_ORDER, BFS_ORDER])
    def test_branches_are_only_opened_when_needed(self, order):
        opened = []
        tree = TreeDefinition({Box: Branch(lambda box: opened.append(box) or box.items)})
        boxes = Box([Box([]), Box([])])

        assert len(list(itertools.islice(tree.walk_values(boxes, order), 2))) == 2
        assert opened == [boxes]

    def test_node_with_fields_called_like_methods(self):
        class Keys(eve.Node):
            keys: int
            values: int

        assert list(Keys(keys=1, values=2).walk_items())[1:] == [("keys", 1), ("values", 2)]


class TestMap:
    def test_containers_are_rebuilt_with_their_class(self):
        Pair = collections.namedtuple("Pair", "a b")
        tree = [Pair(1, {"k": 2}), collections.OrderedDict(x=(3,)), {4}]
        result = CONTAINER_TREE.map(lambda x: x + 1)(tree)

        assert result == [Pair(2, {"k": 3}), collections.OrderedDict(x=(4,)), {5}]
        assert [type(x) for x in result] == [Pair, collections.OrderedDict, set]

    def test_tuples(self):
        increment = TUPLE_TREE.map(lambda x: x + 1)

        assert increment(1) == 2
        assert increment(()) == ()
        assert increment(((), (1, 2), 3)) == ((), (2, 3), 4)

    def test_tuple_tree_forgets_subclasses(self):
        Pair = collections.namedtuple("Pair", "a b")
        result = TUPLE_TREE.map(lambda x: x + 1)((Pair(1, 2), 3))

        assert result == ((2, 3), 4)
        assert type(result[0]) is tuple

    def test_with_path(self):
        testee = TUPLE_TREE.map(lambda x, path: (path, x), with_path=True)
        assert testee(7) == ((), 7)
        assert testee(((1, 2), 3)) == ((((0, 0), 1), ((0, 1), 2)), ((1,), 3))

        testee = TUPLE_TREE.map(lambda x, y, path: (x + y, path), with_path=True)
        assert testee((1, (2,)), (10, (20,))) == ((11, (0,)), ((22, (1, 0)),))

    def test_rebuild_gets_the_first_tree_and_the_new_children(self):
        calls = []

        def rebuild(first, children):
            calls.append((first, children))
            return children

        testee = TUPLE_TREE.map(lambda x, y: x + y, rebuild=rebuild)

        assert testee((1, (2,)), (10, (20,))) == [11, [22]]
        assert calls == [((2,), [22]), ((1, (2,)), [11, [22]])]

    def test_first_tree_defines_the_structure(self):
        # Where the first tree has a leaf, the others are passed on unchecked.
        assert TUPLE_TREE.map(lambda x, y: (x, y))((1, 2), (3, (4, 5))) == ((1, 3), (2, (4, 5)))

    @pytest.mark.parametrize("with_path", [False, True])
    @pytest.mark.parametrize(
        "first, second, error",
        [
            ((1, 2), (10,), ValueError),
            (((1, 2), 3), ((1,), 3), ValueError),
            ((1, 2), 10, TypeError),
            (((1, 2), 3), (1, (2, 3)), TypeError),
            ((1, 2), [10, 20], TypeError),
        ],
        ids=["length", "nested-length", "leaf", "nested-leaf", "list"],
    )
    def test_different_structures(self, first, second, error, with_path):
        with pytest.raises(error, match="Expected (a tree|trees)"):
            TUPLE_TREE.map(lambda *args: args, with_path=with_path)(first, second)

    def test_rebuild_by_key(self):
        result = eve.NODE_TREE.map(lambda x: x, rebuild=lambda _, children: children)(
            Mixed(items=[1], mapping={"k": 2})
        )
        assert result == {"items": [1], "mapping": {"k": 2}, "tail": None}

    def test_unpack_results(self):
        # A function with several results can create several trees.
        make = TUPLE_TREE.map(
            lambda x: (x, -x), rebuild=lambda _, pairs: tuple(tuple(p) for p in zip(*pairs))
        )
        assert make(((1, 2), 3)) == (((1, 2), 3), ((-1, -2), -3))

    def test_children_are_matched_by_key(self):
        pair = CONTAINER_TREE.map(lambda x, y: (x, y))
        assert pair({"a": 1, "b": 2}, {"b": 20, "a": 10}) == {"a": (1, 10), "b": (2, 20)}

    @pytest.mark.parametrize(
        "first, second, error",
        [
            ({"a": 1}, {"b": 1}, ValueError),
            ({"a": 1}, {"a": 1, "b": 2}, ValueError),
            ({"a": 1}, [1], TypeError),
            ([1], {"a": 1}, TypeError),
            ({1}, {1}, TypeError),  # no order
            ([1], {1}, TypeError),
            ({1}, [1], TypeError),
        ],
    )
    def test_children_which_cannot_be_matched(self, first, second, error):
        with pytest.raises(error):
            CONTAINER_TREE.map(lambda x, y: x)(first, second)

    def test_missing_rebuild_is_an_error(self):
        with pytest.raises(TypeError, match="'tuple'.* no `rebuild`"):
            TreeDefinition({tuple: Branch(lambda t: t)}).map(lambda x: x)((1, 2))


class TestLeaves:
    @pytest.mark.parametrize(
        "definition, tree, expected",
        [
            (TUPLE_TREE, 1, [1]),
            (TUPLE_TREE, (), []),
            (TUPLE_TREE, ((), ((),)), []),
            (TUPLE_TREE, (1, (2, 3), ((4,), ())), [1, 2, 3, 4]),
            (TUPLE_TREE, ([1, 2], (3,)), [[1, 2], 3]),
            (CONTAINER_TREE, [1, (2, [3], {"k": 4}), "ab"], [1, 2, 3, 4, "ab"]),
        ],
    )
    def test_leaves(self, definition, tree, expected):
        assert definition.leaves(tree) == expected

    def test_same_paths_as_in_map(self):
        tree = (1, ((2, 3), (), 4), (5,))
        visited = []
        TUPLE_TREE.map(lambda x, path: visited.append((x, path)), with_path=True)(tree)

        assert TUPLE_TREE.leaves(tree, with_path=True) == visited

    def test_deep_tree(self):
        tree: Any = "leaf"
        for _ in range(DEPTH):
            tree = (tree,)

        assert TUPLE_TREE.leaves(tree) == ["leaf"]
        assert TUPLE_TREE.leaves(tree, with_path=True) == [("leaf", (0,) * DEPTH)]

    def test_paths_lead_to_the_leaves(self):
        tree = ((1, ()), 2, ((3, 4),))
        for leaf, path in TUPLE_TREE.leaves(tree, with_path=True):
            obj = tree
            for i in path:
                obj = obj[i]
            assert obj is leaf


def _depth(obj, branch, results):
    return 0 if branch is None else 1 + max(results, default=0)


class TestFold:
    def test_children_are_reduced_before_their_parents(self):
        reduced = []

        def combine(obj, branch, results):
            reduced.append(obj)
            return obj if branch is None else list(results)

        assert CONTAINER_TREE.fold([1, [2, 3]], combine) == [1, [2, 3]]
        assert reduced == [1, 2, 3, [2, 3], [1, [2, 3]]]

    def test_empty_branches(self):
        def combine(obj, branch, results):
            return (type(obj), *results)

        assert CONTAINER_TREE.fold([[], ()], combine) == (list, (list,), (tuple,))

    def test_deep_tree(self):
        tree: tuple = ()
        for _ in range(100_000):
            tree = (tree,)
        assert TUPLE_TREE.fold(tree, _depth) == 100_001

    def test_shared_objects_are_reduced_once(self):
        shared = [1, 2]
        reduced = []

        def combine(obj, branch, results):
            reduced.append(obj)
            return sum(results) if branch else obj

        assert CONTAINER_TREE.fold([shared, (shared,)], combine) == 6
        assert sum(obj is shared for obj in reduced) == 1

    def test_objects_after_a_closed_cycle_are_reduced_once(self):
        cyclic: list = []
        cyclic.append(cyclic)
        shared = [1, 2]
        reduced = []

        def combine(obj, branch, results):
            reduced.append(obj)

        CONTAINER_TREE.fold([cyclic, [shared], (shared,)], combine, on_cycle=lambda levels: None)
        assert sum(obj is shared for obj in reduced) == 1

    def test_children_can_be_any_sequence(self):
        definition = TUPLE_TREE.extended({Box: BOX})
        assert definition.fold(Box(collections.deque([1, (2, 3)])), _depth) == 2

    def test_cycles_are_errors_by_default(self):
        cyclic: list = [1]
        cyclic.append(cyclic)
        with pytest.raises(ValueError, match="'list' contains itself"):
            CONTAINER_TREE.fold(cyclic, _depth)

    @staticmethod
    def _render(tree):
        return CONTAINER_TREE.fold(
            tree,
            lambda obj, branch, results: str(obj) if branch is None else f"[{' '.join(results)}]",
            on_cycle=lambda levels: f"^{levels}",
        )

    def test_cycles(self):
        cyclic: list = [1]
        cyclic.append([cyclic, 2])
        assert self._render(cyclic) == "[1 [^2 2]]"

    def test_results_inside_of_cycles_depend_on_the_position(self):
        # `inner` is reached at two different depths below `outer`, which it contains.
        inner: list = []
        outer = [inner, [inner]]
        inner.append(outer)
        assert self._render(outer) == "[[^2] [[^3]]]"

    def test_closed_cycles_are_reduced_once(self):
        cyclic: list = []
        cyclic.append(cyclic)
        assert self._render([cyclic, [cyclic]]) == "[[^1] [[^1]]]"
