# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import numpy as np
import pytest

from gt4py.next import common
from gt4py.next.embedded import context as embedded_context
from gt4py.next.iterator import embedded

from next_tests.unit_tests.conftest import strict_array_on_device1


def test_lift_accepts_cartesian_dimension_offset():
    K = common.Dimension("K", kind=common.DimensionKind.VERTICAL)
    lifted = embedded.lift(lambda *args: 0)()
    lifted.shift(common.CartesianConnectivity(K), 1)  # must not raise


@pytest.mark.parametrize(
    "make_array",
    [
        pytest.param(lambda: np.arange(3.0), id="numpy"),
        pytest.param(
            lambda: strict_array_on_device1(np.arange(3.0)), id="array_api_strict-device1"
        ),
    ],
)
def test_as_fieldop_result_in_namespace_and_on_device_of_inputs(make_array):
    import array_api_compat

    from gt4py.next.iterator import builtins, runtime

    I = common.Dimension("I")
    data = make_array()
    inp = common._field(data, domain=common.domain({I: 3}))

    with embedded_context.update(offset_provider={}):
        result = builtins.as_fieldop(builtins.deref, runtime.CartesianDomain({I: range(3)}))(inp)

    assert array_api_compat.array_namespace(result.ndarray) is array_api_compat.array_namespace(
        data
    )
    assert array_api_compat.device(result.ndarray) == array_api_compat.device(data)
    np.testing.assert_array_equal(result.asnumpy(), [0.0, 1.0, 2.0])


@pytest.mark.requires_torch
@pytest.mark.requires_torch_cuda
@pytest.mark.requires_gpu
def test_as_fieldop_result_on_device_of_inputs():
    import torch

    from gt4py.next.iterator import builtins, runtime

    I = common.Dimension("I")
    inp = common._field(
        torch.arange(3.0, dtype=torch.float64, device="cuda"), domain=common.domain({I: 3})
    )

    with embedded_context.update(offset_provider={}):
        result = builtins.as_fieldop(builtins.deref, runtime.CartesianDomain({I: range(3)}))(inp)

    assert result.ndarray.device.type == "cuda"
    np.testing.assert_array_equal(result.asnumpy(), [0.0, 1.0, 2.0])


I = common.Dimension("I")
J = common.Dimension("J")


def _located_field(*dims: common.Dimension) -> embedded.LocatedField:
    shape = (3,) * len(dims)
    return embedded._wrap_field(
        common._field(np.zeros(shape), domain=common.domain({d: 3 for d in dims}))
    )


def test_get_axes():
    i_field, j_field, scalar_field = _located_field(I), _located_field(J), _located_field()

    assert embedded._get_axes(i_field) == (I,)
    assert embedded._get_axes((i_field, (i_field, (i_field,)))) == (I,)
    assert embedded._get_axes(()) == []
    assert embedded._get_axes((i_field, ())) == (I,)  # empty tuples hold no field to compare
    assert embedded._get_axes((scalar_field, scalar_field), ignore_zero_dims=True) == []
    assert embedded._get_axes((scalar_field, (i_field,)), ignore_zero_dims=True) == (I,)

    for mixed in [
        (i_field, j_field),
        (i_field, (i_field, (j_field,))),
        (i_field, scalar_field),
    ]:
        with pytest.raises(ValueError, match="different axes"):
            embedded._get_axes(mixed, ignore_zero_dims=False)
    with pytest.raises(ValueError, match="different axes"):
        embedded._get_axes((i_field, (i_field, j_field)), ignore_zero_dims=True)


def test_is_tuple_of_field():
    field = common._field(np.zeros(3), domain=common.domain({I: 3}))

    assert not embedded.is_tuple_of_field(field)
    assert not embedded.is_tuple_of_field(1)
    assert not embedded.is_tuple_of_field([field])
    assert embedded.is_tuple_of_field(())
    assert embedded.is_tuple_of_field((field,))
    assert embedded.is_tuple_of_field((field, ((), (field, (field,)))))
    assert not embedded.is_tuple_of_field((field, 1))
    assert not embedded.is_tuple_of_field((field, (field, [field])))
    assert not embedded.is_tuple_of_field((field, (field, (1,))))
