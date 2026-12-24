# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""The scalar operations of GTIR, following the scalars chapter of its definition.

A scalar is a NumPy scalar, which has the type of the GTIR value. Integers are computed
exactly, as Python integers. Floating-point operations are those of IEEE 754.
"""

from __future__ import annotations

import fractions
import math
import operator
from collections.abc import Callable
from typing import Any, Final, NoReturn

import numpy as np

from .undefined import Undefined, implements


def _undefined(rule: str, message: str) -> NoReturn:
    raise Undefined(f"gtir-scalar-{rule}", message)


def _is_integer(a: np.generic) -> bool:
    return isinstance(a, np.integer)


def _integer(rule: str, value: int, dtype: np.dtype) -> np.generic:
    info = np.iinfo(dtype)
    if not info.min <= value <= info.max:
        _undefined(rule, f"{value} is not a value of the type '{dtype}'.")
    return dtype.type(value)


def _arithmetic(fun: Callable[[Any, Any], Any]) -> Callable[..., np.generic]:
    def apply(a: np.generic, b: np.generic) -> np.generic:
        if _is_integer(a):
            return _integer("integer", fun(int(a), int(b)), a.dtype)
        return fun(a, b)

    return apply


@implements("gtir-scalar-integer", "gtir-scalar-float")
def _neg(a: np.generic) -> np.generic:
    return _integer("integer", -int(a), a.dtype) if _is_integer(a) else -a


@implements("gtir-scalar-integer", "gtir-scalar-float")
def _abs(a: np.generic) -> np.generic:
    return _integer("integer", abs(int(a)), a.dtype) if _is_integer(a) else abs(a)


def _quotient(rule: str, a: np.generic, b: np.generic) -> fractions.Fraction:
    if b == 0:
        _undefined(rule, "division of an integer by zero.")
    return fractions.Fraction(int(a), int(b))


@implements("gtir-scalar-divides")
def _divides(a: np.generic, b: np.generic) -> np.generic:
    if _is_integer(a):
        return _integer("divides", math.trunc(_quotient("divides", a, b)), a.dtype)
    return a / b


@implements("gtir-scalar-floordiv")
def _floordiv(a: np.generic, b: np.generic) -> np.generic:
    if _is_integer(a):
        return _integer("floordiv", math.floor(_quotient("floordiv", a, b)), a.dtype)
    if b == 0 or not (np.isfinite(a) and np.isfinite(b)):
        return np.floor(a / b)
    return a.dtype.type(math.floor(fractions.Fraction(float(a)) / fractions.Fraction(float(b))))


@implements("gtir-scalar-mod")
def _mod(a: np.generic, b: np.generic) -> np.generic:
    if _is_integer(a):
        floor = math.floor(_quotient("mod", a, b))
        return _integer("mod", int(a) - floor * int(b), a.dtype)
    remainder = np.fmod(a, b)
    return remainder + b if remainder != 0 and (remainder < 0) != (b < 0) else remainder


@implements("gtir-scalar-fmod")
def _fmod(a: np.generic, b: np.generic) -> np.generic:
    return np.fmod(a, b)


def _extremum(smaller: bool) -> Callable[..., np.generic]:
    @implements("gtir-scalar-minimum")
    def apply(a: np.generic, b: np.generic) -> np.generic:
        for x in (a, b):
            if x != x:
                return x
        return a if (a < b) == smaller else b

    return apply


@implements("gtir-scalar-power")
def _power(a: np.generic, b: np.generic) -> np.generic:
    if _is_integer(a):
        if b < 0:
            _undefined("power", "negative power of an integer.")
        return _integer("power", int(a) ** int(b), a.dtype)
    return a.dtype.type(np.power(np.float64(a), np.float64(b)))


def _function(fun: Callable[[np.float64], Any]) -> Callable[..., np.generic]:
    @implements("gtir-scalar-math")
    def apply(a: np.generic) -> np.generic:
        return a.dtype.type(fun(np.float64(a)))

    return apply


def _gamma(a: np.float64) -> float:
    if a == -math.inf or (a <= 0 and a == np.floor(a)):
        _undefined("math", f"gamma({a}).")
    try:
        return math.gamma(a)
    except OverflowError:
        return math.inf


def _rounding(fun: Callable[[np.generic], np.generic]) -> Callable[..., np.generic]:
    return implements("gtir-scalar-rounding")(lambda a: fun(a))


def _predicate(fun: Callable[[np.generic], np.bool_]) -> Callable[..., np.generic]:
    return implements("gtir-scalar-predicates")(lambda a: np.bool_(fun(a)))


def _comparison(fun: Callable[[Any, Any], Any]) -> Callable[..., np.generic]:
    return implements("gtir-scalar-compare")(lambda a, b: np.bool_(fun(a, b)))


def _logic(fun: Callable[..., Any]) -> Callable[..., np.generic]:
    return implements("gtir-scalar-logic")(lambda *args: np.bool_(fun(*map(bool, args))))


@implements("gtir-scalar-cast")
def cast(a: np.generic, dtype: np.dtype) -> np.generic:
    if dtype.kind == "b":
        return np.bool_(a != 0)
    if dtype.kind == "f":
        return dtype.type(a)
    if not np.isfinite(a):
        _undefined("cast", f"{a} as an integer.")
    return _integer("cast", math.trunc(a) if a.dtype.kind == "f" else int(a), dtype)


@implements("gtir-scalar-literal")
def literal(value: str, dtype: np.dtype) -> np.generic:
    if dtype.kind == "b":
        return np.bool_({"True": True, "False": False}[value])
    return dtype.type(float(value)) if dtype.kind == "f" else dtype.type(int(value))


for _rule in ("integer", "float"):
    implements(f"gtir-scalar-{_rule}")(_arithmetic)

OPERATIONS: Final[dict[str, Callable[..., np.generic]]] = {
    "plus": _arithmetic(operator.add),
    "minus": _arithmetic(operator.sub),
    "multiplies": _arithmetic(operator.mul),
    "neg": _neg,
    "abs": _abs,
    "divides": _divides,
    "floordiv": _floordiv,
    "mod": _mod,
    "fmod": _fmod,
    "minimum": _extremum(smaller=True),
    "maximum": _extremum(smaller=False),
    "power": _power,
    **{
        name: _function(getattr(np, name))
        for name in (
            *("sin", "cos", "tan", "arcsin", "arccos", "arctan"),
            *("sinh", "cosh", "tanh", "arcsinh", "arccosh", "arctanh"),
            *("sqrt", "cbrt", "exp", "log"),
        )
    },
    "gamma": _function(_gamma),
    **{name: _rounding(getattr(np, name)) for name in ("floor", "ceil", "trunc")},
    **{name: _predicate(getattr(np, name)) for name in ("isfinite", "isinf", "isnan")},
    "eq": _comparison(operator.eq),
    "not_eq": _comparison(operator.ne),
    "less": _comparison(operator.lt),
    "less_equal": _comparison(operator.le),
    "greater": _comparison(operator.gt),
    "greater_equal": _comparison(operator.ge),
    "and_": _logic(lambda a, b: a and b),
    "or_": _logic(lambda a, b: a or b),
    "xor_": _logic(lambda a, b: a != b),
    "not_": _logic(lambda a: not a),
}


def is_infinite_bound(value: Any) -> bool:
    """Whether a value is one of `∞` and `-∞`, which are not numbers of a type."""
    return isinstance(value, float) and not isinstance(value, np.generic)


@implements("gtir-scalar-infinity")
def with_infinity(name: str, *args: Any) -> Any:
    """Apply an operation to operands of which at least one is `∞` or `-∞`."""
    if len(args) == 2 and not all(map(is_infinite_bound, args)):
        if name in ("minimum", "maximum"):
            return min(args) if name == "minimum" else max(args)
        if name == "plus":
            return next(filter(is_infinite_bound, args))
        if name in ("eq", "not_eq", "less", "less_equal", "greater", "greater_equal"):
            return OPERATIONS[name](*args)
    _undefined("infinity", f"'{name}' of an infinity.")
