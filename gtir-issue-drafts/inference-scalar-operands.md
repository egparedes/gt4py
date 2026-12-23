# GTIR type inference does not check the operands of scalar builtins

The type synthesizers of these builtins return a type without a check of the operands:

- arithmetic on `bool`, `fmod` on integers, mathematical functions and predicates on integers;
- comparisons of different types, an order on `bool`, logical operations on integers;
- `power` with a `bool` base, or with an integer base and a floating-point exponent;
- `cast_` of a tuple;
- a comparison of a dimension with a floating-point number, a floating-point bound of a range, a floating-point index of a shift;
- `if_` with branches of different types. A check exists, but it is commented out, because it fails for iterators at different positions;
- a negative index of `tuple_get`, which Python takes as an index from the end.

The programs that the frontend emits in the integration tests satisfy all these conditions.

**Expected:** an error. **Cases:** the 16 of `draft:inference-scalar-operands` in `deviations.toml`.
