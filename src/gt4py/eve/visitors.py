# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Visitor classes to work with IR trees."""

from __future__ import annotations

import copy
import enum
from typing import Any, ClassVar, Final

from . import concepts, datamodels, trees
from .type_definitions import NOTHING


#: `isinstance()` tries these in order, so the ones that carry most leaves of a tree come first.
_IMMUTABLE_LEAF_TYPES: Final = (
    type(None),
    str,
    concepts.SourceLocation,
    concepts.SourceLocationGroup,
    int,
    bool,
    float,
    complex,
    bytes,
    enum.Enum,
)


def _is_immutable(node: Any) -> bool:
    """Check if a value is fully immutable, so it can be shared instead of copied."""
    if isinstance(node, _IMMUTABLE_LEAF_TYPES):
        return True
    params = getattr(node.__class__, datamodels.MODEL_PARAM_DEFINITIONS_ATTR, None)
    return params is not None and params.strict_frozen is True


class NodeVisitor:
    """Simple node visitor class based on :class:`ast.NodeVisitor`.

    A NodeVisitor instance walks a node tree and calls a visitor
    function for every item found. This class is meant to be subclassed,
    with the subclass adding visitor methods.

    Visitor functions for tree elements are named with a standard
    pattern: ``visit_`` + class name of the node. Thus, the visitor
    function for a ``BinOpExpr`` node class should be called ``visit_BinOpExpr``.
    If no visitor function exists for a specific node, the dispatcher
    mechanism looks for the visitor of each one of its parent classes
    in the order define by the class' ``__mro__`` attribute. Finally,
    if no visitor function has been found, the ``generic_visit`` visitor
    is used instead. A concise summary of the steps followed to find an
    appropriate visitor function is:

        1. A ``self.visit_NODE_CLASS_NAME()`` method where `NODE_CLASS_NAME`
           matches ``type(node).__name__``.
        2. A ``self.visit_NODE_BASE_CLASS_NAME()`` method where
           `NODE_BASE_CLASS_NAME` matches ``base.__name__``, and `base` is
           one of the node base classes (evaluated following the order
           given in ``type(node).__mro__``).
        3. ``self.generic_visit()``.

    This dispatching mechanism is implemented in the main :meth:`visit`
    method and can be overridden in subclasses. Therefore, a simple way to extend
    the behavior of a visitor is by inheriting from lightweight `trait` classes
    with a custom ``visit()`` method, which wraps the call to the superclass'
    ``visit()`` and adds extra pre and post visit logic. Check :mod:`eve.traits`
    for further information.

    The default ``generic_visit()`` does not call ``visit()`` for children
    which are immutable leaves (e.g. `None`, strings, numbers or enums) without
    a ``visit_LEAF_CLASS_NAME()`` method.

    Note that return values are not forwarded to the caller in the default
    :meth:`generic_visit` implementation. If you want to return a value from
    a nested node in the tree, make sure all the intermediate nodes explicitly
    return children values.

    The recommended idiom to use and define NodeVisitors can be summarized as:

        * Inside visitor functions:

            + call ``self.visit(child_node)`` to visit children.
            + call ``self.generic_visit(node)`` to continue the tree
              traversal in the usual way.

        * Define an ``apply()`` `classmethod` as a shortcut to create an
          instance and start the visit::

                class Visitor(NodeVisitor)
                    @classmethod
                    def apply(cls, tree, init_var, foo, bar=5, **kwargs):
                        instance = cls(init_var)
                        return instance(tree, foo=foo, bar=bar, **kwargs)

                    ...

                result = Visitor.apply(...)

        * If the visitor has internal state, make sure visitor instances
          are never reused or clean up the state at the end.

    Notes:
        If you want to apply changes to nodes during the traversal,
        use the :class:`NodeTranslator` subclass, which handles correctly
        structural modifications of the visited tree.

    """

    #: Definition of the children visited by `generic_visit()`. Immutable leaves (e.g. `None`,
    #: strings, numbers or enums) are never opened, even if the definition has a branch for them.
    #: `frozen="strict"` datamodels are immutable leaves too, unless there is a branch for them.
    tree_definition: ClassVar[trees.TreeDefinition] = concepts.NODE_TREE

    #: Cache for visitor method names per node class to speed up dispatching.
    #: Note that we cache the visitor method name, not the bound method itself,
    #: to avoid implicitly caching the visitor state, which could lead to
    #: unexpected behavior.
    _node_visitor_cache_: ClassVar[dict[type, str] | None] = None

    def __init_subclass__(cls) -> None:
        super().__init_subclass__()
        if "_node_visitor_cache_" not in cls.__dict__:
            cls._node_visitor_cache_ = {}

    def visit(self, node: concepts.RootNode, **kwargs: Any) -> Any:
        """
        Visit a node, dispatching to the appropriate visitor method.

        The visitor method lookup follows the dispatching mechanism
        described in the class docstring. Keyword arguments are
        forwarded to the visitor method.
        """
        if (cache := self.__class__._node_visitor_cache_) is None or (
            visitor_name := cache.get(node.__class__, None)
        ) is None:
            visitor_name = self._find_visitor_name(node)

        return getattr(self, visitor_name)(node, **kwargs)

    def _find_visitor_name(self, node: concepts.RootNode) -> str:
        """Find, and add to the cache, the name of the visitor method for the class of `node`."""
        node_class = node.__class__
        # For concretized data model classes, use the generic name
        node_class_name = getattr(node_class, "__datamodel_generic_name__", node_class.__name__)
        visitor_name = "visit_" + node_class_name

        if not hasattr(self, visitor_name):
            visitor_name = "generic_visit"
            if isinstance(node, concepts.Node):
                for base_class in node_class.__mro__[1:-1]:
                    if "__datamodel_generic_name__" in base_class.__dict__:
                        node_class_name = base_class.__datamodel_generic_name__  # type: ignore[union-attr]
                    else:
                        node_class_name = base_class.__name__
                    base_visitor_name = "visit_" + node_class_name

                    if hasattr(self, base_visitor_name):
                        visitor_name = base_visitor_name
                        break
                    if base_class is concepts.Node:
                        break
            elif isinstance(node, _IMMUTABLE_LEAF_TYPES) or (
                _is_immutable(node) and self.tree_definition.branches[node_class] is None
            ):
                # Marks the children that `generic_visit` does not need to dispatch.
                visitor_name = "_visit_leaf"

        assert hasattr(self, visitor_name)
        if (cache := self.__class__._node_visitor_cache_) is not None:
            cache[node_class] = visitor_name
        return visitor_name

    def _visit_leaf(self, node: concepts.RootNode, **kwargs: Any) -> Any:
        return self.generic_visit(node, **kwargs)

    def generic_visit(self, node: concepts.RootNode, **kwargs: Any) -> Any:
        cache = self.__class__._node_visitor_cache_
        for child in self.tree_definition.children(node) or ():
            visitor_name = cache.get(child.__class__) if cache is not None else None
            if (visitor_name or self._find_visitor_name(child)) != "_visit_leaf":
                self.visit(child, **kwargs)

        return None


