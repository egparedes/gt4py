# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Cases of the conformance suite of the GT4Py Next language reference.

Each module of a chapter subpackage is one case: real GT4Py code whose
definition is named `entry`, after a comment header (see
`docs/user/next/reference/index.md`). Pytest does not collect these modules;
the tests in `unit_tests/ffront_tests/test_reference_verdicts.py` and
`integration_tests/feature_tests/ffront_tests/test_reference_values.py` load them.
"""

from __future__ import annotations

import contextlib
import importlib
import re
import types
from typing import Any

import pytest

from gt4py.next.ffront import decorator, func_to_foast, func_to_past

from next_tests import reference_suite

from ._suite import SUITE


__all__ = ["SUITE", "has_examples", "import_case", "known_deviation", "marks", "run_frontend"]


def has_examples(case: reference_suite.Case) -> bool:
    return re.search(r"^EXAMPLES\b", case.source, re.MULTILINE) is not None


def _deviation(case: reference_suite.Case) -> reference_suite.Deviation | None:
    return SUITE.deviation(case, "frontend")


def known_deviation(case: reference_suite.Case) -> contextlib.AbstractContextManager[None]:
    return reference_suite.known_deviation(_deviation(case))


def marks(case: reference_suite.Case) -> list[pytest.MarkDecorator]:
    """The markers of the header, and an expected failure if the case has a known deviation."""
    names = [m.strip() for m in case.extra.get("markers", "").split(",") if m.strip()]
    result = [getattr(pytest.mark, name) for name in names]
    if deviation := _deviation(case):
        result.append(
            pytest.mark.xfail(
                strict=True, raises=reference_suite.KnownDeviation, reason=deviation.tracking
            )
        )
    return result


def import_case(case: reference_suite.Case) -> types.ModuleType:
    """Import the case module as a module of this package (named collections need that)."""
    return importlib.import_module(f"{__name__}.{case.id.replace('/', '.')}")


def run_frontend(entry: Any) -> Any:
    """Run the frontend on a decorated definition and return its typed AST.

    Raises the frontend's `DSLError` for an invalid definition.
    """
    if isinstance(entry, decorator.Program):
        return func_to_past.func_to_past(entry.definition_stage).past_node
    if isinstance(entry, decorator.FieldOperator):
        return func_to_foast.func_to_foast(entry.definition_stage).foast_node
    raise TypeError(f"'entry' must be a decorated definition, got '{type(entry).__name__}'.")
