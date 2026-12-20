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
import functools
from collections.abc import Callable, Iterable, Iterator
from typing import Any, Optional, TypeVar

from gt4py import eve
from gt4py.eve import tree_codec, trees, utils as eve_utils
from gt4py.next import named_collections as nc
from gt4py.next.type_system import type_info, type_specifications as ts


_ROOT_KEY = Optional[trees.TreeKey]
_T = TypeVar("_T")


# Unchanged consumers are aliases, not alternate walk implementations.
pre_walk_values = trees.pre_walk_values
pre_walk_items = trees.pre_walk_items
post_walk_items = trees.post_walk_items
post_walk_values = trees.post_walk_values


def _item_children(item: tuple[_ROOT_KEY, Any]) -> Iterable[tuple[trees.TreeKey, Any]]:
    return trees.iter_children_items(item[1])


def _bfs_walk(
    node: _T, children: Callable[[_T], Iterable[_T]], *, __queue__: Optional[list] = None
) -> Iterator[_T]:
    yield node
    pending = children(node)
    if not pending and not __queue__:
        return
    queue = __queue__ or collections.deque(pending)
    if __queue__:
        queue.extend(pending)
    pop_item = queue.popleft if isinstance(queue, collections.deque) else lambda: queue.pop(0)
    while queue:
        item = pop_item()
        yield item
        queue.extend(children(item))


def _bfs_walk_items(
    node: trees.TreeLike, *, __key__: _ROOT_KEY = None, __queue__: Optional[list] = None
) -> Iterable[tuple[_ROOT_KEY, Any]]:
    return _bfs_walk((__key__, node), _item_children, __queue__=__queue__)


def _bfs_walk_values(node: trees.TreeLike, *, __queue__: Optional[list] = None) -> Iterable[Any]:
    yield node
    child_values = getattr(node, "iter_children_values", None)
    if child_values is None and not __queue__:
        return
    pending = () if child_values is None else child_values()
    queue = __queue__ or collections.deque(pending)
    if __queue__:
        queue.extend(pending)
    pop_item = queue.popleft if isinstance(queue, collections.deque) else lambda: queue.pop(0)
    while queue:
        item = pop_item()
        yield item
        child_values = getattr(item, "iter_children_values", None)
        if child_values is not None:
            queue.extend(child_values())


bfs_walk_items = eve_utils.as_xiter(_bfs_walk_items)
bfs_walk_values = eve_utils.as_xiter(_bfs_walk_values)


class CodecTranslator(eve.NodeTranslator):
    """Visitor façade specialized once from the shared reconstruction specifications."""

    generic_visit = tree_codec.make_translator_generic_visit()


def tree_map(
    fun: Optional[Callable] = None,
    *,
    collection_type: type | tuple[type, ...] = tuple,
    result_collection_constructor: Optional[Callable] = None,
    unpack: bool = False,
    with_path_arg: bool = False,
):
    """Map values with the canonical decomposition and reconstruction specification."""
    if result_collection_constructor is None:
        if isinstance(collection_type, tuple):
            raise TypeError(
                "tree_map() requires `result_collection_constructor` when `collection_type` is a tuple of types."
            )

        def result_collection_constructor(_, elts):
            return collection_type(elts)

    if fun:
        constructor = tree_codec.StructureKind.COLLECTION.specialize(result_collection_constructor)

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

                mapped = [impl(*arg) for arg in zip(*args)]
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
