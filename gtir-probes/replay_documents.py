# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Run the documents and examples on `roundtrip`, cell by cell, so that the replay plugin sees their programs."""

import os
import pathlib
import sys

import pytest


ROOT = pathlib.Path(os.environ["GT4PY_ROOT"])
DOCS = [
    p
    for p in (ROOT / "docs/user/next").rglob("*")
    if (p.suffix == ".md" and "format_name: myst" in p.read_text())
    or (
        p.suffix == ".ipynb"
        and "checkpoints" not in str(p)
        and ("exercises" not in p.parts or "solution" in p.name)
    )
]
DOCS += [ROOT / "examples/next/swm/swm.ipynb", ROOT / "examples/lap_cartesian_vs_next.ipynb"]


@pytest.mark.parametrize("path", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_document(path, monkeypatch):
    import jupytext
    import matplotlib

    matplotlib.use("Agg")
    import gt4py.next as gtx
    from gt4py.next.ffront import decorator
    from gt4py.next.program_processors.runners import roundtrip

    monkeypatch.setattr(decorator, "DEFAULT_BACKEND", roundtrip.default)
    monkeypatch.setattr(gtx, "gtfn_cpu", roundtrip.default)
    monkeypatch.chdir(path.parent)
    monkeypatch.syspath_prepend(str(path.parent))
    sys.modules.pop("helpers", None)
    import types

    mod = types.ModuleType("__nb__")
    sys.modules["__nb__"] = mod
    mod.__dict__["display"] = print
    errors = []
    for i, cell in enumerate(jupytext.read(path).cells):
        if cell.cell_type != "code":
            continue
        src = "\n".join(
            "" if line.lstrip().startswith(("%", "!")) else line for line in cell.source.split("\n")
        )
        fn = f"{os.environ['TMPDIR']}/{path.stem}_{i}.py"
        pathlib.Path(fn).write_text(src)  # the frontend reads the source
        try:
            exec(compile(src, fn, "exec"), mod.__dict__)
        except Exception as e:
            if "raises-exception" not in cell.metadata.get("tags", []):
                errors.append(f"cell {i}: {type(e).__name__}: {str(e)[:900]}")
    assert not errors, errors
