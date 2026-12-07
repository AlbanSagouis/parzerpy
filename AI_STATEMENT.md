# Use of generative AI in parzerpy

Status: draft of 2026-12-07, to be edited by the maintainer.

## Tools

Claude Code (Anthropic), with Claude models. Sub-tasks ran in parallel as Claude
Code sub-agents.

## Nature and scope

The AI assistant did most of the writing under the maintainer's direction:

- **Code:** all modules in `src/parzerpy/` (a port of the C++ and R code of parzer
  0.6.2), the benchmark script and the comparison scripts.
- **Tests:** the pytest files, and the R scripts in `dev/` that make the reference data
  from parzer 0.6.2.
- **Documentation and project files:** README, docs site, contributing guide, code of
  conduct, changelog, citation file, CI workflows.
- **Planning and refactoring:** the design options, the performance work and the lessons
  that explain the code.

The maintainer made the design decisions: a pure Python port, no custom classes,
`nan` plus a warning for bad values, plain dicts as results, the choice of tools,
the speed limit, and what the project promises. They are in `DECISIONS.md`.

## What checks the code

- Every public function is compared with parzer 0.6.2, the reference, on about 5,000
  cases. The comparison covers the numbers and the text of the warnings.
- Test coverage is 100% of the statements in `src/`.
- Differences from the R package are written in `DECISIONS.md`.

## Human review

The maintainer is reading and reviewing the code. This section will say when that is
complete and which parts were reviewed. Until then, do not read this project as fully
reviewed by a human.
