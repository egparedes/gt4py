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
Reads = set[tuple[int, tuple[int, ...]]]


def _undefined(rule: str, message: str) -> NoReturn:
    raise Undefined(f"gtir-sem-{rule}", message)


# -- Positions and domains ----------------------------------------------------------


Position = Mapping[common.Dimension, int]


@dataclasses.dataclass(frozen=True)
class Offset:
    """An offset from the dimension `source` to `target`; `table` is `None` if Cartesian."""

    type_: type_checker.Offset
    table: np.ndarray | None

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

    @implements("gtir-sem-domain")
    def positions(self) -> list[Position]:
        if any(r.start < r.stop and math.isinf(r.stop - r.start) for r in self.ranges):
            _undefined("domain", "assignment on an unbounded domain.")
        # A range that ends before it starts is empty, also if a bound is infinite.
        indices = [
            range(int(r.start), int(r.stop)) if r.start < r.stop else () for r in self.ranges
        ]
        return [dict(zip(self.dims, p, strict=True)) for p in itertools.product(*indices)]


# -- Fields -------------------------------------------------------------------------


class _Reads:
    """Records the elements of parameters and temporaries that a computation reads."""

    def __init__(self) -> None:
        self.current: Reads = set()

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


@dataclasses.dataclass(eq=False)
class StoredField(Field):
    """A parameter or a temporary."""

    elements: dict[tuple[int, ...], np.generic]
    reads: _Reads

    def key(self, position: Position) -> tuple[int, ...]:
        return tuple(position[dim] for dim in self.type_.dims)

    @implements("gtir-sem-temporary")
    def element(self, position: Position) -> Any:
        key = self.key(position)
        self.reads.current.add((id(self), key))
        if key not in self.elements:
            _undefined("temporary", f"the element at {position} is read before it is assigned.")
        return self.elements[key]


@dataclasses.dataclass(eq=False)
class ComputedField(Field):
    compute: Callable[[Position], Any]

    def element(self, position: Position) -> Any:
        return self.compute(position)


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
#: Builtins whose semantics is not written yet.
DEFERRED: Final = frozenset(
    {"scan", "lift", "neighbors", "make_const_list", "list_get", "map_list", "reduce"}
    | {"concat_where"}
)


def _is_local(dim: common.Dimension) -> bool:
    return dim.kind == common.DimensionKind.LOCAL


@dataclasses.dataclass(frozen=True)
class _Interpreter:
    offsets: type_checker.Offsets
    tables: Mapping[str, np.ndarray]
    reads: _Reads = dataclasses.field(default_factory=_Reads)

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
            case Domain():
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
        return self.expr(first if self.expr(cond, env) else second, env)

    @implements("gtir-sem-call", "gtir-sem-strict")
    def call(self, fun: Any, args: tuple[Any, ...]) -> Any:
        """Apply a function to values. No value is `⊥`, because that is an exception."""
        match fun:
            case Closure():
                names = [str(param.id) for param in fun.node.params]
                return self.expr(fun.node.expr, {**fun.env, **dict(zip(names, args, strict=True))})
            case Builtin(name) if name in DEFERRED:
                raise NotImplementedError(f"The semantics of '{name}' is not written yet.")
            case Builtin(name) if name in _HIGHER_ORDER:
                return Applied(name, args)
            case Builtin(name) if name in scalar_operations.OPERATIONS:
                if not all(isinstance(arg, np.generic) for arg in args):
                    raise NotImplementedError("The semantics of sets is not written yet.")
                with np.errstate(all="ignore"):
                    return scalar_operations.OPERATIONS[name](*args)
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
        def bound(value: Any) -> Bound:
            return value if isinstance(value, float) and math.isinf(value) else int(value)

        return Range(dim, bound(start), bound(stop))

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

    # -- Fields

    @implements("gtir-sem-as-fieldop", "gtir-sem-as-fieldop-no-domain")
    def apply_as_fieldop(self, fun: tuple[Any, ...], args: tuple[Any, ...]) -> Any:
        stencil, domain = fun if len(fun) == 2 else (*fun, None)
        types = [self.type_of(arg) for arg in args]
        type_ = self.type_of(Applied("as_fieldop", fun)).apply(*types)
        if any(isinstance(t, ts.FieldType) and any(map(_is_local, t.dims)) for t in types):
            raise NotImplementedError("The semantics of lists is not written yet.")
        known: dict[tuple[int, ...], tuple[Any, Reads]] = {}

        def compute(position: Position) -> Any:
            key = tuple(position.values())
            if key not in known:
                with self.reads.record() as reads:
                    value = self.call(stencil, tuple(Iterator(arg, position) for arg in args))
                known[key] = (value, reads)
            value, reads = known[key]
            self.reads.current |= reads
            return value

        def fields(type_: Any, element: Callable[[Position], Any]) -> Any:
            """A tuple of fields for a stencil that gives a tuple."""
            if isinstance(type_, ts.TupleType):
                return tuple(
                    fields(t, lambda p, i=i: element(p)[i]) for i, t in enumerate(type_.types)
                )
            return ComputedField(type_, domain, element)

        return fields(type_, compute)

    @implements("gtir-sem-broadcast")
    def broadcast(self, value: Any, dims: tuple[common.Dimension, ...]) -> Field:
        dtype = value.type_.dtype if isinstance(value, Field) else self.type_of(value)
        type_ = ts.FieldType(dims=[*dims], dtype=dtype)
        return ComputedField(
            type_, None, lambda p: value.at(p) if isinstance(value, Field) else value
        )

    @implements("gtir-sem-index")
    def index(self, dim: common.Dimension) -> Field:
        type_ = ts.FieldType(dims=[dim], dtype=ts.ScalarType(kind=ts.ScalarKind.INT32))
        return ComputedField(type_, None, lambda p: np.int32(p[dim]))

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

    @implements("gtir-sem-set-at", "gtir-sem-set-at-tuple", "gtir-sem-set-at-overlap")
    def set_at(self, stmt: ir.SetAt, env: Mapping[str, Any]) -> None:
        parts = list(
            _parts(
                self.expr(stmt.target, env), self.expr(stmt.domain, env), self.expr(stmt.expr, env)
            )
        )
        writes = {
            (id(target), target.key(position))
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
                own = target.key(position)
                if any(read in writes and read[1] != own for read in reads):
                    _undefined(
                        "set-at-overlap",
                        f"the value for {position} depends on another assigned element.",
                    )
                assignments.append((target, own, element))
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


def _map_type(fun: Callable[[Any], Any], type_: Any) -> Any:
    if isinstance(type_, ts.TupleType):
        return tuple(_map_type(fun, t) for t in type_.types)
    return fun(type_)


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
) -> dict[str, data.Data]:
    """Run a well-typed program.

    Args:
        program: The program, with the types of its parameters.
        offsets: The types of the connectivities.
        tables: The neighbor table of each connectivity.
        inputs: The arguments by name.
        outputs: Data with the domains of the other parameters. Its elements are not used.

    Returns:
        The values of all parameters after the run.

    Raises:
        Undefined: If the result of the program is undefined.
    """
    interpreter = _Interpreter(offsets, tables)
    params = {
        **{name: interpreter.store(value, assigned=False) for name, value in outputs.items()},
        **{name: interpreter.store(value, assigned=True) for name, value in inputs.items()},
    }
    interpreter.program(program, params)
    return {name: _load(params[name], like) for name, like in {**outputs, **inputs}.items()}
