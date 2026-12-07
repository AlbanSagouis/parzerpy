# Run every row of inputs.csv through parzer; write results_parzer.csv.
# Run from this directory: Rscript run_parzer.R
library(parzer)

inputs <- read.csv(
  file = "inputs.csv",
  colClasses = "character",
  na.strings = character(0)
)
stopifnot(!anyNA(inputs[["input"]]), !anyDuplicated(inputs[["id"]]))

.format_arg <- function(format) {
  if (identical(x = format, y = "")) NULL else format
}

.run_row <- function(kind, input, format) {
  value <- switch(
    EXPR = kind,
    lat = parse_lat(lat = input, format = .format_arg(format = format)),
    lon = parse_lon(lon = input, format = .format_arg(format = format)),
    pair = parse_llstr(
      str = input,
      format = .format_arg(format = format)
    ),
    stop("unknown kind: ", kind)
  )
  paste(unlist(x = value), collapse = " | ")
}

.safe_row <- function(kind, input, format) {
  warnings_seen <- character(0)
  result <- withCallingHandlers(
    expr = tryCatch(
      expr = .run_row(kind = kind, input = input, format = format),
      error = function(e) paste0("ERR: ", conditionMessage(e))
    ),
    warning = function(w) {
      warnings_seen <<- c(warnings_seen, conditionMessage(w))
      invokeRestart(r = "muffleWarning")
    }
  )
  data.frame(
    result = result,
    warning = substr(paste(warnings_seen, collapse = " // "), start = 1, stop = 140)
  )
}

pieces <- Map(
  f = .safe_row,
  kind = inputs[["kind"]],
  input = inputs[["input"]],
  format = inputs[["format"]]
)
out <- cbind(inputs, do.call(what = rbind, args = pieces))
stopifnot(identical(x = nrow(out), y = nrow(inputs)))
write.csv(x = out, file = "results_parzer.csv", row.names = FALSE)
cat("parzer", as.character(packageVersion(pkg = "parzer")), "\n")
print(out[, c("id", "input", "format", "result", "warning")], right = FALSE)
