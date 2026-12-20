# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Thin, original-aware structural primitives for tree consumers.

The decomposition contract deliberately reuses Eve's existing singledispatchers. Its values and
items projections are aliases, not wrappers, so using the interface does not add a Python call or
allocate per-edge metadata. Rebuild receives a static structural tag already known by the consumer,
the original object, and the consumer's existing policy object. No decomposition or policy records
are created on a hot path.
"""

from __future__ import annotations

import copy
import enum
from typing import Any, Protocol

from . import concepts, trees


# One decomposition contract with two zero-cost projections. Both names are direct aliases of the
# existing dispatchers, preserving registration, virtual-ABC, ordering, and leaf semantics.
decompose_values = trees.iter_children_values
decompose_items = trees.iter_children_items

# Collection mapping uses the same one-level idea after its own caller-selected collection check.
# This builtin is also an alias: `zip(*decompose_collection(args))` unpacks the original argument
# tuple without constructing a view or metadata object.
decompose_collection = iter


class StructureKind(enum.Enum):
    """Constructor branch for a one-level rebuild; instances are reused static tags."""

    NODE = enum.auto()
    SEQUENCE_OR_SET = enum.auto()
    MAPPING = enum.auto()
    COLLECTION = enum.auto()
    OPAQUE = enum.auto()


class RebuildPolicy(Protocol):
    """Structural attributes supplied by existing visitor and value-map policy objects."""

    IMMUTABLE_LEAF_TYPES: tuple[type, ...]
    PRESERVED_ANNEX_ATTRS: tuple[str, ...]

    def _preserve_annex(self, original: concepts.Node, rebuilt: concepts.Node) -> None: ...


def rebuild(
    original: Any,
    decomposition: StructureKind,
    new_children: Any,
    policy: RebuildPolicy,
    *,
    memo: dict[int, Any] | None = None,
) -> Any:
    """Rebuild one level using the original object and a known structural decomposition.

    Args:
        original: Object whose one level is being rebuilt.
        decomposition: Static structural tag selected by the consumer's decomposition path. This
            avoids both a per-occurrence decomposition record and a second type-classification pass.
        new_children: Constructor-ready children after visitor callbacks and `NOTHING` filtering:
            a dict for Eve nodes and mappings, an iterable for sequences and sets, or a mapped-child
            list for a custom collection constructor.
        policy: Existing consumer policy. Translators supply class attributes and their annex hook
            directly; a value map supplies its result constructor. No policy object is allocated.
        memo: Optional deepcopy memo, matching the existing translator keyword convention.

    Returns:
        The rebuilt level or a deepcopy of an opaque leaf.
    """
    if decomposition is StructureKind.NODE:
        new_node = original.__class__(**new_children)
        if policy.PRESERVED_ANNEX_ATTRS and getattr(original, "__node_annex__", None):
            policy._preserve_annex(original, new_node)
        return new_node

    if decomposition is StructureKind.COLLECTION:
        return policy.result_collection_constructor(original, new_children)  # type: ignore[attr-defined]

    if decomposition is StructureKind.OPAQUE:
        return copy.deepcopy(original, memo=memo)

    if decomposition is StructureKind.SEQUENCE_OR_SET:
        return original.__class__(new_children)

    if decomposition is StructureKind.MAPPING:
        return original.__class__(new_children)

    raise ValueError(f"Unknown structural decomposition: {decomposition!r}")
