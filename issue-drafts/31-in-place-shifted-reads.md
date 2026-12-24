# fix[next]: an in-place call that reads its input through a shift gives wrong results without an error

**Reproduced at:** `main` `5eb3fdc19`, CPython 3.12, Linux, on CPU with
`OMP_NUM_THREADS=1`.

A call can have the same field as input and as `out`. If the operator reads
the input through a shift, `gtfn` and DaCe write points that they read later,
or do not write at all. Nothing reports an error.

ADR `XXXC`, rule 6, decides that a call reads its inputs as they were before
the call, and that such a call is rejected with a `DSLError` until the
backends guarantee this.

## Reproducer

```python
import numpy as np

import gt4py.next as gtx
from gt4py.next import float64
from gt4py.next.program_processors.runners import gtfn, roundtrip
from gt4py.next.program_processors.runners.dace import run_dace_cpu

I = gtx.Dimension("I")
F = gtx.Field[gtx.Dims[I], float64]


@gtx.field_operator
def shifted(a: F) -> F:
    return a(I - 1)


@gtx.field_operator
def shifted_plus(a: F) -> F:
    return a(I - 1) + 1.0


@gtx.program
def shifted_program(a: F):
    shifted(a, out=a, domain={I: (1, 5)})


@gtx.program
def shifted_plus_program(a: F):
    shifted_plus(a, out=a, domain={I: (1, 5)})


if __name__ == "__main__":
    for backend in (None, roundtrip.default, gtfn.run_gtfn, run_dace_cpu):
        print(backend.name if backend else "embedded")
        for op in (shifted, shifted_plus):
            a = gtx.as_field([I], np.arange(5.0) * 2.0)
            op.with_backend(backend)(a, out=a, domain={I: (1, 5)}, offset_provider={})
            print("  direct ", a.asnumpy())
        for program in (shifted_program, shifted_plus_program):
            a = gtx.as_field([I], np.arange(5.0) * 2.0)
            program.with_backend(backend)(a, offset_provider={})
            print("  program", a.asnumpy())
```

## Observed

| Call | Embedded, `roundtrip` (correct) | `gtfn` | DaCe |
|---|---|---|---|
| `shifted`, called directly | `[0 0 2 4 6]` | `[0 0 0 0 0]` | `[0 0 2 4 6]` |
| `shifted`, in a program | `[0 0 2 4 6]` | `[0 0 0 0 0]` | `[0 2 4 6 8]` |
| `shifted_plus`, called directly | `[0 1 3 5 7]` | `[0 1 2 3 4]` | `[0 1 2 3 4]` |
| `shifted_plus`, in a program | `[0 1 3 5 7]` | `[0 1 2 3 4]` | `[0 1 2 3 4]` |

`gtfn` computes the points in ascending order, so with `a(I + 1)` its results
are right. Only one thread was used; with several, the order of the points
may differ. DaCe leaves `a` unchanged when the program only copies with a
shift.

## Expected

A `DSLError`, for a call in a program and for an operator that is called
directly. The check is needed only for inputs that are read through a shift.
In-place calls without one stay valid: `inc(a, out=a)`, which returns
`a + 1.0`, is correct on the four backends above, and existing tests contain
such calls.

Once a backend reads all inputs before it writes, or uses a temporary where
that is needed, the check can be dropped for it.

Exchanging two fields without a shift, `swap(a, b, out=(a, b))`, is a
different defect: the call is valid and has to work. It gives wrong results
too, on DaCe also with arithmetic in the operator when it is called directly
(`return b + 1.0, a + 1.0`). See
`tuple-assignment-to-its-inputs` in the README.
