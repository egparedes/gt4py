# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

from collections.abc import Iterable
from typing import Any, Callable, Optional, TypeVar

from gt4py.next.iterator import ir as itir
from gt4py.next.iterator.ir_utils import ir_makers as im
from gt4py.next.type_system import type_info, type_specifications as ts


# TODO(tehrengruber): The code quality of this function is poor. We should rewrite it.
def process_elements(
    process_func: Callable[..., itir.Expr],
    objs: itir.Expr | Iterable[itir.Expr],
    current_el_type: ts.TypeSpec,
    arg_types: Optional[Iterable[ts.TypeSpec]] = None,
) -> itir.FunCall:
    """
    Recursively applies a processing function to all primitive constituents of a tuple or
    named collection.

    Arguments:
        process_func: A callable that takes an itir.Expr representing a leaf-element of `objs`.
            If multiple `objs` are given the callable takes equally many arguments.
        objs: The object whose elements are to be transformed.
        current_el_type: A type with the same structure as the elements of `objs`. The leaf-types
            are not used and thus not relevant.
        arg_types: If provided, a tuple of the type of each argument is passed to `process_func` as last argument.
            Note, that `arg_types` might coincide with `(current_el_type,)*len(objs)`, but not necessarily,
            in case of implicit broadcasts.
    """
    if isinstance(objs, itir.Expr):
        objs = (objs,)

    var_names = tuple(f"__val_{itir.lenient_ir_fingerprinter(obj)}" for obj in objs)
    # Note: The same `var_name` might appear multiple times if the same object appears multiple
    # times. Since we use a dict to collect the bound variables, this is fine.
    bound_vars = {var_name: obj for var_name, obj in zip(var_names, objs)}
    body = _process_elements_impl(
        process_func,
        tuple(im.ref(var_name) for var_name in var_names),
        current_el_type,
        arg_types=arg_types,
    )

    return im.let(*bound_vars.items())(body)


T = TypeVar("T", bound=itir.Expr, covariant=True)


def _process_elements_impl(
    process_func: Callable[..., itir.Expr],
    _current_el_exprs: Iterable[T],
    current_el_type: ts.TypeSpec,
    arg_types: Optional[Iterable[ts.TypeSpec]],
) -> itir.Expr:
    current_el_exprs = tuple(_current_el_exprs)

    # Called with the leaf of `current_el_type`, the leaf of each of the `arg_types`, and the path.
    def process_leaf(_: ts.TypeSpec, *el_arg_types_and_path: Any) -> itir.Expr:
        *el_arg_types, path = el_arg_types_and_path
        el_exprs = (
            im.tuple_get_path(path, current_el_expr) for current_el_expr in current_el_exprs
        )
        if arg_types is None:
            return process_func(*el_exprs)
        return process_func(*el_exprs, tuple(el_arg_types))

    return type_info.tree_map_type(
        process_leaf,
        result_collection_constructor=lambda _, elements: im.make_tuple(*elements),
        with_path_arg=True,
    )(current_el_type, *(arg_types or ()))
