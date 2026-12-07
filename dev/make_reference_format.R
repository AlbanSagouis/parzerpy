# Regenerate tests/data/reference_format.csv from an installed parzer 0.6.2.
#
# Run from the repository root:
#   PARZER_LIB=/path/to/library Rscript --no-init-file dev/make_reference_format.R
#
# PARZER_LIB: library that holds the parzer 0.6.2 install (required)
#
# One row per call of parse_lat(), parse_lon() or parse_llstr() with a
# format. Vectors (input, format, value) are joined with the unit separator
# "\x1f". NA in a character vector is written "<NA>". A call that stops with
# an error has value "" and the warning column "ERROR: <message>".

lib_path <- Sys.getenv(x = "PARZER_LIB", unset = "")
out_dir <- file.path("tests", "data")

if (stringi::stri_isempty(str = lib_path)) {
  stop("Set the PARZER_LIB environment variable to the parzer library path.")
}
library(parzer, lib.loc = lib_path)
stopifnot(isTRUE(as.character(packageVersion(pkg = "parzer")) == "0.6.2"))
message("parzer ", as.character(packageVersion(pkg = "parzer")), " from ", find.package(package = "parzer", lib.loc = lib_path))

dir.create(path = out_dir, showWarnings = FALSE, recursive = TRUE)

sep <- "\x1f"
na_chr <- NA_character_
cases <- list()

.add <- function(fn, input, format, order = "") {
  cases[[length(cases) + 1L]] <<- list(
    fn = fn,
    input = input,
    format = format,
    order = order
  )
  invisible(NULL)
}
lat <- function(input, format) .add(fn = "parse_lat", input = input, format = format)
lon <- function(input, format) .add(fn = "parse_lon", input = input, format = format)
ll <- function(input, format, order = "auto") {
  .add(fn = "parse_llstr", input = input, format = format, order = order)
}

# --- parse_lat: the Format examples table of ?parse_lat ---
lat("512839N", "DDMMSSH")
lat("4556.98735", "DDMM.mmmmm")
lat("4556.98735", "DDMM.m")
lat("4556.9", "DDMM.m")
lat("N455698735", "HDDMMmmmmm")
lat("2343 56N", "DDMM SSH")
lat("23 4356N", "DD MMSSH")
lat("23   4356N", "DD MMSSH")
lat("2343.5N", "DDMM.mH")
lat("45N54.2356", "DDHMM.m")
lat("s4530", "HDDMM")
lat("40°25'06\"N", "DD°MM'SS\"H")
lat("40:25:06", "DD:MM:SS")
lat("40.25", "DD.MM")
lat("45.5", "DD.d")
lat("-4530", "DDMM")
lat("−4530", "DDMM")
lat("- 4530", "DDMM")
lat("-45S", "DDH")
lat("+45S", "DDH")
lat("-45N", "DDH")
lat("- 45N", "DDH")
lat("45E", "DDH")
lat("4530", c("DDMM", "DD MM"))
lat("45 30", c("DDMM", "DD MM"))
lat("453", "DDMM")
lat("45 03 02N", c("DD MM SSH", "D MM SSH"))
lat("5 03 02N", c("DD MM SSH", "D MM SSH"))
lat("5°3'2\"N", "DD°MM'SS\"H")
lat("4575", "DDMM")
lat("9000S", "DDMMH")
lat("9130", "DDMM")

# --- parse_lon: the Format examples table of ?parse_lon ---
lon("0002741W", "DDDMMSSH")
lon("1452741E", "DDDMMSSH")
lon("01045.5W", "DDDMM.mH")
lon("01045.12345W", "DDDMM.mH")
lon("W0104512345", "HDDDMMmmmmm")
lon("E0451530", "HDDDMMSS")
lon("0451530e", "DDDMMSSH")
lon("045E15.5", "DDDHMM.m")
lon("07443 56W", "DDDMM SSH")
lon("074 3056W", "DDD MMSSH")
lon("074   3056W", "DDD MMSSH")
lon("074°30'56\"W", "DDD°MM'SS\"H")
lon("074:30:56", "DDD:MM:SS")
lon("120.5", "DDD.d")
lon("-0743056", "DDDMMSS")
lon("−0743056", "DDDMMSS")
lon("- 0743056", "DDDMMSS")
lon("-074W", "DDDH")
lon("+074W", "DDDH")
lon("-074E", "DDDH")
lon("- 074E", "DDDH")
lon("074N", "DDDH")
lon("0743056W", c("DDDMMSSH", "DDD MM SSH"))
lon("074 30 56W", c("DDDMMSSH", "DDD MM SSH"))
lon("74 30 56W", c("DDD MM SSH", "DD MM SSH", "D MM SSH"))
lon("7 30 56W", c("DDD MM SSH", "DD MM SSH", "D MM SSH"))
lon("74 30 56W", "DDD MM SSH")
lon("0747530W", "DDDMMSSH")
lon("1800000W", "DDDMMSSH")
lon("1800001W", "DDDMMSSH")
lon("18030W", "DDDMMH")
lon("3600000E", "DDDMMSSH")
lon("3600001E", "DDDMMSSH")

