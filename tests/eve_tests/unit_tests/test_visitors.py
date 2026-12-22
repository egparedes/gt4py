# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

from __future__ import annotations

from typing import Generic, Optional, TypeVar

import pytest

from gt4py import eve

from .. import definitions


T = TypeVar("T")


def test_annex_preservation(compound_node: eve.Node):
    compound_node.annex.foo = 1
    compound_node.annex.bar = None  # None is easily forgotten so test seperately
    compound_node.annex.baz = 2

    class SampleTranslator(eve.NodeTranslator):
        PRESERVED_ANNEX_ATTRS = ("foo", "bar")

    translated_node = SampleTranslator().visit(compound_node)

    assert translated_node.annex.foo == 1
    assert translated_node.annex.bar is None
    assert not hasattr(translated_node.annex, "baz")


def test_annex_preservation_translated_node(compound_node: eve.Node):
    compound_node.annex.foo = 1
    compound_node.annex.baz = 2

    class SampleTranslator(eve.NodeTranslator):
        PRESERVED_ANNEX_ATTRS = ("foo",)

        def visit_Node(self, node: eve.Node):
            # just return an empty node, we care about the annex only anyway
            return eve.Node()

    translated_node = SampleTranslator().visit(compound_node)

    assert translated_node.annex.foo == 1
    assert not hasattr(translated_node.annex, "baz")


def test_annex_preservation_translated_node_overwritten(compound_node: eve.Node):
    compound_node.annex.foo = "1+1"

    class SampleTranslator(eve.NodeTranslator):
        PRESERVED_ANNEX_ATTRS = ("foo",)

        def visit_Node(self, node: eve.Node):
            # just return an empty node, we care about the annex only anyway
            new_node = eve.Node()
            # the annex value is different, but considered equivalent by this pass
            new_node.annex.foo = "2"
            return new_node

    translated_node = SampleTranslator().visit(compound_node)

    assert translated_node.annex.foo == "2"


def test_immutable_leaves_are_shared(simple_node_with_collections: eve.Node):
    """`NodeTranslator` copies what a pass may mutate; immutable leaves are passed through."""
    translated_node = eve.NodeTranslator().visit(simple_node_with_collections)

    assert translated_node is not simple_node_with_collections
    assert translated_node == simple_node_with_collections
    assert translated_node.loc is simple_node_with_collections.loc
    assert translated_node.int_list is not simple_node_with_collections.int_list
    assert translated_node.str_set is not simple_node_with_collections.str_set
    assert translated_node.str_to_int_dict is not simple_node_with_collections.str_to_int_dict


class Leaves(eve.Node):
    string: str
    symbol: eve.SymbolName
    enum_value: definitions.StrKind
    location: eve.SourceLocation
    locations: eve.SourceLocationGroup


def test_immutable_leaf_types_are_shared():

    node = Leaves(
        string="value",
        symbol=eve.SymbolName("name"),
        enum_value=definitions.StrKind.FOO,
        location=(location := eve.SourceLocation(line=1, column=1, filename="source.py")),
        locations=eve.SourceLocationGroup(location),
    )

    translated_node = eve.NodeTranslator().visit(node)

    assert translated_node == node
    for name, value in eve.NODE_TREE.child_items(node):
        assert getattr(translated_node, name) is value


def make_leaves() -> Leaves:
    location = eve.SourceLocation(line=1, column=1, filename="source.py")
    return Leaves(
        string="value",
        symbol=eve.SymbolName("name"),
        enum_value=definitions.StrKind.FOO,
        location=location,
        locations=eve.SourceLocationGroup(location),
    )


def test_leaf_visitor_methods_are_dispatched():
    node = make_leaves()

    class Collector(eve.NodeVisitor):
        def __init__(self):
            self.collected = []

        def visit_SymbolName(self, value):
            self.collected.append(value)

        def visit_StrKind(self, value):
            self.collected.append(value)

    for _ in range(2):
        collector = Collector()
        collector.visit([node])
        assert collector.collected == [node.symbol, node.enum_value]

    class Renamer(eve.NodeTranslator):
        def visit_SymbolName(self, value):
            return eve.SymbolName("new_name")

    for _ in range(2):
        assert Renamer().visit(node).symbol == "new_name"


