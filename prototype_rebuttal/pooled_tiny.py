# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Fresh-process ABBA verification for the hostile four- and sixteen-node trees."""

from __future__ import annotations

import json
import os
import random
import statistics
import subprocess
import sys
from pathlib import Path


WORKER = r"""
import gc, json, time
from gt4py import eve
from gt4py.eve import trees
from prototype_rebuttal import consumers
from prototype_rebuttal.tiny import consume, expr


def abba(current, candidate, inner, pairs=20):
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
for leaves in (1, 2):
    tree = expr(leaves)
    nodes = consume(tree.pre_walk_values())
    operations = (
        ("pre-values", trees.pre_walk_values, consumers.pre_walk_values, True),
        ("pre-items", trees.pre_walk_items, consumers.pre_walk_items, True),
        ("post-items", trees.post_walk_items, consumers.post_walk_items, True),
        ("identity-rebuild", None, None, False),
    )
    for name, main_walk, candidate_walk, is_walk in operations:
        inner = max(1, (400 if is_walk else 300) // nodes)
        if is_walk:
            current = lambda main_walk=main_walk: consume(main_walk(tree))
            candidate = lambda candidate_walk=candidate_walk: consume(candidate_walk(tree))
        else:
            current = lambda: eve.NodeTranslator().visit(tree)
            candidate = lambda: consumers.CodecTranslator().visit(tree)
        out[f"{nodes}-{name}"] = abba(current, candidate, inner)
print(json.dumps(out))
"""


def main() -> None:
    pooled: dict[str, list[float]] = {}
    loadavgs = [os.getloadavg()]
    for process in range(int(os.environ.get("REBUTTAL_TINY_WORKERS", "6"))):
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
        rng = random.Random(79)
        medians = sorted(
            statistics.median([rng.choice(ratios) for _ in ratios]) for _ in range(2000)
        )
        results[cell] = {
            "n": len(ratios),
            "median": statistics.median(ratios),
            "iqr": [sorted(ratios)[len(ratios) // 4], sorted(ratios)[3 * len(ratios) // 4]],
            "min": min(ratios),
            "max": max(ratios),
            "ci95": [medians[49], medians[1949]],
            "ratios": ratios,
        }
        print(
            f"{cell:24s} n={len(ratios):3d} median={results[cell]['median']:.5f} "
            f"CI95={results[cell]['ci95']}"
        )
    output = (
        Path(__file__).parent
        / "results"
        / f"attempt{os.environ.get('REBUTTAL_ATTEMPT', '6')}-pooled-tiny.json"
    )
    output.write_text(json.dumps({"loadavgs": loadavgs, "cells": results}, indent=2) + "\n")


if __name__ == "__main__":
    main()
