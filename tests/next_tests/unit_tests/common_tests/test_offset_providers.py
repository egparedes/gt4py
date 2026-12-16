# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

import pytest

import gt4py.next.common as common

from next_tests.unit_tests.common_tests.dims import IDim, KDim


ECDim = common.DimensionSpec("ECDim", module="pkg.mesh")


class TestDimensionKeyedConfiguration:
    """String-keyed configuration naming dimensions: `symbolic_domain_sizes`."""

    def test_symbolic_domain_sizes_accept_dimensions(self):
        sizes = common.normalize_symbolic_domain_sizes(
            {ECDim: "n_cells", IDim: "n_i", "pkg.mesh:KDim": "n_k"}
        )
        assert sizes == {ECDim.tag: "n_cells", IDim.tag: "n_i", "pkg.mesh:KDim": "n_k"}

    def test_symbolic_domain_sizes_accept_the_tag_of_a_dimension_without_module(self):
        cell = common.DimensionSpec("Cell")
        assert cell.tag == ":Cell"
        assert common.normalize_symbolic_domain_sizes({":Cell": "n"}) == {":Cell": "n"}
        assert common.normalize_symbolic_domain_sizes({cell: "n"}) == {":Cell": "n"}

    def test_symbolic_domain_sizes_may_be_absent(self):
        assert common.normalize_symbolic_domain_sizes(None) is None

    def test_symbolic_domain_sizes_accept_staggered_dimensions(self):
        staggered = KDim.dual
        sizes = common.normalize_symbolic_domain_sizes({staggered: "n"})
        assert sizes == {staggered.tag: "n"}

    @pytest.mark.parametrize(
        "key",
        [
            "Cell",  # a bare name
            "pkg.mod.Cell",
            "pkg:",  # an empty qualified name
            "a:b:c",  # a second colon
        ],
    )
    def test_symbolic_domain_sizes_reject_keys_that_never_match(self, key):
        with pytest.raises(ValueError, match="symbolic_domain_sizes"):
            common.normalize_symbolic_domain_sizes({key: "n"})

    @pytest.mark.parametrize("key", [3, None, ("a", "b")])
    def test_symbolic_domain_sizes_reject_keys_that_are_not_names(self, key):
        with pytest.raises(TypeError, match="string or a dimension"):
            common.normalize_symbolic_domain_sizes({key: "n"})
