# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Attempt-1 consumers sharing the thin decomposition and original-aware rebuild contract."""

from __future__ import annotations

import collections
import collections.abc
import functools
from collections.abc import Callable
from typing import Any, Optional

from gt4py import eve
from gt4py.eve import concepts, tree_codec, utils as eve_utils
from gt4py.eve.type_definitions import NOTHING
from gt4py.next import named_collections as nc
from gt4py.next.type_system import type_info, type_specifications as ts


decompose_values = tree_codec.decompose_values
decompose_items = tree_codec.decompose_items
decompose_collection = tree_codec.decompose_collection
rebuild = tree_codec.rebuild
NODE_KIND = tree_codec.StructureKind.NODE
SEQUENCE_KIND = tree_codec.StructureKind.SEQUENCE_OR_SET
MAPPING_KIND = tree_codec.StructureKind.MAPPING
COLLECTION_KIND = tree_codec.StructureKind.COLLECTION
OPAQUE_KIND = tree_codec.StructureKind.OPAQUE


def _item_children(item):
    return decompose_items(item[1])


def _pre_walk(root, children):
    yield root
    stack = [iter(children(root))]
    while stack:
        for item in stack[-1]:
            yield item
            stack.append(iter(children(item)))
            break
        else:
            stack.pop()


def _post_walk(root, children):
    stack = [(root, iter(children(root)))]
    while stack:
        item, item_children = stack[-1]
        for child in item_children:
            stack.append((child, iter(children(child))))
            break
        else:
            stack.pop()
            yield item


def _bfs_walk(root, children):
    queue = collections.deque([root])
    while queue:
        item = queue.popleft()
        yield item
        queue.extend(children(item))


def _pre_walk_values(root):
    return _pre_walk(root, decompose_values)


def _pre_walk_items(root, *, __key__=None):
    return _pre_walk((__key__, root), _item_children)


def _post_walk_items(root, *, __key__=None):
    return _post_walk((__key__, root), _item_children)


def _own_children_values(node):
    children = getattr(node, "iter_children_values", None)
    return () if children is None else children()


def _post_walk_values(root):
    return _post_walk(root, _own_children_values)


def _bfs_walk_items(root, *, __key__=None):
    return _bfs_walk((__key__, root), _item_children)


def _bfs_walk_values(root):
    return _bfs_walk(root, _own_children_values)


pre_walk_values = eve_utils.as_xiter(_pre_walk_values)
pre_walk_items = eve_utils.as_xiter(_pre_walk_items)
post_walk_items = eve_utils.as_xiter(_post_walk_items)
post_walk_values = eve_utils.as_xiter(_post_walk_values)
bfs_walk_items = eve_utils.as_xiter(_bfs_walk_items)
bfs_walk_values = eve_utils.as_xiter(_bfs_walk_values)


class CodecTranslator(eve.NodeTranslator):
    """Current visitor façade with one-level reconstruction delegated to the shared contract."""

    def generic_visit(self, node: concepts.RootNode, **kwargs: Any) -> Any:
        memo = kwargs.get("__memo__", None)

        if isinstance(node, concepts.Node):
            decomposition = NODE_KIND
            visitor_names = self.__class__._node_visitor_cache_ or {}
            new_children = {
                name: new_child
                for name, child in decompose_items(node)
                if (
                    new_child := child
                    if visitor_names.get(child.__class__) == "_visit_leaf"
                    else self.visit(child, **kwargs)
                )
                is not NOTHING
            }
        elif isinstance(node, self.IMMUTABLE_LEAF_TYPES):
            return node
        elif isinstance(node, (list, set, collections.abc.Set, collections.abc.Sequence)):
            decomposition = SEQUENCE_KIND
            new_children = (
                new_child
                for child in decompose_values(node)
                if (new_child := self.visit(child, **kwargs)) is not NOTHING
            )
        elif isinstance(node, (dict, collections.abc.Mapping)):
            decomposition = MAPPING_KIND
            new_children = {
                name: new_child
                for name, child in decompose_items(node)
                if (new_child := self.visit(child, **kwargs)) is not NOTHING
            }
        else:
            decomposition = OPAQUE_KIND
            new_children = ()

        return rebuild(node, decomposition, new_children, self, memo=memo)


class _ValuePolicy:
    PRESERVED_ANNEX_ATTRS = ()
    IMMUTABLE_LEAF_TYPES = ()

    def __init__(self, result_collection_constructor):
        self.result_collection_constructor = result_collection_constructor

    def _preserve_annex(self, original, rebuilt):
        raise AssertionError("value collections do not have an Eve annex")


def tree_map(
    fun: Optional[Callable] = None,
    *,
    collection_type: type | tuple[type, ...] = tuple,
    result_collection_constructor: Optional[Callable] = None,
    unpack: bool = False,
    with_path_arg: bool = False,
):
    """Current tree_map API using the shared collection decomposition and rebuild operations."""
    if result_collection_constructor is None:
        if isinstance(collection_type, tuple):
            raise TypeError(
                "tree_map() requires `result_collection_constructor` when `collection_type` is a tuple of types."
            )

        def result_collection_constructor(_, elts):
            return collection_type(elts)

    policy = _ValuePolicy(result_collection_constructor)
    if fun:
        constructor = rebuild

        @functools.wraps(fun)
        def impl(*args):
            if isinstance(args[0], collection_type):
                first_arg = args[0]
                if with_path_arg:
                    *non_path_args, path = args
                    args = (*non_path_args, tuple((*path, i) for i in range(len(first_arg))))
                else:
                    non_path_args = args

                assert all(isinstance(arg, collection_type) for arg in non_path_args)
                assert all(len(first_arg) == len(arg) for arg in non_path_args)

                mapped = [impl(*arg) for arg in zip(*decompose_collection(args))]
                if unpack:
                    return tuple(
                        constructor(first_arg, COLLECTION_KIND, elts, policy)
                        for elts in zip(*mapped)
                    )
                return constructor(first_arg, COLLECTION_KIND, mapped, policy)

            return fun(*args)

        if with_path_arg:
            return lambda *args: impl(*args, ())
        return impl

    return functools.partial(
        tree_map,
        collection_type=collection_type,
        result_collection_constructor=result_collection_constructor,
        unpack=unpack,
        with_path_arg=with_path_arg,
    )


def tree_map_type(
    fun: Callable,
    *,
    result_collection_constructor: Callable = type_info.tree_map_type_constructor,
    with_path_arg: bool = False,
    unpack: bool = False,
):
    return tree_map(
        fun,
        collection_type=ts.COLLECTION_TYPE_SPECS,
        result_collection_constructor=result_collection_constructor,
        with_path_arg=with_path_arg,
        unpack=unpack,
    )


def tree_map_named_collection(fun: Callable):
    def impl(*args):
        if nc.is_named_collection_type(type(args[0])):
            extract = nc.make_named_collection_extractor(type(args[0]))
            construct = nc.make_named_collection_constructor(type(args[0]), nested=True)
        else:
            extract = construct = lambda x: x
        plain_tuples = (extract(arg) for arg in args)
        return construct(tree_map(fun=fun)(*plain_tuples))

    return impl
