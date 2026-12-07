# Regenerate tests/data/reference_llstr.csv from an installed parzer 0.6.2.
#
# Run from the repository root:
#   PARZER_LIB=/path/to/library Rscript --no-init-file dev/make_reference_llstr.R
#
# PARZER_LIB: library that holds the parzer 0.6.2 install (required)
# Inputs: the examples of ?parse_llstr and the cases of parzer
# tests/testthat/test-parse_llstr.R, each read with order "auto", "lat_lon" and "lon_lat".
# The format argument is not covered: it is a separate route.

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

inputs <- c(
  # roxygen examples
  "N 04.1683, E 101.5823", "N04.82344, E101.61320", "N 04.25164, E 101.70695",
  "N05.03062, E101.75172", "N05.03062,E101.75172", "N4.9196, E101.345",
  "N4.9196, E101.346", "N4.9196, E101.347", "N4.9196 E101.347",
  "4.9196 -101.347", "N4 51'36\", E101 34'7\"", "4 51'36\"S, 101 34'7\"W",
  "4:51:36S 101:34:7W", "W101.347, N4.9196", "101.347E, 4.9196",
  "-101.347, 4.9196", "E45, E30", "101.347, 4.9196", "abc, -74.5",
  "N4.9196E101.347",
  # test-parse_llstr.R
  "45N54.2356,    45W54.2356", "45N54.2356 45W54.2356",
  "45.542356,    -45.542356", "N45.542356,W45.542356", "190, 45",
  "12' 30', 12' 30'", "4545", "45, 45, 45", "1, 2", "45.5;-74.5",
  "N45.5;W74.5", "  40.5  ,   74.5  ", "40 74", "40.5 74.5", "40.5;74",
  "40.74", "40,5,74", "40,\n74", "\n40, 74", "45 74.5", "45.5 74", "45.74",
  "4574.5", "", "   ", "NA", "abc", "123", "45, 74", "N1, E2",
  # documented formats
  "45.5, -74.5", "45 30 15 S , 74 30 15 W", "45.5 -74.5", "N45.5 W74.5",
  "45.5N 74.5W", "45°30'15\"S 74°30'15\"W", "45:30:15 -74:30:15",
  "N45.5, W74.5", "45.5S, 74.5E", "45 30.5, -74 30.5",
  "N45°30.5', W74°30.5'", "45°30'15\", -74°30'15\"",
  "45:30:15N, 74:30:15W", "45-30-15, 74-30-15", "−45.5, –74.5",
  # unsupported
  "N45.5W74.5", "45, 74, 30", "45 30 74 30", "45,5 74,5",
  # order
  "-74.5, 45.5", "W74.5, N45.5", "74.5E 45.5S", "74.5W, 45.5",
  "45.5, 74.5W", "74.5, 45.5n", "45.5n, 74.5", "N45, N30", "s45, 30N",
  "N45E, 30", "45, 30NE", "45.5, 74.5", "74.5, 45.5N",
  # a latitude that looks like a longitude
  "-91 30", "-180, 4", "360, 4", "90.5 1", "101 30 15, 4", "4.9196, 101.347",
  "400, 45", "45:75, 10", "45, 190.5W", "101.347, 4.9196E", "S101.347, 4.9",
  "4.9, 101.347N", "45, abc", "120, 45", "40.25.30, 10", "45x, 10",
  # the letter E
  "45E30.5, 10", "10, 45E30.5", "1.5e2, 4", "45N, 74E", "E74, N45",
  "10, 74W54", "10, 74E54", "74E54, 10", "10, 74E30'45\"", "10, 74E5423",
  # minus sign
  "- 45.5, - 74.5", "(- 45.5), (- 74.5)", "- 45 30, - 74 30", "S - 45, W - 74",
  "N - 45, E - 74", "- 45.5 - 74.5",
  # other
  "40°25'N, 74°30'W", "45.5,74.5", " 45.5 , 74.5 ", "45.5\t74.5",
  "45,5", "1,2,3", ",", " , ", "45.5,", ",74.5", "45.5 ,", "N, E", "-, -"
)
inputs <- unique(inputs)
orders <- c("auto", "lat_lon", "lon_lat")
grid <- expand.grid(input = inputs, order = orders, stringsAsFactors = FALSE)
grid <- grid[order(match(grid[["order"]], orders), match(grid[["input"]], inputs)), ]
message("cases: ", nrow(grid))

.run_one <- function(input, order) {
  res <- .capture(expr = parse_llstr(str = input, order = order))
  value <- res[["value"]]
  is_error <- is.null(value)
  data.frame(
    input = input,
    order = order,
    lat = if (is_error) "NA" else .num(value[["lat"]]),
    lon = if (is_error) "NA" else .num(value[["lon"]]),
    warning = res[["warning"]],
    stringsAsFactors = FALSE
  )
}

reference <- Map(f = .run_one, grid[["input"]], grid[["order"]]) |>
  unname() |>
  do.call(what = rbind)
.write_checked(
  reference = reference,
  key_cols = c("input", "order"),
  out_path = file.path(out_dir, "reference_llstr.csv")
)
