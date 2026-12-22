# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

from __future__ import annotations

import functools
import inspect
import itertools
import types
from collections.abc import Callable
from typing import Any, ClassVar, Final, TypeGuard, TypeVar, cast

from gt4py.eve import utils as eve_utils


_T = TypeVar("_T")


GT4PY_CLASS_METADATA_NS: Final[str] = "GT4PY_META"


def gt4py_metadata(**kwargs: Any) -> dict[str, dict[str, Any]]:
    """
    Helper function to store dataclass/datamodel field metadata within a GT4Py namespace.

    Individual fields can opt out of fingerprinting with
    `foo = field(..., metadata=gt4py_metadata(fingerprint=False))`.
    """
    return {GT4PY_CLASS_METADATA_NS: kwargs}


class RecursionGuard:
    """
    Context manager to guard against inifinite recursion.

    >>> def foo(i):
    ...     with RecursionGuard(i):
    ...         if i % 2 == 0:
    ...             foo(i)
    ...     return i
    >>> foo(3)
    3
    >>> foo(2)  # doctest:+ELLIPSIS
    Traceback (most recent call last):
        ...
    gt4py.next.utils.RecursionGuard.RecursionDetected
    """

    guarded_objects: ClassVar[set[int]] = set()

    obj: Any

    class RecursionDetected(Exception):
        pass

    def __init__(self, obj: Any):
        self.obj = obj

    def __enter__(self) -> None:
        if id(self.obj) in self.guarded_objects:
            raise self.RecursionDetected()
        self.guarded_objects.add(id(self.obj))

    def __exit__(self, *exc: Any) -> None:
        self.guarded_objects.remove(id(self.obj))


def is_tuple_of(v: Any, t: type[_T]) -> TypeGuard[tuple[_T, ...]]:
    return isinstance(v, tuple) and all(isinstance(e, t) for e in v)


_T1 = TypeVar("_T1")
_T2 = TypeVar("_T2")


def equalize_tuple_structure(
    d1: _T1, d2: _T2, *, fill_value: Any, bidirectional: bool = True
) -> tuple[_T1, _T2]:
    """
    Given two values or tuples thereof equalize their structure.

    If one of the arguments is a tuple the argument will be promoted to a tuple of the same
    structure.

    >>> equalize_tuple_structure((1,), (2, 3), fill_value=None) == (
    ...     (1, None),
    ...     (2, 3),
    ... )
    True

    >>> equalize_tuple_structure(1, (2, 3), fill_value=None) == (
    ...     (1, 1),
    ...     (2, 3),
    ... )
    True

    If `bidirectional` is `False` only the second argument is equalized and an error is raised if
    the first argument would require promotion.
    """
    d1_is_tuple = isinstance(d1, tuple)
    d2_is_tuple = isinstance(d2, tuple)
    if not d1_is_tuple and d2_is_tuple:
        if not bidirectional:
            raise ValueError(f"Expected `{d2!s}` to have same structure as `{d1!s}`.")
        return equalize_tuple_structure(
            (d1,) * len(d2),  # type: ignore[arg-type] # ensured by condition above
            d2,
            fill_value=fill_value,
            bidirectional=bidirectional,
        )
    if d1_is_tuple and not d2_is_tuple:
        return equalize_tuple_structure(
            d1,
            (d2,) * len(d1),  # type: ignore[arg-type] # ensured by condition above
            fill_value=fill_value,
            bidirectional=bidirectional,
        )
    if d1_is_tuple and d2_is_tuple:
        if not bidirectional and len(d1) < len(d2):  # type: ignore[arg-type] # ensured by condition above
            raise ValueError(f"Expected `{d2!s}` to be longer than or equal to `{d1!s}`.")
        return tuple(  # type: ignore[return-value] # mypy not smart enough
            zip(
                *(
                    equalize_tuple_structure(
                        el1, el2, fill_value=fill_value, bidirectional=bidirectional
                    )
                    for el1, el2 in itertools.zip_longest(d1, d2, fillvalue=fill_value)  # type: ignore[call-overload] # d1, d2 are tuples
                )
            )
        )
    return d1, d2


