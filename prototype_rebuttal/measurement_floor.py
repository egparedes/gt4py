# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Measure the code-layout floor against byte-identical copies of main's walkers."""

from __future__ import annotations

import json
import os
import random
import statistics
import subprocess
import sys
from pathlib import Path


WORKER = r"""
import gc, inspect, json, time
from gt4py.eve import trees, utils
from prototype_rebuttal import workloads

namespace = vars(trees).copy()
for function in (trees._pre_walk, trees._item_children, trees._pre_walk_values, trees._pre_walk_items):
    exec(compile(inspect.getsource(function), "main_walk_copy.py", "exec"), namespace)
copy_values = utils.as_xiter(namespace["_pre_walk_values"])
copy_items = utils.as_xiter(namespace["_pre_walk_items"])


def abba(current, candidate, pairs=20):
    for _ in range(3):
        current()
        candidate()
    ratios = []
    for pair in range(pairs):
        order = [current, candidate] if pair % 2 == 0 else [candidate, current]
        elapsed = []
        for function in order + order[::-1]:
            gc.collect()
            gc.disable()
            start = time.perf_counter_ns()
            list(function())
            elapsed.append(time.perf_counter_ns() - start)
            gc.enable()
        if pair % 2 == 0:
            current_total = elapsed[0] + elapsed[3]
            candidate_total = elapsed[1] + elapsed[2]
        else:
            candidate_total = elapsed[0] + elapsed[3]
            current_total = elapsed[1] + elapsed[2]
        ratios.append(candidate_total / current_total)
    return ratios


out = {}
for name, program in (("small", workloads.small_gtir()), ("real", workloads.real_gtir())):
    out[f"{name}-copy-values"] = abba(
        lambda: trees.pre_walk_values(program), lambda: copy_values(program)
    )
    out[f"{name}-copy-items"] = abba(
        lambda: trees.pre_walk_items(program), lambda: copy_items(program)
    )
out["real-same-object-values"] = abba(
    lambda: trees.pre_walk_values(program), lambda: trees.pre_walk_values(program)
)
out["real-same-object-items"] = abba(
    lambda: trees.pre_walk_items(program), lambda: trees.pre_walk_items(program)
)
print(json.dumps(out))
"""


def main() -> None:
    pooled: dict[str, list[float]] = {}
    loadavgs = [os.getloadavg()]
    for process in range(int(os.environ.get("REBUTTAL_FLOOR_WORKERS", "6"))):
        completed = subprocess.run(
            [sys.executable, "-c", WORKER],
            capture_output=True,
            text=True,
            env={**os.environ, "PYTHONPATH": os.getcwd(), "PYTHONDONTWRITEBYTECODE": "1"},
            check=False,
        )
        if completed.returncode:
            raise RuntimeError(completed.stderr)
        result = json.loads(completed.stdout.strip().splitlines()[-1])
        for cell, ratios in result.items():
            pooled.setdefault(cell, []).extend(ratios)
        loadavgs.append(os.getloadavg())
        print(f"worker {process + 1} complete; load={loadavgs[-1][0]:.3f}", file=sys.stderr)

    results = {}
    for cell, ratios in pooled.items():
        rng = random.Random(71)
        medians = sorted(
            statistics.median([rng.choice(ratios) for _ in ratios]) for _ in range(2000)
        )
        results[cell] = {
            "n": len(ratios),
            "median": statistics.median(ratios),
            "min": min(ratios),
            "max": max(ratios),
            "ci95": [medians[49], medians[1949]],
            "ratios": ratios,
        }
        print(
            f"{cell:28s} n={len(ratios):3d} median={results[cell]['median']:.5f} "
            f"CI95={results[cell]['ci95']}"
        )
    output = Path(__file__).parent / "results" / "attempt6-floor.json"
    output.write_text(json.dumps({"loadavgs": loadavgs, "cells": results}, indent=2) + "\n")


if __name__ == "__main__":
    main()
