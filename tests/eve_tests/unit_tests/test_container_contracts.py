# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""`NODE_TREE`, `NodeTranslator` and `TemplatedGenerator` agree on what the children are.

For every kind of container, the children in `NODE_TREE` are the ones visited by `NodeTranslator`
and rendered by `TemplatedGenerator`, and `NodeTranslator` rebuilds the container with the same
class.
"""

from __future__ import annotations

import collections
import enum
import typing
from collections.abc import Iterable, Iterator
from typing import Any

import pytest

from gt4py import eve
from gt4py.eve import codegen


class ListSubclass(list):
    pass


class DictSubclass(dict):
    pass


class SequenceSubclass(collections.abc.Sequence):
    def __init__(self, values: Iterable = ()) -> None:
        self._values = tuple(values)

    def __getitem__(self, index: Any) -> Any:
        return self._values[index]

    def __len__(self) -> int:
        return len(self._values)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, SequenceSubclass) and self._values == other._values


class SetSubclass(collections.abc.Set):
    def __init__(self, values: Iterable = ()) -> None:
        self._values = frozenset(values)

    def __contains__(self, value: object) -> bool:
        return value in self._values

    def __iter__(self) -> Iterator:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


class MappingSubclass(collections.abc.Mapping):
    def __init__(self, values: dict) -> None:
        self._values = dict(values)

    def __getitem__(self, key: Any) -> Any:
        return self._values[key]

    def __iter__(self) -> Iterator:
        return iter(self._values)

    def __len__(self) -> int:
        return len(self._values)


class Named(typing.NamedTuple):
    a: int
    b: int
    c: int


CollectionsNamed = collections.namedtuple("CollectionsNamed", "a b c")

#: Containers with the children 1, 2, 3, and the class of the container rendered by the generator.
CONTAINERS = {
    "list": ([1, 2, 3], list),
    "tuple": ((1, 2, 3), list),
    "set": ({1, 2, 3}, list),
    "frozenset": (frozenset({1, 2, 3}), list),
    "dict": ({"a": 1, "b": 2, "c": 3}, dict),
    "list_subclass": (ListSubclass([1, 2, 3]), list),
    "dict_subclass": (DictSubclass(a=1, b=2, c=3), dict),
    "deque": (collections.deque([1, 2, 3]), list),
    "ordered_dict": (collections.OrderedDict(a=1, b=2, c=3), dict),
    "sequence_subclass": (SequenceSubclass([1, 2, 3]), list),
    "set_subclass": (SetSubclass([1, 2, 3]), list),
    "mapping_subclass": (MappingSubclass({"a": 1, "b": 2, "c": 3}), dict),
    "named_tuple": (Named(1, 2, 3), list),
    "collections_named_tuple": (CollectionsNamed(1, 2, 3), list),
}
#: Containers that are leaves for every tree helper.
STRING_LEAVES = {"str": "abc", "bytes": b"abc"}


class Recorder(eve.NodeTranslator):
    def __init__(self) -> None:
        self.visited: list = []

    def visit_int(self, node: int, **kwargs: Any) -> int:
        self.visited.append(node)
        return node


class IntRenderer(codegen.TemplatedGenerator):
    def visit_int(self, node: int, **kwargs: Any) -> str:
        return f"i{node}"


@pytest.mark.parametrize("container, rendered_class", CONTAINERS.values(), ids=CONTAINERS)
def test_containers_agree_on_children(container, rendered_class):
    children = list(eve.NODE_TREE.children(container))
    assert sorted(children) == [1, 2, 3]

    recorder = Recorder()
    translated = recorder.visit(container)
    assert recorder.visited == children
    assert type(translated) is type(container)
    assert translated == container
    assert translated is not container

    rendered = IntRenderer.apply(container)
    assert type(rendered) is rendered_class
    assert list(rendered.values() if rendered_class is dict else rendered) == [
        f"i{child}" for child in children
    ]


@pytest.mark.parametrize("leaf", STRING_LEAVES.values(), ids=STRING_LEAVES)
def test_strings_are_leaves_for_all_helpers(leaf):
    assert eve.NODE_TREE.children(leaf) is None

    assert eve.NodeTranslator().visit(leaf) is leaf

    assert IntRenderer.apply(leaf) == str(leaf)


class Unknown:
    def __init__(self, items: list) -> None:
        self.items = items


def test_visitor_with_extended_tree():
    unknown_tree = eve.NODE_TREE.extended(
        {Unknown: eve.Branch(lambda u: u.items, rebuild=lambda _, items: Unknown(items))}
    )

    class ExtendedIncrement(Increment):
        tree_definition = unknown_tree

    unknown = Unknown([1, 2, 3])

    assert Increment().visit([unknown])[0].items == [1, 2, 3]  # copied
    assert ExtendedIncrement().visit([unknown])[0].items == [2, 3, 4]


class Holder(eve.Node):
    value: Any


class Increment(eve.NodeTranslator):
    def visit_int(self, node: int, **kwargs: Any) -> int:
        return node + 1


class DropOdd(eve.NodeTranslator):
    def visit_int(self, node: int, **kwargs: Any) -> Any:
        return eve.NOTHING if node % 2 else node


@pytest.mark.parametrize("named_tuple_class", [Named, CollectionsNamed])
def test_named_tuples_are_rebuilt_with_translated_children(named_tuple_class):
    holder = Holder(value=[named_tuple_class(1, 2, 3), (named_tuple_class(4, 5, 6),)])

    translated = Increment().visit(holder)

    assert translated == Holder(value=[named_tuple_class(2, 3, 4), (named_tuple_class(5, 6, 7),)])
    assert type(translated.value[0]) is named_tuple_class
    assert type(translated.value[1][0]) is named_tuple_class


def test_named_tuple_with_nested_nodes_and_containers():
    class Pair(typing.NamedTuple):
        node: Any
        other: Any

    translated = Increment().visit(Pair(Holder(value=1), {"k": [2]}))

    assert translated == Pair(Holder(value=2), {"k": [3]})


@pytest.mark.parametrize("named_tuple_class", [Named, CollectionsNamed])
def test_removing_fields_of_named_tuples_fails(named_tuple_class):
    with pytest.raises(TypeError, match="3 arguments"):
        DropOdd().visit(named_tuple_class(1, 2, 3))

    assert DropOdd().visit(named_tuple_class(2, 4, 6)) == named_tuple_class(2, 4, 6)


class Sealable:
    def __init__(self, items: list, sealed: bool) -> None:
        self.items = items
        self.sealed = sealed


def test_branches_without_children_are_leaves_for_all_helpers():
    # `Branch.children` returns `None` for objects which are leaves in spite of their class.
    definition = eve.NODE_TREE.extended(
        {
            Sealable: eve.Branch(
                lambda obj: None if obj.sealed else obj.items,
                rebuild=lambda obj, items: Sealable(items, obj.sealed),
            )
        }
    )

    class Translator(Increment):
        tree_definition = definition

    class Generator(IntRenderer):
        tree_definition = definition

    sealed, unsealed = Sealable([1, 2], sealed=True), Sealable([1, 2], sealed=False)

    assert definition.leaves([sealed, unsealed]) == [sealed, 1, 2]
    assert [obj.items for obj in Translator().visit([sealed, unsealed])] == [[1, 2], [2, 3]]
    assert Generator.apply([sealed, unsealed]) == [str(sealed), ["i1", "i2"]]


def test_strict_datamodels_are_leaves_for_all_helpers():
    class StrictSequence(eve.datamodels.DataModel, collections.abc.Sequence, frozen="strict"):
        name: str
        items: tuple[int, ...]

        def __getitem__(self, index):
            return self.items[index]

        def __len__(self):
            return len(self.items)

    class StrictTuple(eve.datamodels.DataModel, tuple, frozen="strict"):
        name: str = ""

    for leaf in (StrictSequence(name="a", items=(1, 2)), StrictTuple()):
        assert [id(obj) for obj in eve.NODE_TREE.leaves([leaf, 1])] == [id(leaf), id(1)]
        assert eve.walk_values([leaf]).to_list()[1] is leaf
        assert Increment().visit([leaf, 1])[0] is leaf
        assert IntRenderer.apply([leaf, 1]) == [str(leaf), "i1"]


def test_immutable_containers_are_shared():
    class TupleEnum(tuple, enum.Enum):
        MEMBER = (1, 2)

    class StrictPair(eve.datamodels.DataModel, frozen="strict"):
        items: tuple[int, ...]

    class PairTranslator(Increment):
        tree_definition = eve.NODE_TREE.extended(
            {
                StrictPair: eve.Branch(
                    lambda pair: pair.items, rebuild=lambda _, items: StrictPair(items=tuple(items))
                )
            }
        )

    class PairCollector(eve.NodeVisitor):
        tree_definition = PairTranslator.tree_definition

        def visit_int(self, node, *, seen):
            seen.append(node)

    pair = StrictPair(items=(1, 2))
    for _ in range(2):  # the second visit uses the cached names of the visitor methods
        translated = Increment().visit([pair, TupleEnum.MEMBER, 1])
        assert translated[0] is pair
        assert translated[1] is TupleEnum.MEMBER
        assert translated[2] == 2

        # A strict datamodel is only opened if the definition has a branch for it.
        assert PairTranslator().visit([pair, 1]) == [StrictPair(items=(2, 3)), 2]
        seen = []
        PairCollector().visit([pair, 3], seen=seen)
        assert seen == [1, 2, 3]
