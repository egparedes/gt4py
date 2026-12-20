# GT4Py - GridTools Framework
#
# Copyright (c) 2014-2024, ETH Zurich
# All rights reserved.
#
# Please, refer to the LICENSE file in the root directory.
# SPDX-License-Identifier: BSD-3-Clause

"""Pytest plugin routing the existing contract corpus through the candidate implementation."""

from gt4py import eve
from gt4py.eve import trees
from gt4py.next import named_collections, utils
from gt4py.next.type_system import type_info
from prototype_rebuttal import consumers


for name in (
    "pre_walk_values",
    "pre_walk_items",
    "post_walk_items",
    "post_walk_values",
    "bfs_walk_values",
    "bfs_walk_items",
):
    setattr(trees, name, getattr(consumers, name))

eve.NodeTranslator.generic_visit = consumers.CodecTranslator.generic_visit
utils.tree_map = consumers.tree_map
type_info.tree_map_type = consumers.tree_map_type
named_collections.tree_map_named_collection = consumers.tree_map_named_collection
