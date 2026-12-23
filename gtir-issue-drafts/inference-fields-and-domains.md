# GTIR type inference accepts inconsistent targets and domains

- `visit_SetAt` ignores the type of the domain: a field on `IDim` can be assigned on a domain on `JDim`.
- It also accepts a tuple target that is shorter than the value, on purpose according to a comment, and any expression as target. Of the backends, only `gtfn` compiles a program with a shorter target.
- A domain can have a dimension twice, or its dimensions in an order that a `FieldType` does not allow.
- `broadcast` can drop a dimension of its argument.
- `get_domain_range` accepts a scalar, and a dimension that the field does not have.

**Expected:** an error. **Cases:** the 8 of `draft:inference-fields-and-domains`.
