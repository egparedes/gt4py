# GTIR parser accepts a literal whose value is not of its type

`pparse("300:i8")` gives `Literal(value="300", type=int8)`, and `pparse("1.5:i32")` an `int32` literal with the value `1.5`. The node class and the type inference do not check the value either.

**Expected:** an error that names the literal and its type.

**Cases:** `syntax/literal_typed_out_of_range`, `syntax/literal_typed_fraction`.
