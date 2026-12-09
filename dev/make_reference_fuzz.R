# Regenerate tests/data/reference_fuzz.csv from an installed parzer 0.6.2.
#
# Run from the repository root:
#   PARZER_LIB=/path/to/library Rscript --no-init-file dev/make_reference_fuzz.R
#
# PARZER_LIB: library that holds the parzer 0.6.2 install (required)
# Inputs: random text made of the parts of coordinates (digits, signs, degree
# marks, letters, spaces, junk), with and without a format, and random strings
# for parse_llstr(). The other reference files hold cases chosen by hand; this
# one finds the cases nobody thought of. The seed is fixed, so the file is
# the same each time. To look for new differences, change the seed and run
# tests/test_fuzz.py on the new file.

lib_path <- Sys.getenv(x = "PARZER_LIB", unset = "")
out_dir <- file.path("tests", "data")

if (stringi::stri_isempty(str = lib_path)) {
  stop("Set the PARZER_LIB environment variable to the parzer library path.")
}
library(parzer, lib.loc = lib_path)
stopifnot(isTRUE(as.character(packageVersion(pkg = "parzer")) == "0.6.2"))
message("parzer ", as.character(packageVersion(pkg = "parzer")))

dir.create(path = out_dir, showWarnings = FALSE, recursive = TRUE)
set.seed(seed = 20261209, kind = "Mersenne-Twister", sample.kind = "Rejection")

.pick <- function(x) {
  x[[sample.int(n = length(x), size = 1L)]]
}
.chance <- function(p) {
  stats::runif(n = 1L) < p
}

.signs <- c("", "", "", "-", "+", "\u2212", "\u2013", "- ")
.marks <- c(
  "", "", " ", "  ", "\u00b0", "\u00ba", "d", "D", ":", "-", "/", "_", ",", "\t",
  "'", "\u2019", "\u00b4", "\"", "\u201d", "\u2033", "\u00b0 ", "' "
)
.letters <- c("N", "S", "E", "W", "n", "s", "e", "w", "X", "NS", "EW", "")
.junk <- c("e5", "e", ".", "..", "(", ")", "#", "\u00e9", "\u00b2", "1e-2", "")

# a number: whole, with leading zeros, or with decimals
.number <- function(max_value = 100) {
  value <- sample.int(n = max_value + 1L, size = 1L) - 1L
  switch(
    EXPR = sample.int(n = 4L, size = 1L),
    as.character(value),
    sprintf(fmt = "%02d", value),
    paste0(value, ".", sample.int(n = 99999L, size = 1L)),
    sprintf(fmt = "%03d", value)
  )
}

# text that follows the layout of a coordinate: sign, D, M, S, letter, with
# marks between them
.structured <- function() {
  parts <- c(
    .pick(x = .signs),
    .number(max_value = 190),
    .pick(x = .marks)
  )
  if (.chance(p = 0.7)) {
    parts <- c(parts, .number(max_value = 65), .pick(x = .marks))
  }
  if (.chance(p = 0.4)) {
    parts <- c(parts, .number(max_value = 65), .pick(x = .marks))
  }
  text <- paste0(parts, collapse = "")
  letter <- .pick(x = .letters)
  if (.chance(p = 0.5)) {
    paste0(letter, if (.chance(p = 0.5)) " " else "", text)
  } else {
    paste0(text, if (.chance(p = 0.5)) " " else "", letter)
  }
}

# a random string of tokens
.noisy <- function() {
  n_tokens <- sample.int(n = 7L, size = 1L) + 1L
  pool <- c(.signs, .marks, .letters, .junk)
  tokens <- vapply(
    X = seq_len(length.out = n_tokens),
    FUN = function(i) {
      if (.chance(p = 0.4)) .number() else .pick(x = pool)
    },
    FUN.VALUE = character(length = 1L)
  )
  paste0(tokens, collapse = "")
}

# text that is a clean coordinate most of the time: one kind of mark, minutes
# and seconds below 60, and the letter of the right pair
.clean <- function(what) {
  max_deg <- if (identical(x = what, y = "lat")) 90L else 180L
  pair <- if (identical(x = what, y = "lat")) c("N", "S") else c("E", "W")
  marks <- .pick(x = list(
    c("\u00b0", "'", "\""),
    c("d", "m", "s"),
    c(" ", " ", ""),
    c(":", ":", ""),
    c("\u00b0 ", "' ", "\" "),
    c("-", "-", "")
  ))
  n_units <- sample.int(n = 3L, size = 1L)
  numbers <- c(
    as.character(sample.int(n = max_deg + 1L, size = 1L) - 1L),
    as.character(sample.int(n = 60L, size = 1L) - 1L),
    as.character(sample.int(n = 60L, size = 1L) - 1L)
  )[seq_len(length.out = n_units)]
  if (.chance(p = 0.3)) {
    last <- n_units
    numbers[[last]] <- paste0(
      numbers[[last]], ".", sample.int(n = 9999L, size = 1L)
    )
  }
  text <- paste0(numbers, marks[seq_len(length.out = n_units)], collapse = "")
  text <- trimws(x = text)
  letter <- .pick(x = c(pair, pair, tolower(x = pair), ""))
  sign <- if (identical(x = letter, y = "")) .pick(x = c("", "-", "+")) else ""
  gap <- .pick(x = c("", " "))
  if (.chance(p = 0.5)) {
    paste0(sign, letter, gap, text)
  } else {
    paste0(sign, text, gap, letter)
  }
}

.text <- function(what) {
  draw <- stats::runif(n = 1L)
  if (draw < 0.65) {
    .clean(what = what)
  } else if (draw < 0.85) {
    .structured()
  } else {
    .noisy()
  }
}

