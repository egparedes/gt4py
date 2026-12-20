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
allocate per-edge metadata. Rebuild receives the original object and the consumer's existing
policy object; it never creates decomposition or policy records on a hot path.
"""

from __future__ import annotations

import collections.abc
import copy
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


class RebuildPolicy(Protocol):
    """Structural attributes supplied by existing visitor and value-map policy objects."""

    IMMUTABLE_LEAF_TYPES: tuple[type, ...]
    PRESERVED_ANNEX_ATTRS: tuple[str, ...]

    def _preserve_annex(self, original: concepts.Node, rebuilt: concepts.Node) -> None: ...


def rebuild(
    original: Any,
    new_children: Any,
    policy: RebuildPolicy,
    *,
    memo: dict[int, Any] | None = None,
) -> Any:
    """Rebuild one level while preserving the original object's construction policy.

    Args:
        original: Object whose one level is being rebuilt.
        new_children: Constructor-ready children: a dict for Eve nodes and mappings, an iterable
            for sequences and sets, or a mapped-child list for a custom collection constructor.
        policy: Existing consumer policy. A value map can provide
            `result_collection_constructor`; a translator supplies its class attributes and annex
            hook directly. No new policy instance is required per rebuilt object.
        memo: Optional deepcopy memo, matching the existing translator keyword convention.

    Returns:
        The rebuilt level, a shared immutable leaf, or a deepcopy of an opaque leaf.
    """
    result_collection_constructor = getattr(policy, "result_collection_constructor", None)
    if result_collection_constructor is not None:
        return result_collection_constructor(original, new_children)

    if isinstance(original, concepts.Node):
        new_node = original.__class__(**new_children)
        if policy.PRESERVED_ANNEX_ATTRS and getattr(original, "__node_annex__", None):
            policy._preserve_annex(original, new_node)
        return new_node

    if isinstance(original, policy.IMMUTABLE_LEAF_TYPES):
        return original

    if isinstance(original, (list, set, collections.abc.Set, collections.abc.Sequence)):
        return original.__class__(new_children)  # type: ignore[call-arg]

    if isinstance(original, (dict, collections.abc.Mapping)):
        return original.__class__(new_children)  # type: ignore[call-arg]

    return copy.deepcopy(original, memo=memo)
