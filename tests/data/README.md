Reference data for parzerpy tests, generated from the R package parzer.
Source: parzer 0.6.2 (rOpenSci); scrub-cases.csv is copied from parzer/tests/testthat/.
Regenerate: from the repo root, run PARZER_LIB=<lib with parzer 0.6.2> PARZER_SRC=../parzer Rscript --no-init-file dev/make_reference.R (--no-init-file skips the renv profile)
reference_parse.csv columns: fn (parse_lat or parse_lon), input, format (empty for now), value (NA or 17 significant digits), warning (messages joined with " | ").
scrub-cases.csv columns: input, expected.
