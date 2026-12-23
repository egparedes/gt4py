#
# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Tests for the ``reference-suite`` script, on a suite in a temporary directory."""

from __future__ import annotations

import sys

import pytest
import reference_suite
from helpers import common
from typer import testing


SUITE_MODULE = """
import pathlib

from next_tests import reference_suite

HERE = pathlib.Path(__file__).parent
SUITE = reference_suite.Suite("demo", HERE, HERE, ("ops",), other_pages=())
"""

PAGE = """<!-- generated: rules-all -->
<!-- end generated: rules-all -->

<!-- generated: rules-ops -->
<!-- end generated: rules-ops -->

(rule-add)=
"""


@pytest.fixture
def suite_dir(tmp_path, monkeypatch):
    """A `next_tests` directory whose packages cannot be imported regularly."""
    core = reference_suite.TESTS_DIR / "reference_suite.py"
    (tmp_path / "__init__.py").write_text("raise ImportError('no gt4py')")
    (tmp_path / "reference_suite.py").write_text(core.read_text())
    package = tmp_path / "demo"
    (package / "ops").mkdir(parents=True)
    (package / "__init__.py").write_text("raise ImportError('no gt4py')")
    (package / "_suite.py").write_text(SUITE_MODULE)
    (package / "ops.md").write_text(PAGE)
    (package / "tables.toml").write_text(
        '[[rule]]\nid = "add"\nchapter = "ops"\ntitle = "adds"\nno_reject = "always valid"\n'
    )
    (package / "ops" / "add.py").write_text("# rule: add\n# expect: accept\n")
    monkeypatch.setattr(reference_suite, "TESTS_DIR", tmp_path)
    monkeypatch.setattr(common, "REPO_ROOT", tmp_path)
    for name in [name for name in sys.modules if name.split(".")[0] == "next_tests"]:
        monkeypatch.delitem(sys.modules, name)
    yield package
    for name in [name for name in sys.modules if name.split(".")[0] == "next_tests"]:
        del sys.modules[name]


def test_generate_then_check(suite_dir):
    runner = testing.CliRunner()
    result = runner.invoke(reference_suite.cli, ["check"])
    assert result.exit_code == 1
    assert "demo: Page 'ops.md' is out of date" in result.output
    result = runner.invoke(reference_suite.cli, ["generate"])
    assert (result.exit_code, result.output.strip()) == (0, "Updated demo/ops.md")
    assert "adds" in (suite_dir / "ops.md").read_text()
    result = runner.invoke(reference_suite.cli, ["check"])
    assert (result.exit_code, result.output) == (0, "")


def test_check_reports_an_invalid_case(suite_dir):
    (suite_dir / "ops" / "bad.py").write_text("# rule: add\n")
    result = testing.CliRunner().invoke(reference_suite.cli, ["check"])
    assert result.exit_code == 1
    assert "demo: Case 'ops/bad': header: missing keys: expect." in result.output