# --- the text of the Format section ---
lat("05", "DD")
lat("5", "DD")
lon(2741, "DDDMMSS")
lon("0002741", "DDDMMSS")
lon(c(1452741, 0.5), c("DDDMMSS", "D.d"))
lat(c(4530, 45.5), c("DDMM", "DD.d"))
lat("4556987", "DDMMmmm")
lat("4530", "DDX")

# --- @examples of parse_lat() and parse_lon() ---
lat(c("4556.9", "4556.98735"), "DDMM.m")
lat(c("-45S", "+45S"), "DDH")
lat(4530, "DDMM")
lat(c("4530", "45 30", "N4530"), c("DDMM", "DD MM", "HDDMM"))
lat(c("45 03 02N", "5 03 02N"), c("DD MM SSH", "D MM SSH"))
lat(c("-45N", "45E", "4575"), c("DDH", "DDMM"))
lon(c("0002741W", "000 27 41W"), c("DDDMMSSH", "DDD MM SSH"))
lon(
  c("074 30 56W", "74 30 56W", "7 30 56W"),
  c("DDD MM SSH", "DD MM SSH", "D MM SSH")
)
lon(c("045N", "18030W"), c("DDDH", "DDDMMH"))

# --- white space ---
lat("  512839N\t", "DDMMSSH")
lat("45\t30", "DD MM")
lat("4530", "DD MM")
lat("40° 25' 06\" N", "DD° MM' SS\" H")
lat("45\v30", "DD MM")
lat("45\u00a030", "DD MM")
lat("45\u300030", "DD MM")
lat("-\u00a045", "DD")
lat("+\f45", "DD")
lat("45", "DD ")
lat("45 ", "DD")
lat("4 5", "DD")
lat("N 45", "HDD")
# --- regex metacharacters match themselves ---
lat("40x25", "DD.MM")
lat("(45)", "(DD)")
lat("[45]", "[DD]")
lat("{45}", "{DD}")
lat("45*", "DD*")
lat("45?", "DD?")
lat("45|", "DD|")
lat("45+30", "DD+MM")
lat("45^30$", "DD^MM$")
lat("45\\30", "DD\\MM")
# --- the input is not cleaned as with format = NULL ---
lat("40d25", "DD°MM")
lat("40°25", "DD°MM")
lat("45.5", "DDMM")
lat("４５", "DD")
lat("\u066345", "DD")
# --- decimal digits ---
lat("N45569873", "HDDMMmmmmm")
lat("N4556987350", "HDDMMmmmmm")
lat("4556.", "DDMM.m")
lat("45123", "DDddd")
lat("45.123456789", "DD.d")
lat("403025.5N", "DDMMSS.sH")
lat("40302555N", "DDMMSSssH")
lat("4559.999", "DDMM.m")
lat("45.5", "DD.dd")
lat("45.55", "DD.dd")
lat("45.5.5", "DD.d.d")
# --- range ---
lat("4560", "DDMM")
lat("453060", "DDMMSS")
lat("9000", "DDMM")
lat("-9000", "DDMM")
lat("9001", "DDMM")
lon("180W", "DDDH")
lon("18001W", "DDDMMH")
lon("360E", "DDDH")
lon("36001E", "DDDMMH")
lat("045", "DDD")
lat("9999", "DDDD")
lat("9999999999999999999999", "DDDDDDDDDDDDDDDDDDDDDD")
# --- signs and letters ---
lat("+4530", "DDMM")
lat("–4530", "DDMM")
lat("—4530", "DDMM")
lat("−45S", "DDH")
lat("−45N", "DDH")
lat("+45N", "DDH")
lat("N-45", "HDD")
lat("S-45", "HDD")
lat("N -45", "H DD")
lat("S -45", "H DD")
lat("-N45", "HDD")
lat("--45", "DD")
lat("45-", "DD")
lat("45n", "DDH")
lat("45w", "DDH")
lon("45w", "DDH")
lon("045e", "DDDH")
lon("-045E", "DDDH")
lon("-045W", "DDDH")
lat("45W", "DDH")
lon("45n", "DDH")
lat("45X", "DDH")
lat(c("45E", "45w"), "DDH")
lon("045s", "DDDH")
lat(c("- 45.5", "-45.5", "+ 45.5", "\u2212 45.5", "\t- 45.5"), "DD.d")
lat(c("– 45.5", "—  45.5", "-\t45.5", "- 45.5 "), "DD.d")
lat(c("-- 45.5", "- +45.5", "+ -45.5"), "DD.d")
lat("- 45 30", "DD MM")
lat("(- 45.5)", "(DD.d)")
lon("- 120", "DDD")
lat("S - 45", "H DD")
lon("W - 120", "H DDD")
lat("N - 45", "H DD")
lon("E \u2212 120", "H DDD")
lat(c("- 45", NA, ""), "DD")
lat(
  c("- 45 30 15", "-45 30 15", "S 45 30 15"),
  c("DD MM SS", "H DD MM SS")
)
# --- missing values give NA without a warning ---
lat(na_chr, "DDMM")
lat("", "DDMM")
lat("   ", "DDMM")
lat(c("4530", NA), "DDMM")
lat(c("453", "4530", "45.5", NA, ""), "DDMM")
lat(c(NA_character_, NA), "DDMM")
lon(NA_real_, "DDDH")
lat(c(4530, NA, NaN), "DDMM")
# --- numbers ---
lat(-4530, "DDMM")
lat(4556.98735, "DDMM.m")
lon(c(12043, 1.5), c("DDDMM", "D.d"))
lat(0.00001, "D.ddddd")
# --- the first format that matches wins, even if the value is bad ---
lon("1234", c("DDMM", "DDDM"))
lon("1234", c("DDDM", "DDMM"))
lat("4575", c("DDMM", "DDMm"))
lat("4575", c("DDMm", "DDMM"))
# --- the one warning ---
lat(c("9130", "4575", "453"), "DDMM")
lat(as.character(1:10), "DDMM")
lat(as.character(1:11), "DDMM")
lat(as.character(1:12), "DDMM")
lat(c("\\", "a\"b", "x\ny", "\001", "\u00a0z", "é", "中", "\177", "\u0085", "\u2028", "\u200b", "😀"), "DD")
lat(c("a\tb", "\a\b\f\v"), "DD")
lat(c("45", "x"), c("DD", "DD."))
# --- bad formats are errors: the message names the format ---
for (f in c(
  "MM", ".ddd", "dms", "DDXX", "DDN", "DDmmSS", "DDmm", "DD.mm", "DDMMs",
  "DDdMM", "DD.dMM", "MMDD", "DDSSMM", "DDMMDD", "DD DD", "DDSS", "HDDH",
  "HHDD", "", "DDXY", "DDxX", "DD.m.m", "DDMM.dd", "D.mm", "HHH", "dD"
)) {
  lat("4530", f)
}
lon("4530", "DDMMXX")
lat("4530", c("DDMM", "MMDD"))
lat("4530", na_chr)
lat("4530", c("DDMM", NA))