def make_args_canonicalizer(
    signature: inspect.Signature,
    *,
    name: str | None = None,
) -> Callable[..., tuple[tuple, dict[str, Any]]]:
    """
    Create a call arguments canonicalizer function from a given signature.

    The canonicalizer returns the call arguments in a tuple with the
    following two items:

        - a tuple of values containing all the positional parameters
        - a dictionary of parameter names to values for all keyword-only parameters

    Args:
        signature: The signature for which to create the canonicalizer.

    Keyword Args:
        name: Name of the function for which the canonicalizer is created.

    """

    params = []
    pos_args = []
    key_args = []
    var_pos_arg: str | None = None
    var_key_arg: str | None = None

    for key, param in signature.parameters.items():
        match param.kind:
            case inspect.Parameter.POSITIONAL_ONLY | inspect.Parameter.POSITIONAL_OR_KEYWORD:
                pos_args.append(f"{key}")
            case inspect.Parameter.VAR_POSITIONAL:
                var_pos_arg = key
                pos_args.append(f"*{key}")
            case inspect.Parameter.KEYWORD_ONLY:
                key_args.append(f"'{key}': {key}")
            case inspect.Parameter.VAR_KEYWORD:
                var_key_arg = key
                key_args.append(f"**{key}")

        # Remove annotations to avoid issues in case `str(annotation)`
        # produces incorrect python expressions
        params.append(param.replace(annotation=param.empty))

    canonicalizer_signature = inspect.Signature(parameters=params)

    if len(pos_args) == 1:
        if var_pos_arg:
            # If there is only an '*args' parameter, we can just return it directly
            pos_args_tuple_expr = var_pos_arg
        else:
            pos_args_tuple_expr = f"({pos_args[0]},)"  # Add trailing comma to make it a tuple
    else:
        # In the regular case, assemble the output tuple with all positional arguments
        pos_args_tuple_expr = f"({str.join(', ', pos_args)})"

    if len(key_args) == 1 and var_key_arg:
        # If there is only a '**kwargs' parameter, we can just return it directly
        key_args_dict_expr = var_key_arg
    else:
        # In the regular case, assemble the output dictionary with all keyword arguments
        key_args_dict_expr = f"{{ {str.join(', ', key_args)} }}"

    canonicalize_func_name = f"canonicalize_args_for_{name}" if name else "canonicalize_args"
    canonicalizer_src = f"""
def {canonicalize_func_name}{canonicalizer_signature!s}:
    return {pos_args_tuple_expr}, {key_args_dict_expr}
"""
    namespace: dict[str, Any] = {}
    exec(canonicalizer_src, namespace)
    canonicalizer = namespace[canonicalize_func_name]

    return cast(Callable[..., tuple[tuple, dict[str, Any]]], canonicalizer)


@functools.cache
def make_args_canonicalizer_for_function(
    func: types.FunctionType,
) -> Callable[..., tuple[tuple, dict[str, Any]]]:
    return make_args_canonicalizer(inspect.signature(func), name=func.__name__)


def canonicalize_call_args(
    func: Callable,
    /,
    args: tuple,
    kwargs: dict[str, Any],
) -> tuple[tuple, dict[str, Any]]:
    """
    Canonicalize call arguments for a given function.

    Args:
        func: The function for which to canonicalize the call arguments.
        args: Positional arguments.
        kwargs: Keyword arguments.

    Returns:
        A tuple of positional arguments and a dictionary with keyword arguments.

    Note:
        This is a convenience wrapper around `make_args_canonicalizer_for_function`.
    """

    return make_args_canonicalizer_for_function(func)(*args, **kwargs)


class IDGeneratorPool(eve_utils.CustomDefaultDictBase):
    """
    Utility for providing unique IDs for each prefix.

    The use-case for this implementation is to provide a single IDGeneratorPool for the whole
    transformation pipeline, which ensure unique names (prefix+counter) across all transformations.

    The reason for this implementation of a single counter per prefix (over a global increasing counter)
    is that parts of the IR might still be stable when comparing different versions of a transformation.

    >>> uids = IDGeneratorPool()
    >>> next(uids["foo"])
    'foo_0'
    >>> next(uids["foo"])
    'foo_1'
    >>> next(uids["bar"])
    'bar_0'
    """

    def value_factory(self, prefix: str) -> eve_utils.SequentialIDGenerator:
        return eve_utils.SequentialIDGenerator(prefix=prefix)
