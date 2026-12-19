# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Contract tests freezing the CURRENT behavior of the `gt4py.next` value-tree helpers and of the
eve walks/visitors/translator on a real FOAST and a real GTIR program.

Companion of `eve_tests/unit_tests/test_tree_contracts.py`. Data is recorded by
`tree_contracts_next_corpus.py` into `tree_contracts_next_golden.json`.
"""

from __future__ import annotations

import json
import pathlib

import pytest

from gt4py.next import utils

from . import tree_contracts_next_corpus as corpus


_GOLDEN = json.loads(
    (pathlib.Path(__file__).parent / "tree_contracts_next_golden.json").read_text()
)
_RECORDERS = {
    "real_programs": corpus.record_real_programs,
    "flatten_equalize": corpus.record_flatten_equalize,
    "tree_map": corpus.record_tree_map,
    "type_trees": corpus.record_type_trees,
    "named_collections": corpus.record_named_collections,
}


@pytest.fixture(scope="module")
def recorded():
    cache: dict = {}

    def get(section: str) -> dict:
        if section not in cache:
            cache[section] = corpus.normalize(_RECORDERS[section]())
        return cache[section]

    return get


@pytest.mark.parametrize(
    "section,key",
    [(s, k) for s, entries in _GOLDEN.items() for k in entries],
    ids=lambda v: str(v),
)
def test_frozen_contract(recorded, section, key):
    assert recorded(section)[key] == _GOLDEN[section][key]


@pytest.mark.parametrize("section", list(_GOLDEN))
def test_no_unfrozen_entries(recorded, section):
    assert set(recorded(section)) == set(_GOLDEN[section])


# -- explicit statements -------------------------------------------------------------------------


def test_current_tree_map_shape_checks_are_asserts():
    with pytest.raises(AssertionError):
        utils.tree_map(lambda x, y: x + y)((1, 2), (10,))


def test_current_tree_map_is_driven_by_first_argument():
    with pytest.raises(AssertionError):
        utils.tree_map(lambda x, y: (x, y))((1, 2), 3)
    assert utils.tree_map(lambda x, y: (x, y))(1, (2, 3)) == (1, (2, 3))


def test_current_tree_map_degrades_namedtuple_to_tuple():
    from . import tree_contracts_next_corpus as c

    res = utils.tree_map(lambda x: x + 1)(c.NT(1, 2))
    assert type(res) is tuple


def test_current_flatten_nested_tuple_is_quadratic_in_width():
    # semantic contract only (timing is not asserted): lists inside tuples are leaves
    assert utils.flatten_nested_tuple((1, [2, 3], (4, (5,)))) == (1, [2, 3], 4, 5)
