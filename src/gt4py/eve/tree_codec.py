# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Thin, original-aware structural primitives for tree consumers.

One-level decomposition uses Eve's existing singledispatchers directly. This preserves standard
registration and revalidation behavior without a second registry, snapshot or memoization policy.
One-level rebuild uses static, original-aware recipe callables. `rebuild` is the generic interface;
specialized consumers derive their efficient code from the same checked recipes.
"""

from __future__ import annotations

import copy
from collections.abc import Callable
from typing import Any, Protocol

from . import concepts, trees
from .type_definitions import NOTHING


# Expose both the raw dispatchers (useful to reference baseline behavior) and aliases used by hot
# paths. These are the same callable objects: no memoization or wrapper is inserted between them.
raw_decompose_values = trees.iter_children_values
raw_decompose_items = trees.iter_children_items
decompose_values = raw_decompose_values
decompose_items = raw_decompose_items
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

    def specialize(self, policy: RebuildPolicy) -> Callable[..., Any]:
        """Bind this recipe once while preserving `rebuild` semantics."""
        if self is not StructureKind.COLLECTION:
            raise TypeError("Only collection recipes support constructor specialization")
        return policy.result_collection_constructor  # type: ignore[attr-defined]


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
    generic_visit.__module__ = __name__
    return generic_visit
