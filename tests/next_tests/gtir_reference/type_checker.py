# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""A type checker of GTIR that follows the typing rules of its definition one by one.

It is written for comparison with the type inference and shares no code with it or
with the passes. It is slow: a function is checked again at each application.
"""

from __future__ import annotations

import dataclasses
import functools
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any, Final, NoReturn

from gt4py.next import common
from gt4py.next.iterator import builtins, ir
from gt4py.next.type_system import type_specifications as ts


Offsets = Mapping[str, common.NeighborConnectivityType]
Dims = tuple[common.Dimension, ...]

_BOOL: Final = ts.ScalarType(kind=ts.ScalarKind.BOOL)
_INDEX: Final = ts.ScalarType(kind=ts.ScalarKind.INT32)


class IllTyped(Exception):
    """A program violates a typing rule.

    Attributes:
        rule: Id of the rule.
    """

    def __init__(self, rule: str, message: str) -> None:
        super().__init__(f"{rule}: {message}")
        self.rule = f"gtir-type-{rule}"


def _reject(rule: str, message: str) -> NoReturn:
    raise IllTyped(rule, message)


def _require(condition: object, rule: str, message: str) -> None:
    if not condition:
        _reject(rule, message)


# -- Types that are not types of data --------------------------------------------


@dataclasses.dataclass(frozen=True)
class Dimension:
    dim: common.Dimension


@dataclasses.dataclass(frozen=True)
class Range:
    dim: common.Dimension


@dataclasses.dataclass(frozen=True)
class Domain:
    dims: Dims


@dataclasses.dataclass(frozen=True)
class Offset:
    """An offset from the dimension `source` to `target`; `local` is `None` if Cartesian."""

    source: common.Dimension
    target: common.Dimension
    local: common.Dimension | None


@dataclasses.dataclass(frozen=True)
class DomainTuple:
    """The domains of a tuple target."""

    elements: tuple[Domain | DomainTuple, ...]


@dataclasses.dataclass(frozen=True)
class Function:
    apply: Callable[..., Any]


@dataclasses.dataclass(frozen=True)
class Scan:
    """A scan is only the first argument of `as_fieldop` and not a function."""

    apply: Callable[..., Any]
    axis: common.Dimension


class Iterator:
    """An iterator: its dereferenced type depends on the dimensions of its position.

    `position` is `None` while the domain of an `as_fieldop` is deduced, and for a lifted
    function without arguments, which has a value at every position.
    """

    position: frozenset[common.Dimension] | None

    def shifted(self, offset: Offset) -> Iterator:
        raise NotImplementedError

    def deref(self) -> Any:
        raise NotImplementedError


def _move(
    position: frozenset[common.Dimension] | None, offset: Offset
) -> frozenset[common.Dimension] | None:
    if position is None:
        return None
    _require(
        offset.source in position,
        "shift",
        f"the position has no dimension '{offset.source}'.",
    )
    return position - {offset.source} | {offset.target}


@dataclasses.dataclass(frozen=True)
class FieldIterator(Iterator):
    element: Any
    defined: frozenset[common.Dimension]
    position: frozenset[common.Dimension] | None
    shifts: tuple[Offset, ...] = ()
    needed: set[common.Dimension] = dataclasses.field(default_factory=set)

    def shifted(self, offset: Offset) -> FieldIterator:
        return dataclasses.replace(
            self, position=_move(self.position, offset), shifts=(*self.shifts, offset)
        )

    def deref(self) -> Any:
        if self.position is None:
            # The dimensions that a position needs before the shifts, so that it has
            # those of the field after them.
            dims = set(self.defined)
            for offset in reversed(self.shifts):
                if offset.target in dims:
                    dims = dims - {offset.target} | {offset.source}
            self.needed.update(dims)
        else:
            missing = self.defined - self.position
            _require(not missing, "deref", f"the position lacks the dimensions {set(missing)}.")
        return self.element


@dataclasses.dataclass(frozen=True)
class LiftedIterator(Iterator):
    stencil: Any
    args: tuple[Iterator, ...]
    position: frozenset[common.Dimension] | None

    def shifted(self, offset: Offset) -> LiftedIterator:
        args = tuple(arg.shifted(offset) for arg in self.args)
        return LiftedIterator(self.stencil, args, _move(self.position, offset))

    def deref(self) -> Any:
        return _data(_apply(self.stencil, *self.args), "lift")


@dataclasses.dataclass(frozen=True)
class ChoiceIterator(Iterator):
    branches: tuple[Iterator, Iterator]

    @property
    def position(self) -> frozenset[common.Dimension] | None:  # type: ignore[override]
        return self.branches[0].position

    def shifted(self, offset: Offset) -> ChoiceIterator:
        first, second = self.branches
        return ChoiceIterator((first.shifted(offset), second.shifted(offset)))

    def deref(self) -> Any:
        first, second = self.branches
        return _same_branches(first.deref(), second.deref())


# -- Helpers ----------------------------------------------------------------------


def _list(element: Any, local: common.Dimension | None) -> ts.ListType:
    return ts.ListType(element_type=element, offset_type=local)


def _is_number(type_: Any) -> bool:
    return isinstance(type_, ts.ScalarType) and type_ != _BOOL and type_.shape is None


def _is_float(type_: Any) -> bool:
    return isinstance(type_, ts.ScalarType) and type_.kind in (
        ts.ScalarKind.FLOAT32,
        ts.ScalarKind.FLOAT64,
    )


def _is_integer(type_: Any) -> bool:
    return _is_number(type_) and not _is_float(type_)


def _is_data(type_: Any) -> bool:
    if isinstance(type_, ts.TupleType):
        return all(map(_is_data, type_.types))
    return isinstance(type_, (ts.ScalarType, ts.FieldType, ts.ListType))


def _data(type_: Any, rule: str) -> Any:
    _require(_is_data(type_), rule, f"'{type_}' is not the type of a value.")
    return type_


def _dims(rule: str, *dims: Iterable[common.Dimension]) -> Dims:
    """The union of dimensions, in the order that all fields and domains have."""
    try:
        return tuple(common.promote_dims(*([*d] for d in dims)))
    except ValueError as e:
        _reject(rule, str(e))


def _checked_dims(dims: Sequence[common.Dimension]) -> Dims:
    try:
        common.check_dims([*dims])
    except ValueError as e:
        _reject("dims", str(e))
    _require(len(set(dims)) == len(dims), "dims", "a dimension is given twice.")
    return tuple(dims)


def _map(fun: Callable[..., Any], *types: Any, rule: str) -> Any:
    """Apply `fun` to the elements of nested tuples of the same structure."""
    if not any(isinstance(t, ts.TupleType) for t in types):
        return fun(*types)
    _require(
        all(isinstance(t, ts.TupleType) for t in types) and len({len(t.types) for t in types}) == 1,
        rule,
        "the tuples have different structures.",
    )
    elements = zip(*(t.types for t in types), strict=True)
    return ts.TupleType(types=[_map(fun, *e, rule=rule) for e in elements])


def _apply(fun: Any, *args: Any) -> Any:
    _require(isinstance(fun, Function), "call", f"'{fun}' is not a function.")
    return fun.apply(*args)


def _signature(type_: Any) -> Any:
    """What has to be equal between the applications of one lambda."""
    if isinstance(type_, FieldIterator):
        return (type_.element, type_.defined)
    if isinstance(type_, (Iterator, Function)):
        return None
    return type_


# -- Builtins ---------------------------------------------------------------------


def _arithmetic(a: Any, b: Any) -> Any:
    _require(_is_number(a) and a == b, "arith", f"operands of type '{a}' and '{b}'.")
    return a


def _float_arithmetic(a: Any, b: Any) -> Any:
    _require(_is_float(a) and a == b, "arith", f"operands of type '{a}' and '{b}'.")
    return a


def _number_function(a: Any) -> Any:
    _require(_is_number(a), "arith", f"operand of type '{a}'.")
    return a


def _math_function(a: Any) -> Any:
    _require(_is_float(a), "math", f"argument of type '{a}'.")
    return a


def _math_predicate(a: Any) -> Any:
    _math_function(a)
    return _BOOL


def _power(a: Any, b: Any) -> Any:
    _require(
        _is_number(a) and _is_number(b) and (_is_float(a) or _is_integer(b)),
        "power",
        f"base of type '{a}' and exponent of type '{b}'.",
    )
    return a


def _compare(a: Any, b: Any, *, order: bool) -> Any:
    for dim, bound in ((a, b), (b, a)):
        if isinstance(dim, Dimension):
            _require(_is_integer(bound), "domain-set", f"comparison with type '{bound}'.")
            return Domain((dim.dim,))
    _require(
        isinstance(a, ts.ScalarType) and a == b and (_is_number(a) or not order),
        "compare",
        f"operands of type '{a}' and '{b}'.",
    )
    return _BOOL


def _logic(a: Any, b: Any, *, domains: bool) -> Any:
    if domains and isinstance(a, Domain) and isinstance(b, Domain):
        return Domain(_dims("domain-set", a.dims, b.dims))
    _require(a == b == _BOOL, "logic", f"operands of type '{a}' and '{b}'.")
    return _BOOL


def _not(a: Any) -> Any:
    _require(a == _BOOL, "logic", f"operand of type '{a}'.")
    return _BOOL


def _same(rule: str, a: Any, b: Any) -> Any:
    """The common type of two branches: equal types, or a constant list and another list."""
    if (
        isinstance(a, ts.ListType)
        and isinstance(b, ts.ListType)
        and a.element_type == b.element_type
        and None in (a.offset_type, b.offset_type)
    ):
        return _list(a.element_type, a.offset_type or b.offset_type)
    _require(_is_data(a) and a == b, rule, f"branches of type '{a}' and '{b}'.")
    return a


def _same_branches(a: Any, b: Any) -> Any:
    if isinstance(a, Iterator) and isinstance(b, Iterator):
        _require(a.position == b.position, "if", "iterators at different positions.")
        return ChoiceIterator((a, b))

    return _map(functools.partial(_same, "if"), a, b, rule="if")


def _if(cond: Any, a: Any, b: Any) -> Any:
    _require(cond == _BOOL, "if", f"condition of type '{cond}'.")
    return _same_branches(a, b)


def _make_tuple(*elements: Any) -> Any:
    if all(isinstance(e, Dimension) for e in elements) and elements:
        return elements  # the second argument of `broadcast`
    if all(isinstance(e, (Domain, DomainTuple)) for e in elements) and elements:
        return DomainTuple(elements)
    return ts.TupleType(types=[_data(element, "tuple") for element in elements])


def _map_tuple(fun: Any, *, recursive: bool) -> Function:
    def apply(tuple_: Any) -> Any:
        _require(isinstance(tuple_, ts.TupleType), "map-tuple", f"argument of type '{tuple_}'.")
        if recursive:
            return _map(functools.partial(_apply, fun), tuple_, rule="map-tuple")
        return ts.TupleType(types=[_apply(fun, element) for element in tuple_.types])

    return Function(apply)


def _named_range(dim: Any, start: Any, stop: Any) -> Range:
    _require(isinstance(dim, Dimension), "range", "the first argument is not a dimension.")
    _require(_is_integer(start) and _is_integer(stop), "range", "a bound is not an integer.")
    return Range(dim.dim)


def _domain(*ranges: Any) -> Domain:
    _require(all(isinstance(r, Range) for r in ranges), "domain", "an argument is not a range.")
    return Domain(_checked_dims([r.dim for r in ranges]))


def _get_domain_range(field: Any, dim: Any) -> Any:
    _require(
        isinstance(field, ts.FieldType) and isinstance(dim, Dimension) and dim.dim in field.dims,
        "domain-range",
        f"a field of type '{field}' has no dimension '{dim}'.",
    )
    return ts.TupleType(types=[_INDEX, _INDEX])


def _shift(*args: Any) -> Function:
    _require(len(args) % 2 == 0, "shift", "an offset without an index.")
    offsets, indices = args[::2], args[1::2]
    _require(all(isinstance(o, Offset) for o in offsets), "shift", "an argument is no offset.")
    _require(all(_is_integer(i) for i in indices), "shift", "an index is not an integer.")

    def apply(it: Any) -> Any:
        _require(isinstance(it, Iterator), "shift", f"'{it}' is not an iterator.")
        for offset in offsets:
            it = it.shifted(offset)
        return it

    return Function(apply)


def _deref(it: Any) -> Any:
    _require(isinstance(it, Iterator), "deref", f"'{it}' is not an iterator.")
    return it.deref()


def _can_deref(it: Any) -> Any:
    _require(isinstance(it, Iterator), "can-deref", f"'{it}' is not an iterator.")
    return _BOOL


def _lift(stencil: Any) -> Function:
    _require(isinstance(stencil, Function), "lift", f"'{stencil}' is not a function.")

    def apply(*args: Any) -> Any:
        _require(all(isinstance(a, Iterator) for a in args), "lift", "an argument is no iterator.")
        return LiftedIterator(stencil, args, args[0].position if args else None)

    return Function(apply)


def _is_entry(type_: Any) -> bool:
    if isinstance(type_, ts.TupleType):
        return all(map(_is_entry, type_.types))
    return isinstance(type_, (ts.ScalarType, ts.ListType))


def _neighbors(offset: Any, it: Any) -> ts.ListType:
    _require(
        isinstance(offset, Offset) and offset.local is not None,
        "neighbors",
        "the first argument is not a connectivity.",
    )
    _require(isinstance(it, Iterator), "neighbors", f"'{it}' is not an iterator.")
    element = it.shifted(offset).deref()
    _require(_is_entry(element), "neighbors", f"neighbors of type '{element}'.")
    return _list(element, offset.local)


def _make_const_list(value: Any) -> ts.ListType:
    _require(isinstance(value, ts.ScalarType), "list", f"list of type '{value}'.")
    return _list(value, None)


def _list_get(index: Any, list_: Any) -> Any:
    _require(_is_integer(index), "list", f"index of type '{index}'.")
    _require(isinstance(list_, ts.ListType), "list", f"'{list_}' is not a list.")
    return list_.element_type


def _common_local(lists: Sequence[Any], rule: str) -> common.Dimension:
    _require(
        lists and all(isinstance(x, ts.ListType) for x in lists), rule, "an argument is no list."
    )
    local = {x.offset_type for x in lists} - {None}
    _require(len(local) == 1, rule, "the lists do not have one common local dimension.")
    return local.pop()


def _map_list(fun: Any) -> Function:
    def apply(*lists: Any) -> ts.ListType:
        local = _common_local(lists, "map-list")
        element = _apply(fun, *(x.element_type for x in lists))
        _require(isinstance(element, ts.ScalarType), "map-list", f"elements of type '{element}'.")
        return _list(element, local)

    return Function(apply)


def _reduce(fun: Any, init: Any) -> Function:
    def apply(*lists: Any) -> Any:
        _common_local(lists, "reduce")
        result = _apply(fun, init, *(x.element_type for x in lists))
        _require(result == init, "reduce", f"from '{init}', the function gives '{result}'.")
        return result

    return Function(apply)


def _scan(fun: Any, forward: Any, init: Any, axis: Any) -> Scan:
    _require(forward == _BOOL, "scan", f"direction of type '{forward}'.")
    _require(isinstance(axis, Dimension), "scan", "the last argument is not a dimension.")
    _data(init, "scan")

    def apply(*args: Any) -> Any:
        result = _apply(fun, init, *args)
        _require(result == init, "scan", f"from '{init}', the function gives '{result}'.")
        return result

    return Scan(apply, axis.dim)


def _iterator(arg: Any, position: frozenset[common.Dimension] | None) -> FieldIterator:
    defined: set[common.Dimension] = set()

    def element(type_: Any) -> Any:
        if isinstance(type_, ts.ScalarType):
            return type_
        _require(isinstance(type_, ts.FieldType), "as-fieldop", f"argument of type '{type_}'.")
        local = [dim for dim in type_.dims if dim.kind == common.DimensionKind.LOCAL]
        defined.update(dim for dim in type_.dims if dim not in local)
        return _list(type_.dtype, *local) if local else type_.dtype

    type_ = _map_any(element, arg)
    return FieldIterator(type_, frozenset(defined), position)


def _map_any(fun: Callable[[Any], Any], type_: Any) -> Any:
    if isinstance(type_, ts.TupleType):
        return ts.TupleType(types=[_map_any(fun, t) for t in type_.types])
    return fun(type_)


def _as_fieldop(stencil: Any, domain: Any = None) -> Function:
    _require(isinstance(stencil, (Function, Scan)), "as-fieldop", "the stencil is no function.")
    _require(domain is None or isinstance(domain, Domain), "as-fieldop", "invalid domain.")

    def apply(*args: Any) -> Any:
        if domain is not None:
            dims = domain.dims
        else:
            its = [_iterator(arg, None) for arg in args]
            stencil.apply(*its)
            axis = [stencil.axis] if isinstance(stencil, Scan) else []
            needed = common.order_dimensions({*axis, *(dim for it in its for dim in it.needed)})
            dims = _dims("as-fieldop-domain", needed)
        if isinstance(stencil, Scan):
            _require(stencil.axis in dims, "scan", f"the domain has no axis '{stencil.axis}'.")
        result = stencil.apply(*(_iterator(arg, frozenset(dims)) for arg in args))

        def field(element: Any) -> ts.FieldType:
            _require(
                isinstance(element, (ts.ScalarType, ts.ListType)),
                "as-fieldop",
                f"elements of type '{element}'.",
            )
            return ts.FieldType(dims=[*dims], dtype=element)

        return _map_any(field, result)

    return Function(apply)


def _field_parts(type_: Any, rule: str) -> tuple[Sequence[common.Dimension], ts.ScalarType]:
    if isinstance(type_, ts.ScalarType):
        return (), type_
    _require(isinstance(type_, ts.FieldType), rule, f"argument of type '{type_}'.")
    return type_.dims, type_.dtype


def _broadcast(arg: Any, dims: Any) -> Any:
    _require(
        dims == ts.TupleType(types=[])
        or (isinstance(dims, tuple) and all(isinstance(d, Dimension) for d in dims)),
        "broadcast",
        "the second argument is not a tuple of dimensions.",
    )
    new = _checked_dims([d.dim for d in dims] if isinstance(dims, tuple) else [])
    old, dtype = _field_parts(arg, "broadcast")
    _require(set(old) <= set(new), "broadcast", "a dimension of the field is missing.")
    return ts.FieldType(dims=[*new], dtype=dtype)


def _index(dim: Any) -> Any:
    _require(isinstance(dim, Dimension), "index", "the argument is not a dimension.")
    return ts.FieldType(dims=[dim.dim], dtype=_INDEX)


def _concat_where(domain: Any, a: Any, b: Any) -> Any:
    _require(isinstance(domain, Domain), "concat-where", "the first argument is not a domain.")

    def result(a: Any, b: Any) -> ts.FieldType:
        (dims_a, dtype_a), (dims_b, dtype_b) = (_field_parts(x, "concat-where") for x in (a, b))
        dtype = _same("concat-where", dtype_a, dtype_b)
        dims = _dims("concat-where", domain.dims, dims_a, dims_b)
        return ts.FieldType(dims=[*dims], dtype=dtype)

    return _map(result, a, b, rule="concat-where")


_FLOAT_ONLY: Final = {"fmod"}

_BUILTINS: Final[dict[str, Any]] = {
    **{name: _arithmetic for name in builtins.BINARY_MATH_NUMBER_BUILTINS - _FLOAT_ONLY},
    **{name: _float_arithmetic for name in _FLOAT_ONLY},
    **{name: _number_function for name in builtins.UNARY_MATH_NUMBER_BUILTINS},
    **{name: _math_function for name in builtins.UNARY_MATH_FP_BUILTINS},
    **{name: _math_predicate for name in builtins.UNARY_MATH_FP_PREDICATE_BUILTINS},
    **{
        name: functools.partial(_compare, order=name not in ("eq", "not_eq"))
        for name in builtins.BINARY_MATH_COMPARISON_BUILTINS
    },
    "and_": functools.partial(_logic, domains=True),
    "or_": functools.partial(_logic, domains=True),
    "xor_": functools.partial(_logic, domains=False),
    "not_": _not,
    "power": _power,
    "if_": _if,
    "make_tuple": _make_tuple,
    "map_tuple": functools.partial(_map_tuple, recursive=False),
    "tree_map_tuple": functools.partial(_map_tuple, recursive=True),
    "named_range": _named_range,
    "cartesian_domain": _domain,
    "unstructured_domain": _domain,
    "get_domain_range": _get_domain_range,
    "shift": _shift,
    "deref": _deref,
    "can_deref": _can_deref,
    "lift": _lift,
    "neighbors": _neighbors,
    "make_const_list": _make_const_list,
    "list_get": _list_get,
    "map_list": _map_list,
    "reduce": _reduce,
    "scan": _scan,
    "as_fieldop": _as_fieldop,
    "broadcast": _broadcast,
    "index": _index,
    "concat_where": _concat_where,
}


def _builtin(name: str, fun: Callable[..., Any]) -> Function:
    def apply(*args: Any) -> Any:
        try:
            return fun(*args)
        except TypeError as e:
            if e.__traceback__ is not None and e.__traceback__.tb_next is None:
                _reject("call", f"'{name}' does not take {len(args)} arguments.")
            raise

    return Function(apply)


# -- Expressions and programs -------------------------------------------------------


@dataclasses.dataclass(frozen=True)
class Checker:
    offsets: Offsets

    def expr(self, node: ir.Expr, env: Mapping[str, Any]) -> Any:
        match node:
            case ir.Literal():
                return node.type
            case ir.InfinityLiteral():
                return _INDEX
            case ir.AxisLiteral():
                return Dimension(common.Dimension(node.value, kind=node.kind))
            case ir.CartesianOffset():
                source, target = (self.expr(d, env).dim for d in (node.domain, node.codomain))
                return Offset(source, target, None)
            case ir.OffsetLiteral():
                _require(node.value in self.offsets, "offset", f"unknown offset '{node.value}'.")
                conn = self.offsets[node.value]
                return Offset(conn.domain[0], conn.codomain, conn.domain[1])
            case ir.SymRef():
                if node.id in env:
                    return env[node.id]
                _require(node.id in builtins.BUILTINS, "function", f"'{node.id}' is not visible.")
                _require(node.id in _BUILTINS, "call", f"'{node.id}' cannot be used here.")
                return _builtin(node.id, _BUILTINS[node.id])
            case ir.Lambda():
                return self.function(node, env)
            case ir.FunCall(fun=ir.SymRef(id="tuple_get"), args=args) if "tuple_get" not in env:
                return self.tuple_get(args, env)
            case ir.FunCall(fun=ir.SymRef(id="cast_"), args=args) if "cast_" not in env:
                return self.cast(args, env)
            case ir.FunCall():
                fun = self.expr(node.fun, env)
                return _apply(fun, *(self.expr(arg, env) for arg in node.args))
        raise NotImplementedError(f"No rule for '{type(node).__name__}'.")

    def tuple_get(self, args: Sequence[ir.Expr], env: Mapping[str, Any]) -> Any:
        _require(
            len(args) == 2 and isinstance(args[0], ir.Literal) and _is_integer(args[0].type),
            "tuple-get",
            "the index is not an integer literal.",
        )
        tuple_ = self.expr(args[1], env)
        _require(isinstance(tuple_, ts.TupleType), "tuple-get", f"'{tuple_}' is not a tuple.")
        index = int(args[0].value)
        _require(0 <= index < len(tuple_.types), "tuple-get", f"no element {index}.")
        return tuple_.types[index]

    def cast(self, args: Sequence[ir.Expr], env: Mapping[str, Any]) -> Any:
        _require(
            len(args) == 2
            and isinstance(args[1], ir.SymRef)
            and args[1].id in builtins.TYPE_BUILTINS
            and args[1].id not in env,
            "cast",
            "the second argument is not a type.",
        )
        value = self.expr(args[0], env)
        _require(isinstance(value, ts.ScalarType), "cast", f"value of type '{value}'.")
        return ts.ScalarType(kind=ts.ScalarKind[args[1].id.upper()])

    def function(self, node: ir.Lambda | ir.FunctionDefinition, env: Mapping[str, Any]) -> Function:
        first: list[list[Any]] = []

        def apply(*args: Any) -> Any:
            _require(
                len(args) == len(node.params),
                "call",
                f"{len(args)} arguments for {len(node.params)} parameters.",
            )
            signature = [_signature(arg) for arg in args]
            if not first:
                first.append(signature)
            for a, b in zip(first[0], signature, strict=True):
                _require(a is None or b is None or a == b, "call", f"applied to '{a}' and '{b}'.")
            names = [param.id for param in node.params]
            return self.expr(node.expr, {**env, **dict(zip(names, args, strict=True))})

        return Function(apply)

    def program(self, program: ir.Program) -> list[Any]:
        env: dict[str, Any] = {}
        for param in program.params:
            env[param.id] = self.param(param)
        for definition in program.function_definitions:
            env[definition.id] = self.function(definition, dict(env))
        targets = {param.id for param in program.params}
        for temporary in program.declarations:
            env[temporary.id] = self.temporary(temporary, env)
            targets.add(temporary.id)
        types: list[Any] = []
        self.statements(program.body, env, targets, types)
        return types

    def param(self, param: ir.Sym) -> Any:
        def check(type_: Any) -> Any:
            _require(
                isinstance(type_, ts.ScalarType)
                or (isinstance(type_, ts.FieldType) and isinstance(type_.dtype, ts.ScalarType)),
                "param",
                f"parameter '{param.id}' of type '{type_}'.",
            )
            return type_

        return _map_any(check, param.type)

    def temporary(self, node: ir.Temporary, env: Mapping[str, Any]) -> Any:
        _require(node.domain and node.dtype, "temporary", "no domain or no dtype.")
        domain = self.expr(node.domain, env)
        _require(isinstance(domain, Domain), "temporary", f"domain of type '{domain}'.")
        return _map_any(lambda t: ts.FieldType(dims=[*domain.dims], dtype=t), node.dtype)

    def statements(
        self,
        body: Sequence[ir.Stmt],
        env: Mapping[str, Any],
        targets: set[str],
        types: list[Any],
    ) -> None:
        for stmt in body:
            if isinstance(stmt, ir.IfStmt):
                cond = self.expr(stmt.cond, env)
                _require(cond == _BOOL, "if-stmt", f"condition of type '{cond}'.")
                self.statements(stmt.true_branch, env, targets, types)
                self.statements(stmt.false_branch, env, targets, types)
            else:
                assert isinstance(stmt, ir.SetAt)
                types.append(self.set_at(stmt, env, targets))

    def set_at(self, stmt: ir.SetAt, env: Mapping[str, Any], targets: set[str]) -> Any:
        def target_type(target: ir.Expr) -> Any:
            if isinstance(target, ir.SymRef) and target.id in targets:
                return env[target.id]
            _require(
                isinstance(target, ir.FunCall)
                and target.fun in (ir.SymRef(id="make_tuple"), ir.SymRef(id="tuple_get")),
                "set-at",
                f"'{target}' cannot be a target.",
            )
            if target.fun.id == "tuple_get":
                target_type(target.args[1])
                return self.expr(target, env)
            return ts.TupleType(types=[target_type(arg) for arg in target.args])

        def check(target: Any, value: Any) -> Any:
            _require(
                isinstance(target, ts.FieldType) and target == value,
                "set-at",
                f"a value of type '{value}' for a target of type '{target}'.",
            )
            return value

        def check_domain(domain: Any, target: Any) -> None:
            if isinstance(domain, DomainTuple):
                _require(
                    isinstance(target, ts.TupleType) and len(domain.elements) == len(target.types),
                    "set-at",
                    "the domains and the target have different structures.",
                )
                for d, t in zip(domain.elements, target.types, strict=True):
                    check_domain(d, t)
                return
            _require(isinstance(domain, Domain), "set-at", "invalid domain.")
            if isinstance(target, ts.TupleType):
                for t in target.types:
                    check_domain(domain, t)
                return
            _require([*domain.dims] == [*target.dims], "set-at", "the domain has other dimensions.")

        target = target_type(stmt.target)
        value = self.expr(stmt.expr, env)
        _map(check, target, value, rule="set-at")
        check_domain(self.expr(stmt.domain, env), target)
        return value


def check_program(program: ir.Program, offsets: Offsets) -> list[Any]:
    """Check a program whose parameters have types.

    Args:
        program: The program.
        offsets: The type of the connectivity of every unstructured offset.

    Returns:
        The types of the assigned expressions, in the order of the statements.

    Raises:
        IllTyped: If the program violates a typing rule.
    """
    return Checker(offsets).program(program)
