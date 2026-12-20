# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Contract-specialized consumers for the tree utility rebuttal."""

from __future__ import annotations

import collections
import collections.abc
import contextlib
import contextvars
import copy
import functools
from collections.abc import Callable
from typing import Any, Optional

from gt4py import eve
from gt4py.eve import concepts, tree_codec, trees, utils as eve_utils
from gt4py.eve.type_definitions import NOTHING
from gt4py.next import named_collections as nc
from gt4py.next.type_system import type_info, type_specifications as ts


decompose_values = tree_codec.decompose_values
decompose_items = tree_codec.decompose_items
decompose_collection = tree_codec.decompose_collection
COLLECTION_KIND = tree_codec.StructureKind.COLLECTION


def _item_children(item):
    return decompose_items(item[1])


def _pre_walk(node, children, *, scope=None):
    with scope or contextlib.nullcontext():
        yield node
        stack = [iter(children(node))]
        while stack:
            for item in stack[-1]:
                yield item
                stack.append(iter(children(item)))
                break
            else:
                stack.pop()


def _post_walk(node, children, *, scope=None):
    with scope or contextlib.nullcontext():
        stack = [(node, iter(children(node)))]
        while stack:
            item, item_children = stack[-1]
            for child in item_children:
                stack.append((child, iter(children(child))))
                break
            else:
                stack.pop()
                yield item


def _bfs_walk(node, children, *, scope=None):
    with scope or contextlib.nullcontext():
        yield node
        pending = children(node)
        if not pending:
            return
        queue = collections.deque(pending)
        while queue:
            item = queue.popleft()
            yield item
            queue.extend(children(item))


def _pre_walk_values(node):
    return _pre_walk(node, decompose_values, scope=decompose_values.scoped())


def _pre_walk_items(node, *, __key__=None):
    return _pre_walk((__key__, node), _item_children, scope=decompose_items.scoped())


def _post_walk_items(node, *, __key__=None):
    return _post_walk((__key__, node), _item_children, scope=decompose_items.scoped())


def _own_children_values(node):
    children = getattr(node, "iter_children_values", None)
    return () if children is None else children()


def _post_walk_values(node):
    return trees._post_walk(node, _own_children_values)


def _bfs_walk_items(node, *, __key__=None):
    return _bfs_walk((__key__, node), _item_children, scope=decompose_items.scoped())


def _bfs_walk_values(node):
    yield node
    child_values = getattr(node, "iter_children_values", None)
    if child_values is None:
        return
    queue = collections.deque(child_values())
    while queue:
        item = queue.popleft()
        yield item
        child_values = getattr(item, "iter_children_values", None)
        if child_values is not None:
            queue.extend(child_values())


pre_walk_values = eve_utils.as_xiter(_pre_walk_values)
pre_walk_items = eve_utils.as_xiter(_pre_walk_items)
post_walk_items = eve_utils.as_xiter(_post_walk_items)
post_walk_values = eve_utils.as_xiter(_post_walk_values)
bfs_walk_items = eve_utils.as_xiter(_bfs_walk_items)
bfs_walk_values = eve_utils.as_xiter(_bfs_walk_values)


def _accelerated_pre_walk_values(node):
    with decompose_values.scoped():
        yield from trees._pre_walk(node, decompose_values)


def _accelerated_item_children(item):
    return decompose_items(item[1])


def _accelerated_pre_walk_items(node, *, __key__=None):
    with decompose_items.scoped():
        yield from trees._pre_walk((__key__, node), _accelerated_item_children)


def _accelerated_post_walk_items(node, *, __key__=None):
    with decompose_items.scoped():
        yield from trees._post_walk((__key__, node), _accelerated_item_children)


def _accelerated_main_bfs_walk(node, children, *, scope=None):
    with scope or contextlib.nullcontext():
        yield node
        pending = children(node)
        if not pending:
            return
        queue = collections.deque(pending)
        while queue:
            item = queue.popleft()
            yield item
            queue.extend(children(item))


def _accelerated_own_children_values(node):
    child_values = getattr(node, "iter_children_values", None)
    return () if child_values is None else child_values()


def _accelerated_bfs_walk_items(node, *, __key__=None):
    return _accelerated_main_bfs_walk(
        (__key__, node), _accelerated_item_children, scope=decompose_items.scoped()
    )


def _accelerated_bfs_walk_values(node):
    yield node
    child_values = getattr(node, "iter_children_values", None)
    if child_values is None:
        return
    queue = collections.deque(child_values())
    while queue:
        item = queue.popleft()
        yield item
        child_values = getattr(item, "iter_children_values", None)
        if child_values is not None:
            queue.extend(child_values())


