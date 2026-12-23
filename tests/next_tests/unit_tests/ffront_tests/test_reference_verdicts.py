# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Verdicts of the cases of the GT4Py Next language reference, without a backend.

`accept` and `undefined` cases must pass the frontend, with the return type of
their `returns` header if they have one. `reject` cases must raise a `DSLError`;
any other exception is a defect, not a rejection. The cases of the excluded
constructs that `main` rejects with a hint must get that hint.
"""

import pytest

from gt4py.next import errors

from next_tests import reference_cases, reference_suite


HINT_CASES = {
    e["case"]
    for e in reference_cases.SUITE.tables["excluded"]
    if e["at_main"] == "hint" and "case" in e
}


@pytest.mark.parametrize(
    "case",
    [
        pytest.param(c, id=c.id, marks=reference_cases.marks(c))
        for c in reference_cases.SUITE.cases.values()
    ],
)
def test_verdict(case: reference_suite.Case) -> None:
    with reference_cases.known_deviation(case):
        # The decorator runs the frontend, so a rejection can already come from the import.
        if case.expect == "reject":
            with pytest.raises(errors.DSLError) as excinfo:
                reference_cases.run_frontend(reference_cases.import_case(case).entry)
            if case.id in HINT_CASES:
                assert isinstance(excinfo.value, errors.UnsupportedPythonFeatureError)
            return
        node = reference_cases.run_frontend(reference_cases.import_case(case).entry)
        if "returns" in case.extra:
            assert str(node.type.definition.returns) == case.extra["returns"]
