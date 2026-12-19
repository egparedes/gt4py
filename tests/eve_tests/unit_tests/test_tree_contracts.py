# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Contract tests freezing the CURRENT behavior of the eve tree-handling machinery.

These tests document what the code does today, including behavior that may be a defect
(marked "CURRENT"). They are the safety net for any refactoring of walks, visitors and
translators: a failing entry means observable behavior changed and the change needs an
explicit decision. Data is recorded by `tree_contracts_corpus.py` into
`tree_contracts_golden.json`.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from gt4py import eve
from gt4py.eve import trees

from . import tree_contracts_corpus as corpus


_GOLDEN = json.loads((pathlib.Path(__file__).parent / "tree_contracts_golden.json").read_text())
_RECORDERS = {
    "walks": corpus.record_walks,
    "walk_misc": corpus.record_walk_misc,
    "limits": corpus.record_limits,
    "visitor": corpus.record_visitor,
    "translator": corpus.record_translator,
}


@pytest.fixture(scope="module")
def recorded():
    cache: dict = {}

    def get(section: str) -> dict:
        if section not in cache:
            cache[section] = corpus.normalize(_RECORDERS[section]())
        return cache[section]

    return get


@pytest.mark.parametrize(
    "section,key",
    [(s, k) for s, entries in _GOLDEN.items() for k in entries],
    ids=lambda v: str(v),
)
def test_frozen_contract(recorded, section, key):
    assert recorded(section)[key] == _GOLDEN[section][key]


@pytest.mark.parametrize("section", list(_GOLDEN))
def test_no_unfrozen_entries(recorded, section):
    assert set(recorded(section)) == set(_GOLDEN[section])


# -- explicit, human-readable statements of the most contested contracts ------------------------


class _Holder(eve.Node):
    items: list[int]


def test_current_value_walks_post_and_bfs_do_not_descend_into_containers():
    """CURRENT (DEC-G): only `pre_walk_values` enters lists; post/bfs values stop at the field."""
    node = _Holder(items=[1, 2, 3])
    assert len(list(trees.pre_walk_values(node))) == 5  # node, list, 1, 2, 3
    assert len(list(trees.post_walk_values(node))) == 2  # list, node
    assert len(list(trees.bfs_walk_values(node))) == 2  # node, list
    assert len(list(trees.post_walk_items(node))) == 5
    assert len(list(trees.bfs_walk_items(node))) == 5


def test_current_value_walks_post_and_bfs_do_not_use_registered_tree_like():
    """CURRENT (DEC-G): post/bfs values only call the object's own `iter_children_values`."""

    class Registered:
        def __init__(self, kids):
            self.kids = kids

    trees.register_tree_like(
        Registered,
        iter_values_fn=lambda r: iter(r.kids),
        iter_items_fn=lambda r: enumerate(r.kids),
    )
    tree = Registered([Registered([]), Registered([])])
    assert len(list(trees.pre_walk_values(tree))) == 3
    assert len(list(trees.post_walk_values(tree))) == 1
    assert len(list(trees.bfs_walk_values(tree))) == 1


def test_current_none_children_attribute_pre_walk_raises_post_bfs_treat_as_leaf():
    """CURRENT: `iter_children_values = None` is a leaf for post/bfs values, a TypeError for pre."""

    class NoChildren:
        iter_children_values = None

    leaf = NoChildren()
    assert list(trees.post_walk_values(leaf)) == [leaf]
    assert list(trees.bfs_walk_values(leaf)) == [leaf]
    with pytest.raises(TypeError):
        list(trees.pre_walk_values(leaf))


def test_current_bfs_items_is_recursive_and_overflows_on_wide_nodes():
    """CURRENT: `bfs_walk_items` recurses once per emitted item."""
    fan = corpus.Fan(kids=list(range(5 * 400)))
    with pytest.raises(RecursionError):
        list(trees.bfs_walk_items(fan))


def test_current_deep_chain_walks_and_visitors():
    """CURRENT: pre/post walks are iterative; BFS, NodeVisitor and NodeTranslator recurse."""
    import sys

    depth = 5 * sys.getrecursionlimit()
    chain = corpus.Chain()
    for _ in range(depth - 1):
        chain = corpus.Chain(nxt=chain)
    # `depth` nodes plus the terminating `None` leaf
    assert len(list(trees.pre_walk_values(chain))) == depth + 1
    assert len(list(trees.post_walk_items(chain))) == depth + 1
    with pytest.raises(RecursionError):
        list(trees.bfs_walk_items(chain))
    with pytest.raises(RecursionError):
        eve.NodeVisitor().visit(chain)
    with pytest.raises(RecursionError):
        eve.NodeTranslator().visit(chain)


def test_current_translator_does_not_preserve_aliases_but_node_copy_does():
    aliased = corpus.build_trees()["aliased"]
    rebuilt = eve.NodeTranslator().visit(aliased)
    assert rebuilt == aliased
    assert rebuilt.lst is not rebuilt.mp["x"]
    assert rebuilt.tup[0] is not rebuilt.tup[1]
    copied = aliased.copy({})
    assert copied.lst is copied.mp["x"]
    assert copied.tup[0] is copied.tup[1]


def test_current_translator_cannot_rebuild_namedtuple_or_defaultdict():
    import collections

    Named = collections.namedtuple("Named", "a b")
    with pytest.raises(TypeError):
        eve.NodeTranslator().visit(Named(1, 2))
    with pytest.raises(TypeError):
        eve.NodeTranslator().visit(collections.defaultdict(list, {"a": 1}))


def test_current_translator_nothing_deletes_but_none_is_a_value():
    class DropOdd(eve.NodeTranslator):
        def visit_int(self, node, **kwargs):
            return eve.NOTHING if node % 2 else node

    tree = corpus.build_trees()["none_inside"]  # lst=[None, 1], mp={"k": None}
    res = DropOdd().visit(tree)
    assert res.lst == [None]
    assert res.mp == {"k": None}


def test_current_visitor_dispatches_each_immutable_leaf_class_once_then_skips():
    """CURRENT: the first leaf of a class reaches `generic_visit`; later ones are skipped."""
    v = corpus.fresh(corpus.GenericOnly)
    tree = corpus.build_trees()["scalars"]  # s="abc", b=b"xy", n=None
    v.visit(tree)
    cold = list(v.log)
    v.log.clear()
    v.visit(tree)
    assert {"'abc'", "b'xy'", "None"} <= set(cold)
    assert not {"'abc'", "b'xy'", "None"} & set(v.log)
