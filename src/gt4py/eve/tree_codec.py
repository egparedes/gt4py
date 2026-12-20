# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Shared reconstruction specifications for tree translators and value maps.

Expressions in `StructureKind` are the single implementation: four constructor expressions are
substituted into a static translator, while COLLECTION binds a value-map constructor once at mapper
creation. Decomposition stays with Eve's stdlib dispatchers; there is no runtime rebuild callable,
parallel registry or memoization policy. Generated source is registered with `linecache`.
"""

from __future__ import annotations

import collections
import copy
import linecache
from collections.abc import Callable
from typing import Any, cast

from . import concepts, trees
from .type_definitions import NOTHING


class RebuildRecipe:
    """Original-constructor expression; `{value}` is substituted during source generation."""

    def __init__(self, expression: str) -> None:
        self.expression = expression

    def specialize(self, constructor: Callable[..., Any]) -> Callable[..., Any]:
        """Bind a value-map constructor once, with no per-occurrence recipe call."""
        if self is not StructureKind.COLLECTION:
            raise TypeError("Only collection recipes support constructor specialization")
        return constructor


class StructureKind:
    """Static reconstruction expressions shared by every applicable consumer."""

    NODE = RebuildRecipe("{value}.__class__")
    SEQUENCE_OR_SET = RebuildRecipe("{value}.__class__")
    MAPPING = RebuildRecipe("{value}.__class__")
    COLLECTION = RebuildRecipe("constructor")
    OPAQUE = RebuildRecipe("copy.deepcopy")


_TRANSLATOR_SOURCE = """
def generic_visit(self, node: concepts.RootNode, **kwargs: Any) -> Any:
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
            for child in trees.iter_children_values(node)
            if (new_child := self.visit(child, **kwargs)) is not NOTHING
        )
    if isinstance(node, (dict, collections.abc.Mapping)):
        return __MAPPING_CONSTRUCTOR__(
            {
                name: new_child
                for name, child in trees.iter_children_items(node)
                if (new_child := self.visit(child, **kwargs)) is not NOTHING
            }
        )
    return __OPAQUE_CONSTRUCTOR__(node, memo=memo)
"""


_GENERATED_FILENAME = "gt4py_tree_codec_generic_visit.py"


def make_translator_generic_visit() -> Callable[..., Any]:
    """Emit a specialized translator from the shared reconstruction specifications.

    Generation happens once at class-definition time. The source is static, uses call-time
    `trees` attribute lookup, and remains retrievable through `inspect.getsource`.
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
    linecache.cache[_GENERATED_FILENAME] = (
        len(source),
        None,
        source.splitlines(keepends=True),
        _GENERATED_FILENAME,
    )
    code = compile(source, _GENERATED_FILENAME, "exec")
    namespace = {
        "Any": Any,
        "collections": collections,
        "concepts": concepts,
        "copy": copy,
        "trees": trees,
        "NOTHING": NOTHING,
    }
    exec(code, namespace)
    generic_visit = cast(Callable[..., Any], namespace["generic_visit"])
    generic_visit.__module__ = __name__
    return generic_visit
