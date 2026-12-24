# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause
"""Random programs of GTIR give the result of the reference interpreter everywhere.

A failure prints the text of a program, which can be the start of a case of the suite.

By default the programs are always the same few. For a search on new ones, set
`GTIR_RANDOM_PROGRAMS` to the number of programs for each test.
"""

import collections
import os
import re

import hypothesis
import pytest

from gt4py.next.iterator import ir
from gt4py.next.iterator.pretty_parser import pparse
from gt4py.next.iterator.pretty_printer import pformat
from gt4py.next.iterator.type_system import inference

from next_tests import gtir_reference
from next_tests.gtir_reference import (
    backends,
    passes,
    profiles,
    programs,
    random_programs,
    type_checker,
)


_SEARCH = int(os.environ.get("GTIR_RANDOM_PROGRAMS", 0))


def _settings(examples, *, shrink=True):
    phases = [hypothesis.Phase.generate, *([hypothesis.Phase.shrink] if shrink else [])]
    return hypothesis.settings(
        max_examples=_SEARCH or examples,
        derandomize=not _SEARCH,
        database=None,
        deadline=None,
        phases=phases,
        suppress_health_check=list(hypothesis.HealthCheck),
    )


#: Something that shows a construct in the text of a program.
_CONSTRUCTS = {
    "as_fieldop": r"as_fieldop\(λ",
    "scan": r"as_fieldop\(scan\(",
    "scan with a tuple": r"scan\(λ\(s[^→]*→ \{",
    "shift in a scan": r"scan\(λ\(s[^→]*→[^λ]*⟪",
    "Cartesian shift": r"⟪KDimᵥ→KDimᵥ, -?\d",
    "neighbor": r"⟪V2Eₒ, \d",
    "missing neighbor": r"-1\][\s\S]*can_deref\(",
    "if between fields": r"else a\d",
    "if in a stencil": r"if \(·",
    "concat_where": r"concat_where\(\w+ [<>=]",
    "concat_where on an intersection": r"concat_where\([^()]* ∧ ",
    "concat_where on a union": r"concat_where\([^()]* ∨ ",
    "reduce": r"reduce\((plus|minimum|maximum)",
    "reduce with a lambda": r"reduce\(λ",
    "map_list": r"map_list\(",
    "list_get": r"list_get\(",
    "make_const_list": r"make_const_list\(",
    "lift": r"↑",
    "shifted lift": r"⟫\(\(↑",
    "broadcast": r"broadcast\(",
    "index": r"index\(",
    "tuple of fields": r"← \{",
    "tuple argument": r"\(·i\d\)\[1\]",
    "map_tuple": r"(?<!_)map_tuple\(",
    "tree_map_tuple": r"tree_map_tuple\(",
    "let": r"\(λ\(t\d+\) →",
    "function": r"f\(",
    "cast": r"cast_\(",
    "IfStmt": r"\{ out",
    "domain of two dimensions": r"\[0, 3\[, KDimᵥ: \[0, 3\[ ⟩ ←",
    "assignment that is read": r"out\d+ @[\s\S]*[( ]out\d+[,)]",
}


def test_random_programs_have_every_construct():
    count = collections.Counter()

    @_settings(400)
    @hypothesis.given(random_programs.random_texts())
    def collect(text):
        count.update(name for name, pattern in _CONSTRUCTS.items() if re.search(pattern, text))

    collect()
    assert [name for name in _CONSTRUCTS if not count[name]] == []


@pytest.mark.parametrize("name", random_programs.EXCLUSIONS)
def test_exclusion_has_a_case(name):
    # Without this, a construct would still be left out after its defect is corrected.
    known = {
        (implementation, deviation.tracking)
        for (_, implementation), deviation in gtir_reference.SUITE.deviations.items()
    }
    for exclusion in random_programs.EXCLUSIONS[name]:
        if exclusion.tracking:
            assert {(i, exclusion.tracking) for i in exclusion.implementations} <= known


@_settings(60)
@hypothesis.given(random_programs.random_programs())
def test_text_and_types(program):
    hypothesis.note(program.text)
    execution = program.execution
    assert pparse(pformat(execution.program)) == execution.program
    inferred = inference.infer(execution.program, offset_provider_type=execution.offsets)
    types = [stmt.expr.type for stmt in inferred.walk_values().if_isinstance(ir.SetAt)]
    assert types == type_checker.check_program(execution.program, execution.offsets)


def _run(implementation, program):
    execution = program.execution
    hypothesis.note(program.text)
    try:
        if implementation in passes.PIPELINES:
            passes.check(execution, passes.PIPELINES[implementation])
            return
        results = backends.run(implementation, execution)
    except (passes.ChangedMeaning, backends.OutsideWrite):
        raise
    except Exception:
        claims = {"passes-gtfn": "gtfn", "passes-fieldview": "gtir", "passes-scan-fusion": "dace"}
        if profiles.unclaimed_constructs(
            execution.program, claims.get(implementation, implementation)
        ):
            return
        raise
    programs.check_results(execution, results)


#: The number of programs for each implementation. `gtfn` and DaCe compile each of them.
_PROGRAMS = {
    "passes-gtfn": 40,
    "passes-fieldview": 40,
    "passes-scan-fusion": 40,
    "roundtrip": 40,
    "gtir": 40,
    "gtfn": 8,
    "dace": 8,
}


@pytest.mark.parametrize(
    "implementation",
    [
        pytest.param(
            name, marks=[pytest.mark.uses_dace] if name in ("dace", "passes-scan-fusion") else []
        )
        for name in _PROGRAMS
    ],
)
def test_result(implementation, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # DaCe writes an invalid graph to the working directory
    without = random_programs.excluded(implementation)

    @_settings(_PROGRAMS[implementation], shrink=implementation not in ("gtfn", "dace"))
    @hypothesis.given(random_programs.random_programs(without))
    def check(program):
        _run(implementation, program)

    check()
