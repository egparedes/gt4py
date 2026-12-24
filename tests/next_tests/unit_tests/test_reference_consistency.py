# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Consistency of the GT4Py Next language reference: its tables, pages and cases."""

import pytest

from next_tests import reference_cases, reference_suite


SUITE = reference_cases.SUITE
CASES = SUITE.cases.values()


def _markers(case: reference_suite.Case) -> set[str]:
    return {m.strip() for m in case.extra.get("markers", "").split(",") if m.strip()}


def test_suite() -> None:
    assert reference_suite.check_suite(SUITE) == []


def test_rule_status_agrees_with_cases() -> None:
    assert reference_suite.check_status(SUITE) == []


def test_case_markers_are_registered(pytestconfig: pytest.Config) -> None:
    registered = {line.split(":")[0].strip() for line in pytestconfig.getini("markers")}
    assert sorted({m for c in CASES for m in _markers(c)} - registered) == []


def test_case_files_are_not_collected_as_tests(pytestconfig: pytest.Config) -> None:
    # A case module named like a test module would be imported by pytest's
    # collection, which fails at decoration for every rejected case.
    patterns = pytestconfig.getini("python_files")
    assert [c.id for c in CASES if any(c.path.match(p) for p in patterns)] == []


def test_value_cases_are_accepted() -> None:
    assert [c.id for c in CASES if reference_cases.has_examples(c) and c.expect != "accept"] == []