@pytest.mark.parametrize("base", [eve.NodeVisitor, eve.NodeTranslator])
def test_leaves_without_visitor_method_are_not_dispatched(base):
    node = make_leaves()

    class Recorder(base):
        def __init__(self):
            self.visited = []

        def visit(self, node, **kwargs):
            self.visited.append(node)
            return super().visit(node, **kwargs)

        def visit_SymbolName(self, value):
            return value

    Recorder().visit(node)
    recorder = Recorder()
    result = recorder.visit(node)

    assert recorder.visited == [node, node.symbol]
    assert result == (node if base is eve.NodeTranslator else None)


class MutableLeaf:
    def __init__(self, value):
        self.value = value

    def __eq__(self, other):
        return isinstance(other, MutableLeaf) and self.value == other.value


class NodeWithMutableLeaf(eve.Node):
    leaf: MutableLeaf


def test_mutable_leaves_are_copied():
    node = NodeWithMutableLeaf(leaf=MutableLeaf([1]))

    for _ in range(2):
        translated_node = eve.NodeTranslator().visit(node)

        assert translated_node.leaf == node.leaf
        assert translated_node.leaf is not node.leaf


class StrictLeaf(eve.datamodels.DataModel, frozen="strict"):
    value: tuple[int, ...]


class DerivedStrictLeaf(StrictLeaf):
    other: int = 0


class FrozenLeaf(eve.datamodels.DataModel, frozen=True):
    value: list[int]


class NodeWithModelLeaves(eve.Node):
    strict: StrictLeaf
    derived: DerivedStrictLeaf
    frozen: FrozenLeaf
    strict_items: list[StrictLeaf]


def test_strict_frozen_datamodel_leaves_are_shared():
    node = NodeWithModelLeaves(
        strict=StrictLeaf(value=(1,)),
        derived=DerivedStrictLeaf(value=(2,), other=3),
        frozen=FrozenLeaf(value=[3]),
        strict_items=[StrictLeaf(value=(4,))],
    )

    for _ in range(2):  # the second visit exercises the visitor method cache
        translated_node = eve.NodeTranslator().visit(node)

        assert translated_node is not node
        assert translated_node.strict is node.strict
        assert translated_node.derived is node.derived
        assert translated_node.strict_items[0] is node.strict_items[0]
        assert translated_node.frozen == node.frozen
        assert translated_node.frozen is not node.frozen
        assert translated_node.frozen.value is not node.frozen.value


def test_strict_frozen_datamodel_visitor_method_is_used():
    class Translator(eve.NodeTranslator):
        def visit_StrictLeaf(self, node: StrictLeaf):
            return StrictLeaf(value=(*node.value, 0))

    node = NodeWithModelLeaves(
        strict=StrictLeaf(value=(1,)),
        derived=DerivedStrictLeaf(value=(2,), other=3),
        frozen=FrozenLeaf(value=[3]),
        strict_items=[StrictLeaf(value=(4,))],
    )

    for _ in range(2):
        translated_node = Translator().visit(node)
        assert translated_node.strict.value == (1, 0)
        assert translated_node.strict_items[0].value == (4, 0)
        assert translated_node.derived is node.derived


def test_strict_frozen_datamodel_leaves_are_dispatched_to_visitor_methods():
    class Collector(eve.NodeVisitor):
        def __init__(self):
            self.values = []

        def visit_StrictLeaf(self, node: StrictLeaf):
            self.values.append(node.value)

    node = NodeWithModelLeaves(
        strict=StrictLeaf(value=(1,)),
        derived=DerivedStrictLeaf(value=(2,), other=3),
        frozen=FrozenLeaf(value=[3]),
        strict_items=[StrictLeaf(value=(4,))],
    )
    for _ in range(2):
        collector = Collector()
        collector.visit(node)
        assert collector.values == [(1,), (4,)]


class IntCollector(eve.NodeVisitor):
    def __init__(self):
        self.collected = []

    def visit_int(self, value):
        self.collected.append(value)

    @classmethod
    def apply(cls, tree):
        collector = cls()
        collector.visit(tree)
        return collector.collected


