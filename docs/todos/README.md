# Todos

Sketches for work not yet done, one file per idea, each opening with a
**Status:** line. When one lands, mark it DONE with the date (its decisions
become the record), or fold the useful background into `docs/notes/`.

Work on the Outhouse Framework's side (using mpyaml there) is out of scope
here and lives in its own docs, e.g. its `docs/migration/mpyaml.md`.

## Current sketches

- [known-bugs.md](known-bugs.md) — the bugs found while writing the test
  suite (2026-12-02): data silently lost or mangled, malformed input
  accepted, and `safe_dump` output that can't be read back. The two worst
  (a `#` with no space before it starting a comment, a list at its key's
  indent being dropped) were fixed the same day. 3–11 (list-item mappings,
  colons in values and keys, one-line scalar blocks, and malformed input now
  raising `ValueError`), empty `{}`/`[]` and double-quoted escapes were
  fixed 2026-12-03. What's left is multi-line values (folded long ones, and
  ones holding a newline), an expected failure in
  `tests/lib/mpyaml/KnownBugsTest.py`.
