# Regenerate tests/data/ reference files from an installed parzer 0.6.2.
#
# Run from the repository root:
#   PARZER_LIB=/path/to/library PARZER_SRC=../parzer Rscript dev/make_reference.R
#
# PARZER_LIB: library that holds the parzer 0.6.2 install (required)
# PARZER_SRC: parzer source checkout, for its tests (default "../parzer")

lib_path <- Sys.getenv(x = "PARZER_LIB", unset = "")
src_path <- Sys.getenv(x = "PARZER_SRC", unset = "../parzer")
out_dir <- file.path("tests", "data")

if (stringi::stri_isempty(str = lib_path)) {
  stop("Set the PARZER_LIB environment variable to the parzer library path.")
}
library(parzer, lib.loc = lib_path)
stopifnot(isTRUE(as.character(packageVersion(pkg = "parzer")) == "0.6.2"))
message("parzer ", as.character(packageVersion(pkg = "parzer")), " from ", find.package(package = "parzer", lib.loc = lib_path))

dir.create(path = out_dir, showWarnings = FALSE, recursive = TRUE)

# (1) plain copy of the scrub cases
scrub_path <- file.path(out_dir, "scrub-cases.csv")
stopifnot(file.copy(
  from = file.path(src_path, "tests", "testthat", "scrub-cases.csv"),
  to = scrub_path,
  overwrite = TRUE
))

# (2) inputs: scrub cases, inputs.csv, string literals in the parse_lat/lon tests
.read_utf8_csv <- function(path) {
  utils::read.csv(
    file = path,
    colClasses = "character",
    na.strings = character(0),
    fileEncoding = "UTF-8"
  )
}

.literal_args <- function(expr) {
  # string literals passed as arguments to parse_lat()/parse_lon(), in order
  if (!is.call(expr)) {
    return(character(0))
  }
  found <- character(0)
  fn_name <- if (is.name(expr[[1]])) as.character(expr[[1]]) else ""
  if (is.element(fn_name, c("parse_lat", "parse_lon"))) {
    for (arg in as.list(expr)[-1]) {
      if (is.character(arg) && length(arg) == 1 && !is.na(arg)) { # NA_character_ is not a string
        found <- c(found, arg)
      }
    }
  }
  for (part in as.list(expr)) {
    if (!missing(part) && is.call(part)) {
      found <- c(found, .literal_args(expr = part))
    }
  }
  found
}

.test_literals <- function(path) {
  parse(file = path, keep.source = FALSE, encoding = "UTF-8") |>
    as.list() |>
    lapply(FUN = .literal_args) |>
    unlist(use.names = FALSE)
}

inputs_scrub <- .read_utf8_csv(path = scrub_path)[["input"]]
inputs_extra <- .read_utf8_csv(path = file.path("dev", "comparison", "inputs.csv"))[["input"]]
stopifnot(length(inputs_extra) == 35)
inputs_tests <- file.path(src_path, "tests", "testthat", c("test-parse_lat.R", "test-parse_lon.R")) |>
  lapply(FUN = .test_literals) |>
  unlist(use.names = FALSE)

inputs <- unique(c(inputs_scrub, inputs_extra, inputs_tests))
stopifnot(!anyNA(inputs))
message(
  "inputs: scrub ", length(inputs_scrub), ", inputs.csv ", length(inputs_extra),
  ", tests ", length(inputs_tests), ", unique ", length(inputs)
)

# (3) run parzer one string at a time
.run_one <- function(fn_name, input) {
  fn <- get(x = fn_name, envir = asNamespace(ns = "parzer"))
  warns <- character(0)
  value <- tryCatch(
    withCallingHandlers(
      expr = fn(input),
      warning = function(w) {
        warns <<- c(warns, conditionMessage(w))
        invokeRestart(r = "muffleWarning")
      }
    ),
    error = function(e) {
      warns <<- c(warns, paste0("ERROR: ", conditionMessage(e)))
      NA_real_
    }
  )
  data.frame(
    fn = fn_name,
    input = input,
    format = "",
    value = if (is.na(value)) "NA" else sprintf(fmt = "%.17g", value),
    warning = stringi::stri_flatten(str = warns, collapse = " | "),
    stringsAsFactors = FALSE
  )
}

reference <- expand.grid(
  input = inputs,
  fn = c("parse_lat", "parse_lon"),
  stringsAsFactors = FALSE
) |>
  (\(grid) grid[order(grid[["fn"]], match(grid[["input"]], inputs)), ])() |>
  (\(grid) mapply(FUN = .run_one, fn_name = grid[["fn"]], input = grid[["input"]], SIMPLIFY = FALSE, USE.NAMES = FALSE))() |>
  do.call(what = rbind)

# (4) quality checks, write, read back
stopifnot(
  !anyDuplicated(reference[, c("fn", "input")]),
  nrow(reference) == 2 * length(inputs)
)
out_path <- file.path(out_dir, "reference_parse.csv")
utils::write.csv(
  x = reference,
  file = out_path,
  row.names = FALSE,
  na = "NA",
  quote = c(1, 2, 3, 5), # value column stays unquoted
  fileEncoding = "UTF-8"
)
back <- .read_utf8_csv(path = out_path)
stopifnot(isTRUE(all.equal(target = back, current = reference, check.attributes = FALSE)), identical(back[["input"]], reference[["input"]]))
message("wrote ", nrow(reference), " rows to ", out_path, "; read-back identical")
