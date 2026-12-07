# Regenerate tests/data/reference_lon_lat.csv from an installed parzer 0.6.2.
#
# Run from the repository root:
#   PARZER_LIB=/path/to/library Rscript --no-init-file dev/make_reference_lon_lat.R
#
# PARZER_LIB: library that holds the parzer 0.6.2 install (required)
# Inputs: the cases of parzer tests/testthat/test-parse_lon_lat.R and test-doc-examples.R,
# and the roxygen examples without format. lon_format and lat_format are not covered.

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

cases <- data.frame(
  lon = c(
    "45W54.2356", "45", "-120", "S60.1", "12' 30'", "", "40°25'", "40°25'",
    "10", "40:25:6E", "0.00001", "100000", "100000000000000000000",
    "-120.43", "-120.43", "-190", "240", "-190", "181", "45", "45.234234",
    "-45.98739874", "−120.5", "E - 120", "- 120", "W - 120", "40°25'6\"",
    "40:25:6", "40d 25' 6\"", "40 25 6", "40,25,6", "40.4183", "-120",
    "NA", "45W54.2356", "45", "abc", "0", "-0", "0W", "360", "361", "-180",
    "-181", "74.123E", "", "NA", "-120.43"
  ),
  lat = c(
    "45N54.2356", "190", "45", "", "", "12' 30'", "40°25'", "10",
    "40d 25’ 6\" N", "40:25:6N", "0.00002", "0", "1", "49.12", "93", "49.12",
    "49.12", "92", "40.123N74.123W", "191.89", "12", "N45 04.25764", "−45.5",
    "N - 45", "- 45", "S - 45", "40°25'6\"", "40:25:6", "40d 25' 6\"",
    "40 25 6", "40,25,6", "40.4183", "NA", "45", "40.123°", "abc", "45",
    "0", "-0", "0S", "10", "10", "10", "10", "45N54.2356", "", "NA", "4907.2"
  ),
  stringsAsFactors = FALSE
)
big <- strrep(x = "9", times = 400)
cases <- rbind(
  cases,
  data.frame(lon = paste("10", big), lat = "10", stringsAsFactors = FALSE),
  data.frame(lon = paste("10", big, "30"), lat = "10", stringsAsFactors = FALSE)
)
stopifnot(length(cases[["lon"]]) == length(cases[["lat"]]))

.run_one <- function(lon, lat) {
  res <- .capture(expr = parse_lon_lat(lon = lon, lat = lat))
  value <- res[["value"]]
  is_error <- is.null(value)
  data.frame(
    lon = lon,
    lat = lat,
    out_lon = if (is_error) "NA" else .num(value[["lon"]]),
    out_lat = if (is_error) "NA" else .num(value[["lat"]]),
    warning = res[["warning"]],
    stringsAsFactors = FALSE
  )
}

reference <- Map(f = .run_one, cases[["lon"]], cases[["lat"]]) |>
  unname() |>
  do.call(what = rbind)
.write_checked(
  reference = reference,
  key_cols = c("lon", "lat"),
  out_path = file.path(out_dir, "reference_lon_lat.csv")
)
