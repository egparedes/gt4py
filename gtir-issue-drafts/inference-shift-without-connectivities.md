# GTIR type inference does not check shifts if the offset provider is empty

`shift` in `type_synthesizer.py` tests `if offset_provider_type:` to find out whether there is an offset provider. An empty one, as in every program without connectivities, is false too, and the position becomes `"unknown"`. All checks of positions are then skipped, those of `deref` after the shift included.

The same invalid programs are rejected as soon as the offset provider has any entry.

**Expected:** `if offset_provider_type is not None:`. **Cases:** `types/shift_missing_dimension`, `types/shift_no_index`.
