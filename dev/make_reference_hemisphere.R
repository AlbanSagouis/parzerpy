# Regenerate tests/data/reference_hemisphere.csv from an installed parzer 0.6.2.
#
# Run from the repository root:
#   PARZER_LIB=/path/to/library Rscript --no-init-file dev/make_reference_hemisphere.R
#
# PARZER_LIB: library that holds the parzer 0.6.2 install (required)
# Inputs: the cases of parzer tests/testthat/test-parse_hemisphere.R and test-parse_lon_lat.R,
# the roxygen examples, and edge cases.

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
    "74.123E", "-120", "-120", "120", "120", "420", "-200", "-0", "-0",
    "45", "190", "40°25'W", "40d 25’ 6\" E", "0.00001", "-0.00001",
    "0.00001", "-0.00001", "−120", "–120", "E -120", "-120", "E - 120",
    "- 120", "W - 120", "120", "", "-120", "", "blah", "45", "181", "360",
    "361", "0", "0W", "-0.0", "200.5", "-181", "N45", "0E", "-120",
    "40:25:6E", "180", "180.000001", "  74.123E  ", "NA", "45", "5 Fantasy"
  ),
  lat = c(
    "45N54.2356", "40.4183318", "-40.4183318", "-40.4183318", "-240.4183318",
    "-40.4183318", "-240.4183318", "45", "-45", "190", "45", "40°25'S",
    "40:25:6N", "0.00001", "-0.00001", "-0.00002", "10", "−45", "45",
    "S -45", "N -45", "N - 45", "- 45", "S - 45", "45", "", "", "45", "45",
    "blah", "10", "10", "10", "0", "0S", "-0.0", "10", "-45", "74", "0N",
    "N", "40.123N", "10", "10", "45", "NA", "NA", "45"
  ),
  stringsAsFactors = FALSE
)
stopifnot(length(cases[["lon"]]) == length(cases[["lat"]]))

rows <- Map(
  f = function(lon, lat) {
    res <- .capture(expr = parse_hemisphere(lon = lon, lat = lat))
    data.frame(
      lon = lon,
      lat = lat,
      value = res[["value"]],
      warning = res[["warning"]],
      stringsAsFactors = FALSE
    )
  },
  cases[["lon"]],
  cases[["lat"]]
)
reference <- do.call(what = rbind, args = unname(rows))
.write_checked(
  reference = reference,
  key_cols = c("lon", "lat"),
  out_path = file.path(out_dir, "reference_hemisphere.csv")
)
