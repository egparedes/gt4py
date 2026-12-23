#!/usr/bin/env -S uv run -q --frozen --isolated --python 3.12 --only-group scripts python3
#
# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Generate and check the generated parts of the GT4Py Next language references."""

from __future__ import annotations

import importlib
import sys
import types
from typing import Any

import typer
from helpers import common


TESTS_DIR = common.REPO_ROOT / "tests" / "next_tests"

cli = typer.Typer(no_args_is_help=True, name="reference-suite", help=__doc__)


def _import_without_init(name: str) -> types.ModuleType:
    """Import a module of `next_tests` without running the `__init__` of its packages.

    The scripts environment does not contain `gt4py`, which these packages import.
    """
    parts = name.split(".")
    for i in range(1, len(parts)):
        package = ".".join(parts[:i])
        if package not in sys.modules:
            module = types.ModuleType(package)
            module.__path__ = [str(TESTS_DIR.joinpath(*parts[1:i]))]
            sys.modules[package] = module
    return importlib.import_module(name)


def _load_suites() -> list[Any]:
    """The `SUITE` of every `tests/next_tests/<package>/_suite.py`."""
    packages = sorted(path.parent.name for path in TESTS_DIR.glob("*/_suite.py"))
    return [_import_without_init(f"next_tests.{package}._suite").SUITE for package in packages]


@cli.command()
def generate() -> None:
    """Rewrite the generated blocks of the reference pages from their tables."""
    core = _import_without_init("next_tests.reference_suite")
    for suite in _load_suites():
        for path in core.outdated_pages(suite, write=True):
            typer.echo(f"Updated {path.relative_to(common.REPO_ROOT)}")


@cli.command()
def check() -> None:
    """Fail if the tables, pages and cases of a language reference do not agree."""
    core = _import_without_init("next_tests.reference_suite")
    problems = []
    for suite in _load_suites():
        try:
            problems += [f"{suite.name}: {problem}" for problem in core.check_suite(suite)]
        except (OSError, ValueError) as e:
            problems.append(f"{suite.name}: {e}")
    for problem in problems:
        typer.echo(problem, err=True)
    if problems:
        raise typer.Exit(1)


if __name__ == "__main__":
    cli()
