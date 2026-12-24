# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""Random well-typed programs of GTIR, as cases of the suite.

A program is generated as text, with its input. The reference interpreter gives its output.
Three things make the result of nearly every program defined:

- A program has a budget of shifts, and its inputs have elements around the domain for all of them.
- Numbers are small, and a divisor is a literal.
- A neighbor that can be missing is only read after `can_deref`, or with `neighbors`.
"""

from __future__ import annotations

import collections
import contextlib
import dataclasses
import functools
import pathlib
import random
from collections.abc import Collection, Iterator, Mapping
from typing import Any, Final

import hypothesis
from hypothesis import strategies as st

from next_tests import reference_suite as core

from . import interpreter, programs, type_checker
from .undefined import Undefined


#: The type of the elements of a field: the name of a scalar type, or a tuple of them.
Shape = str | tuple["Shape", ...]
Dims = tuple[str, ...]

_I, _K, _V, _E = "IDimₕ", "KDimᵥ", "Vertexₕ", "Edgeₕ"
_SCALARS: Final = ("i32", "f64", "i1")

_PASSES: Final = ("passes-gtfn", "passes-fieldview", "passes-scan-fusion")
_ALL: Final = ("roundtrip", "gtir", "gtfn", "dace", *_PASSES)


@dataclasses.dataclass(frozen=True)
class Exclusion:
    """A construct that the programs for some implementations do not have.

    Attributes:
        construct: What the programs do not have.
        implementations: The implementations that have the defect.
        tracking: The defect, as in `deviations.toml`, where a case shows it for each of the
            implementations. If the construct is not claimed instead, this is `None`.
    """

    construct: str
    implementations: tuple[str, ...]
    tracking: str | None = None


#: The constructs that can be left out, by the name that `random_programs` takes.
EXCLUSIONS: Final[dict[str, tuple[Exclusion, ...]]] = {
    "concat_where": (
        Exclusion("`concat_where`", ("gtir",), "draft:gtir-backend-infinity"),
        Exclusion("`concat_where`", ("dace",), "draft:dace-concat-where-scan"),
        Exclusion("`concat_where`", ("passes-gtfn",), "draft:temporaries-widen-assignment"),
    ),
    "field_if": (
        Exclusion(
            "`if_` between fields", ("gtfn", "passes-gtfn"), "draft:temporaries-widen-assignment"
        ),
    ),
    "if_neighbors": (
        Exclusion(
            "`neighbors` in a branch of an `if_` in a stencil",
            ("dace",),
            "draft:dace-neighbors-in-branch",
        ),
    ),
    "if_stmt": (
        Exclusion("`IfStmt`", ("dace",), "draft:dace-if-stmt"),
        Exclusion("`IfStmt`", ("roundtrip", "gtir", "gtfn", *_PASSES)),
    ),
    "index_assigned": (
        Exclusion(
            "`index` that is not an argument",
            ("roundtrip", "gtir", "gtfn"),
            "draft:index-not-an-argument",
        ),
    ),
    "integer_division": (
        Exclusion("`divides` of integers", _ALL, "draft:constant-folding-integer-division"),
    ),
    "let_tuple": (
        Exclusion("`let` of a tuple in a stencil", ("dace",), "draft:dace-constant-condition"),
    ),
    "lift": (Exclusion("`lift`", ("dace",)),),
    "lift_tuple": (
        Exclusion("`lift` with a tuple argument", ("gtfn",), "draft:gtfn-lift-of-a-tuple"),
    ),
    "list_get": (
        Exclusion("`list_get`", ("roundtrip",), "draft:embedded-lists"),
        Exclusion("`list_get`", ("dace",), "draft:dace-list-get"),
    ),
    "missing_neighbors": (
        Exclusion("missing neighbors", _ALL, "draft:domain-of-missing-neighbors"),
    ),
    "minimum_maximum": (
        Exclusion(
            "`minimum` and `maximum` of floating-point numbers",
            _ALL,
            "draft:constant-folding-minimum-maximum",
        ),
    ),
    "neighbor_chain": (Exclusion("several shifts to neighbors", ("dace",)),),
    "scan": (),
    "scan_shift": (Exclusion("shifts in a `scan`", ("dace",)),),
    "scan_of_scan": (
        Exclusion(
            "a second `scan` in a statement, as it can be in an argument of the first",
            ("passes-scan-fusion",),
            "draft:scan-fusion-copies-scan",
        ),
    ),
    "tuple_fields": (),
    "tuple_get": (
        Exclusion(
            "`tuple_get` of a field operator", ("gtfn", "dace"), "draft:tuple-get-of-a-stencil"
        ),
    ),
    "tuple_if": (
        Exclusion("`if_` between tuples of fields", ("dace",), "draft:dace-if-tuple-argument"),
        Exclusion(
            "`if_` between tuples of fields",
            ("roundtrip", "gtfn", "passes-gtfn"),
            "draft:condition-between-tuples",
        ),
    ),
    "tuple_if_stencil_of_tuple": (
        Exclusion(
            "`if_` between tuples in a statement with a stencil from a tuple to a tuple",
            _ALL,
            "draft:condition-between-stencils-of-tuples",
        ),
    ),
    "two_locations": (
        Exclusion(
            "shifts of a lifted stencil to a location that an argument does not have",
            _ALL,
            "draft:argument-read-at-two-locations",
        ),
    ),
    "tuple_results": (
        Exclusion(
            "stencils with a tuple as result",
            ("dace",),
            "draft:dace-tuple-elements-on-different-domains",
        ),
    ),
    "unread_arguments": (
        Exclusion("arguments that are not read", _ALL, "draft:unread-computed-argument"),
    ),
    "vertical_fields": (
        Exclusion(
            "fields on a mesh without a horizontal dimension",
            ("gtfn",),
            "draft:gtfn-unstructured-vertical-domain",
        ),
    ),
}


def excluded(implementation: str) -> tuple[str, ...]:
    """The names of the constructs to leave out in programs for an implementation."""
    return tuple(
        name
        for name, exclusions in EXCLUSIONS.items()
        if any(implementation in exclusion.implementations for exclusion in exclusions)
    )


#: Number of locations in the mesh, and its tables. -1 is a missing neighbor.
_SIZES: Final = {_V: 3, _E: 4}
_TABLES: Final = {
    False: "V2E = [[0, 1], [3, 0], [2, 3]], E2V = [[0, 1], [1, 2], [2, 2], [0, 2]]",
    True: "V2E = [[0, 1], [3, -1], [-1, -1]], E2V = [[0, 1], [1, 2], [2, 2], [0, 2]]",
}
_OFFSETS: Final = f"V2E: {_V} × V2Eₗ[2] → {_E}, E2V: {_E} × E2Vₗ[2] → {_V}"

#: The size of a domain, and the sum of the distances of all shifts in a direction.
_SIZE: Final = 3
_SHIFT_BUDGET: Final = 4


@dataclasses.dataclass(frozen=True)
class _Iterator:
    """An iterator in a stencil, for a field on `dims`, at a position on the location `at`."""

    dims: Dims
    shape: Shape
    at: str | None


@dataclasses.dataclass(frozen=True)
class _Function:
    """A function definition from a field to a field of the same type."""

    dims: Dims
    shape: Shape
    shifts: collections.Counter[str]


def _horizontal(dims: Dims) -> str | None:
    return next((dim for dim in dims if dim != _K), None)


def _is_scalar(shape: Shape) -> bool:
    return isinstance(shape, str)


def _notation(dims: Dims, shape: Shape) -> str:
    """The type of a parameter in the header of a case."""
    if isinstance(shape, tuple):
        return f"{{{', '.join(_notation(dims, element) for element in shape)}}}"
    return f"[{', '.join(dims)}] {shape}" if dims else shape


class _Generator:
    def __init__(self, draw: st.DrawFn, without: Collection[str]) -> None:
        self.draw = draw
        self.without = without
        self.mesh = self.chance(2)
        self.missing = self.mesh and "missing_neighbors" not in without and self.chance(2)
        self.names = 0
        self.is_scan = False
        #: Whether the current expression is in a branch of an `if_` in a stencil.
        self.is_in_branch = False
        #: Whether the current expression is an argument of `as_fieldop`.
        self.is_argument = False
        #: Whether the current statement or function has a `scan`.
        self.has_scan = False
        self.has_scan_function = False
        #: Whether the current statement or function has an `if_` between tuples, and whether
        #: it has a stencil with a tuple as argument and as result.
        self.has_tuple_if = self.has_stencil_of_tuple = False
        #: The parameters and their types.
        self.params: dict[str, tuple[Dims, Shape]] = {}
        #: What the names mean at the current place of the text.
        self.scope: dict[str, Any] = {}
        self.shifts: collections.Counter[str] = collections.Counter()
        self.left = {_I: _SHIFT_BUDGET, _K: _SHIFT_BUDGET}

    # -- Choices

    def pick(self, options: Collection[Any]) -> Any:
        return self.draw(st.sampled_from(list(options)))

    def chance(self, n: int) -> bool:
        """True in about one of `n` cases, and false in the simplest one."""
        return self.draw(st.integers(0, n - 1)) == n - 1

    def name(self, prefix: str) -> str:
        """A name for a binding, sometimes the one of an outer binding."""
        bound = [name for name in self.scope if name.startswith(prefix)]
        if bound and self.chance(6):
            return self.pick(bound)
        self.names += 1
        return f"{prefix}{self.names}"

    @contextlib.contextmanager
    def binding(self, names: Mapping[str, Any], *, only: bool = False) -> Iterator[None]:
        """Bind names, in addition to the ones in scope or instead of them."""
        outer = self.scope
        self.scope = {} if only else dict(outer)
        self.scope |= names
        try:
            yield
        finally:
            self.scope = outer

    def shape(self, depth: int = 1) -> Shape:
        if depth and self.chance(4):
            size = self.pick([2, 1, 3])
            if self.chance(3):
                return (self.shape(depth - 1),) * size
            return tuple(self.shape(depth - 1) for _ in range(size))
        return self.pick(_SCALARS)

    def dims(self) -> Dims:
        horizontal = self.pick([_V, _E]) if self.mesh else _I
        options: list[Dims] = [(horizontal, _K), (horizontal,)]
        if not self.mesh or "vertical_fields" not in self.without:
            options.append((_K,))
        return self.pick(options)

    # -- Scalar expressions

    def number(self, dtype: str) -> str:
        if dtype == "i1":
            return self.pick(["True", "False"])
        value = self.pick([1, 2, 0, 3, -1, -2])
        return str(value) if dtype == "i32" else f"{value}.0"

    def constant(self, shape: Shape) -> str:
        if isinstance(shape, tuple):
            return f"{{{', '.join(map(self.constant, shape))}}}"
        return self.number(shape)

    def convert(self, text: str, source: str, target: str) -> str:
        """The text of an expression of the type `target` that depends on the value."""
        if source == target:
            return text
        if target == "i1":
            return f"({text} > {'0' if source == 'i32' else '0.0'})"
        if source == "i1":
            one, zero = ("1", "0") if target == "i32" else ("1.0", "0.0")
            return f"(if {text} then {one} else {zero})"
        return f"cast_({text}, {'int32' if target == 'i32' else 'float64'})"

    def total(self, text: str, shape: Shape, dtype: str) -> str:
        """An expression that depends on all the scalars in a value."""
        if not isinstance(shape, tuple):
            return self.convert(text, shape, dtype)
        parts = [self.total(f"{text}[{i}]", element, dtype) for i, element in enumerate(shape)]
        return functools.reduce(lambda a, b: self.combine(a, b, dtype), parts)

    def combine(self, a: str, b: str, dtype: str) -> str:
        return f"xor_({a}, {b})" if dtype == "i1" else f"({a} + {b})"

    def leaf(self, text: str, shape: Shape, dtype: str) -> str:
        """One of the scalars in a value, converted to a type."""
        while isinstance(shape, tuple):
            index = self.draw(st.integers(0, len(shape) - 1))
            text, shape = f"{text}[{index}]", shape[index]
        return self.convert(text, shape, dtype)

    def path(self, it: _Iterator, target: str | None) -> tuple[list[str], bool]:
        """Shifts from the position of an iterator to a location, and whether it can be missing."""
        steps: list[str] = []
        at = it.at
        extra = 0 if self.is_scan and "scan_shift" in self.without else 2
        if "neighbor_chain" in self.without:
            extra = 0
        while target in _SIZES and (at != target or (len(steps) < extra and self.chance(4))):
            steps.append(f"{'V2E' if at == _V else 'E2V'}ₒ, {self.pick([0, 1])}")
            at = _E if at == _V else _V
        return steps, self.missing and any(step.startswith("V2E") for step in steps)

    def distances(self, dims: Dims) -> list[str]:
        """Cartesian shifts, as far as the budget allows them."""
        steps: list[str] = []
        if self.is_scan and "scan_shift" in self.without:
            return steps
        for dim in (_I, _K):
            if dim in dims and self.left[dim] and self.chance(3):
                distance = self.pick([d for d in (1, -1, 2, -2) if abs(d) <= self.left[dim]])
                self.left[dim] -= abs(distance)
                self.shifts[dim] += abs(distance)
                steps.append(f"{dim}→{dim}, {distance}")
        return steps

    def read(self, name: str, it: _Iterator, dtype: str) -> str:
        """A scalar from the element that an iterator points to after some shifts."""
        steps, can_miss = self.path(it, _horizontal(it.dims))
        steps += self.distances(it.dims)
        if len(steps) > 1 and self.chance(3):
            shifted = name
            for step in steps:
                shifted = f"⟪{step}⟫({shifted})"
        else:
            shifted = f"⟪{', '.join(steps)}⟫({name})" if steps else name
        value = self.leaf(f"(·{shifted})", it.shape, dtype)
        if can_miss:
            return f"(if can_deref({shifted}) then {value} else {self.number(dtype)})"
        return value

    def neighbors(self, name: str, it: _Iterator, dtype: str, depth: int) -> tuple[str, str]:
        """A list, and the location of its neighbors."""
        horizontal = _horizontal(it.dims)
        source = _V if horizontal == _E else _E
        steps, can_miss = self.path(it, source)
        hypothesis.assume(not can_miss)
        shifted = f"⟪{', '.join(steps)}⟫({name})" if steps else name
        text = f"neighbors({'V2E' if source == _V else 'E2V'}ₒ, {shifted})"
        if it.shape != dtype or (depth and self.chance(3)):
            assert isinstance(it.shape, str)
            x, y = self.name("x"), self.name("y")
            with self.binding({x: it.shape, y: dtype}, only=True):
                body = self.value(dtype, depth - 1, {x} if x != y else {y})
            if x == y:
                return f"map_list(λ({x}) → {self.convert(x, it.shape, dtype)})({text})", source
            text = f"map_list(λ({x}, {y}) → {body})({text}, make_const_list({self.number(dtype)}))"
        return text, source

    def reduction(self, name: str, it: _Iterator, dtype: str, depth: int) -> str:
        list_, source = self.neighbors(name, it, dtype, depth)
        complete = source == _E or not self.missing
        if complete and "list_get" not in self.without and self.chance(4):
            return f"list_get({self.pick([0, 1])}, {list_})"
        if dtype != "i1" and self.chance(2):
            return f"reduce({self.pick(['plus', 'maximum', 'minimum'])}, {self.number(dtype)})({list_})"
        state, x = "acc", self.name("x")
        with self.binding({state: dtype, x: dtype}, only=True):
            body = self.value(dtype, depth - 1, {state, x})
        return f"reduce(λ({state}, {x}) → {body}, {self.number(dtype)})({list_})"

    def compare(self, a: str, b: str) -> str:
        symbol = self.pick(["<", ">=", "==", "<=", ">", "not_eq"])
        return f"not_eq({a}, {b})" if symbol == "not_eq" else f"{a} {symbol} {b}"

    def operation(self, dtype: str, depth: int) -> str:
        def operand(dtype: str = dtype) -> str:
            return self.scalar(dtype, depth - 1)

        if dtype == "i1":
            kind = self.pick(["compare", "logic", "not"])
            if kind == "compare":
                other = self.pick(["i32", "f64"])
                return f"({self.compare(operand(other), operand(other))})"
            if kind == "logic":
                return f"({operand()} {self.pick(['∧', '∨'])} {operand()})"
            return f"(¬{operand()})"
        options = ["+", "-", "×", "neg", "abs"]
        if dtype == "i32" or "minimum_maximum" not in self.without:
            options += ["minimum", "maximum"]
        if dtype == "f64" or "integer_division" not in self.without:
            options.append("/")
        kind = self.pick(options)
        if kind == "/":
            return f"({operand()} / {self.pick(['2', '-4']) + ('.0' if dtype == 'f64' else '')})"
        if kind in ("neg", "abs"):
            return f"{kind}({operand()})"
        if kind in ("minimum", "maximum"):
            return f"{kind}({operand()}, {operand()})"
        return f"({operand()} {kind} {operand()})"

    def scalar(self, dtype: str, depth: int) -> str:
        """A scalar in the body of a stencil or of another function on scalars."""
        iterators = {name: x for name, x in self.scope.items() if isinstance(x, _Iterator)}
        values = {name: x for name, x in self.scope.items() if name not in iterators}
        options = ["constant", *["read"] * 3 * bool(iterators), *["name"] * 3 * bool(values)]
        if depth > 0:
            options += ["operation"] * 3 + ["if", "let"]
            options += ["lift"] * (bool(iterators) and "lift" not in self.without)
            lists = {
                name: it
                for name, it in iterators.items()
                if _horizontal(it.dims) in _SIZES
                and _is_scalar(it.shape)
                and ("neighbor_chain" not in self.without or it.at != _horizontal(it.dims))
            }
            if not (self.is_in_branch and "if_neighbors" in self.without):
                options += ["reduction"] * 6 * bool(lists)
        match self.pick(options):
            case "read":
                name = self.pick(iterators)
                return self.read(name, iterators[name], dtype)
            case "name":
                name = self.pick(values)
                return self.leaf(name, values[name], dtype)
            case "operation":
                return self.operation(dtype, depth)
            case "if":
                cond = self.scalar("i1", depth - 1)
                outer, self.is_in_branch = self.is_in_branch, True
                a, b = (self.scalar(dtype, depth - 1) for _ in range(2))
                self.is_in_branch = outer
                return f"(if {cond} then {a} else {b})"
            case "let":
                shape = self.shape(0 if "let_tuple" in self.without else 1)
                x = self.name("x")
                value = self.value(shape, depth - 1)
                with self.binding({x: shape}):
                    return f"(λ({x}) → {self.value(dtype, depth - 1, {x})})({value})"
            case "lift":
                return self.lift(iterators, dtype, depth)
            case "reduction":
                name = self.pick(lists)
                return self.reduction(name, lists[name], dtype, depth)
        return self.number(dtype)

    def lift(self, iterators: Mapping[str, _Iterator], dtype: str, depth: int) -> str:
        """The value of a lifted stencil, which can be shifted like an argument."""
        if self.mesh and "two_locations" in self.without:
            iterators = {n: it for n, it in iterators.items() if _horizontal(it.dims) in _SIZES}
        if "lift_tuple" in self.without:
            iterators = {n: it for n, it in iterators.items() if _is_scalar(it.shape)}
        if not iterators:
            return self.number(dtype)
        names = self.draw(st.lists(self.sampled(iterators), min_size=1, max_size=2, unique=True))
        its = [iterators[name] for name in names]
        horizontal = its[0].at
        if horizontal in _SIZES:
            horizontal = self.pick([_V, _E])
        dims = tuple(d for d in (_I, _K) if any(d in it.dims for it in its))
        if horizontal in _SIZES:
            dims = (horizontal, *dims)
        inner = {f"j{i}": dataclasses.replace(it, at=horizontal) for i, it in enumerate(its)}
        shape = self.shape()
        with self.binding(inner, only=True):
            stencil = f"λ({', '.join(inner)}) → {self.value(shape, depth - 1, inner)}"
        lifted, x = f"(↑({stencil}))({', '.join(names)})", self.name("i")
        it = _Iterator(dims, shape, its[0].at)
        if self.chance(2):
            return self.read(lifted, it, dtype)
        with self.binding({x: it}):
            return f"(λ({x}) → {self.value(dtype, depth - 1, {x})})({lifted})"

    def sampled(self, options: Collection[Any]) -> st.SearchStrategy:
        return st.sampled_from(list(options))

    def value(self, shape: Shape, depth: int, used: Collection[str] = ()) -> str:
        """An element of a field, in which each of the given names occurs."""
        if isinstance(shape, tuple):
            first, *others = shape
            elements = [self.value(first, depth, used), *(self.value(s, depth) for s in others)]
            return f"{{{', '.join(elements)}}}"
        text = self.scalar(shape, depth)
        for name in used:
            if name in _tokens(text):
                continue
            what = self.scope[name]
            is_iterator = isinstance(what, _Iterator)
            read = self.read(name, what, shape) if is_iterator else self.leaf(name, what, shape)
            text = self.combine(text, read, shape)
        return text

    # -- Expressions on fields

    def param(self, dims: Dims, shape: Shape) -> str:
        """A parameter of a type, an existing or a new one."""
        prefix = "a" if dims else "n"
        names = [name for name, type_ in self.params.items() if type_ == (dims, shape)]
        names = [name for name in names if name[0] == prefix and name not in self.scope]
        if names and self.chance(2):
            return self.pick(names)
        name = f"{prefix}{len(self.params)}"
        self.params[name] = (dims, shape)
        return name

    def named(self, dims: Dims, shape: Shape) -> str:
        """The name of a field: something bound by the text, or a parameter."""
        names = [name for name, type_ in self.scope.items() if type_ == (dims, shape)]
        return self.pick(names) if names and not self.chance(3) else self.param(dims, shape)

    def condition(self) -> str:
        if self.chance(2):
            return f"({self.param((), 'i32')} {self.pick(['<', '>='])} {self.pick([1, 0])})"
        return self.param((), "i1")

    def argument_dims(self, dims: Dims) -> Dims:
        """Dimensions of a field that a stencil on `dims` can read."""
        horizontal = _horizontal(dims)
        options: list[Dims] = [dims, dims]
        if horizontal in _SIZES:
            options += [tuple(self.pick([_V, _E]) if d in _SIZES else d for d in dims)]
        if len(dims) == 2:
            options += [(dims[0],)]
            if horizontal not in _SIZES or "vertical_fields" not in self.without:
                options += [(dims[1],)]
        return self.pick([*options, ()])

    def field(self, dims: Dims, shape: Shape, depth: int) -> str:
        options = ["name"]
        if depth > 0:
            options += ["let"] * 2
            if _is_scalar(shape) or "tuple_results" not in self.without:
                options += ["stencil"] * 6
                if _K in dims and not (self.has_scan and "scan_of_scan" in self.without):
                    options += ["scan"] * 3 * ("scan" not in self.without)
            can_have_tuple_if = "tuple_if" not in self.without and not (
                self.has_stencil_of_tuple and "tuple_if_stencil_of_tuple" in self.without
            )
            if _is_scalar(shape) or can_have_tuple_if:
                options += ["if"] * ("field_if" not in self.without)
            options += ["concat_where"] * 2 * ("concat_where" not in self.without)
            options += ["broadcast"] * (len(dims) == 2 and _is_scalar(shape))
            if self.is_argument or "index_assigned" not in self.without:
                options += ["index"] * (len(dims) == 1 and shape == "i32")
            if "tuple_fields" not in self.without:
                options += ["tuple_get"] * ("tuple_get" not in self.without)
                options += ["tuple"] * 3 * isinstance(shape, tuple)
                is_uniform = isinstance(shape, tuple) and len(set(shape)) == 1
                options += ["map_tuple"] * 3 * is_uniform
            options += (
                ["call"]
                * 2
                * any(
                    isinstance(f, _Function) and (f.dims, f.shape) == (dims, shape)
                    for f in self.scope.values()
                )
            )
        return getattr(self, f"field_{self.pick(options)}")(dims, shape, depth)

    def field_name(self, dims: Dims, shape: Shape, depth: int) -> str:
        return self.named(dims, shape)

    def arguments(self, dims: Dims, result: Shape, depth: int) -> tuple[dict[str, _Iterator], str]:
        """Arguments of a stencil, and the iterators for them. The first one has all dimensions."""
        its: dict[str, _Iterator] = {}
        args = []
        for i in range(self.pick([1, 2, 3])):
            arg_dims = self.argument_dims(dims) if i else dims
            shape = self.shape(1 if arg_dims and "tuple_fields" not in self.without else 0)
            if isinstance(shape, tuple) and isinstance(result, tuple):
                if self.has_tuple_if and "tuple_if_stencil_of_tuple" in self.without:
                    shape = self.shape(0)
                else:
                    self.has_stencil_of_tuple = True
            its[f"i{i}"] = _Iterator(arg_dims, shape, _horizontal(dims))
            outer, self.is_argument = self.is_argument, True
            args.append(self.field(arg_dims, shape, depth) if arg_dims else self.param((), shape))
            self.is_argument = outer
        return its, ", ".join(args)

    def body(self, shape: Shape, depth: int, its: Mapping[str, _Iterator], state: str = "") -> str:
        """The result of a stencil or of a step of a `scan`."""
        names = [state, *its] if state else [*its]
        if "unread_arguments" not in self.without:
            return self.value(shape, depth, names)
        text = self.value(shape, depth, [state] if state else [])
        first, name = shape, self.name("x")
        while isinstance(first, tuple):
            first = first[0]
        total = self.constant(first)
        for n in its:
            steps, can_miss = self.path(its[n], _horizontal(its[n].dims))
            shifted = f"⟪{', '.join(steps)}⟫({n})" if steps else n
            read = self.total(f"(·{shifted})", its[n].shape, first)
            if can_miss:
                read = f"(if can_deref({shifted}) then {read} else {self.number(first)})"
            total = self.combine(total, read, first)

        def rebuilt(shape: Shape, text: str, is_first: bool) -> str:
            if isinstance(shape, tuple):
                parts = (
                    rebuilt(e, f"{text}[{i}]", is_first and i == 0) for i, e in enumerate(shape)
                )
                return f"{{{', '.join(parts)}}}"
            return self.combine(text, total, shape) if is_first else text

        if isinstance(shape, str):
            return self.combine(text, total, shape)
        return f"(λ({name}) → {rebuilt(shape, name, True)})({text})"

    def field_stencil(self, dims: Dims, shape: Shape, depth: int) -> str:
        its, args = self.arguments(dims, shape, depth - 1)
        with self.binding(its, only=True):
            body = self.body(shape, self.pick([1, 2, 0, 3]), its)
        return f"as_fieldop(λ({', '.join(its)}) → {body})({args})"

    def field_scan(self, dims: Dims, shape: Shape, depth: int) -> str:
        self.has_scan = True
        its, args = self.arguments(dims, shape, depth - 1)
        if "scan_shift" in self.without:
            hypothesis.assume(all(_horizontal(it.dims) in (None, it.at) for it in its.values()))
        with self.binding({"s": shape, **its}, only=True):
            self.is_scan = True
            body = self.body(shape, self.pick([1, 2, 0]), its, "s")
            self.is_scan = False
        forward = self.pick(["True", "False"])
        function = f"λ({', '.join(['s', *its])}) → {body}"
        return f"as_fieldop(scan({function}, {forward}, {self.constant(shape)}, {_K}))({args})"

    def field_let(self, dims: Dims, shape: Shape, depth: int) -> str:
        bound = (self.pick([dims, dims, self.dims()]), self.pick([shape, self.shape()]))
        if "tuple_fields" in self.without and not _is_scalar(bound[1]):
            bound = (dims, "i32")
        name, value = self.name("t"), self.field(*bound, depth - 1)
        with self.binding({name: bound}):
            return f"(λ({name}) → {self.field(dims, shape, depth - 1)})({value})"

    def field_if(self, dims: Dims, shape: Shape, depth: int) -> str:
        self.has_tuple_if |= isinstance(shape, tuple)
        first, second = (self.field(dims, shape, depth - 1) for _ in range(2))
        return f"(if {self.condition()} then {first} else {second})"

    def field_concat_where(self, dims: Dims, shape: Shape, depth: int) -> str:
        dim = self.pick(dims)

        def compare() -> str:
            return self.compare(dim, self.pick(["1", "0", "2", "4"]))

        condition = compare()
        if self.chance(3):
            condition = f"{condition} {self.pick(['∧', '∨'])} {compare()}"
        first, second = (self.field(dims, shape, depth - 1) for _ in range(2))
        if _is_scalar(shape) and self.chance(4):
            second = self.constant(shape)
        if self.chance(2):
            first, second = second, first
        return f"concat_where({condition}, {first}, {second})"

    def field_broadcast(self, dims: Dims, shape: Shape, depth: int) -> str:
        without_vertical = self.mesh and "vertical_fields" in self.without
        small = (dims[0] if without_vertical else self.pick(dims),)
        return f"broadcast({self.field(small, shape, depth - 1)}, {{{', '.join(dims)}}})"

    def field_index(self, dims: Dims, shape: Shape, depth: int) -> str:
        return f"index({dims[0]})"

    def field_tuple(self, dims: Dims, shape: Shape, depth: int) -> str:
        assert isinstance(shape, tuple)
        return f"{{{', '.join(self.field(dims, element, depth - 1) for element in shape)}}}"

    def field_tuple_get(self, dims: Dims, shape: Shape, depth: int) -> str:
        shapes = [shape, *(self.shape(0) for _ in range(self.pick([1, 0])))]
        if self.chance(2):
            shapes.reverse()
        return f"{self.field(dims, tuple(shapes), depth - 1)}[{shapes.index(shape)}]"

    def field_map_tuple(self, dims: Dims, shape: Shape, depth: int) -> str:
        assert isinstance(shape, tuple)
        source = self.pick([shape[0], self.shape(0)])
        name = self.name("t")
        with self.binding({name: (dims, source)}):
            body = self.field(dims, shape[0], depth - 1)
        argument = self.field(dims, (source,) * len(shape), depth - 1)
        operator = "tree_map_tuple" if _is_scalar(source) and self.chance(2) else "map_tuple"
        return f"{operator}(λ({name}) → {body})({argument})"

    def field_call(self, dims: Dims, shape: Shape, depth: int) -> str:
        functions = {name: f for name, f in self.scope.items() if isinstance(f, _Function)}
        name = self.pick([n for n, f in functions.items() if (f.dims, f.shape) == (dims, shape)])
        # A function can be applied to its own result, so its shifts count for every call.
        self.shifts += functions[name].shifts
        return f"{name}({self.field(dims, shape, depth - 1)})"

    # -- Programs

    def domain(self, dims: Dims, halo: Mapping[str, int]) -> str:
        ranges = ", ".join(
            f"{dim}: [{start}, {stop}[" for dim, (start, stop) in self.ranges(dims, halo).items()
        )
        return f"{'u' if self.mesh else 'c'}⟨ {ranges} ⟩"

    def ranges(self, dims: Dims, halo: Mapping[str, int]) -> dict[str, tuple[int, int]]:
        return {
            dim: (0, _SIZES[dim]) if dim in _SIZES else (-halo[dim], _SIZE + halo[dim])
            for dim in dims
        }

    def statement(self) -> tuple[str, Dims, Shape, collections.Counter[str], str]:
        dims = self.dims()
        shape = self.shape(0 if "tuple_fields" in self.without else 2)
        self.shifts = collections.Counter()
        # A function can be called in every statement.
        self.has_scan = self.has_scan_function
        self.has_tuple_if = self.has_stencil_of_tuple = False
        expr = self.field(dims, shape, self.pick([2, 1, 3]))
        name = f"out{len(self.params)}"
        self.params[name] = (dims, shape)
        # The statements after this one can read what it assigns.
        self.scope[name] = (dims, shape)
        return name, dims, shape, self.shifts, expr

    def function(self) -> str:
        dims, shape = self.dims(), self.pick(_SCALARS)
        self.shifts = collections.Counter()
        outer, self.params = self.params, {}
        with self.binding({"t0": (dims, shape)}):
            body = self.field(dims, shape, 2)
        # A function has no access to the parameters of the program.
        hypothesis.assume(not self.params)
        self.params = outer
        self.has_scan_function = self.has_scan
        self.scope["f"] = _Function(dims, shape, self.shifts)
        return f"f = λ(t0) → {body};"

    def program(self) -> str:
        """The text of a case, without its output."""
        lines = [self.function()] if self.chance(4) else []
        statements = [self.statement() for _ in range(self.pick([1, 2, 3]))]
        body = []
        halo: collections.Counter[str] = collections.Counter()
        halos = {}
        for name, dims, shape, shifts, expr in reversed(statements):
            halos[name] = dict(halo)

            def domains(shape: Shape, dims: Dims = dims) -> str:
                if isinstance(shape, tuple):
                    return f"{{{', '.join(map(domains, shape))}}}"
                return self.domain(dims, halo)

            body.append(f"{name} @ {domains(shape)} ← {expr};")
            halo = halo + shifts
        if "if_stmt" not in self.without and self.chance(4):
            body[0] = f"if ({self.condition()}) {{ {body[0]} }} else {{ }}"
        lines += reversed(body)
        self.halos = {name: halos.get(name, halo) for name in self.params}
        header = {
            "rule": "gtir-sem-program",
            "expect": "accept",
            "params": ", ".join(f"{n}: {_notation(*type_)}" for n, type_ in self.params.items()),
            "offsets": _OFFSETS if self.mesh else "",
            "input": self.input(),
            "tables": _TABLES[self.missing] if self.mesh else "",
        }
        comments = [f"# {key}: {value}" for key, value in header.items() if value]
        text = "\n  ".join([f"p({', '.join(self.params)}) {{", *lines])
        return "\n".join([*comments, "", f"{text}\n}}\n"])

    def input(self) -> str:
        """The values of all parameters. The targets have elements around the assigned ones."""
        source = random.Random(self.draw(st.integers(0, 99)))

        def element(dtype: str) -> str:
            if dtype == "i1":
                return source.choice(["false", "true"])
            return str(source.randint(-9, 9) if dtype == "i32" else source.randint(-9, 9) / 2)

        def nested(sizes: list[int], dtype: str) -> str:
            if not sizes:
                return element(dtype)
            return f"[{', '.join(nested(sizes[1:], dtype) for _ in range(sizes[0]))}]"

        def value(dims: Dims, shape: Shape, halo: Mapping[str, int]) -> str:
            if isinstance(shape, tuple):
                return f"[{', '.join(value(dims, s, halo) for s in shape)}]"
            if not dims:
                return element(shape)
            ranges = self.ranges(dims, halo).values()
            values = nested([stop - start for start, stop in ranges], shape)
            return f"{{start = {[start for start, _ in ranges]}, values = {values}}}"

        halos = {
            name: collections.Counter({_I: halo.get(_I, 0) + 1, _K: halo.get(_K, 0) + 1})
            for name, halo in self.halos.items()
        }
        return ", ".join(f"{n} = {value(*type_, halos[n])}" for n, type_ in self.params.items())


def _tokens(text: str) -> set[str]:
    return set("".join(c if c.isalnum() or c == "_" else " " for c in text).split())


@dataclasses.dataclass(frozen=True)
class RandomProgram:
    """A random program with its data.

    Attributes:
        text: The text of a case for it, without its output.
        execution: The program and its data. The outputs are the ones of the interpreter.
    """

    text: str = dataclasses.field(repr=False)
    execution: programs.Execution = dataclasses.field(repr=False)


def load(text: str) -> RandomProgram:
    """Run the text of a random program on the reference interpreter.

    Raises:
        Undefined: If the result of the program is undefined.
    """
    header, source = core.split_header(text)
    extra = {key: value for key, value in header.items() if key not in ("rule", "expect")}
    case = core.Case(
        *("random/program", pathlib.Path(), header["rule"], "accept", None, None), extra, source
    )
    execution = programs.load_execution(case)
    type_checker.check_program(execution.program, execution.offsets)
    results = interpreter.run(
        execution.program, execution.offsets, execution.tables, execution.inputs, {}
    )
    outputs = {name: value for name, value in results.items() if name.startswith("out")}
    return RandomProgram(text, dataclasses.replace(execution, outputs=outputs))


@st.composite
def random_texts(draw: st.DrawFn, without: Collection[str] = ()) -> str:
    """The texts of the programs, which can have an undefined result."""
    return _Generator(draw, without).program()


@st.composite
def random_programs(draw: st.DrawFn, without: Collection[str] = ()) -> RandomProgram:
    """Programs with a defined result.

    Args:
        draw: Given by `hypothesis`.
        without: Names from `EXCLUSIONS` of constructs that the programs must not have.
    """
    text = draw(random_texts(without))
    try:
        return load(text)
    except Undefined as error:
        hypothesis.event(f"undefined: {error.rule}")
        hypothesis.reject()
