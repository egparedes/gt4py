# Workshop: the diffusion solution passes a float field for a `bool` parameter

`docs/user/next/workshop/exercises/8_diffusion_exercise_solution.ipynb` declares `boundary_edge: gtx.Field[Dims[E], bool]` and calls `diffusion_step` with the random float field `L` for it. Without a backend this works, because the arguments are not checked there. With a backend, which the comments in the cell suggest, it fails: `DSLError: Invalid call to 'diffusion_step'`. I ran it with `roundtrip`.

**Expected:** a field of `bool` in the notebook.
