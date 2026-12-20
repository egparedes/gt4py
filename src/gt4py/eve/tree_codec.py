# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Thin, original-aware structural primitives for tree consumers.

One-level decomposition reuses Eve's existing singledispatchers. A correctness-preserving
exact-type memo can be placed in front of those dispatchers without introducing a second registry
or changing MRO/ABC behavior. One-level rebuild uses static, original-aware recipe callables. A
consumer that already knows its structural branch invokes the corresponding recipe directly;
`rebuild` offers the same common signature without any per-occurrence metadata allocation.
"""

from __future__ import annotations

import abc
import copy
import functools
import weakref
from collections.abc import Callable
from typing import Any, Protocol

from . import concepts, trees
from .type_definitions import NOTHING


def memoize_dispatch(sd: Callable[..., Any]) -> Callable[[Any], Any]:
    """Memoize an existing singledispatch function while preserving its complete contract.

    This is the corrected committee wrapper: dispatch fills through `sd.dispatch`, late virtual-ABC
    registrations invalidate via the cache token, direct registrations clear the memo, and weak
    class references prevent dynamic classes or reused class IDs from becoming stale entries.
    """
    memo: dict[int, Callable[..., Any]] = {}
    refs: dict[int, weakref.ref] = {}
    token = [abc.get_cache_token()]

    def clear() -> None:
        memo.clear()
        refs.clear()

    original_register = sd.register  # type: ignore[attr-defined]

    @functools.wraps(original_register)
    def register(cls: Any, func: Any = None) -> Any:
        result = original_register(cls, func)
        if func is None and isinstance(cls, type):

            def decorator(f: Any, _inner: Any = result) -> Any:
                out = _inner(f)
                clear()
                return out

            return decorator
        clear()
        return result

    sd.register = register  # type: ignore[attr-defined]

    def lookup(node: Any) -> Any:
        cls = node.__class__
        current = abc.get_cache_token()
        if current != token[0]:
            clear()
            token[0] = current
        key = id(cls)
        try:
            implementation = memo[key]
        except KeyError:
            implementation = sd.dispatch(cls)  # type: ignore[attr-defined]
            memo[key] = implementation

            def on_class_collected(_reference: weakref.ref, key: int = key) -> None:
                memo.pop(key, None)
                refs.pop(key, None)

            refs[key] = weakref.ref(cls, on_class_collected)
        return implementation(node)

    lookup.register = register  # type: ignore[attr-defined]
    lookup.dispatch = sd.dispatch  # type: ignore[attr-defined]
    lookup.registry = sd.registry  # type: ignore[attr-defined]
    lookup.clear = clear  # type: ignore[attr-defined]
    lookup.memo = memo  # type: ignore[attr-defined]
    return lookup


# Raw singledispatchers remain available to build a main+memo comparison and to test equivalence.
raw_decompose_values = trees.iter_children_values
raw_decompose_items = trees.iter_children_items
decompose_values = memoize_dispatch(raw_decompose_values)
decompose_items = memoize_dispatch(raw_decompose_items)
decompose_collection = iter


class RebuildPolicy(Protocol):
    """Structural attributes supplied by existing visitor and value-map policy objects."""

    IMMUTABLE_LEAF_TYPES: tuple[type, ...]
    PRESERVED_ANNEX_ATTRS: tuple[str, ...]

    def _preserve_annex(self, original: concepts.Node, rebuilt: concepts.Node) -> None: ...


def _rebuild_node(
    original: Any,
    new_children: Any,
    policy: RebuildPolicy,
    *,
    memo: dict[int, Any] | None = None,
) -> Any:
    new_node = original.__class__(**new_children)
    if policy.PRESERVED_ANNEX_ATTRS and getattr(original, "__node_annex__", None):
        policy._preserve_annex(original, new_node)
    return new_node


def _rebuild_sequence(
    original: Any,
    new_children: Any,
    policy: Any,
    *,
    memo: dict[int, Any] | None = None,
) -> Any:
    return original.__class__(new_children)


def _rebuild_mapping(
    original: Any,
    new_children: Any,
    policy: Any,
    *,
    memo: dict[int, Any] | None = None,
) -> Any:
    return original.__class__(new_children)


def _rebuild_collection(
    original: Any,
    new_children: Any,
    policy: Any,
    *,
    memo: dict[int, Any] | None = None,
) -> Any:
    return policy.result_collection_constructor(original, new_children)


def _rebuild_opaque(
    original: Any,
    new_children: Any,
    policy: Any,
    *,
    memo: dict[int, Any] | None = None,
) -> Any:
    return copy.deepcopy(original, memo=memo)


class RebuildRecipe:
    """Callable rebuild behavior and its equivalent expression for import-time specialization."""

    __slots__ = ("expression", "function")

    def __init__(self, function: Callable[..., Any], expression: str) -> None:
        self.function = function
        self.expression = expression


class StructureKind:
    """Static rebuild recipes shared by all consumers; no instances are created per occurrence."""

    NODE = RebuildRecipe(_rebuild_node, "{value}.__class__")
    SEQUENCE_OR_SET = RebuildRecipe(_rebuild_sequence, "{value}.__class__")
    MAPPING = RebuildRecipe(_rebuild_mapping, "{value}.__class__")
    COLLECTION = RebuildRecipe(_rebuild_collection, "policy.result_collection_constructor")
    OPAQUE = RebuildRecipe(_rebuild_opaque, "copy.deepcopy")


def rebuild(
    original: Any,
    decomposition: RebuildRecipe,
    new_children: Any,
    policy: RebuildPolicy,
    *,
    memo: dict[int, Any] | None = None,
) -> Any:
    """Apply one original-aware one-level rebuild recipe.

    Args:
        original: Object whose level is being rebuilt.
        decomposition: Static recipe from `StructureKind`, already known by the consumer.
        new_children: Constructor-ready children after visitor callbacks and `NOTHING` filtering.
        policy: Existing translator or value-map policy object.
        memo: Optional deepcopy memo for opaque leaves.

    Returns:
        The rebuilt level or a deepcopy of an opaque leaf.
    """
    return decomposition.function(original, new_children, policy, memo=memo)


_TRANSLATOR_SOURCE = """
def generic_visit(self, node, **kwargs):
    memo = kwargs.get("__memo__", None)
    if isinstance(node, concepts.Node):
        visitor_names = self.__class__._node_visitor_cache_ or {}
        new_node = __NODE_CONSTRUCTOR__(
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
    if isinstance(node, self.IMMUTABLE_LEAF_TYPES):
        return node
    if isinstance(node, (list, set, collections.abc.Set, collections.abc.Sequence)):
        return __SEQUENCE_CONSTRUCTOR__(
            new_child
            for child in decompose_values(node)
            if (new_child := self.visit(child, **kwargs)) is not NOTHING
        )
    if isinstance(node, (dict, collections.abc.Mapping)):
        return __MAPPING_CONSTRUCTOR__(
            {
                name: new_child
                for name, child in decompose_items(node)
                if (new_child := self.visit(child, **kwargs)) is not NOTHING
            }
        )
    return __OPAQUE_CONSTRUCTOR__(node, memo=memo)
"""


def make_translator_generic_visit() -> Callable[..., Any]:
    """Specialize the shared reconstruction recipes once into a translator method.

    The emitted code is static and generated at class-definition time, never from user data. It
    retains current visitor dispatch and constructor order while eliminating the per-level Python
    helper call that an ordinary recipe invocation would require.
    """
    replacements = {
        "__NODE_CONSTRUCTOR__": StructureKind.NODE,
        "__SEQUENCE_CONSTRUCTOR__": StructureKind.SEQUENCE_OR_SET,
        "__MAPPING_CONSTRUCTOR__": StructureKind.MAPPING,
        "__OPAQUE_CONSTRUCTOR__": StructureKind.OPAQUE,
    }
    source = _TRANSLATOR_SOURCE
    for marker, recipe in replacements.items():
        source = source.replace(marker, recipe.expression.format(value="node"))
    namespace = {
        "collections": __import__("collections"),
        "concepts": concepts,
        "copy": copy,
        "decompose_values": decompose_values,
        "decompose_items": decompose_items,
        "NOTHING": NOTHING,
    }
    exec(source, namespace)
    generic_visit = namespace["generic_visit"]
    assert callable(generic_visit)
    return generic_visit
