# Embedded execution of GTIR supports only five of the scalar types

`type_translation.as_dtype` knows `bool`, `int32`, `int64`, `float32` and `float64`. A program with a result of another type, such as `int8` or `uint32`, fails on `roundtrip` and `gtir` with `ValueError: Scalar type 'int8' not supported.`. The types are builtins of GTIR, and `gtfn` and DaCe compute with them.

**Expected:** all scalar types of the language.

**Cases:** `scalars/integer_int8`, `scalars/integer_unsigned`, `scalars/cast_between_integers`.
