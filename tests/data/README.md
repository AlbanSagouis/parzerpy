Reference data for parzerpy tests, generated from the R package parzer.
Source: parzer 0.6.2 (rOpenSci); scrub-cases.csv is copied from parzer/tests/testthat/.
Regenerate: from the repo root, run PARZER_LIB=<lib with parzer 0.6.2> PARZER_SRC=../parzer Rscript --no-init-file dev/make_reference.R (--no-init-file skips the renv profile)
reference_parse.csv columns: fn (parse_lat or parse_lon), input, format (empty for now), value (NA or 17 significant digits), warning (messages joined with " | ").
scrub-cases.csv columns: input, expected.

More reference files, each made by the script of the same name in `dev/`
(`make_reference_<name>.R`, run with `Rscript --no-init-file` and `PARZER_LIB` set
to a library with parzer 0.6.2):

- `reference_hemisphere.csv`, `reference_parts.csv`, `reference_llstr.csv`,
  `reference_lon_lat.csv`: the result and the warnings of each call.
- `reference_numeric.csv`: numbers (not text) as input, stored as exact hexadecimal
  doubles: `-0.0`, `Inf`, `1e20`, and random numbers with at most 5 decimals.
- `reference_fuzz.csv`: about 6,000 random inputs (text with and without a `format`,
  and strings for `parse_llstr()`), made with a fixed seed.
- `reference_format.csv`: calls with the `format` argument. Rows that are errors in
  R hold the error message.
