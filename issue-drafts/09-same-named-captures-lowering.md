# fix[next]: two operators capturing different values under the same name fail in lowering

**Reproduced at:** `main` `a4b2d1f34` (gt4py `1.2.7.post7+a4b2d1f34`),
CPython 3.12.13, Linux.

## Reproducer

```python
import gt4py.next as gtx

I = gtx.Dimension("I")
IField = gtx.Field[gtx.Dims[I], gtx.float64]


def make_child():
    factor = 1.0

    @gtx.field_operator
    def child(a: IField) -> IField:
        return factor * a

    return child


child = make_child()
factor = 2.0


@gtx.field_operator
def parent(a: IField) -> IField:
    return factor * child(a)


if __name__ == "__main__":
    for backend in (None, gtx.itir_python):
        out = gtx.zeros({I: 3})
        parent.with_backend(backend)(gtx.ones({I: 3}), out=out)
        print(out.asnumpy())
```

## Observed

- Embedded execution (`backend=None`) prints `[2. 2. 2.]`, which is correct.
- `gtx.itir_python` raises:

  ```
  NotImplementedError: Using closure vars with same name but different value
  across functions is not implemented yet.
  Collisions: 'factor'.
  ```

  The exception comes from `src/gt4py/next/ffront/transform_utils.py:34`
  (`_get_closure_vars_recursively`), called from
  `src/gt4py/next/ffront/past_to_itir.py:72` (`past_to_gtir`).

## Expected

The result must not depend on the backend. Today embedded execution accepts
the program and compiled backends refuse it.

- For now, the limitation is reported as a `DSLError` at decoration, naming
  both capture sites, on every backend including embedded execution.
- Later, each operator's captures belong to that operator, and the program
  gives `[2. 2. 2.]` on every backend.

## Where

`src/gt4py/next/ffront/transform_utils.py:15-38`,
`_get_closure_vars_recursively`. It merges the captures of all called
operators into one namespace, and gives up when two of them differ.