def test_tree_of_visitor_defines_the_children():
    class Box:
        def __init__(self, content):
            self.content = content

    class BoxCollector(IntCollector):
        tree_definition = eve.NODE_TREE.extended({Box: eve.Branch(lambda box: (box.content,))})

    assert IntCollector.apply([Box(1), 2]) == [2]
    assert BoxCollector.apply([Box(1), Box(Box(2))]) == [1, 2]


@pytest.mark.parametrize("base_class", [eve.NodeVisitor, eve.NodeTranslator])
def test_overridden_visit_is_never_called_for_immutable_leaves(base_class):
    class Recorder(base_class):
        def __init__(self):
            self.visited = []

        def visit(self, node, **kwargs):
            self.visited.append(node)
            return super().visit(node, **kwargs)

    tree = [1, Child(value=2), (3,)]
    for _ in range(2):  # the result does not depend on what was visited before
        recorder = Recorder()
        recorder.visit(tree)
        assert recorder.visited == [tree, *tree[1:]]


def test_disabled_visitor_cache_sees_new_leaf_visitor_methods():
    class Visitor(eve.NodeVisitor):
        pass

    class Uncached(eve.NodeVisitor):
        _node_visitor_cache_ = None

    for visitor in (eve.NodeVisitor(), Uncached(), Visitor()):
        visitor.visit(["a"])
        visitor.visit(["a"])
        visitor.__class__._node_visitor_cache_ = None

        collected = []
        visitor.visit_str = collected.append
        visitor.visit(["a"])

        assert collected == ["a"]


class Base(eve.Node):
    value: int = 0


class Child(Base):
    pass


class GrandChild(Child):
    pass


class GenericBox(eve.GenericNode, Generic[T]):
    value: T


class _Recorder(eve.NodeVisitor):
    def __init__(self):
        self.calls = []

    def generic_visit(self, node, **kwargs):
        self.calls.append(("generic_visit", type(node).__name__))


def _make_recorder_class(*visit_methods):
    def make_method(name):
        def method(self, node, **kwargs):
            self.calls.append((name, type(node).__name__))

        return method

    return type(
        "Recorder", (_Recorder,), {f"visit_{name}": make_method(name) for name in visit_methods}
    )


@pytest.mark.parametrize(
    "visit_methods, node, expected",
    [
        (["GrandChild", "Child", "Base"], GrandChild(), ("GrandChild", "GrandChild")),
        (["Child", "Base"], GrandChild(), ("Child", "GrandChild")),
        (["Base"], GrandChild(), ("Base", "GrandChild")),
        (["Child", "Base"], Base(), ("Base", "Base")),
        (["Child"], Base(), ("generic_visit", "Base")),
        (["Node"], GrandChild(), ("Node", "GrandChild")),
        (["Base", "Node"], Child(), ("Base", "Child")),
        ([], Base(), ("generic_visit", "Base")),
        (["GenericBox"], GenericBox[int](value=1), ("GenericBox", "GenericBox__int")),
    ],
)
def test_visit_dispatches_on_the_class_hierarchy(visit_methods, node, expected):
    recorder_class = _make_recorder_class(*visit_methods)

    for _ in range(2):  # the second visit uses the dispatch cache
        recorder = recorder_class()
        recorder.visit(node)
        assert recorder.calls == [expected]


class Wrapper(eve.Node):
    bases: list
    by_name: dict
    base: Base


class _DepthVisitor(eve.NodeVisitor):
    def __init__(self):
        self.depths = []

    def visit_Base(self, node, *, depth=0, **kwargs):
        self.depths.append((type(node).__name__, depth))
        self.generic_visit(node, depth=depth + 1, **kwargs)

    def visit_int(self, node, *, depth=0, **kwargs):
        self.depths.append((node, depth))


def test_visit_forwards_keyword_arguments_to_children():
    node = Wrapper(bases=[Base(value=1)], by_name={"k": Child(value=2)}, base=GrandChild(value=3))

    visitor = _DepthVisitor()
    visitor.visit(node, depth=10)

    assert visitor.depths == [
        ("Base", 10),
        (1, 11),
        ("Child", 10),
        (2, 11),
        ("GrandChild", 10),
        (3, 11),
    ]


class _LeafLogger(eve.NodeVisitor):
    def __init__(self):
        self.visited = []

    def visit(self, node, **kwargs):
        self.visited.append(node)
        return super().visit(node, **kwargs)


