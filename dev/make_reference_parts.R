# Regenerate tests/data/reference_parts.csv from an installed parzer 0.6.2.
#
# Run from the repository root:
#   PARZER_LIB=/path/to/library Rscript --no-init-file dev/make_reference_parts.R
#
# PARZER_LIB: library that holds the parzer 0.6.2 install (required)
# Inputs: every input of tests/data/reference_parse.csv (make_reference.R must have run
# first), plus the values of parzer tests/testthat/test-parse_parts.R and test-dms.R.
# Both parse_parts_lat() and parse_parts_lon() read each input, one string at a time.

lib_path <- Sys.getenv(x = "PARZER_LIB", unset = "")
out_dir <- file.path("tests", "data")

if (stringi::stri_isempty(str = lib_path)) {
  stop("Set the PARZER_LIB environment variable to the parzer library path.")
}
library(parzer, lib.loc = lib_path)
stopifnot(isTRUE(as.character(packageVersion(pkg = "parzer")) == "0.6.2"))
message("parzer ", as.character(packageVersion(pkg = "parzer")))

dir.create(path = out_dir, showWarnings = FALSE, recursive = TRUE)

# value of `expr` and the messages of its warnings (an error becomes "ERROR: ...")
.capture <- function(expr) {
  warns <- character(0)
  value <- tryCatch(
    withCallingHandlers(
      expr = expr,
      warning = function(w) {
        warns <<- c(warns, conditionMessage(w))
        invokeRestart(r = "muffleWarning")
      }
    ),
    error = function(e) {
      warns <<- c(warns, paste0("ERROR: ", conditionMessage(e)))
      NULL
    }
  )
  list(
    value = value,
    warning = stringi::stri_flatten(str = warns, collapse = " | ")
  )
}

# 17 significant digits, so that Python reads back the same double
.num <- function(x) {
  if (is.null(x) || is.na(x)) "NA" else sprintf(fmt = "%.17g", x)
}

.read_utf8_csv <- function(path) {
  utils::read.csv(
    file = path,
    colClasses = "character",
    na.strings = character(0),
    fileEncoding = "UTF-8"
  )
}

# quality checks, write, read back
.write_checked <- function(reference, key_cols, out_path) {
  stopifnot(
    !anyDuplicated(reference[, key_cols]),
    !anyNA(reference)
  )
  utils::write.csv(
    x = reference,
    file = out_path,
    row.names = FALSE,
    fileEncoding = "UTF-8"
  )
  back <- .read_utf8_csv(path = out_path)
  stopifnot(isTRUE(all.equal(
    target = back,
    current = reference,
    check.attributes = FALSE
  )))
  message("wrote ", nrow(reference), " rows to ", out_path, "; read-back identical")
}

inputs_parse <- .read_utf8_csv(path = file.path(out_dir, "reference_parse.csv"))[["input"]]
inputs_tests <- c(
  "45N54.2356", "45W54.2356", "45N54.30", "45W54.30", "blablabla", "W60.1",
  "N60.1", "-0.5", "0.5S", "0.5W", "-0.001", "0", "-0", "-45.5", "0.5",
  "10.35", "0.1", "0.7", "1.15", "20.2", "33.3", "89.99999999999",
  "59.99999999999", "0.99999999999", "10.999999999999", "-10.35",
  "-89.99999999999", "45.0833333333333", "12.0166666666667",
  "10.99999999999999", "-10.99999999999999", "40.41833", "-74.64111",
  "-45.23323", "45.23323", "178.23423", "445.23323", "40:25:6N",
  "40° 25´ 5.994 S", "-45.98739874", "40.123W", "191.89", "N45 04.25764",
  "−45.5", "–120.5", "N -45.5", "-120E", "- 45.5", "(- 45 30 15)",
  "S - 45 30", "N - 45.5", "E - 120", "-0.000001", "0.000001",
  "0.000000001", "-0.000000001", "0.30000000000000004",
  "0.33333333333333331", "-0.33333333333333331", "90", "-90", "180", "359.999999"
)
# deterministic stand-ins for the random values of the R tests
inputs_grid <- c(
  sprintf(fmt = "%.2f", seq(from = -5, to = 5, by = 0.05)),
  sprintf(fmt = "%.15g", c(1 / 3, -1 / 3, 2 / 3, 1 / 7, -22 / 7, 89.9999999999999))
)
inputs <- unique(c(inputs_parse, inputs_tests, inputs_grid))
stopifnot(!anyNA(inputs))
message("inputs: ", length(inputs))

.run_one <- function(fn_name, input) {
  fn <- get(x = fn_name, envir = asNamespace(ns = "parzer"))
  res <- .capture(expr = fn(input))
  value <- res[["value"]]
  is_error <- is.null(value)
  data.frame(
    fn = fn_name,
    input = input,
    degree = if (is_error) "NA" else .num(value[["deg"]]),
    minute = if (is_error) "NA" else .num(value[["min"]]),
    second = if (is_error) "NA" else .num(value[["sec"]]),
    warning = res[["warning"]],
    stringsAsFactors = FALSE
  )
}

grid <- expand.grid(
  input = inputs,
  fn = c("parse_parts_lat", "parse_parts_lon"),
  stringsAsFactors = FALSE
)
grid <- grid[order(grid[["fn"]], match(grid[["input"]], inputs)), ]
reference <- Map(f = .run_one, grid[["fn"]], grid[["input"]]) |>
  unname() |>
  do.call(what = rbind)
.write_checked(
  reference = reference,
  key_cols = c("fn", "input"),
  out_path = file.path(out_dir, "reference_parts.csv")
)