class NodeTranslator(NodeVisitor):
    """Special `NodeVisitor` to translate nodes and trees.

    A NodeTranslator instance will walk the tree exactly as a regular
    :class:`NodeVisitor` while building an output tree using the return
    values of the visitor methods. If the return value is :obj:`eve.NOTHING`,
    the node will be removed from its location in the output tree,
    otherwise it will be replaced with this new value. The default visitor
    method (:meth:`generic_visit`) returns a `deepcopy` of the original
    node. Named tuples are rebuilt with the same class, so their elements
    cannot be removed: returning `eve.NOTHING` for one of them raises
    a `TypeError`.

    Keep in mind that if the node you're operating on has child nodes
    you must either transform the child nodes yourself or call the
    :meth:`generic_visit` method for the node first.

    Immutable leaves (e.g. `None`, strings, numbers, enums and instances of
    fully immutable `frozen="strict"` datamodels) are returned as-is instead
    of being deep-copied.

    Usually you use a NodeTranslator like this::

       output_node = YourTranslator.apply(input_node)

    Notes:
        Check :class:`NodeVisitor` documentation for more details.

    """

    PRESERVED_ANNEX_ATTRS: ClassVar[tuple[str, ...]] = ()

    def generic_visit(self, node: concepts.RootNode, **kwargs: Any) -> Any:
        branch = self.tree_definition.branches[type(node)]
        if (
            branch is None
            or (children := branch.children(node)) is None
            or (not isinstance(node, concepts.Node) and isinstance(node, _IMMUTABLE_LEAF_TYPES))
        ):
            # A `deepcopy` of an immutable leaf would only produce an equal object.
            return (
                node
                if _is_immutable(node)
                else copy.deepcopy(node, memo=kwargs.get("__memo__", None))
            )

        cache = self.__class__._node_visitor_cache_
        new_children: Any = [
            child
            if (
                (cache.get(child.__class__) if cache is not None else None)
                or self._find_visitor_name(child)
            )
            == "_visit_leaf"
            else self.visit(child, **kwargs)
            for child in children
        ]
        if branch.keys is None:
            new_children = [child for child in new_children if child is not NOTHING]
        else:
            new_children = {
                key: child
                for key, child in zip(branch.keys(node), new_children)
                if child is not NOTHING
            }
        new_node = branch.rebuild(node, new_children)
        if (
            self.PRESERVED_ANNEX_ATTRS
            and isinstance(node, concepts.Node)
            and getattr(node, "__node_annex__", None)
        ):
            self._preserve_annex(node, new_node)
        return new_node

    def visit(self, node: concepts.RootNode, **kwargs: Any) -> Any:
        new_node = super().visit(node, **kwargs)

        if (
            isinstance(node, concepts.Node)
            and isinstance(new_node, concepts.Node)
            and self.PRESERVED_ANNEX_ATTRS
            and getattr(node, "__node_annex__", None)
        ):
            self._preserve_annex(node, new_node)

        return new_node

    def _preserve_annex(self, node: concepts.Node, new_node: concepts.Node) -> None:
        # access to `new_node.annex` implicitly creates the `__node_annex__` attribute in the property getter
        new_annex_dict = new_node.annex.__dict__
        old_annex_dict = node.annex.__dict__
        for key in (old_annex_dict.keys() & self.PRESERVED_ANNEX_ATTRS) - new_annex_dict.keys():
            # Note: The annex item's value of the new node might not be equal
            # (in the sense that an equality comparison returns false), to
            # the old one, but in the context of the pass, they are
            # equivalent. Therefore, we don't assert equality here.
            new_annex_dict[key] = old_annex_dict[key]