# --- parse_llstr(format =): the Format examples table of ?parse_llstr ---
ll("512839N 0002741W", "DDMMSSH DDDMMSSH")
ll("512839N0002741W", "DDMMSSHDDDMMSSH")
ll("512839N/0002741W", "DDMMSSH/DDDMMSSH")
ll("51°28'39\"N 000°27'41\"W", "DD°MM'SS\"H DDD°MM'SS\"H")
ll("4556.98735N 01045.12345W", "DDMM.mH DDDMM.mH")
ll("4916.45,N,12311.12,W", "DDMM.m,H,DDDMM.m,H")
ll("N455698735W0104512345", "HDDMMmmmmmHDDDMMmmmmm")
ll("N4.9196E101.347", "HD.ddddHDDD.ddd")
ll("4.9196N101.347E", "D.dHDDD.dH")
ll("-45.5 -074.5", "DD.d DDD.d")
ll("0002741W 512839N", "DDDMMSSH DDMMSSH")
ll("E101.347N4.9196", "HDDD.dHD.d")
ll("101.347 4.9196", "DDD.d D.d", "lon_lat")
ll("101.347 4.9196", "DDD.d D.d", "auto")
ll("512839N 0002741W", "DDMMSSH DDDMMSSH", "lon_lat")
ll("512839N 0002741N", "DDMMSSH DDDMMSSH")
ll("517539N 0002741W", "DDMMSSH DDDMMSSH")
ll("512839N 1900000W", "DDMMSSH DDDMMSSH")
ll("51 28 39N 000 27 41W", "DDMMSSH DDDMMSSH")
ll("51 28 39N 000 27 41W", c("DDMMSSH DDDMMSSH", "DD MM SSH DDD MM SSH"))
ll("512839N0002741W", c("DDMMSSH DDDMMSSH", "DDMMSSHDDDMMSSH"))
ll(
  c("512839N 0002741W", "512839N0002741W", "51 28 39N 000 27 41W"),
  c("DDMMSSH DDDMMSSH", "DDMMSSHDDDMMSSH", "DD MM SSH DDD MM SSH")
)
ll(c("517539N 0002741W", "512839N 0002741N"), "DDMMSSH DDDMMSSH")
ll("512839N 0002741W", "DDMMSSH DDDMMSSH", "lat_lon")
# --- parse_llstr(format =): the pair tests ---
ll("- 45 - 120", "DD DDD")
ll(
  c("S - 45 W - 120", "S 45 W 120", "- 45 - 120"),
  c("H DD H DDD", "DD DDD")
)
ll("N - 45 E - 120", "H DD H DDD")
ll(
  c(
    "512839N 0002741W", "51 28 39N 000 27 41W", "517539N 0002741W",
    "512839N 1900000W", "917539N 1900000W", "512839N 0002741N", NA, "", "  "
  ),
  "DDMMSSH DDDMMSSH"
)
ll(c(NA, "", "45 074"), "DD DDD")
ll(character(0), "DD DDD")
ll("  51°28'39\"N 000°27'41\"W ", "DD°MM'SS\"H DDD°MM'SS\"H")
ll("51d28'39\"N 000d27'41\"W", "DD°MM'SS\"H DDD°MM'SS\"H")
ll(c("-45.5 −074.5", "+45.5S 074.5W"), c("DD.d DDD.d", "DD.dH DDD.dH"))
ll("-45.5N 074.5W", "DD.dH DDD.dH")
ll(
  c("51 28 39N 000 27 41W", "512839N0002741W", "512839N 0002741W"),
  c("DDMMSSH DDDMMSSH", "DDMMSSHDDDMMSSH", "DD MM SSH DDD MM SSH")
)
ll("4575 07430", c("DDMM DDDMM", "DDMm DDDMm"))
ll(
  c("512839N 0002741W", "0002741W 512839N"),
  c("DDMMSSH DDDMMSSH", "DDDMMSSH DDMMSSH")
)
ll("0002741W 512839", "DDDMMSSH DDMMSS")
ll("45 074", "DD DDD")
ll("074 45", "DDD DD", "lon_lat")
ll("0002741W 512839N", "DDDMMSSH DDMMSSH", "lon_lat")
ll("0002741W 512839N", "DDDMMSSH DDMMSSH", "lat_lon")
ll("512839N 0002741W", "DDDMMSSH DDMMSSH", "lon_lat")
ll("917539N 1900000W", "DDMMSSH DDDMMSSH")
ll("45 074", "DD DDD", "lat_lon")
ll("074 45", "DDD DD", "auto")
ll("074 45", "DDD DD", "lat_lon")
ll("-74.5 45.5", "DDD.d DD.d", "lon_lat")
ll("45.5N 74.5E", "DD.dH DDD.dH", "lon_lat")
ll("45.5E 74.5N", "DD.dH DDD.dH", "auto")
ll("45.5E 74.5E", "DD.dH DDD.dH", "auto")
ll("45.5N 74.5N", "DD.dH DDD.dH", "auto")
ll("45.5N 74.5", "DD.dH DDD.d", "auto")
ll("45.5 74.5W", "DD.d DDD.dH", "auto")
ll("45.5 74.5W", "DD.d DDD.dH", "lon_lat")
ll("95.5 74.5", "DD.d DDD.d")
ll("95.5 94.5", "DD.d DDD.d")
ll("95.5 194.5", "DD.d DDD.d")
ll("95.5N 74.5", "DD.dH DDD.d")
ll("74.5 95.5N", "DDD.d DD.dH")
ll("4575.5 07430", "DDMM.m DDDMM")
ll("4575 07460", "DDMM DDDMM")
ll("45 30 074", "DD MM DDD")
ll("45,074", "DD,DDD")
ll("N45 W074", "HDD HDDD")
ll("N45W074", "HDDHDDD")
ll("45N074W", "DDHDDDH")
ll("N45074W", "HDDDDDH")
ll("45N W074", "DDH HDDD")
ll("N45 074W", "HDD DDDH")
ll("N45.5 E 74.5", "HDD.d H DDD.d")
ll("45H 74", "DDH DDD")
ll("45 74", "DD DDD   ")
ll("45    74", "DD DDD")
ll("45 74", "DD  DDD")
# pair formats that are errors
for (f in c(
  "DDMMSSH", "DD DD DD", "MM SS", "HHDD DDD", "DDMMSSH DDDMMSSHH",
  "HDDHMM HDDD", "DDX DDD", "DDmm DDD", "MMDD DDD", "DD DDDSS", "", "DD",
  "DDMM DDMM DDMM", "DD DDD H", "DDMM.d DDD", "DDd DDDd", "DDdd DDD"
)) {
  ll("45 074", f)
}
ll("45 074", c("DD DDD", "DDMMSS"))
ll("45 074", na_chr)
ll("45 074", c("DD DDD", NA))
ll("512839N", "DDMMSSH")

