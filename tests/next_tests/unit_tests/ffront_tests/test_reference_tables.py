# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""The scalar operator tables of the GT4Py Next language reference, row by row.

Each row applies one operator to scalar operands of given dtypes, or to a
scalar and a literal, and expects the verdict and result dtype of
`docs/user/next/reference/tables.toml`. Where `main` does not implement the
reference yet, the table records what `main` does (`at_main`), and the row is an
expected failure as long as the frontend does exactly that.
"""

import importlib.util
import sys
import types
from collections.abc import Iterator

import pytest

from gt4py import next as gtx
from gt4py.next import errors

from next_tests import reference_cases
from next_tests.reference_cases import _tables


TABLES = reference_cases.SUITE.tables
ROWS = list(_tables.table_rows(TABLES))


class ReferenceMismatch(AssertionError):
    """The frontend gives the recorded behaviour at `main`, not the reference's."""


def _function_name(index: int) -> str:
    return f"row_{index}"


@pytest.fixture(scope="module")
def row_functions(
    tmp_path_factory: pytest.TempPathFactory,
) -> Iterator[dict[str, types.FunctionType]]:
    """One undecorated function per row, in a module written to a file (for `inspect`)."""
    dtypes = sorted({dt for row in ROWS for dt in row.params} - {"bool"})
    lines = [f"from gt4py.next import {', '.join(dtypes)}", ""]
    for i, row in enumerate(ROWS):
        params = ", ".join(f"{name}: {dt}" for name, dt in zip("xy", row.params))
        lines += [f"def {_function_name(i)}({params}):", f"    return {row.source}", ""]
    path = tmp_path_factory.mktemp("reference_tables") / "reference_table_rows.py"
    path.write_text("\n".join(lines))
    spec = importlib.util.spec_from_file_location("reference_table_rows", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield {row.id: getattr(module, _function_name(i)) for i, row in enumerate(ROWS)}
    finally:
        del sys.modules[spec.name]


def _verdict(function: types.FunctionType) -> _tables.Verdict:
    try:
        node = reference_cases.run_frontend(gtx.field_operator(function))
    except errors.DSLError:
        return _tables.REJECT
    return ("accept", str(node.type.definition.returns))


def _marks(row: _tables.TableRow) -> list[pytest.MarkDecorator]:
    if row.tracking is None:
        return []
    return [
        pytest.mark.xfail(strict=True, raises=ReferenceMismatch, reason=f"proposed: {row.tracking}")
    ]


@pytest.mark.parametrize("row", [pytest.param(r, id=r.id, marks=_marks(r)) for r in ROWS])
def test_operator_table(
    row: _tables.TableRow, row_functions: dict[str, types.FunctionType]
) -> None:
    actual = _verdict(row_functions[row.id])
    if actual == row.reference:
        if row.tracking is not None:
            pytest.fail(
                f"'{row.source}' now conforms to the reference: drop the 'at_main' entry "
                f"of the operator, or the status 'proposed' of rule '{row.rule}'."
            )
        return
    if row.tracking is not None and actual == row.at_main:
        raise ReferenceMismatch(
            f"'{row.source}': {actual} at 'main', {row.reference} in the reference"
        )
    pytest.fail(
        f"'{row.source}' gives {actual}; the reference says {row.reference}"
        + (f" and 'main' was recorded as {row.at_main}." if row.tracking else ".")
    )


def test_rows_cover_all_operator_dtype_pairs() -> None:
    dtypes = TABLES["meta"]["dtypes"]
    binary = [o for o in TABLES["operator"] if o["arity"] == 2]
    unary = [o for o in TABLES["operator"] if o["arity"] == 1]
    assert sum(r.id.startswith("binary") for r in ROWS) == len(binary) * len(dtypes) ** 2
    assert sum(r.id.startswith("unary") for r in ROWS) == len(unary) * len(dtypes)
