# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""
Definition and traversal of trees.

The same object can be seen as a tree in different ways: a `list` in a `tuple` can be a leaf or
a branch with its own children. A `TreeDefinition` says which one it is. It maps classes to
a `Branch`, which knows how the objects of the class are taken apart into their children and how
they are put together again. Objects of all the other classes are leaves.

The operations are methods of the definition:

- `walk_values()`, `walk_items()`: iterate over all the objects of a tree, for `walk_items()`
  together with the key of each one,
- `leaves()`: collect the leaves of a tree,
- `map()`: create a new tree by applying a function to the leaves,
- `fold()`: reduce a tree to one value, from the leaves to the root.

Examples:
    >>> TUPLE_TREE.leaves(((1, [2, 3]), 4))
    [1, [2, 3], 4]

    >>> CONTAINER_TREE.leaves(((1, [2, 3]), 4))
    [1, 2, 3, 4]

    A new class is added by extending a definition:

    >>> class Pair:
    ...     def __init__(self, a, b):
    ...         self.a, self.b = a, b
    >>> PAIR_TREE = TUPLE_TREE.extended(
    ...     {Pair: Branch(lambda pair: (pair.a, pair.b), rebuild=lambda _, items: Pair(*items))}
    ... )
    >>> PAIR_TREE.leaves((1, Pair(2, (3, 4))))
    [1, 2, 3, 4]
    >>> PAIR_TREE.map(lambda x: 10 * x)((1, Pair(2, 3)))[1].b
    30