accelerated_pre_walk_values = eve_utils.as_xiter(_accelerated_pre_walk_values)
accelerated_pre_walk_items = eve_utils.as_xiter(_accelerated_pre_walk_items)
accelerated_post_walk_items = eve_utils.as_xiter(_accelerated_post_walk_items)
accelerated_bfs_walk_items = eve_utils.as_xiter(_accelerated_bfs_walk_items)
accelerated_bfs_walk_values = eve_utils.as_xiter(_accelerated_bfs_walk_values)


_TRANSLATION_SCOPE = contextvars.ContextVar("rebuttal_translation_scope", default=False)


class _ScopedVisit(eve.NodeVisitor):
    """Use one registry snapshot per outer visitor call, including trait-wrapped visits."""

    def visit(self, node: concepts.RootNode, **kwargs: Any) -> Any:
        if _TRANSLATION_SCOPE.get():
            new_node = eve.NodeVisitor.visit(self, node, **kwargs)
        else:
            with decompose_values.scoped(), decompose_items.scoped():
                token = _TRANSLATION_SCOPE.set(True)
                try:
                    new_node = eve.NodeVisitor.visit(self, node, **kwargs)
                finally:
                    _TRANSLATION_SCOPE.reset(token)
        if (
            isinstance(node, concepts.Node)
            and isinstance(new_node, concepts.Node)
            and self.PRESERVED_ANNEX_ATTRS
            and getattr(node, "__node_annex__", None)
        ):
            self._preserve_annex(node, new_node)
        return new_node


class CodecTranslator(_ScopedVisit, eve.NodeTranslator):
    """Visitor façade specialized once from the shared decomposition/rebuild recipes."""

    generic_visit = tree_codec.make_translator_generic_visit()


class MainAcceleratedTranslator(_ScopedVisit, eve.NodeTranslator):
    """Main-derived translator with the same child lookup and exact main annex behavior."""

    def generic_visit(self, node: concepts.RootNode, **kwargs: Any) -> Any:
        memo = kwargs.get("__memo__", None)

        if isinstance(node, concepts.Node):
            visitor_names = self.__class__._node_visitor_cache_ or {}
            new_node = node.__class__(
                **{
                    name: new_child
                    for name, child in node.iter_children_items()
                    if (
                        new_child := child
                        if visitor_names.get(child.__class__) == "_visit_leaf"
                        else self.visit(child, **kwargs)
                    )
                    is not NOTHING
                }
            )
            if self.PRESERVED_ANNEX_ATTRS and getattr(node, "__node_annex__", None):
                self._preserve_annex(node, new_node)
            return new_node
        elif isinstance(node, self.IMMUTABLE_LEAF_TYPES):
            return node
        elif isinstance(node, (list, set, collections.abc.Set, collections.abc.Sequence)):
            return node.__class__(
                new_child
                for child in decompose_values(node)
                if (new_child := self.visit(child, **kwargs)) is not NOTHING
            )
        elif isinstance(node, (dict, collections.abc.Mapping)):
            return node.__class__(
                {
                    name: new_child
                    for name, child in decompose_items(node)
                    if (new_child := self.visit(child, **kwargs)) is not NOTHING
                }
            )
        return copy.deepcopy(node, memo=memo)


class _ValuePolicy:
    __slots__ = ("result_collection_constructor",)

    PRESERVED_ANNEX_ATTRS = ()
    IMMUTABLE_LEAF_TYPES = ()

    def __init__(self, result_collection_constructor):
        self.result_collection_constructor = result_collection_constructor

    def _preserve_annex(self, original, rebuilt):
        raise AssertionError("value collections do not have an Eve annex")


_DEFAULT_VALUE_POLICY = _ValuePolicy(lambda _, elements: tuple(elements))
_TYPE_VALUE_POLICY = _ValuePolicy(type_info.tree_map_type_constructor)


def tree_map(
    fun: Optional[Callable] = None,
    *,
    collection_type: type | tuple[type, ...] = tuple,
    result_collection_constructor: Optional[Callable] = None,
    unpack: bool = False,
    with_path_arg: bool = False,
):
    """Current tree_map API using the shared collection decomposition and rebuild operations."""
    using_default_constructor = result_collection_constructor is None
    if result_collection_constructor is None:
        if isinstance(collection_type, tuple):
            raise TypeError(
                "tree_map() requires `result_collection_constructor` when `collection_type` is a tuple of types."
            )

        def result_collection_constructor(_, elts):
            return collection_type(elts)

    if result_collection_constructor is type_info.tree_map_type_constructor:
        policy = _TYPE_VALUE_POLICY
    elif using_default_constructor and collection_type is tuple:
        policy = _DEFAULT_VALUE_POLICY
    else:
        policy = _ValuePolicy(result_collection_constructor)
    if fun:
        constructor = COLLECTION_KIND.specialize(policy)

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
                    return tuple(constructor(first_arg, elts) for elts in zip(*mapped))
                return constructor(first_arg, mapped)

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
