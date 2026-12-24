# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""A reference interpreter of GTIR that follows the semantics of its definition rule by rule.

It is meant to be compared with the text of the definition, and is slow: it computes one
element at a time. It shares no code with the backends or the passes. It runs well-typed
programs only, and asks `type_checker` for the types of values.
"""

from __future__ import annotations

import contextlib
import dataclasses
import functools
import itertools
import math
from collections.abc import Callable, Iterator as PyIterator, Mapping, Sequence
from typing import Any, Final, NoReturn

import numpy as np

from gt4py.next import common
from gt4py.next.iterator import builtins, ir
from gt4py.next.type_system import type_specifications as ts

from . import data, scalar_operations, type_checker
from .undefined import Undefined, implements


Bound = int | float  # an infinite bound is a `float`
# The ids are of the `elements` of a field, and of the field itself.
Reads = set[tuple[int, tuple[int, ...]]]
Accesses = set[tuple[int, tuple[int, ...], int]]


def _undefined(rule: str, message: str) -> NoReturn:
    raise Undefined(f"gtir-sem-{rule}", message)


# -- Positions and domains ----------------------------------------------------------


Position = Mapping[common.Dimension, int]


@dataclasses.dataclass(frozen=True)
class Offset:
    """An offset from the dimension `source` to `target`; `table` is `None` if Cartesian."""

    type_: type_checker.Offset
    table: np.ndarray | None = dataclasses.field(compare=False)

    @implements("gtir-sem-shift", "gtir-sem-shift-cartesian", "gtir-sem-shift-neighbor")
    def move(self, position: Position | None, index: int) -> Position | None:
        """The position after a shift, or `None` if it is invalid."""
        if position is None:
            return None
        source, target = self.type_.source, self.type_.target
        rest = {dim: i for dim, i in position.items() if dim != source}
        if self.table is None:
            return {**rest, target: position[source] + index}
        rows, neighbors = self.table.shape
        if not (0 <= position[source] < rows and 0 <= index < neighbors):
            _undefined("shift-neighbor", f"no entry ({position[source]}, {index}) in the table.")
        neighbor = int(self.table[position[source], index])
        return None if neighbor == data.NO_NEIGHBOR else {**rest, target: neighbor}


@dataclasses.dataclass(frozen=True)
class Range:
    dim: common.Dimension
    start: Bound
    stop: Bound


@dataclasses.dataclass(frozen=True)
class Domain:
    """A product of ranges."""

    ranges: tuple[Range, ...]

    @property
    def dims(self) -> tuple[common.Dimension, ...]:
        return tuple(r.dim for r in self.ranges)

    @implements("gtir-sem-domain")
    def __contains__(self, position: Position) -> bool:
        return all(r.start <= position[r.dim] < r.stop for r in self.ranges)

    @property
    def products(self) -> tuple[Domain, ...]:
        return (self,)

    @implements("gtir-sem-domain")
    def positions(self) -> list[Position]:
        if any(r.start < r.stop and math.isinf(r.stop - r.start) for r in self.ranges):
            _undefined("domain", "assignment on an unbounded domain.")
        # A range that ends before it starts is empty, also if a bound is infinite.
        indices = [
            range(int(r.start), int(r.stop)) if r.start < r.stop else () for r in self.ranges
        ]
        return [dict(zip(self.dims, p, strict=True)) for p in itertools.product(*indices)]


@dataclasses.dataclass(frozen=True)
class DomainUnion:
    """A union of products of ranges, all of them on the dimensions `dims`."""

    dims: tuple[common.Dimension, ...]
    products: tuple[Domain, ...]

    @implements("gtir-sem-domain-set")
    def __contains__(self, position: Position) -> bool:
        return any(position in product for product in self.products)

    def positions(self) -> list[Position]:
        found = [p for product in self.products for p in product.positions()]
        return [dict(key) for key in dict.fromkeys(tuple(p.items()) for p in found)]


def _extended(product: Domain, dims: tuple[common.Dimension, ...]) -> Domain:
    """The same condition on positions with more dimensions."""
    own = {r.dim: r for r in product.ranges}
    return Domain(tuple(own.get(dim, Range(dim, -math.inf, math.inf)) for dim in dims))


def _intersection(a: Domain, b: Domain) -> Domain:
    """The intersection of two products on the same dimensions."""
    return Domain(
        tuple(
            Range(r.dim, max(r.start, s.start), min(r.stop, s.stop))
            for r, s in zip(a.ranges, b.ranges, strict=True)
        )
    )


def _complement(domain: Domain | DomainUnion) -> list[Domain]:
    """Products whose union is the set of the positions that are not in `domain`."""
    rest = [_extended(Domain(()), domain.dims)]
    for product in domain.products:
        outside = [
            _extended(Domain((part,)), domain.dims)
            for r in product.ranges
            for part in (Range(r.dim, -math.inf, r.start), Range(r.dim, r.stop, math.inf))
            if part.start != part.stop  # `r` is unbounded on this side
        ]
        rest = [_intersection(a, b) for a in rest for b in outside]
    return rest


# -- Lists ----------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class List:
    """One entry for each neighbor index, which is `MISSING` if there is no such neighbor."""

    entries: tuple[Any, ...]


@dataclasses.dataclass(frozen=True)
class ConstantList:
    """A list with the same entry for each index."""

    value: Any


MISSING: Final = object()


# -- Demand -----------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Part:
    """A product of ranges at which a field is needed.

    Attributes:
        ranges: The range of each dimension.
        empty: Whether there is no position in the product that the demand comes from.
        used: Whether a result depends on the elements, as far as the text says.
    """

    ranges: Mapping[common.Dimension, tuple[Bound, Bound]]
    empty: bool = False
    used: bool = True

    def __post_init__(self) -> None:
        if any(stop <= start for start, stop in self.ranges.values()):
            object.__setattr__(self, "empty", True)

    @classmethod
    def of(cls, product: Domain) -> Part:
        return cls({r.dim: (r.start, r.stop) for r in product.ranges})

    def _with(self, ranges: Mapping[common.Dimension, tuple[Bound, Bound]]) -> Part:
        return dataclasses.replace(self, ranges=ranges)

    def restricted(self, dims: Sequence[common.Dimension]) -> Part:
        return self._with({dim: self.ranges[dim] for dim in dims})

    def intersected(self, product: Domain) -> Part:
        dims = tuple(self.ranges)
        own = Domain(tuple(Range(dim, *range_) for dim, range_ in self.ranges.items()))
        return self._with(Part.of(_intersection(own, _extended(product, dims))).ranges)

    def unused(self) -> Part:
        return dataclasses.replace(self, used=False)

    @implements("gtir-sem-demand")
    def shifted(self, offset: Offset, index: int | None) -> Part:
        """The part after a shift. Nothing is known for a neighbor or an unknown index."""
        source, target = self.ranges[offset.type_.source], offset.type_.target
        rest = {dim: r for dim, r in self.ranges.items() if dim != offset.type_.source}
        if offset.table is None and index is not None:
            return self._with({**rest, target: (source[0] + index, source[1] + index)})
        return self._with({**rest, target: (-math.inf, math.inf)})


def _leaves(value: Any) -> PyIterator[Any]:
    if isinstance(value, tuple):
        for element in value:
            yield from _leaves(element)
    else:
        yield value


def _demand(value: Any, part: Part) -> None:
    """Demand a part of each field in a tuple. A field needs only its own dimensions."""
    for leaf in _leaves(value):
        if isinstance(leaf, Field):
            leaf.demand(part.restricted([d for d in leaf.type_.dims if not _is_local(d)]))


# -- Fields -------------------------------------------------------------------------


def _bound(value: Any) -> Bound:
    return value if scalar_operations.is_infinite_bound(value) else int(value)


class _Reads:
    """Records the elements of parameters and temporaries that a computation reads."""

    def __init__(self) -> None:
        self.current: Reads = set()
        self.statement: Accesses = set()

    def add(self, field: StoredField, key: tuple[int, ...]) -> None:
        self.current.add((id(field.elements), key))
        self.statement.add((id(field.elements), key, id(field)))

    @contextlib.contextmanager
    def record(self) -> PyIterator[Reads]:
        outer, self.current = self.current, set()
        try:
            yield self.current
        finally:
            self.current, inner = outer, self.current
            self.current |= inner


@dataclasses.dataclass(eq=False)
class Field:
    """A partial function from positions to elements.

    Attributes:
        type_: The type of the field.
        domain: Where it can be defined; `None` if there is no limit.
    """

    type_: ts.FieldType
    domain: Domain | None

    @implements("gtir-sem-field", "gtir-sem-as-fieldop-argument")
    def at(self, position: Position) -> Any:
        """The element at a position, which can have more dimensions than the field."""
        own = {dim: position[dim] for dim in self.type_.dims}
        if self.domain is not None and own not in self.domain:
            _undefined("field", f"a field on {self.domain} is read at {own}.")
        return self.element(own)

    def element(self, position: Position) -> Any:
        raise NotImplementedError

    def demand(self, part: Part) -> None:
        """Take note that a statement needs a part of the field, before it reads any element."""


@dataclasses.dataclass(eq=False)
class StoredField(Field):
    """A parameter or a temporary. Parameters that share memory have the same `elements`."""

    elements: dict[tuple[int, ...], np.generic]
    reads: _Reads

    def key(self, position: Position) -> tuple[int, ...]:
        return tuple(position[dim] for dim in self.type_.dims)

    @implements("gtir-sem-temporary")
    def element(self, position: Position) -> Any:
        key = self.key(position)
        self.reads.add(self, key)
        if key not in self.elements:
            _undefined("temporary", f"the element at {position} is read before it is assigned.")
        return self.elements[key]


class _SharedMemory:
    """Checks the accesses to memory that several parameters share.

    Attributes:
        memory: The ids of the `elements` that are shared.
    """

    def __init__(self) -> None:
        self.memory: set[int] = set()
        self._accessed: dict[tuple[int, tuple[int, ...]], set[int]] = {}
        self._assigned: dict[tuple[int, tuple[int, ...]], set[int]] = {}

    @implements("gtir-sem-program")
    def check(self, reads: Accesses, writes: Accesses) -> None:
        """Compare the accesses of a statement with each other and with the ones before it."""
        reads = {access for access in reads if access[0] in self.memory}
        writes = {access for access in writes if access[0] in self.memory}
        targets: dict[tuple[int, tuple[int, ...]], set[int]] = {}
        for memory, key, field in writes:
            targets.setdefault((memory, key), set()).add(field)
        conflicts = [
            *(self._assigned.get((memory, key), set()) - {field} for memory, key, field in reads),
            *(self._accessed.get((memory, key), set()) - {field} for memory, key, field in writes),
            *(fields for fields in targets.values() if len(fields) > 1),
        ]
        if any(conflicts):
            _undefined("program", "assignment to memory that two parameters share.")
        for memory, key, field in reads | writes:
            self._accessed.setdefault((memory, key), set()).add(field)
        for memory, key, field in writes:
            self._assigned.setdefault((memory, key), set()).add(field)


@dataclasses.dataclass(eq=False)
class ComputedField(Field):
    """A field that is given by its elements, and by what it needs of other fields."""

    compute: Callable[[Position], Any]
    needs: Callable[[Part], None]

    def element(self, position: Position) -> Any:
        return self.compute(position)

    def demand(self, part: Part) -> None:
        self.needs(part)


# -- Iterators ------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Iterator:
    """A position in the value `data`: a field, a scalar, or a tuple of them."""

    data: Any
    position: Position | None

    @implements("gtir-sem-shift")
    def shift(self, offset: Offset, index: int) -> Iterator:
        return Iterator(self.data, offset.move(self.position, index))

    @implements("gtir-sem-can-deref")
    def can_deref(self) -> np.bool_:
        return np.bool_(self.position is not None)

    @implements("gtir-sem-deref")
    def deref(self) -> Any:
        position = self.position
        if position is None:
            _undefined("deref", "the position is invalid.")

        def element(value: Any) -> Any:
            if isinstance(value, tuple):
                return tuple(map(element, value))
            return value.at(position) if isinstance(value, Field) else value

        return element(self.data)


@dataclasses.dataclass(frozen=True)
class LiftedIterator:
    """The iterator `lift(stencil)(*args)`."""

    stencil: Callable[..., Any]
    args: tuple[Any, ...]

    @implements("gtir-sem-lift")
    def shift(self, offset: Offset, index: int) -> LiftedIterator:
        return LiftedIterator(self.stencil, tuple(arg.shift(offset, index) for arg in self.args))

    @implements("gtir-sem-lift")
    def can_deref(self) -> np.bool_:
        return np.bool_(all(arg.can_deref() for arg in self.args))

    @implements("gtir-sem-lift")
    def deref(self) -> Any:
        if not self.can_deref():
            _undefined("lift", "the position of an argument is invalid.")
        return self.stencil(*self.args)


# -- Functions ------------------------------------------------------------------------


@dataclasses.dataclass(frozen=True, eq=False)
class Closure:
    """A lambda or function definition with the values of the names around it."""

    node: ir.Lambda | ir.FunctionDefinition
    env: Mapping[str, Any]


@dataclasses.dataclass(frozen=True)
class Builtin:
    name: str


@dataclasses.dataclass(frozen=True, eq=False)
class Applied:
    """A builtin applied to its first arguments, such as `shift(o, i)`."""

    name: str
    args: tuple[Any, ...]


#: Builtins that give a function when applied.
_HIGHER_ORDER: Final = frozenset(
    {"shift", "lift", "as_fieldop", "map_tuple", "tree_map_tuple", "map_list", "reduce", "scan"}
)
#: The comparison with the operands exchanged.
_MIRRORED: Final = {
    "less": "greater",
    "less_equal": "greater_equal",
    "greater": "less",
    "greater_equal": "less_equal",
    "eq": "eq",
    "not_eq": "not_eq",
}


def _is_local(dim: common.Dimension) -> bool:
    return dim.kind == common.DimensionKind.LOCAL


@dataclasses.dataclass(frozen=True)
class _Interpreter:
    offsets: type_checker.Offsets
    tables: Mapping[str, np.ndarray]
    reads: _Reads = dataclasses.field(default_factory=_Reads)
    shared: _SharedMemory = dataclasses.field(default_factory=_SharedMemory)
    elaborated: bool = False

    # -- Types of values

    def type_of(self, value: Any) -> Any:
        """The type of a value that is not an iterator, in the terms of `type_checker`."""
        checker = type_checker.Checker(self.offsets)
        match value:
            case np.generic():
                return ts.ScalarType(kind=ts.ScalarKind[value.dtype.name.upper()])
            case tuple() if value and all(isinstance(v, common.Dimension) for v in value):
                return tuple(map(self.type_of, value))
            case tuple():
                return ts.TupleType(types=[self.type_of(v) for v in value])
            case Field():
                return value.type_
            case common.Dimension():
                return type_checker.Dimension(value)
            case Range():
                return type_checker.Range(value.dim)
            case Domain() | DomainUnion():
                return type_checker.Domain(value.dims)
            case Offset():
                return value.type_
            case Closure():
                env = {name: self.type_of(v) for name, v in value.env.items()}
                return checker.function(value.node, env)
            case Builtin():
                return checker.expr(ir.SymRef(id=value.name), {})
            case Applied():
                fun = checker.expr(ir.SymRef(id=value.name), {})
                return fun.apply(*map(self.type_of, value.args))
        raise NotImplementedError(f"Type of '{value}'.")

    # -- Expressions

    @implements("gtir-sem-name")
    def expr(self, node: ir.Expr, env: Mapping[str, Any]) -> Any:
        match node:
            case ir.Literal():
                return scalar_operations.literal(node.value, data.dtype_of(node.type))
            case ir.InfinityLiteral():
                return -math.inf if node == ir.InfinityLiteral.NEGATIVE else math.inf
            case ir.AxisLiteral():
                return common.Dimension(node.value, kind=node.kind)
            case ir.CartesianOffset() | ir.OffsetLiteral():
                type_ = type_checker.Checker(self.offsets).expr(node, {})
                table = self.tables[node.value] if isinstance(node, ir.OffsetLiteral) else None
                return Offset(type_, table)
            case ir.SymRef():
                if node.id in env:
                    return env[node.id]
                if node.id in builtins.TYPE_BUILTINS:
                    return np.dtype(node.id)
                return Builtin(node.id)
            case ir.Lambda():
                return Closure(node, env)
            case ir.FunCall():
                fun = self.expr(node.fun, env)
                if fun == Builtin("if_"):
                    return self.if_(node, env)
                return self.call(fun, tuple(self.expr(arg, env) for arg in node.args))
        raise NotImplementedError(f"No rule for '{type(node).__name__}'.")

    @implements("gtir-sem-if")
    def if_(self, node: ir.FunCall, env: Mapping[str, Any]) -> Any:
        cond, first, second = node.args
        selected, other = (first, second) if self.expr(cond, env) else (second, first)
        value = self.expr(selected, env)
        if any(isinstance(leaf, Field) for leaf in _leaves(value)):
            names = {str(ref.id) for ref in cond.walk_values().if_isinstance(ir.SymRef)}
            with contextlib.suppress(Undefined):
                return self._with_demand(
                    value, self.expr(other, env), used=not names.isdisjoint(env)
                )
        return value

    @implements("gtir-sem-demand")
    def _with_demand(self, selected: Any, other: Any, *, used: bool) -> Any:
        """The selected branch, which needs what the other branch needs too."""
        if isinstance(selected, tuple):
            pairs = zip(selected, other, strict=True)
            return tuple(self._with_demand(a, b, used=used) for a, b in pairs)
        if not isinstance(selected, Field):
            return selected

        def needs(part: Part) -> None:
            _demand(selected, part)
            _demand(other, part if used else part.unused())

        return ComputedField(selected.type_, selected.domain, selected.at, needs)

    @implements("gtir-sem-call", "gtir-sem-strict")
    def call(self, fun: Any, args: tuple[Any, ...]) -> Any:
        """Apply a function to values. No value is `⊥`, because that is an exception."""
        match fun:
            case Closure():
                names = [str(param.id) for param in fun.node.params]
                return self.expr(fun.node.expr, {**fun.env, **dict(zip(names, args, strict=True))})
            case Builtin(name) if name in _HIGHER_ORDER:
                return Applied(name, args)
            case Builtin(name) if name in scalar_operations.OPERATIONS:
                if any(isinstance(arg, common.Dimension | Domain | DomainUnion) for arg in args):
                    return self.domain_set(name, *args)
                if any(map(scalar_operations.is_infinite_bound, args)):
                    return scalar_operations.with_infinity(name, *args)
                with np.errstate(all="ignore"):
                    return scalar_operations.OPERATIONS[name](*args)
            case Builtin("if_"):  # applied by `map_list` to entries, which have values already
                return args[1] if args[0] else args[2]
            case Builtin(name):
                return getattr(self, name)(*args)
            case Applied(name):
                return getattr(self, f"apply_{name}")(fun.args, args)
        raise NotImplementedError(f"Call of '{fun}'.")

    def cast_(self, value: np.generic, dtype: np.dtype) -> np.generic:
        with np.errstate(all="ignore"):
            return scalar_operations.cast(value, dtype)

    # -- Tuples

    @implements("gtir-sem-tuple")
    def make_tuple(self, *elements: Any) -> tuple[Any, ...]:
        return elements

    @implements("gtir-sem-tuple")
    def tuple_get(self, index: np.generic, value: tuple[Any, ...]) -> Any:
        return value[int(index)]

    @implements("gtir-sem-map-tuple")
    def apply_map_tuple(self, fun: tuple[Any], args: tuple[Any]) -> tuple[Any, ...]:
        return tuple(self.call(fun[0], (element,)) for element in args[0])

    @implements("gtir-sem-map-tuple")
    def apply_tree_map_tuple(self, fun: tuple[Any], args: tuple[Any]) -> Any:
        (value,) = args
        if isinstance(value, tuple):
            return tuple(self.apply_tree_map_tuple(fun, (element,)) for element in value)
        return self.call(fun[0], args)

    # -- Domains

    def named_range(self, dim: common.Dimension, start: Any, stop: Any) -> Range:
        return Range(dim, _bound(start), _bound(stop))

    def cartesian_domain(self, *ranges: Range) -> Domain:
        return Domain(ranges)

    def unstructured_domain(self, *ranges: Range) -> Domain:
        return Domain(ranges)

    @implements("gtir-sem-domain-range")
    def get_domain_range(self, field: Field, dim: common.Dimension) -> tuple[Any, Any]:
        if field.domain is None:
            _undefined("domain-range", "the field has no domain.")
        (range_,) = (r for r in field.domain.ranges if r.dim == dim)
        if math.isinf(range_.start) or math.isinf(range_.stop):
            _undefined("domain-range", "the range is not bounded.")
        return (np.int32(range_.start), np.int32(range_.stop))

    @implements("gtir-sem-domain-set")
    def domain_set(self, name: str, a: Any, b: Any) -> Domain | DomainUnion:
        """A comparison between a dimension and a number, or `and_` or `or_` of two domains."""
        if isinstance(b, common.Dimension):
            return self.domain_set(_MIRRORED[name], b, a)
        if isinstance(a, common.Dimension):
            n = _bound(b)
            below, above = (a, -math.inf, n), (a, n + 1, math.inf)
            products = {
                "less": [below],
                "less_equal": [(a, -math.inf, n + 1)],
                "greater": [above],
                "greater_equal": [(a, n, math.inf)],
                "eq": [(a, n, n + 1)],
                "not_eq": [below, above],
            }[name]
            return DomainUnion((a,), tuple(Domain((Range(*range_),)) for range_ in products))
        dims = tuple(common.promote_dims(a.dims, b.dims))
        first, second = ([_extended(p, dims) for p in d.products] for d in (a, b))
        if name == "or_":
            return DomainUnion(dims, (*first, *second))
        return DomainUnion(dims, tuple(_intersection(p, q) for p in first for q in second))

    # -- Iterators

    @implements("gtir-sem-shift")
    def apply_shift(self, offsets: tuple[Any, ...], args: tuple[Iterator]) -> Iterator:
        (it,) = args
        for offset, index in zip(offsets[::2], offsets[1::2], strict=True):
            it = it.shift(offset, int(index))
        return it

    def deref(self, it: Iterator) -> Any:
        return it.deref()

    def can_deref(self, it: Iterator) -> np.bool_:
        return it.can_deref()

    @implements("gtir-sem-lift")
    def apply_lift(self, fun: tuple[Any], args: tuple[Any, ...]) -> LiftedIterator:
        return LiftedIterator(lambda *its: self.call(fun[0], its), args)

    # -- Lists

    @implements("gtir-sem-neighbors")
    def neighbors(self, offset: Offset, it: Any) -> List:
        assert offset.table is not None
        shifted = [it.shift(offset, i) for i in range(offset.table.shape[1])]
        return List(tuple(s.deref() if s.can_deref() else MISSING for s in shifted))

    @implements("gtir-sem-list")
    def make_const_list(self, value: Any) -> ConstantList:
        return ConstantList(value)

    @implements("gtir-sem-list")
    def list_get(self, index: np.generic, list_: List | ConstantList) -> Any:
        if isinstance(list_, ConstantList):
            return list_.value
        i = int(index)
        if not 0 <= i < len(list_.entries) or list_.entries[i] is MISSING:
            _undefined("list", f"the list has no entry {i}.")
        return list_.entries[i]

    def _rows(self, rule: str, lists: tuple[List | ConstantList, ...]) -> list[Any]:
        """The entries of the lists at each index, or `MISSING`."""
        entries = [list_.entries for list_ in lists if isinstance(list_, List)]
        if not entries:
            _undefined(rule, "all lists are constant.")
        rows = []
        for i in range(len(entries[0])):
            missing = {e[i] is MISSING for e in entries}
            if len(missing) > 1:
                _undefined(rule, f"only some of the lists have an entry {i}.")
            if True in missing:
                rows.append(MISSING)
            else:
                rows.append(tuple(self.list_get(np.int32(i), list_) for list_ in lists))
        return rows

    @implements("gtir-sem-map-list")
    def apply_map_list(self, fun: tuple[Any], lists: tuple[Any, ...]) -> List:
        rows = self._rows("map-list", lists)
        return List(tuple(MISSING if row is MISSING else self.call(fun[0], row) for row in rows))

    @implements("gtir-sem-reduce")
    def apply_reduce(self, fun: tuple[Any, Any], lists: tuple[Any, ...]) -> Any:
        function, state = fun
        for row in self._rows("reduce", lists):
            if row is not MISSING:
                state = self.call(function, (state, *row))
        return state

    # -- Fields

    @implements("gtir-sem-list-field")
    def _with_lists(self, value: Any) -> Any:
        """An argument of `as_fieldop` with a list instead of each local dimension."""
        if isinstance(value, tuple):
            return tuple(map(self._with_lists, value))
        if not (isinstance(value, Field) and any(map(_is_local, value.type_.dims))):
            return value
        (local,) = filter(_is_local, value.type_.dims)
        dims = [dim for dim in value.type_.dims if dim != local]
        (name,) = (n for n, type_ in self.offsets.items() if type_.neighbor_dim == local)
        table, source = self.tables[name], self.offsets[name].source_dim

        def entries(position: Position) -> List:
            def entry(i: int) -> Any:
                if source in position and table[position[source], i] == data.NO_NEIGHBOR:
                    return MISSING
                return value.at({**position, local: i})

            return List(tuple(map(entry, range(table.shape[1]))))

        type_ = ts.FieldType(
            dims=dims, dtype=ts.ListType(element_type=value.type_.dtype, offset_type=local)
        )
        return ComputedField(type_, None, entries, lambda part: _demand(value, part))

    @implements("gtir-sem-as-fieldop", "gtir-sem-as-fieldop-no-domain")
    def apply_as_fieldop(self, fun: tuple[Any, ...], args: tuple[Any, ...]) -> Any:
        stencil, domain = fun if len(fun) == 2 else (*fun, None)
        type_ = self.type_of(Applied("as_fieldop", fun)).apply(*map(self.type_of, args))
        args = tuple(map(self._with_lists, args))
        is_scan = isinstance(stencil, Applied) and stencil.name == "scan"
        application = (_Scan if is_scan else _Application)(self, stencil, domain, args)

        def fields(type_: Any, element: Callable[[Position], Any]) -> Any:
            """A tuple of fields for a stencil that gives a tuple."""
            if isinstance(type_, ts.TupleType):
                return tuple(
                    fields(t, lambda p, i=i: element(p)[i]) for i, t in enumerate(type_.types)
                )
            return ComputedField(type_, domain, element, application.demand)

        return fields(type_, application.at)

    @implements("gtir-sem-broadcast")
    def broadcast(self, value: Any, dims: tuple[common.Dimension, ...]) -> Field:
        dtype = value.type_.dtype if isinstance(value, Field) else self.type_of(value)
        type_ = ts.FieldType(dims=[*dims], dtype=dtype)
        return ComputedField(
            type_, None, lambda p: _element(value, p), lambda part: _demand(value, part)
        )

    @implements("gtir-sem-index")
    def index(self, dim: common.Dimension) -> Field:
        type_ = ts.FieldType(dims=[dim], dtype=ts.ScalarType(kind=ts.ScalarKind.INT32))
        return ComputedField(type_, None, lambda p: np.int32(p[dim]), lambda part: None)

    @implements("gtir-sem-concat-where")
    def concat_where(self, domain: Domain | DomainUnion, a: Any, b: Any) -> Any:
        fun = type_checker.Checker(self.offsets).expr(ir.SymRef(id="concat_where"), {})
        outside = _complement(domain)

        def field(type_: Any, a: Any, b: Any) -> Any:
            if isinstance(type_, ts.TupleType):
                return tuple(map(field, type_.types, a, b))

            def needs(part: Part) -> None:
                for product in domain.products:
                    _demand(a, part.intersected(product))
                for product in outside:
                    _demand(b, part.intersected(product))

            return ComputedField(type_, None, lambda p: _element(a if p in domain else b, p), needs)

        return field(fun.apply(*map(self.type_of, (domain, a, b))), a, b)

    # -- Statements

    @implements("gtir-sem-program", "gtir-sem-if-stmt")
    def statements(self, body: Sequence[ir.Stmt], env: Mapping[str, Any]) -> None:
        for stmt in body:
            if isinstance(stmt, ir.IfStmt):
                branch = stmt.true_branch if self.expr(stmt.cond, env) else stmt.false_branch
                self.statements(branch, env)
            else:
                assert isinstance(stmt, ir.SetAt)
                self.set_at(stmt, env)

    @implements(
        "gtir-sem-set-at", "gtir-sem-set-at-tuple", "gtir-sem-set-at-overlap", "gtir-sem-demand"
    )
    def set_at(self, stmt: ir.SetAt, env: Mapping[str, Any]) -> None:
        parts = list(
            _parts(
                self.expr(stmt.target, env), self.expr(stmt.domain, env), self.expr(stmt.expr, env)
            )
        )
        self.reads.statement = set()
        for _, domain, value in parts:
            for product in domain.products:
                _demand(value, Part.of(product))
        writes = {
            (id(target.elements), target.key(position))
            for target, domain, _ in parts
            for position in domain.positions()
        }
        # All values are computed before the first one is written.
        assignments = []
        for target, domain, value in parts:
            for position in domain.positions():
                assert target.domain is not None
                if position not in target.domain:
                    _undefined("set-at", f"assignment to {position}, outside {target.domain}.")
                with self.reads.record() as reads:
                    element = value.at(position)
                if scalar_operations.is_infinite_bound(element):
                    raise Undefined("gtir-scalar-infinity", "assignment of an infinity.")
                own = target.key(position)
                if any(read in writes and read[1] != own for read in reads):
                    _undefined(
                        "set-at-overlap",
                        f"the value for {position} depends on another assigned element.",
                    )
                assignments.append((target, own, element))
        self.shared.check(
            self.reads.statement,
            {(id(target.elements), key, id(target)) for target, key, _ in assignments},
        )
        for target, key, element in assignments:
            target.elements[key] = element

    @implements("gtir-sem-program", "gtir-sem-temporary")
    def program(self, program: ir.Program, params: Mapping[str, Any]) -> None:
        env: dict[str, Any] = dict(params)
        for definition in program.function_definitions:
            env[str(definition.id)] = Closure(definition, dict(env))
        for temporary in program.declarations:
            domain = self.expr(temporary.domain, env)
            env[str(temporary.id)] = _map_type(
                lambda dtype: StoredField(  # noqa: B023 [function-uses-loop-variable]
                    ts.FieldType(dims=[*domain.dims], dtype=dtype), domain, {}, self.reads
                ),
                temporary.dtype,
            )
        self.statements(program.body, env)

    # -- Data

    def store(self, value: data.Data, *, assigned: bool) -> Any:
        """The value of a parameter; one that is not `assigned` has no elements yet."""
        if isinstance(value, tuple):
            return tuple(self.store(v, assigned=assigned) for v in value)
        if not isinstance(value, data.FieldData):
            return value
        shape = value.values.shape
        ranges = [
            Range(dim, start, start + size)
            for dim, start, size in zip(value.dims, value.start, shape, strict=True)
        ]
        elements = {
            tuple(int(s + i) for s, i in zip(value.start, index, strict=True)): value.values[index]
            for index in np.ndindex(shape)
        }
        dtype = ts.ScalarType(kind=ts.ScalarKind[value.values.dtype.name.upper()])
        type_ = ts.FieldType(dims=[*value.dims], dtype=dtype)
        return StoredField(type_, Domain(tuple(ranges)), elements if assigned else {}, self.reads)


# -- Field operators --------------------------------------------------------------------


def _element(value: Any, position: Position) -> Any:
    return value.at(position) if isinstance(value, Field) else value


@dataclasses.dataclass(eq=False)
class _Application:
    """The application of a stencil to fields.

    Attributes:
        parts: What the current statement needs of the result.
    """

    interpreter: _Interpreter
    stencil: Any
    domain: Domain | DomainUnion | None
    args: tuple[Any, ...]
    parts: list[Part] = dataclasses.field(default_factory=list)
    known: dict[tuple[int, ...], Any] = dataclasses.field(default_factory=dict)

    @functools.cached_property
    def accesses(self) -> set[Access]:
        return _Tracer.accesses(self.interpreter, self.stencil, len(self.args))

    @implements("gtir-sem-demand")
    def demand(self, part: Part) -> None:
        if part in self.parts:
            return
        self.parts.append(part)
        for access in self.accesses:
            moved = part if access.used else part.unused()
            for offset, index in access.shifts:
                moved = moved.shifted(offset, index)
            arg = self.args[access.arg]
            for i in access.path:
                arg = arg[i]
            _demand(arg, moved)

    def iterators(self, position: Position) -> tuple[Iterator, ...]:
        return tuple(Iterator(arg, position) for arg in self.args)

    @implements("gtir-sem-as-fieldop")
    def at(self, position: Position) -> Any:
        reads = self.interpreter.reads
        key = tuple(position.values())
        if key not in self.known:
            with reads.record() as own:
                value = self.interpreter.call(self.stencil, self.iterators(position))
            self.known[key] = (value, own)
        value, own = self.known[key]
        reads.current |= own
        return value


class _Scan(_Application):
    """The application of a `scan`."""

    @functools.cached_property
    def first(self) -> int:
        """The level at which every column starts."""
        _, forward, _, axis = self.stencil.args

        def first(part: Part) -> Bound:
            start, stop = part.ranges[axis]
            return start if forward else 1 - stop  # the first level is the smallest number

        if self.interpreter.elaborated and self.domain is not None:
            (domain,) = self.domain.products
            (start, stop) = next((r.start, r.stop) for r in domain.ranges if r.dim == axis)
            return int(start) if forward else int(stop) - 1
        start = min((first(part) for part in self.parts if not part.empty), default=math.inf)
        if math.isinf(start):
            _undefined("scan-start", "the text of the program does not say which levels are read.")
        if any(first(part) < start for part in self.parts):
            _undefined("scan-start", "a part without positions starts before the first level.")
        used = [first(part) for part in self.parts if part.used and not part.empty]
        if used and min(used) != start:
            _undefined("scan-start", "only a value that is not used needs the first level.")
        if self.domain is not None:
            if len(self.domain.products) != 1:
                _undefined("scan-start", "the domain is not a product of ranges.")
            if first(Part.of(self.domain.products[0])) != start:
                _undefined("scan-start", "the domain does not start at the first level read.")
        return int(start) if forward else -int(start)

    @implements("gtir-sem-scan", "gtir-sem-scan-start", "gtir-sem-set-at-overlap")
    def at(self, position: Position) -> Any:
        function, forward, init, axis = self.stencil.args
        interpreter, step = self.interpreter, 1 if forward else -1
        column = self.known.setdefault(tuple(i for d, i in position.items() if d != axis), [])
        count = (position[axis] - self.first) * step
        if count < 0:
            _undefined("scan-start", "a level before the first one is read.")
        while len(column) <= count:
            level = {**position, axis: self.first + len(column) * step}
            state = column[-1][0] if column else init
            with interpreter.reads.record() as own:
                state = interpreter.call(function, (state, *self.iterators(level)))
            column.append((state, own))
        value, own = column[count]
        # What the state depends on does not count as read at this position.
        interpreter.reads.current |= own
        return value


# -- Accesses of a stencil ----------------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Access:
    """A place where a stencil can read an argument.

    Attributes:
        arg: The index of the argument.
        shifts: The offsets and indices of the shifts before it. The index is `None` if it
            is not constant.
        path: The element of a tuple that is taken from an argument, as a list of indices.
        used: Whether the result of the stencil depends on what is read.
    """

    arg: int
    shifts: tuple[tuple[Offset, int | None], ...] = ()
    path: tuple[int, ...] = ()
    used: bool = True


@dataclasses.dataclass(frozen=True)
class _Unknown:
    """A value that is not constant. A list is represented by one of its entries.

    Attributes:
        reads: The accesses that it depends on.
        source: The access that gives this value, if there is nothing else in it.
    """

    reads: frozenset[Access] = frozenset()
    source: Access | None = None


@dataclasses.dataclass(frozen=True)
class _OneOf:
    """One of several iterators, and what the choice depends on."""

    iterators: tuple[Any, ...]
    reads: frozenset[Access]


def _is_iterator(value: Any) -> bool:
    return isinstance(value, (Access, LiftedIterator, _OneOf))


def _reads(*values: Any) -> frozenset[Access]:
    """The accesses that values depend on."""
    leaves = (leaf for value in values for leaf in _leaves(value))
    return frozenset().union(*(leaf.reads for leaf in leaves if isinstance(leaf, _Unknown)))


def _is_constant(value: Any) -> bool:
    return not isinstance(value, _Unknown) and not _is_iterator(value)


@dataclasses.dataclass(frozen=True)
class _Tracer(_Interpreter):
    """Finds the accesses in the text of a stencil, for unknown values of the arguments.

    The value of an expression is itself if it is constant, a tuple, or an `_Unknown`.
    """

    found: set[Access] = dataclasses.field(default_factory=set)

    @classmethod
    @implements("gtir-sem-demand")
    def accesses(cls, interpreter: _Interpreter, stencil: Any, arity: int) -> set[Access]:
        """All accesses in the text, and for the used ones what they take from the arguments."""
        tracer = cls(interpreter.offsets, interpreter.tables)
        args: tuple[Any, ...] = tuple(map(Access, range(arity)))
        if isinstance(stencil, Applied) and stencil.name == "scan":
            step, _, init, _ = stencil.args
            result = tracer._fold(step, init, args)
        else:
            result = tracer.call(stencil, args)
        return {dataclasses.replace(a, used=False) for a in tracer.found} | _reads(result)

    def if_(self, node: ir.FunCall, env: Mapping[str, Any]) -> Any:
        return self._select(*(self.expr(arg, env) for arg in node.args))

    def _select(self, cond: Any, a: Any, b: Any) -> Any:
        if _is_constant(cond):
            return a if cond else b
        return self._either(a, b, _reads(cond))

    def _either(self, a: Any, b: Any, reads: frozenset[Access] = frozenset()) -> Any:
        if isinstance(a, tuple) and isinstance(b, tuple):
            return tuple(self._either(x, y, reads) for x, y in zip(a, b, strict=True))
        if _is_iterator(a):
            return _OneOf((a, b), reads)
        return _Unknown(reads | _reads(a, b))

    def _fold(self, function: Any, init: Any, args: tuple[Any, ...]) -> Any:
        """The state after any number of steps."""
        state, before = self._either(init, init), None
        while state != before:
            before, state = state, self._either(state, self.call(function, (state, *args)))
        return state

    def call(self, fun: Any, args: tuple[Any, ...]) -> Any:
        match fun:
            case Builtin("deref"):
                return self._deref(*args)
            case Builtin("neighbors"):
                return self._deref(self._shift(args[1], args[0], None))
            case Builtin("make_tuple"):
                return args
            case Builtin("make_const_list"):
                return args[0]
            case Builtin("tuple_get"):
                return self._element(*args)
            case Builtin("if_"):
                return self._select(*args)
            case Builtin("can_deref"):
                return _Unknown()
            case Builtin(name) if name not in _HIGHER_ORDER:
                if name != "list_get" and all(map(_is_constant, args)):
                    with contextlib.suppress(Undefined):
                        return super().call(fun, args)
                return _Unknown(_reads(*args))
            case Applied("map_tuple" | "tree_map_tuple") if not isinstance(args[0], tuple):
                return _Unknown(_reads(self.call(fun.args[0], args)))
            case Applied("map_list"):
                return self.call(fun.args[0], args)
            case Applied("reduce"):
                return self._fold(*fun.args, args)
            case Applied("shift"):
                (it,) = args
                for offset, index in zip(fun.args[::2], fun.args[1::2], strict=True):
                    it = self._shift(it, offset, int(index) if _is_constant(index) else None)
                return it
        return super().call(fun, args)

    def _element(self, index: np.generic, value: Any) -> Any:
        if isinstance(value, tuple):
            return value[int(index)]
        if value.source is None:
            return value
        access = dataclasses.replace(value.source, path=(*value.source.path, int(index)))
        return _Unknown(frozenset({access}), access)

    def _shift(self, it: Any, offset: Offset, index: int | None) -> Any:
        if isinstance(it, Access):
            return dataclasses.replace(it, shifts=(*it.shifts, (offset, index)))
        if isinstance(it, _OneOf):
            its = tuple(self._shift(i, offset, index) for i in it.iterators)
            return dataclasses.replace(it, iterators=its)
        return LiftedIterator(it.stencil, tuple(self._shift(i, offset, index) for i in it.args))

    def _deref(self, it: Any) -> Any:
        if isinstance(it, Access):
            self.found.add(it)
            return _Unknown(frozenset({it}), it)
        if isinstance(it, _OneOf):
            return functools.reduce(
                lambda a, b: self._either(a, b, it.reads), map(self._deref, it.iterators)
            )
        return it.stencil(*it.args)


# -- Running a program ------------------------------------------------------------------


def _map_type(fun: Callable[[Any], Any], type_: Any) -> Any:
    if isinstance(type_, ts.TupleType):
        return tuple(_map_type(fun, t) for t in type_.types)
    return fun(type_)


def _alias(value: Any) -> Any:
    """The same memory as another parameter."""
    if isinstance(value, tuple):
        return tuple(map(_alias, value))
    return dataclasses.replace(value) if isinstance(value, StoredField) else value


def _parts(target: Any, domain: Any, value: Any) -> PyIterator[tuple[StoredField, Domain, Field]]:
    """The assignments of fields that an assignment of nested tuples consists of."""
    if not isinstance(target, tuple):
        yield target, domain, value
        return
    domains = domain if isinstance(domain, tuple) else [domain] * len(target)
    for t, d, v in zip(target, domains, value, strict=True):
        yield from _parts(t, d, v)


def _load(value: Any, like: data.Data) -> data.Data:
    """The data of a parameter after the run."""
    if isinstance(like, tuple):
        return tuple(_load(v, x) for v, x in zip(value, like, strict=True))
    if not isinstance(like, data.FieldData):
        return value
    values = np.empty_like(like.values)
    for index in np.ndindex(values.shape):
        key = tuple(int(s + i) for s, i in zip(like.start, index, strict=True))
        if key not in value.elements:
            _undefined("temporary", f"the element {key} of an output is not assigned.")
        values[index] = value.elements[key]
    return data.FieldData(like.dims, like.start, values)


def run(
    program: ir.Program,
    offsets: type_checker.Offsets,
    tables: Mapping[str, np.ndarray],
    inputs: Mapping[str, data.Data],
    outputs: Mapping[str, data.Data],
    shared: Mapping[str, str] | None = None,
    *,
    elaborated: bool = False,
) -> dict[str, data.Data]:
    """Run a well-typed program.

    Args:
        program: The program, with the types of its parameters.
        offsets: The types of the connectivities.
        tables: The neighbor table of each connectivity.
        inputs: The arguments by name.
        outputs: Data with the domains of the other parameters. Its elements are not used.
        shared: Parameters that have the same memory as another one, with its name.
        elaborated: Whether the program comes from the domain inference. Then the explicit
            domain of a `scan` says where it starts, and parameters that share memory
            are one field.

    Returns:
        The values of all parameters after the run, without those in `shared`.

    Raises:
        Undefined: If the result of the program is undefined.
    """
    reads = _Reads()
    interpreter = _Interpreter(offsets, tables, reads, elaborated=elaborated)
    params = {
        **{name: interpreter.store(value, assigned=False) for name, value in outputs.items()},
        **{name: interpreter.store(value, assigned=True) for name, value in inputs.items()},
    }
    if shared:
        params |= {name: _alias(params[other]) for name, other in shared.items()}
        fields = (leaf for other in shared.values() for leaf in _leaves(params[other]))
        if not elaborated:
            interpreter.shared.memory.update(id(field.elements) for field in fields)
    interpreter.program(program, params)
    return {name: _load(params[name], like) for name, like in {**outputs, **inputs}.items()}