"""

from __future__ import annotations

import collections.abc
import dataclasses
import operator
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from typing import Any, Final, Generic, Literal, TypeAlias, TypeVar, overload

from . import utils
from .type_definitions import Enum


_T = TypeVar("_T")
_R = TypeVar("_R")


def _not_rebuildable(obj: Any, children: Any) -> Any:
    raise TypeError(f"Cannot rebuild a '{type(obj).__name__}': its `Branch` has no `rebuild`.")


@dataclasses.dataclass(frozen=True, slots=True)
class Branch(Generic[_T]):
    """
    How the objects of a class are taken apart into children and put together again.

    Attributes:
        children: Return the children of an object, or `None` if this object is a leaf.
        rebuild: Create an object like the first argument from its new children: a `dict` by key
            if there are `keys`, otherwise a `list`. Only needed to create new trees.
        keys: Return the names of the children, if they have any.
        ordered: Whether the order of the children has a meaning.
    """

    children: Callable[[_T], Sequence[Any] | None]
    rebuild: Callable[[_T, Any], Any] = _not_rebuildable
    keys: Callable[[_T], Iterable[Any]] | None = None
    ordered: bool = True


#: Rule for the classes whose objects are leaves.
LEAF: Final = None

#: A branch, a function which creates the branch for a given (sub)class, or `LEAF`.
Rule: TypeAlias = Branch | Callable[[type], Branch | None] | None


class TraversalOrder(Enum):
    """Order of the objects in a walk."""

    #: Each object before its children.
    PRE_ORDER = "pre"
    #: Each object after its children.
    POST_ORDER = "post"
    #: By levels, from the root to the leaves (breadth-first search).
    BFS_ORDER = "bfs"


def _walk(
    root: _T, children: Callable[[_T], Sequence[_T] | None], order: TraversalOrder
) -> Iterator[_T]:
    todo = [root]
    if order is TraversalOrder.PRE_ORDER:
        while todo:
            item = todo.pop()
            yield item
            if item_children := children(item):
                todo += reversed(item_children)
    elif order is TraversalOrder.BFS_ORDER:
        for item in todo:  # which grows while it is iterated
            yield item
            todo += children(item) or ()
    elif order is TraversalOrder.POST_ORDER:
        # This is the reverse of a walk with the parents first and the children from last to first.
        items = []
        while todo:
            item = todo.pop()
            items.append(item)
            todo += children(item) or ()
        yield from reversed(items)
    else:
        raise ValueError(f"Invalid '{order}' traversal order.")


class _BranchByClass(dict[type, Branch | None]):
    """The branches of a definition, computed when they are used for the first time."""

    __slots__ = ("find_branch",)

    def __init__(self, find_branch: Callable[[type], Branch | None]) -> None:
        self.find_branch = find_branch

    def __missing__(self, cls: type) -> Branch | None:
        branch = self[cls] = self.find_branch(cls)
        return branch


class TreeDefinition:
    """
    Definition of the objects which are the branches of a tree.

    The rule for an object is the rule for the first class in the `__mro__` of its class which has
    one. If there is none, it is the rule for the most specific abstract class which has the class
    as virtual subclass (e.g. `collections.abc.Sequence`), or else `default`.

    A definition does not change after it is created, see `extended()`.
    """

    __slots__ = ("_default", "_rules", "branches")

    #: Branch by class, or `None` for leaves.
    branches: Mapping[type, Branch | None]

    def __init__(self, rules: Mapping[type, Rule], *, default: Rule = LEAF) -> None:
        self._rules = dict(rules)
        self._default = default
        self.branches = _BranchByClass(self._find_branch)

    def _find_branch(self, cls: type) -> Branch | None:
        matches = [base for base in cls.__mro__ if base in self._rules]
        if not matches:
            abstract = [base for base in self._rules if issubclass(cls, base)]
            matches = [
                base
                for base in abstract
                if not any(issubclass(other, base) for other in abstract if other is not base)
            ] or abstract  # classes can be subclasses of each other
        rule = self._rules[matches[0]] if matches else self._default
        branch = rule if rule is None or isinstance(rule, Branch) else rule(cls)
        if branch is not None and not isinstance(branch, Branch):
            raise TypeError(f"Expected a `Branch` or `LEAF` for '{cls.__name__}', got '{branch}'.")
        return branch

    def extended(self, rules: Mapping[type, Rule]) -> TreeDefinition:
        """Create a definition with these rules in addition to, or instead of, the existing ones."""
        # The new rules come first, since the order decides between unrelated abstract classes.
        return TreeDefinition({**rules, **self._rules, **rules}, default=self._default)

    def children(self, obj: Any) -> Sequence[Any] | None:
        """Return the children of an object, or `None` if it is a leaf."""
        branch = self.branches[type(obj)]
        return None if branch is None else branch.children(obj)

    def child_items(self, obj: Any) -> list[tuple[Any, Any]] | None:
        """
        Return the children of an object with their keys, or `None` if it is a leaf.

        The key is the name of the child or, if the children have no names, its position.
        """
        branch = self.branches[type(obj)]
        if branch is None or (children := branch.children(obj)) is None:
            return None
        return list(enumerate(children) if branch.keys is None else zip(branch.keys(obj), children))

    def walk_values(
        self, tree: Any, traversal_order: TraversalOrder = TraversalOrder.PRE_ORDER
    ) -> utils.XIterable[Any]:
        """
        Iterate over all the objects of a tree.

        Examples:
            >>> TUPLE_TREE.walk_values(((1, 2), 3)).to_list()
            [((1, 2), 3), (1, 2), 1, 2, 3]

            >>> TUPLE_TREE.walk_values(((1, 2), 3), TraversalOrder.POST_ORDER).to_list()
            [1, 2, (1, 2), 3, ((1, 2), 3)]
        """
        return utils.xiter(_walk(tree, self.children, traversal_order))

    def walk_items(
        self, tree: Any, traversal_order: TraversalOrder = TraversalOrder.PRE_ORDER
    ) -> utils.XIterable[tuple[Any, Any]]:
        """
        Iterate over all the objects of a tree with their keys, as `(key, object)` pairs.

        The keys are the ones of `child_items()`, and `None` for the root.

        Examples:
            >>> CONTAINER_TREE.walk_items({"a": [1, 2]}).to_list()
            [(None, {'a': [1, 2]}), ('a', [1, 2]), (0, 1), (1, 2)]
        """
        return utils.xiter(
            _walk((None, tree), lambda item: self.child_items(item[1]), traversal_order)
        )

    @overload
    def leaves(self, tree: Any, *, with_path: Literal[False] = False) -> list[Any]: ...

    @overload
    def leaves(
        self, tree: Any, *, with_path: Literal[True]
    ) -> list[tuple[Any, tuple[int, ...]]]: ...

    def leaves(self, tree: Any, *, with_path: bool = False) -> list[Any]:
        """
        Return the leaves of a tree in order.

        Args:
            tree: The tree, which can also be a single leaf.
            with_path: Return `(leaf, path)` pairs. The path is the position of the child to take
                at each level to get from the root to the leaf.

        Examples:
            >>> TUPLE_TREE.leaves(((1, 2), (), 3))
            [1, 2, 3]

            >>> TUPLE_TREE.leaves(((1, 2), (), 3), with_path=True)
            [(1, (0, 0)), (2, (0, 1)), (3, (2,))]
        """
        branches = self.branches
        leaves: list[Any] = []
        todo: list[Any]
        # The last child is the first one to be removed from `todo`, so the leaves are reversed.
        if with_path:
            todo = [(tree, ())]
            while todo:
                obj, path = todo.pop()
                if (children := self.children(obj)) is None:
                    leaves.append((obj, path))
                else:
                    todo += [(child, (*path, i)) for i, child in enumerate(children)]
        else:
            todo = [tree]
            while todo:
                obj = todo.pop()
                if (branch := branches[type(obj)]) is None or (
                    children := branch.children(obj)
                ) is None:
                    leaves.append(obj)
                else:
                    todo += children
        leaves.reverse()
        return leaves

    def map(
        self,
        fun: Callable[..., Any],
        *,
        rebuild: Callable[[Any, Any], Any] | None = None,
        with_path: bool = False,
    ) -> Callable[..., Any]:
        """
        Turn a function of leaves into a function of trees.

        The first tree defines the structure: wherever it has a leaf, `fun` is called with the
        objects at this position of all the trees. Children with `keys` are matched by key.

        Args:
            fun: Function of one leaf of each tree.
            rebuild: Creates the branches of the result, instead of `Branch.rebuild`.
            with_path: Pass also the path of the leaf to `fun`, see `leaves()`.

        Raises:
            TypeError: If another tree has a leaf, or children with another kind of keys, where the
                first one has a branch, or if the children to match have no order.
            ValueError: If two branches at the same position have a different number of children, or
                different keys.

        Examples:
            >>> TUPLE_TREE.map(lambda x, y: x + y)(((1, 2), 3), ((4, 5), 6))
            ((5, 7), 9)

            >>> TUPLE_TREE.map(str, rebuild=lambda _, items: items)(((1, 2), 3))
            [['1', '2'], '3']

            >>> TUPLE_TREE.map(lambda x, path: (x, path), with_path=True)(((1, 2), 3))
            (((1, (0, 0)), (2, (0, 1))), (3, (1,)))
        """
        if with_path:

            def map_with_path(tree: Any, *others: Any) -> Any:
                paths = iter([path for _, path in self.leaves(tree, with_path=True)])
                add_path = lambda *leaves: fun(*leaves, next(paths))  # noqa: E731 [lambda-assignment]
                return self.map(add_path, rebuild=rebuild)(tree, *others)

            return map_with_path

        branches, match = self.branches, self._matching_children

        def map_tree(tree: Any, *others: Any) -> Any:
            if (branch := branches[type(tree)]) is None or (
                children := branch.children(tree)
            ) is None:
                return fun(tree, *others)

            new_children: Any
            if others:
                matched = [match(tree, branch, children, other) for other in others]
                new_children = [map_tree(*args) for args in zip(children, *matched)]
            else:
                new_children = [map_tree(child) for child in children]

            if branch.keys is not None:
                new_children = dict(zip(branch.keys(tree), new_children))
            return (rebuild or branch.rebuild)(tree, new_children)

        return map_tree

    def _matching_children(
        self, tree: Any, branch: Branch, children: Sequence[Any], other: Any
    ) -> Sequence[Any]:
        """Return the children of `other` in the order of the children of `tree`."""
        other_branch = self.branches[type(other)]
        other_children = None if other_branch is None else other_branch.children(other)
        if other_branch is None or other_children is None:
            raise TypeError(f"Expected a tree like '{tree!r}', got the leaf '{other!r}'.")
        if not branch.ordered or (
            other_branch is not branch
            and ((branch.keys is None) != (other_branch.keys is None) or not other_branch.ordered)
        ):
            raise TypeError(f"Cannot match the children of '{tree!r}' and '{other!r}'.")
        if len(other_children) != len(children):
            raise ValueError(
                f"Expected trees with the same structure, got '{tree!r}' and '{other!r}'."
            )
        if branch.keys is None or other_branch.keys is None:
            return other_children
        by_key = dict(zip(other_branch.keys(other), other_children))
        try:
            return [by_key[key] for key in branch.keys(tree)]
        except KeyError as error:
            raise ValueError(
                f"Expected trees with the same keys, got '{tree!r}' and '{other!r}'."
            ) from error

    def fold(
        self,
        tree: Any,
        combine: Callable[[Any, Branch | None, list[_R]], _R],
        *,
        on_cycle: Callable[[int], _R] | None = None,
    ) -> _R:
        """
        Reduce a tree to one value, from the leaves to the root.

        The tree can have any depth. An object which appears more than once is only reduced once.

        Args:
            tree: The tree, which can also be a single leaf.
            combine: Return the result for an object from the object, its branch (`None` for
                a leaf) and the results for its children. The result must not depend on anything
                else, since it is used for all the positions of the object.
            on_cycle: Return the result for an object found inside of itself, from the number of
                levels between both positions.

        Raises:
            ValueError: If an object contains itself and there is no `on_cycle`.

        Examples:
            >>> def depth(obj, branch, results):
            ...     return 0 if branch is None else 1 + max(results, default=0)
            >>> TUPLE_TREE.fold(((1, (2,)), 3), depth)
            3
        """
        branches = self.branches
        done: dict[int, _R] = {}
        done_objects = []  # the `id()` of an object is only valid while the object is alive
        open_levels: dict[int, int] = {}
        # The result for an object is only valid at its position, and not added to `done`, while
        # it depends on an object above it which is still open. This is the level of that one.
        cycle_level: float = float("inf")

        results: list[_R] = []
        open_branches: list[tuple[Any, Branch, int]] = []
        close_branch = object()
        todo: list[Any] = [tree]
        while todo:
            obj = todo.pop()

            if obj is close_branch:
                obj, open_branch, n_children = open_branches.pop()
                start = len(results) - n_children
                result = combine(obj, open_branch, results[start:])
                results[start:] = [result]
                level = open_levels.pop(id(obj))
                if level <= cycle_level:
                    done[id(obj)] = result
                    done_objects.append(obj)
                    if level == cycle_level:
                        cycle_level = float("inf")
                continue

            key = id(obj)
            if key in done:
                results.append(done[key])
            elif key in open_levels:
                if on_cycle is None:
                    raise ValueError(f"An object of type '{type(obj).__name__}' contains itself.")
                level = open_levels[key]
                cycle_level = min(cycle_level, level)
                results.append(on_cycle(len(open_levels) - level))
            elif (branch := branches[type(obj)]) is None or (
                children := branch.children(obj)
            ) is None:
                result = done[key] = combine(obj, None, [])
                done_objects.append(obj)
                results.append(result)
            else:
                open_levels[key] = len(open_levels)
                open_branches.append((obj, branch, len(children)))
                todo.append(close_branch)
                todo += reversed(children)

        return results[0]


def fields_branch(cls: type, names: Iterable[str]) -> Branch:
    """Create the branch for a class whose children are the attributes with these names."""
    names = tuple(names)
    children: Callable[[Any], tuple] = (
        operator.attrgetter(*names)
        if len(names) > 1  # otherwise it does not return a tuple
        else lambda obj: tuple(getattr(obj, name) for name in names)
    )
    return Branch(children, rebuild=lambda _, fields: cls(**fields), keys=lambda _: names)


def _itself(obj: _T) -> _T:
    return obj


def _rebuild(obj: Any, items: Any) -> Any:
    return type(obj)(items)


def tuple_branch(cls: type) -> Branch:
    """Create the branch for a tuple class, which can be a named tuple."""
    create = getattr(cls, "_make", cls)  # named tuples
    return Branch(_itself, rebuild=lambda _, items: create(items))


#: Trees of nested tuples. Everything else is a leaf, also a `list`.
TUPLE_TREE: Final = TreeDefinition({tuple: Branch(_itself, rebuild=lambda _, items: tuple(items))})

#: Trees of nested Python collections. The keys of a mapping are not children.
CONTAINER_TREE: Final = TreeDefinition(
    {
        list: Branch(_itself, _rebuild),
        tuple: tuple_branch,
        str: LEAF,
        bytes: LEAF,
        collections.abc.Sequence: Branch(tuple, _rebuild),
        collections.abc.Set: Branch(tuple, _rebuild, ordered=False),
        collections.abc.Mapping: Branch(lambda m: tuple(m.values()), _rebuild, keys=_itself),
    }
)
