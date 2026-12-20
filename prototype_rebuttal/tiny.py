# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Sixty-pair in-process small-tree walk and translator measurements."""

from __future__ import annotations

import gc
import json
import os
import random
import statistics
import time
from pathlib import Path

from gt4py import eve
from gt4py.eve import trees
from gt4py.next.iterator.ir_utils import ir_makers as im

from . import consumers


PAIRS = 60


def expr(leaves):
    root = im.ref("x0")
    for index in range(1, leaves):
        root = im.plus(root, im.ref(f"x{index}"))
    return root


def consume(iterable):
    return sum(1 for _ in iterable)


def measure(current, candidate, inner):
    for _ in range(5):
        current()
        candidate()
    ratios = []
    current_times = []
    candidate_times = []
    for pair in range(PAIRS):
        order = (
            (("current", current), ("candidate", candidate))
            if pair % 2 == 0
            else (
                ("candidate", candidate),
                ("current", current),
            )
        )
        elapsed = {}
        for name, callback in order:
            gc.collect()
            start = time.perf_counter_ns()
            for _ in range(inner):
                callback()
            elapsed[name] = (time.perf_counter_ns() - start) / inner
        ratios.append(elapsed["candidate"] / elapsed["current"])
        current_times.append(elapsed["current"])
        candidate_times.append(elapsed["candidate"])
    ordered = sorted(ratios)
    rng = random.Random(2026)
    medians = sorted(statistics.median([rng.choice(ratios) for _ in ratios]) for _ in range(2000))
    return {
        "ratio": statistics.median(ratios),
        "iqr": [ordered[PAIRS // 4], ordered[3 * PAIRS // 4]],
        "min": min(ratios),
        "max": max(ratios),
        "ci95": [medians[49], medians[1949]],
        "main_us": statistics.median(current_times) / 1000,
        "candidate_us": statistics.median(candidate_times) / 1000,
        "ratios": ratios,
        "pairs": PAIRS,
        "inner": inner,
    }


def main():
    loadavg_start = os.getloadavg()
    rows = []
    operations = (
        ("pre-values", trees.pre_walk_values, consumers.pre_walk_values, True),
        ("pre-items", trees.pre_walk_items, consumers.pre_walk_items, True),
        ("post-items", trees.post_walk_items, consumers.post_walk_items, True),
        ("identity-rebuild", None, None, False),
    )
    for leaves in (1, 2, 4, 8, 16, 32, 64):
        tree = expr(leaves)
        nodes = consume(tree.pre_walk_values())
        for name, main_walk, codec_walk, is_walk in operations:
            inner = max(1, (400 if is_walk else 300) // nodes)
            if is_walk:

                def current(main_walk=main_walk, tree=tree):
                    return consume(main_walk(tree))

                def candidate(codec_walk=codec_walk, tree=tree):
                    return consume(codec_walk(tree))
            else:

                def current(tree=tree):
                    return eve.NodeTranslator().visit(tree)

                def candidate(tree=tree):
                    return consumers.CodecTranslator().visit(tree)

            cells = measure(current, candidate, inner)
            print(
                f"leaves={leaves:2d} nodes={nodes:3d} {name:18s} median-ratio {cells['ratio']:.3f}"
            )
            rows.append({"leaves": leaves, "nodes": nodes, "operation": name, **cells})
    output = (
        Path(__file__).parent
        / "results"
        / f"attempt{os.environ.get('REBUTTAL_ATTEMPT', '6')}-tiny.json"
    )
    output.write_text(
        json.dumps(
            {"loadavg_start": loadavg_start, "loadavg_end": os.getloadavg(), "cells": rows},
            indent=2,
        )
        + "\n"
    )
    print(output)


if __name__ == "__main__":
    main()
