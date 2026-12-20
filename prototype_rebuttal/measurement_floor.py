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
import gc, inspect, json, textwrap, time
from gt4py import eve
from gt4py.eve import trees, utils
from prototype_rebuttal import workloads
from prototype_rebuttal.tiny import consume, expr

namespace = vars(trees).copy()
for function in (trees._pre_walk, trees._item_children, trees._pre_walk_values, trees._pre_walk_items):
    exec(compile(inspect.getsource(function), "main_walk_copy.py", "exec"), namespace)
copy_values = utils.as_xiter(namespace["_pre_walk_values"])
copy_items = utils.as_xiter(namespace["_pre_walk_items"])
visitor_namespace = vars(eve.visitors).copy()
exec(
    compile(
        textwrap.dedent(inspect.getsource(eve.NodeTranslator.generic_visit)),
        "main_translator_copy.py",
        "exec",
    ),
    visitor_namespace,
)


class MainCopyTranslator(eve.NodeTranslator):
    generic_visit = visitor_namespace["generic_visit"]


def abba(current, candidate, pairs=20, inner=1):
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
            for _ in range(inner):
                function()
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
        lambda: list(trees.pre_walk_values(program)), lambda: list(copy_values(program))
    )
    out[f"{name}-copy-items"] = abba(
        lambda: list(trees.pre_walk_items(program)), lambda: list(copy_items(program))
    )
out["real-same-object-values"] = abba(
    lambda: list(trees.pre_walk_values(program)), lambda: list(trees.pre_walk_values(program))
)
out["real-same-object-items"] = abba(
    lambda: list(trees.pre_walk_items(program)), lambda: list(trees.pre_walk_items(program))
)
for leaves in (1, 2):
    tree = expr(leaves)
    nodes = consume(tree.pre_walk_values())
    out[f"{nodes}-copy-identity"] = abba(
        lambda: eve.NodeTranslator().visit(tree),
        lambda: MainCopyTranslator().visit(tree),
        inner=max(1, 300 // nodes),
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
    output = (
        Path(__file__).parent
        / "results"
        / f"attempt{os.environ.get('REBUTTAL_ATTEMPT', '6')}-floor.json"
    )
    output.write_text(json.dumps({"loadavgs": loadavgs, "cells": results}, indent=2) + "\n")


if __name__ == "__main__":
    main()