# --- run parzer ---
.fmt_num <- function(v) {
  ifelse(is.na(v), "NA", sprintf(fmt = "%.17g", v))
}
.run_one <- function(case) {
  warns <- character(0)
  fn <- get(x = case[["fn"]], envir = asNamespace(ns = "parzer"))
  res <- tryCatch(
    withCallingHandlers(
      expr = if (case[["fn"]] == "parse_llstr") {
        fn(case[["input"]], format = case[["format"]], order = case[["order"]])
      } else {
        fn(case[["input"]], format = case[["format"]])
      },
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
  value <- ""
  value_lon <- ""
  if (!is.null(res) && case[["fn"]] == "parse_llstr") {
    value <- stringi::stri_flatten(str = .fmt_num(res[["lat"]]), collapse = sep)
    value_lon <- stringi::stri_flatten(str = .fmt_num(res[["lon"]]), collapse = sep)
  } else if (!is.null(res)) {
    value <- stringi::stri_flatten(str = .fmt_num(res), collapse = sep)
  }
  input <- case[["input"]]
  data.frame(
    fn = case[["fn"]],
    type = if (is.numeric(input)) "numeric" else "character",
    input = stringi::stri_flatten(
      str = if (is.numeric(input)) {
        ifelse(is.na(input) & !is.nan(input), "NA", sprintf(fmt = "%.17g", input))
      } else {
        ifelse(is.na(input), "<NA>", input)
      },
      collapse = sep
    ),
    format = stringi::stri_flatten(
      str = ifelse(is.na(case[["format"]]), "<NA>", case[["format"]]),
      collapse = sep
    ),
    order = case[["order"]],
    value = value,
    value_lon = value_lon,
    warning = stringi::stri_flatten(str = warns, collapse = " | "),
    stringsAsFactors = FALSE
  )
}
reference <- do.call(what = rbind, args = lapply(X = cases, FUN = .run_one))

# --- quality checks, write, read back ---
stopifnot(
  !anyDuplicated(reference[, c("fn", "type", "input", "format", "order")]),
  !anyNA(reference)
)
out_path <- file.path(out_dir, "reference_format.csv")
utils::write.csv(
  x = reference,
  file = out_path,
  row.names = FALSE,
  na = "NA",
  fileEncoding = "UTF-8"
)
back <- utils::read.csv(
  file = out_path,
  colClasses = "character",
  na.strings = character(0),
  fileEncoding = "UTF-8"
)
stopifnot(isTRUE(all.equal(target = back, current = reference, check.attributes = FALSE)))
message("wrote ", nrow(reference), " rows to ", out_path, "; read-back identical")
