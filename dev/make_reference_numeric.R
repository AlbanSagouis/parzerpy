# Regenerate tests/data/reference_numeric.csv from an installed parzer 0.6.2.
#
# Run from the repository root:
#   PARZER_LIB=/path/to/library Rscript --no-init-file dev/make_reference_numeric.R
#
# PARZER_LIB: library that holds the parzer 0.6.2 install (required)
# Inputs: numbers, not text. The other reference files hold text only, so the
# way a number is written as text (-0, Inf, 1e20, many digits) had no test.
# A number is stored as an exact hexadecimal double ("%a"), so that Python
# reads back the same bits.

lib_path <- Sys.getenv(x = "PARZER_LIB", unset = "")
out_dir <- file.path("tests", "data")

if (stringi::stri_isempty(str = lib_path)) {
  stop("Set the PARZER_LIB environment variable to the parzer library path.")
}
library(parzer, lib.loc = lib_path)
stopifnot(isTRUE(as.character(packageVersion(pkg = "parzer")) == "0.6.2"))
message("parzer ", as.character(packageVersion(pkg = "parzer")))

dir.create(path = out_dir, showWarnings = FALSE, recursive = TRUE)

# value of `expr` and the messages of its warnings
.capture <- function(expr) {
  warns <- character(0)
  value <- withCallingHandlers(
    expr = expr,
    warning = function(w) {
      warns <<- c(warns, conditionMessage(w))
      invokeRestart(r = "muffleWarning")
    }
  )
  list(
    value = value,
    warning = stringi::stri_flatten(str = warns, collapse = " | ")
  )
}

# an exact text for a double: hexadecimal, or Inf and -Inf
.hex <- function(x) {
  if (is.infinite(x)) as.character(x) else sprintf(fmt = "%a", x)
}

# 17 significant digits, so that Python reads back the same double
.num <- function(x) {
  if (is.na(x)) "NA" else sprintf(fmt = "%.17g", x)
}

# Numbers with at most 5 decimals: R's as.character() rounds the 15th digit
# differently from Python's "%.15g" (see DECISIONS.md), so no random doubles
# with more digits are used.
set.seed(seed = 2026)
random_numbers <- round(x = stats::runif(n = 80L, min = -400, max = 400), digits = 5L)

numbers <- c(
  0, -0, 1e-5, -1e-5, 1e-20, -1e-20, 45, -45, 45.5, -45.5, 90, -90, 91, -91,
  180, -180, 181, 360, 361, -361, 4530, 4530.5, -4530, 453015, 45.123456,
  123456789.123456, 1e5, 1e10, 1e15, 1e16, 1e20, -1e20, 0.1 + 0.2, 100, 0.5,
  Inf, -Inf, random_numbers
)

formats <- c("", "DD", "DDMM")

grid <- expand.grid(
  fn = c("parse_lat", "parse_lon", "parse_hemisphere"),
  format = formats,
  number = numbers,
  stringsAsFactors = FALSE
)
# parse_hemisphere has no format argument
grid <- grid[!(grid[["fn"]] == "parse_hemisphere" & grid[["format"]] != ""), ]

.run_one <- function(fn, format, number) {
  format_arg <- if (stringi::stri_isempty(str = format)) NULL else format
  res <- .capture(
    expr = switch(
      EXPR = fn,
      parse_lat = parse_lat(lat = number, format = format_arg),
      parse_lon = parse_lon(lon = number, format = format_arg),
      parse_hemisphere = parse_hemisphere(lon = number, lat = number)
    )
  )
  data.frame(
    fn = fn,
    format = format,
    number = .hex(x = number),
    value = if (is.character(x = res[["value"]])) res[["value"]] else .num(x = res[["value"]]),
    warning = res[["warning"]],
    stringsAsFactors = FALSE
  )
}

rows <- Map(
  f = .run_one,
  grid[["fn"]],
  grid[["format"]],
  grid[["number"]]
)
reference <- do.call(what = rbind, args = unname(rows))

stopifnot(
  !anyDuplicated(reference[, c("fn", "format", "number")]),
  !anyNA(reference)
)
out_path <- file.path(out_dir, "reference_numeric.csv")
utils::write.csv(
  x = reference,
  file = out_path,
  row.names = FALSE,
  fileEncoding = "UTF-8"
)
back <- utils::read.csv(
  file = out_path,
  colClasses = "character",
  na.strings = character(0),
  fileEncoding = "UTF-8"
)
stopifnot(isTRUE(all.equal(
  target = back,
  current = reference,
  check.attributes = FALSE
)))
message("wrote ", nrow(reference), " rows to ", out_path, "; read-back identical")
