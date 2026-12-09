# Contributing to parzerpy

Thank you for your interest. parzerpy is a pure Python port of the R package
[parzer](https://github.com/ropensci/parzer) 0.6.2. Bug reports, questions and
pull requests are welcome.

Please read our [Code of Conduct](CODE_OF_CONDUCT.md) first. It applies to all
project spaces.

## Report a bug

Open an issue at <https://github.com/AlbanSagouis/parzerpy/issues> and choose
"Bug report". Please give:

- a minimal example: the call, the input values, what you got and what you expected;
- the output of
  `python -c "import importlib.metadata as m; print(m.version('parzerpy'))"`
  and of `python --version`;
- your operating system.

If you know what parzer 0.6.2 gives for the same input, say so. A difference
between parzerpy and parzer is a bug, unless it is listed in
[DECISIONS.md](DECISIONS.md).

For a question or an idea, open an issue with "Feature request", or write in
the discussion forum of rOpenSci: <https://discuss.ropensci.org>.

## Set up

You need [uv](https://docs.astral.sh/uv/) and Python 3.13 or newer.

```sh
git clone https://github.com/<your-user-name>/parzerpy.git
cd parzerpy
git remote add upstream https://github.com/AlbanSagouis/parzerpy.git
uv sync --all-groups
```

`uv sync --all-groups` makes a `.venv` with the package (editable) and the
`dev` and `docs` dependency groups. Run every command below with `uv run`.

## Run the checks

```sh
uv run pytest -q                                      # tests and doctests
uv run pytest --cov=parzerpy --cov-report=term-missing  # with coverage
uv run ruff check .                                   # lint
uv run ruff format .                                  # format
uv run mypy                                           # types (strict)
```

Pre-commit runs ruff and some file checks before each commit:

```sh
uv run pre-commit install        # once
uv run pre-commit run --all-files
```

GitHub Actions runs the same checks on Linux, macOS and Windows with Python
3.13 and 3.14.

## Build the documentation

The docs use Sphinx, with the pydata-sphinx-theme, numpydoc and MyST.

```sh
uv run sphinx-build -W --keep-going -b html docs docs/_build/html
```

Open `docs/_build/html/index.html` in a browser. The option `-W` turns
warnings into errors, as in the CI. Docstrings use the numpydoc style, and their
examples run as doctests.

## Tests and the R reference

parzer is the reference. The tests do not only check what we think is right:
they check that parzerpy gives the same values and the same warnings as
parzer 0.6.2.

- `tests/data/` holds CSV files with the results of parzer 0.6.2 for many
  inputs (see `tests/data/README.md`). `tests/test_reference.py` and the other
  `tests/test_*.py` files read them.
- The CSV files are made by the R scripts `dev/make_reference*.R`. You only
  need to run them to add cases or to move to a new parzer version. You need R
  and an installed parzer 0.6.2. From the repository root:

  ```sh
  PARZER_LIB=<library with parzer 0.6.2> PARZER_SRC=<parzer source at 0.6.2> \
    Rscript --no-init-file dev/make_reference.R
  ```

  The other scripts (`make_reference_format.R`, `make_reference_hemisphere.R`,
  `make_reference_llstr.R`, `make_reference_lon_lat.R`, `make_reference_numeric.R`,
  `make_reference_parts.R`, `make_reference_fuzz.R`) are run the same way. `PARZER_SRC` is a checkout
  of the parzer source, whose tests are reused. Check out the commit of the
  0.6.2 release: the main branch of parzer is newer (0.6.2.9000) and has test
  cases that add rows the 0.6.2 package does not agree with.
- **The R result is the source of truth.** If a test fails, change the Python
  code, not the CSV file. Never edit the CSV files by hand.
- If parzerpy must give a different result than parzer (for example, because
  Python has no `NA_integer_`), write the difference and the reason in
  [DECISIONS.md](DECISIONS.md), and mark the case in the test (for example with
  `pytest.mark.xfail(strict=True)` until it is fixed).
- New behaviour needs new tests. Prefer a new row in the R reference scripts
  over a hand-written expected value.

Python files and R files go in separate commits.

## Pull requests

1. Fork the repository and make a branch from `main`.
2. Make your change, with tests, and update `CHANGELOG.md` (section
   "Unreleased") for anything a user can see.
3. Run `uv run pytest -q`, `uv run ruff check .` and
   `uv run pre-commit run --all-files`.
4. Push to your fork and open a pull request to `main`. Fill in the template.
   Link the issue it closes, for example "Fixes #4".
5. The CI must pass. A maintainer will review and may ask for changes.

Small pull requests are easier to review. If you plan a big change, open an
issue first.

### Commit messages

We use [Conventional Commits](https://www.conventionalcommits.org/): a type, an
optional scope in brackets, a colon, and a short summary in the imperative.

```text
feat: add the format argument to parse_llstr
fix: a number too big for a double is an invalid number
test(R): reference data for the format route
docs: explain the order argument
perf: add a fast path for numbers
chore: update the dev dependencies
```

Types: `feat`, `fix`, `docs`, `test`, `perf`, `refactor`, `chore`, `ci`.
Use the scope `(R)` for commits that only change R files.