@pytest.mark.parametrize(
    "root, expected_visited",
    [
        ([1, (2, [3])], [[1, (2, [3])], 1, (2, [3]), 2, [3], 3]),
        ((1, 2), [(1, 2), 1, 2]),
        ({"key": [1], "other": 2}, [{"key": [1], "other": 2}, [1], 1, 2]),
        (["ab", b"cd"], [["ab", b"cd"], "ab", b"cd"]),
        ("ab", ["ab"]),
        (b"ab", [b"ab"]),
    ],
)
def test_visit_descends_into_containers_but_not_strings(root, expected_visited):
    class Logger(_LeafLogger):
        def visit_int(self, node, **kwargs):
            pass

        def visit_str(self, node, **kwargs):
            pass

        def visit_bytes(self, node, **kwargs):
            pass

    logger = Logger()
    logger.visit(root)

    assert logger.visited == expected_visited


@pytest.mark.parametrize("root", [{1, 2}, frozenset({1, 2})])
def test_visit_descends_into_sets(root):
    assert sorted(IntCollector.apply(root)) == [1, 2]


def test_generic_visit_returns_nothing():
    class Returning(eve.NodeVisitor):
        def visit_Child(self, node, **kwargs):
            return "child"

    assert Returning().visit(Child()) == "child"
    assert Returning().visit(Base()) is None
    assert Returning().visit([Child()]) is None


class DropOdd(eve.NodeTranslator):
    def visit_int(self, node, **kwargs):
        return eve.NOTHING if node % 2 else node

    def visit_NoneType(self, node, **kwargs):
        return eve.NOTHING


class Containers(eve.Node):
    items: list
    mapping: dict
    tail: Optional[int] = None


def test_nothing_removes_elements_from_node_fields_and_containers():
    node = Containers(items=[1, 2, 3, 4], mapping={"a": 1, "b": 2}, tail=3)

    assert DropOdd().visit(node) == Containers(items=[2, 4], mapping={"b": 2}, tail=None)


@pytest.mark.parametrize(
    "root, expected",
    [([1, 2, 3, 4], [2, 4]), ((1, 2, 3, 4), (2, 4)), ({1, 2, 3, 4}, {2, 4})],
    ids=type,
)
def test_nothing_removes_elements_from_containers(root, expected):
    assert DropOdd().visit(root) == expected


def test_nothing_in_a_required_field_fails():
    class Required(eve.Node):
        value: int

    with pytest.raises(TypeError, match="value"):
        DropOdd().visit(Required(value=1))


def test_translator_replaces_nodes_by_visitor_results():
    class Replace(eve.NodeTranslator):
        def visit_Child(self, node, **kwargs):
            return GrandChild(value=node.value + 1)

    result = Replace().visit(
        Wrapper(bases=[Child(value=1)], by_name={"k": Child(value=2)}, base=Base())
    )

    assert result == Wrapper(
        bases=[GrandChild(value=2)], by_name={"k": GrandChild(value=3)}, base=Base()
    )


def test_translator_forwards_keyword_arguments_to_children():
    class AddDepth(eve.NodeTranslator):
        def visit_Base(self, node, *, depth=0, **kwargs):
            return self.generic_visit(node, depth=depth + 1, **kwargs)

        def visit_int(self, node, *, depth=0, **kwargs):
            return depth * 100 + node

    result = AddDepth().visit(
        Wrapper(bases=[Base(value=1)], by_name={"k": Child(value=2)}, base=Base(value=3))
    )

    assert result == Wrapper(
        bases=[Base(value=101)], by_name={"k": Child(value=102)}, base=Base(value=103)
    )


class Opaque:
    """Neither a node nor a registered tree-like type: copied with `deepcopy`."""

    def __init__(self, items):
        self.items = items


def test_translator_deep_copies_other_objects_with_the_given_memo():
    shared = Opaque([1])

    result = eve.NodeTranslator().visit([shared, shared])
    assert result[0] is not shared
    assert result[0].items == [1] and result[0].items is not shared.items
    assert result[0] is not result[1]

    memo = {}
    result = eve.NodeTranslator().visit([shared, shared], __memo__=memo)
    assert result[0] is not shared
    assert result[0] is result[1]
    assert memo
