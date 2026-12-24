# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""The conformance suite of the GT4Py Next language reference."""

from __future__ import annotations

import pathlib
from typing import Final

from next_tests import reference_suite
from next_tests.reference_cases import _tables


SUITE: Final = reference_suite.Suite(
    name="dsl",
    cases_dir=pathlib.Path(__file__).resolve().parent,
    pages_dir=reference_suite.REPO_ROOT / "docs" / "user" / "next" / "reference",
    chapters=(
        "syntax",
        "datatypes",
        "literals",
        "expressions",
        "statements",
        "numerics",
        "excluded",
    ),
    header_keys=("markers", "returns"),
    rule_keys=("adr", "category", "judgement"),
    implementations=("frontend",),
    has_status=True,
    cross_chapters=("excluded",),
    extra_blocks=_tables.render_blocks,
)
