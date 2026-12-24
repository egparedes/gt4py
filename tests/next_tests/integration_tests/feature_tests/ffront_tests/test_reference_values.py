# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Values of the cases of the GT4Py Next language reference, on every backend.

A value case lists `EXAMPLES`, pairs of inputs and the expected output. Each
field parameter gets a 1-D field over `IDim` with one point per example; if the
definition also has scalar parameters, each example runs on its own, with
fields of one point.

Integer and `bool` results are compared exactly on every backend, and
floating-point results exactly on embedded NumPy and the `roundtrip` backends.
Other backends compare floating-point results within the case's `RTOL`
(default `1e-14`): see `num-float-source-order`.
"""

from typing import Any

import numpy as np
import pytest

import gt4py.next as gtx
from gt4py.next.type_system import type_specifications as ts

from next_tests import definitions, reference_cases, reference_suite
from next_tests.integration_tests import cases
from next_tests.integration_tests.cases import cartesian_case  # noqa: F401 [unused-import]
from next_tests.integration_tests.cases_utils import (  # noqa: F401 [unused-import]
    IDim,
    exec_alloc_descriptor,
)


VALUE_CASES = [c for c in reference_cases.SUITE.cases.values() if reference_cases.has_examples(c)]

EXACT_FLOAT_BACKENDS = {
    definitions.EmbeddedIds.NUMPY_EXECUTION,
    definitions.EmbeddedIds.ARRAY_API_STRICT_EXECUTION,
    definitions.ProgramBackendId.ROUNDTRIP,
    definitions.ProgramBackendId.ROUNDTRIP_NO_TRANSFORMS,
    definitions.ProgramBackendId.GTIR_EMBEDDED,
    definitions.ProgramBackendId.ROUNDTRIP_WITH_TEMPORARIES,
    definitions.ProgramBackendId.DOUBLE_ROUNDTRIP,
}


def _dtype(type_: ts.TypeSpec) -> np.dtype:
    scalar = type_.dtype if isinstance(type_, ts.FieldType) else type_
    assert isinstance(scalar, ts.ScalarType)
    return np.dtype(scalar.kind.name.lower())


@pytest.mark.parametrize(
    "case", [pytest.param(c, id=c.id, marks=reference_cases.marks(c)) for c in VALUE_CASES]
)
def test_values(
    case: reference_suite.Case, cartesian_case: cases.Case, request: pytest.FixtureRequest
) -> None:
    with reference_cases.known_deviation(case):
        module = reference_cases.import_case(case)
        definition = reference_cases.run_frontend(module.entry).type.definition
        params = list(definition.pos_or_kw_args.values())
        is_field = [isinstance(p, ts.FieldType) for p in params]
        out_dtype = _dtype(definition.returns)
        examples: list[tuple[tuple[Any, ...], Any]] = module.EXAMPLES
        runs = [examples] if all(is_field) else [[example] for example in examples]

        for run in runs:
            args = []
            for i, param in enumerate(params):
                column = [inputs[i] for inputs, _ in run]
                if is_field[i]:
                    values = np.asarray(column, dtype=_dtype(param))
                    args.append(gtx.as_field([IDim], values, allocator=cartesian_case.allocator))
                else:
                    args.append(_dtype(param).type(column[0]))
            expected = np.asarray([output for _, output in run], dtype=out_dtype)
            out = gtx.zeros({IDim: len(run)}, dtype=out_dtype, allocator=cartesian_case.allocator)

            cases.run(cartesian_case, module.entry, *args, out=out)

            backend_id = request.node.callspec.params["exec_alloc_descriptor"]
            if out_dtype.kind in "biu" or backend_id in EXACT_FLOAT_BACKENDS:
                np.testing.assert_array_equal(out.asnumpy(), expected, strict=True)
            else:
                rtol = getattr(module, "RTOL", 1e-14)
                np.testing.assert_allclose(out.asnumpy(), expected, rtol=rtol, equal_nan=True)