# formats for text that follows a format; D, M and S are digit counts
.formats <- c(
  "DD", "DDD", "DDH", "DDDH", "HDD", "HDDD", "DDMM", "DDDMM", "DDMMH", "DDDMMH",
  "HDDMM", "HDDDMM", "DDMMSS", "DDDMMSS", "DDMMSSH", "DDDMMSSH", "HDDMMSS",
  "HDDDMMSS", "DD.d", "DDD.d", "DDMM.m", "DDDMM.m", "DDMM.mmm", "DDDMM.mmm",
  "DDMMSS.s", "DDDMMSS.s", "DDMMmmm", "DDMMSSss", "DD MM", "DD MM SS",
  "DD MM SSH", "DDD MM SSH", "H DD MM", "D MM SS", "DD\u00b0MM'SS\"H",
  "DD\u00b0 MM' SS\" H", "DD:MM:SS", "DD-MM-SS", "DD/MM", "DD MM.m",
  "DD MM.m H", "H DD MM.m", "DDMM.mH", "HDDMM.m"
)

# a text that fits a format: each block of D, M, S, d, m, s gets digits of its
# length (minutes and seconds below 60), H gets a direction letter; then the
# text is changed now and then
.fill <- function(format, what) {
  pair <- if (identical(x = what, y = "lat")) c("N", "S") else c("E", "W")
  max_deg <- if (identical(x = what, y = "lat")) 90L else 180L
  runs <- rle(x = strsplit(x = format, split = "")[[1]])
  pieces <- Map(
    f = function(ch, n) {
      digits <- function(max_value) {
        value <- sample.int(n = min(10^n, max_value + 1), size = 1L) - 1L
        sprintf(fmt = paste0("%0", n, "d"), value)
      }
      switch(
        EXPR = ch,
        D = digits(max_value = max_deg),
        M = digits(max_value = 59),
        S = digits(max_value = 59),
        d = ,
        m = ,
        s = digits(max_value = 10^n - 1),
        H = .pick(x = c(pair, pair, tolower(x = pair), "X")),
        strrep(x = ch, times = n)
      )
    },
    runs[["values"]],
    runs[["lengths"]]
  )
  text <- paste0(unlist(x = pieces), collapse = "")
  if (.chance(p = 0.3) && nchar(x = text) > 1L) {
    # change one character: drop it, double it or replace it
    at <- sample.int(n = nchar(x = text), size = 1L)
    left <- substr(x = text, start = 1L, stop = at - 1L)
    right <- substr(x = text, start = at + 1L, stop = nchar(x = text))
    here <- substr(x = text, start = at, stop = at)
    text <- switch(
      EXPR = sample.int(n = 3L, size = 1L),
      paste0(left, right),
      paste0(left, here, here, right),
      paste0(left, .pick(x = c("-", " ", "9", "N", ".", "6")), right)
    )
  }
  paste0(.pick(x = c("", "", "", "-", "+")), text)
}

# value of expr and the messages of its warnings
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

# 17 significant digits, so that Python reads back the same double
.num <- function(x) {
  if (is.na(x)) "NA" else sprintf(fmt = "%.17g", x)
}

.row <- function(fn, format, input) {
  res <- .capture(
    expr = switch(
      EXPR = fn,
      parse_lat = parse_lat(lat = input),
      parse_lon = parse_lon(lon = input),
      parse_lat_format = parse_lat(lat = input, format = format),
      parse_lon_format = parse_lon(lon = input, format = format),
      parse_llstr = parse_llstr(str = input)
    )
  )
  value <- res[["value"]]
  data.frame(
    fn = sub(pattern = "_format$", replacement = "", x = fn),
    format = format,
    input = input,
    value = if (is.data.frame(x = value)) {
      paste(.num(x = value[["lat"]]), .num(x = value[["lon"]]), sep = "|")
    } else {
      .num(x = value)
    },
    warning = res[["warning"]],
    stringsAsFactors = FALSE
  )
}

# two coordinates in one string, with a separator
.pair <- function() {
  sep <- .pick(x = c(", ", " ", ",", ";", "  ", " , ", "; "))
  if (.chance(p = 0.2)) {
    paste0(.text(what = "lat"), sep, .text(what = "lat"))
  } else if (.chance(p = 0.25)) {
    paste0(.clean(what = "lon"), sep, .clean(what = "lat"))
  } else {
    paste0(.clean(what = "lat"), sep, .clean(what = "lon"))
  }
}

n_text <- 1500L
n_format <- 1000L
n_pair <- 1000L

rows <- c(
  lapply(
    X = seq_len(length.out = n_text),
    FUN = function(i) .row(fn = "parse_lat", format = "", input = .text(what = "lat"))
  ),
  lapply(
    X = seq_len(length.out = n_text),
    FUN = function(i) .row(fn = "parse_lon", format = "", input = .text(what = "lon"))
  ),
  lapply(
    X = seq_len(length.out = n_pair),
    FUN = function(i) .row(fn = "parse_llstr", format = "", input = .pair())
  ),
  lapply(
    X = seq_len(length.out = n_format),
    FUN = function(i) {
      format <- .pick(x = .formats)
      .row(fn = "parse_lat_format", format = format, input = .fill(format = format, what = "lat"))
    }
  ),
  lapply(
    X = seq_len(length.out = n_format),
    FUN = function(i) {
      format <- .pick(x = .formats)
      .row(fn = "parse_lon_format", format = format, input = .fill(format = format, what = "lon"))
    }
  )
)
reference <- do.call(what = rbind, args = rows)
reference <- reference[!duplicated(x = reference[, c("fn", "format", "input")]), ]

stopifnot(!anyNA(reference))
out_path <- file.path(out_dir, "reference_fuzz.csv")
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
