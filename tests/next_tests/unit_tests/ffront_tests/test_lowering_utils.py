# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import gt4py.next as gtx
from gt4py.next.ffront import lowering_utils
from gt4py.next.iterator import ir as itir
from gt4py.next.iterator.ir_utils import ir_makers as im
from gt4py.next.iterator.transforms import inline_lambdas
from gt4py.next.type_system import type_specifications as ts

TDim = gtx.Dimension("TDim")

float_type = ts.ScalarType(kind=ts.ScalarKind.FLOAT64)
int_type = ts.ScalarType(kind=ts.ScalarKind.INT32)
field_type = ts.FieldType(dims=[TDim], dtype=float_type)


def _call_f(expr: itir.Expr) -> itir.FunCall:
    return im.call("f")(expr)


def _inlined(expr: itir.Expr) -> itir.Expr:
    # `process_elements` binds the objects with a `let`, which is inlined for easier testing
    return inline_lambdas.InlineLambdas.apply(expr)


def test_process_elements_scalar():
    result = lowering_utils.process_elements(_call_f, im.ref("a"), float_type)

    assert _inlined(result) == im.call("f")("a")


def test_process_elements_nested_tuple():
    type_ = ts.TupleType(types=[ts.TupleType(types=[field_type, float_type]), field_type])

    result = lowering_utils.process_elements(_call_f, im.ref("a"), type_)

    assert _inlined(result) == im.make_tuple(
        im.make_tuple(
            im.call("f")(im.tuple_get(0, im.tuple_get(0, "a"))),
            im.call("f")(im.tuple_get(1, im.tuple_get(0, "a"))),
        ),
        im.call("f")(im.tuple_get(1, "a")),
    )


def test_process_elements_empty_tuple():
    result = lowering_utils.process_elements(_call_f, im.ref("a"), ts.TupleType(types=[]))

    assert _inlined(result) == im.make_tuple()


def test_process_elements_named_collection():
    type_ = ts.NamedCollectionType(
        types=[float_type, ts.TupleType(types=[field_type, int_type])],
        keys=["x", "y"],
        original_python_type="some.module:SomeClass",
    )

    result = lowering_utils.process_elements(_call_f, im.ref("a"), type_)

    assert _inlined(result) == im.make_tuple(
        im.call("f")(im.tuple_get(0, "a")),
        im.make_tuple(
            im.call("f")(im.tuple_get(0, im.tuple_get(1, "a"))),
            im.call("f")(im.tuple_get(1, im.tuple_get(1, "a"))),
        ),
    )


def test_process_elements_multiple_objects_and_arg_types():
    type_ = ts.TupleType(types=[ts.TupleType(types=[field_type, float_type]), field_type])
    # implicit broadcast: the second object has a scalar where the first has a field
    other_type = ts.TupleType(types=[ts.TupleType(types=[float_type, float_type]), field_type])
    seen_arg_types = []

    def process(a: itir.Expr, b: itir.Expr, arg_types: tuple[ts.TypeSpec, ts.TypeSpec]):
        seen_arg_types.append(arg_types)
        return im.call("f")(a, b)

    result = lowering_utils.process_elements(
        process,
        (im.ref("a"), im.ref("b")),
        type_,
        arg_types=(type_, other_type),
    )

    assert _inlined(result) == im.make_tuple(
        im.make_tuple(
            im.call("f")(
                im.tuple_get(0, im.tuple_get(0, "a")), im.tuple_get(0, im.tuple_get(0, "b"))
            ),
            im.call("f")(
                im.tuple_get(1, im.tuple_get(0, "a")), im.tuple_get(1, im.tuple_get(0, "b"))
            ),
        ),
        im.call("f")(im.tuple_get(1, "a"), im.tuple_get(1, "b")),
    )
    assert seen_arg_types == [
        (field_type, float_type),
        (float_type, float_type),
        (field_type, field_type),
    ]


def test_process_elements_arg_types_on_scalar_root():
    seen_arg_types = []

    def process(a: itir.Expr, arg_types: tuple[ts.TypeSpec]):
        seen_arg_types.append(arg_types)
        return im.call("f")(a)

    lowering_utils.process_elements(process, im.ref("a"), float_type, arg_types=(field_type,))

    assert seen_arg_types == [(field_type,)]
