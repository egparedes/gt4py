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
import contextlib
import contextvars
import copy
import functools
import operator
import types
import weakref
from collections.abc import Callable, Iterator
from typing import Any, Protocol, Union, get_args, get_origin

from . import concepts, trees
from .type_definitions import NOTHING


def memoize_dispatch(
    sd: Callable[..., Any], *, protocol_method: str | None = None
) -> Callable[[Any], Any]:
    """Memoize an existing singledispatch function while preserving its complete contract.

    This is the corrected committee wrapper: dispatch fills through `sd.dispatch`, late virtual-ABC
    registrations invalidate via the cache token, direct registrations clear the memo, and weak
    class references prevent dynamic classes or reused class IDs from becoming stale entries.
    """
    memo: dict[int, Callable[..., Any]] = {}
    refs: dict[int, weakref.ref] = {}
    methodcallers: dict[int, Callable[[Any], Any]] = {}
    registry_contents = [dict(sd.registry)]  # type: ignore[attr-defined]
    in_scope = contextvars.ContextVar(f"tree_registry_{id(sd)}_active", default=False)
    default_implementation = sd.dispatch(object)  # type: ignore[attr-defined]
    token = [abc.get_cache_token()]

    def clear() -> None:
        memo.clear()
        refs.clear()
        methodcallers.clear()
        registry_contents[0] = dict(sd.registry)  # type: ignore[attr-defined]

    original_register = sd.register  # type: ignore[attr-defined]

    def is_valid_dispatch_target(cls: Any) -> bool:
        if isinstance(cls, type):
            return True
        return get_origin(cls) in {Union, types.UnionType} and all(
            isinstance(arg, type) for arg in get_args(cls)
        )

    @functools.wraps(original_register)
    def register(cls: Any, func: Any = None) -> Any:
        result = original_register(cls, func)
        if func is None and is_valid_dispatch_target(cls):
            # Stdlib returns a decorator here, including union forms. Invalidate after the
            # decorated function has actually been registered, not just before returning it.
            def decorator(f: Any, _inner: Any = result) -> Any:
                out = _inner(f)
                clear()
                return out

            return decorator
        # Positional and annotation-only registrations have already completed.
        clear()
        return result

    sd.register = register  # type: ignore[attr-defined]

    @contextlib.contextmanager
    def scoped() -> Iterator[None]:
        """Validate one operation boundary, then reuse that stable registry snapshot."""
        current = abc.get_cache_token()
        if current != token[0]:
            clear()
            token[0] = current
        if sd.registry != registry_contents[0]:  # type: ignore[attr-defined]
            clear()
        scope_token = in_scope.set(True)
        try:
            yield
        finally:
            in_scope.reset(scope_token)

    def lookup(node: Any) -> Any:
        cls = node.__class__
        if not in_scope.get():
            current = abc.get_cache_token()
            if current != token[0]:
                clear()
                token[0] = current
            if sd.registry != registry_contents[0]:  # type: ignore[attr-defined]
                # Outside a traversal, every lookup checks for pre-captured alias changes.
                clear()
        key = id(cls)
        if (
            protocol_method is not None
            and (call_protocol := methodcallers.get(key)) is not None
            and hasattr(node, protocol_method)
        ):
            # sd.dispatch selected the ordinary object protocol at fill time; this cached C-level
            # caller avoids repeating the default wrapper's extra Python function/hasattr work.
            return call_protocol(node)
        implementation = memo.get(key)
        if implementation is None:
            implementation = sd.dispatch(cls)  # type: ignore[attr-defined]
            memo[key] = implementation
            if (
                implementation is default_implementation
                and protocol_method is not None
                and callable(getattr(node, protocol_method, None))
            ):
                methodcallers[key] = operator.methodcaller(protocol_method)

            def on_class_collected(_reference: weakref.ref, key: int = key) -> None:
                memo.pop(key, None)
                refs.pop(key, None)
                methodcallers.pop(key, None)

            refs[key] = weakref.ref(cls, on_class_collected)
        return implementation(node)

    lookup.register = register  # type: ignore[attr-defined]
    lookup.dispatch = sd.dispatch  # type: ignore[attr-defined]
    lookup.registry = sd.registry  # type: ignore[attr-defined]
    lookup.clear = clear  # type: ignore[attr-defined]
    lookup.memo = memo  # type: ignore[attr-defined]
    lookup.scoped = scoped  # type: ignore[attr-defined]
    return lookup


# Raw singledispatchers remain available to build a main+memo comparison and to test equivalence.
raw_decompose_values = trees.iter_children_values
raw_decompose_items = trees.iter_children_items
decompose_values = memoize_dispatch(raw_decompose_values, protocol_method="iter_children_values")
decompose_items = memoize_dispatch(raw_decompose_items, protocol_method="iter_children_items")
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
