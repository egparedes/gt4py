# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Pooled fresh-process rebuild verification: six workers times twenty ABBA pairs per cell."""

from __future__ import annotations

import json
import os
import random
import statistics
import subprocess
import sys
from pathlib import Path


WORKER = r"""
import gc, json, statistics, time
from gt4py import eve
from prototype_rebuttal import consumers, workloads

class DeleteCurrent(eve.NodeTranslator):
    def visit_Literal(self, node):
        return eve.NOTHING

class DeleteCodec(consumers.CodecTranslator):
    def visit_Literal(self, node):
        return eve.NOTHING


def abba(current, candidate, pairs=20):
    for _ in range(3):
        current()
        candidate()
    ratios = []
    for pair in range(pairs):
        order = [current, candidate] if pair % 2 == 0 else [candidate, current]
        sequence = order + order[::-1]
        elapsed = []
        for function in sequence:
            gc.collect()
            gc.disable()
            start = time.perf_counter_ns()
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


small = workloads.small_gtir()
real = workloads.real_gtir()
out = {}
out["small-identity"] = abba(
    lambda: eve.NodeTranslator().visit(small),
    lambda: consumers.CodecTranslator().visit(small),
)
out["real-identity"] = abba(
    lambda: eve.NodeTranslator().visit(real),
    lambda: consumers.CodecTranslator().visit(real),
)
out["small-deletion"] = abba(
    lambda: DeleteCurrent().visit(small), lambda: DeleteCodec().visit(small)
)
out["real-deletion"] = abba(
    lambda: DeleteCurrent().visit(real), lambda: DeleteCodec().visit(real)
)
print(json.dumps(out))
"""


def main() -> None:
    cells = ["small-identity", "real-identity", "small-deletion", "real-deletion"]
    pooled = {cell: [] for cell in cells}
    output = (
        Path(__file__).parent
        / "results"
        / f"attempt{os.environ.get('REBUTTAL_ATTEMPT', '6')}-pooled-rebuild.json"
    )
    output.parent.mkdir(exist_ok=True)
    loadavgs = [os.getloadavg()]
    for process in range(int(os.environ.get("REBUTTAL_REBUILD_WORKERS", "6"))):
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
        for cell in cells:
            pooled[cell].extend(result[cell])
        loadavgs.append(os.getloadavg())
        print(f"worker {process + 1} complete; load={loadavgs[-1][0]:.3f}", file=sys.stderr)

    results = {}
    for cell, ratios in pooled.items():
        rng = random.Random(7)
        medians = sorted(
            statistics.median([rng.choice(ratios) for _ in ratios]) for _ in range(2000)
        )
        from math import comb

        n = len(ratios)
        faster = sum(ratio < 1 for ratio in ratios)
        sign_p = min(2 * sum(comb(n, i) for i in range(min(faster, n - faster) + 1)) / 2**n, 1.0)
        results[cell] = {
            "n": n,
            "median": statistics.median(ratios),
            "min": min(ratios),
            "max": max(ratios),
            "faster": faster,
            "sign_p": sign_p,
            "ci95": [medians[49], medians[1949]],
            "ratios": ratios,
        }
        print(
            f"{cell:16s} n={n:3d} median={results[cell]['median']:.4f} "
            f"CI95={results[cell]['ci95']} faster={faster}/{n} p={sign_p:.4f}"
        )
    output.write_text(json.dumps({"loadavgs": loadavgs, "cells": results}, indent=2) + "\n")


if __name__ == "__main__":
    main()
