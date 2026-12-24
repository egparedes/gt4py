# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Conformance suite of GTIR, defined in `docs/development/next/gtir`.

A case is a file with GTIR text after a header that names the rule it shows, see
`next_tests.reference_suite`. The directory of a case is the chapter of its rule.
"""

from __future__ import annotations

from collections.abc import Collection, Iterable

import pytest

from next_tests import reference_suite as core

from ._suite import SUITE


__all__ = ["SUITE", "case_params"]


def case_params(
    chapter: str, implementations: Iterable[str], *, expects: Collection[str] = core.EXPECTS
) -> list:
    """Parameters `(case, implementation, deviation)` of a test that runs a chapter.

    Args:
        chapter: The directory of the cases.
        implementations: The implementations that the test runs, as named in `deviations.toml`.
        expects: The verdicts of the cases to run.
    """
    params = []
    for case in SUITE.cases.values():
        if case.chapter != chapter or case.expect not in expects:
            continue
        for implementation in implementations:
            deviation = SUITE.deviation(case, implementation)
            marks: list[pytest.MarkDecorator] = (
                [
                    pytest.mark.xfail(
                        strict=True, raises=core.KnownDeviation, reason=deviation.tracking
                    )
                ]
                if deviation
                else []
            )
            if implementation in ("dace", "passes-scan-fusion"):
                marks.append(pytest.mark.uses_dace)
            params.append(
                pytest.param(
                    case, implementation, deviation, marks=marks, id=f"{case.id}-{implementation}"
                )
            )
    return params
