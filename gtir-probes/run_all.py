# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

# ruff: noqa
"""Run every probe on every CPU backend: `nice uv run python gtir-probes/run_all.py > gtir-probes/results.txt`."""

import pathlib, sys
import harness

FILES = sys.argv[1:] or [
    "scalars.py",
    "statements_domains.py",
    "scans_scalars_domains.py",
    "neighbors_lists.py",
    "if_lift_broadcast.py",
    "strictness.py",
    "scan_domains.py",
]
if __name__ == "__main__":
    for name in FILES:
        exec(
            compile(pathlib.Path(__file__).with_name(name).read_text(), name, "exec"),
            {"__name__": name},
        )
    harness.main(4)
