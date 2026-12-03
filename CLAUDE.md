# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

`mpyaml` is a minimal YAML subset parser for MicroPython config files, in one
pure-Python module that runs on boards and on CPython. It was split out of the
Outhouse Framework, where it was `lib/yaml.py` and parsed every board's
`configs/<env>.yaml` at boot. The Outhouse Framework is the first consumer.
Its side of the move (pinning mpyaml, shipping it as a device dependency,
using it on CPython too) is the Outhouse Framework's `docs/migration/mpyaml.md`,
not a todo here.

In docs, call it "the Outhouse Framework" and don't use relative paths to its
repo (no `../pico2-boiler`): name its files as "the Outhouse Framework's
`docs/...`".

Target is MicroPython 1.27+ on every board; CPython is the dev/test host. Pure
Python, no build step, no dependencies.

## Layout

- `src/lib/mpyaml/__init__.py` — the whole library. On a board it
  lives at `/lib/mpyaml`, so it's imported as `import mpyaml` (`/lib` is on
  MicroPython's `sys.path`). Tests and `src/main.py` put `src/lib` on the path
  to match.
- `src/main.py` — demo: parse a small config and print it.
- `tests/lib/mpyaml/*Test.py` — unittest suite: `ScalarTest` (typing one
  value), `StructureTest` (mappings, lists, comments, malformed input, the
  fixture), `PyyamlParityTest` (agreement with PyYAML, and every intended
  difference with both results), `UnsupportedTest` (what unsupported syntax
  does: literal text, or an error where content would be lost),
  `SafeDumpRoundTripTest` (what PyYAML writes, mpyaml reads back), `KnownBugsTest` (one `expectedFailure` per open bug, asserting the
  right answer). `tests/fixtures/board.yaml` is a board config in the
  Outhouse Framework's shape, with invented values: never copy a real board's
  config in (this repo is public). `tests/PackageTest.py` checks the PyPI
  packages. `tests/ad-hoc/` is for on-device scripts, listed in
  `tests/ad-hoc/README.md`.
- `tools/compare_pyyaml.py` — CPython dev tool: a table of every value in a
  YAML file as mpyaml and PyYAML read it, differences marked. Not packaged.
  Tested by `tests/tools/ComparePyyamlTest.py`.
- `docs/notes/` — background. `docs/todos/` — one sketch per idea with a
  **Status:** line, indexed in `docs/todos/README.md`.

## The parser

`load(stream)` takes a `str` or anything with `.read()`, splits it into lines
and recursive-descends on indentation: `_parse_block` looks at the first
non-empty line and hands off to `_parse_dict` or `_parse_list`; `_scalar`
types a plain value (quoted string, `true`/`false`, `null`/`~`, `{}`/`[]`,
int, hex int, otherwise a string), with `_unescape` decoding a double-quoted
string's backslash escapes; `_strip_comment` drops a `#` comment outside
quotes, using `_quote_end` (shared with `_split_key`) to find where a quoted
span ends.
Malformed input raises `ValueError("line N: ...")` (`_error`) rather than being
skipped: silently dropping a line of config is the failure to avoid.

The supported subset is listed in `README.md`. Keep the README, this file and
the tests in step when it changes. It must stay small and allocation-light:
it runs at boot on boards with tens of KB of heap (an ESP8266-class D1 mini is
the tight one), so no regexes, no big tables, and no recursion deeper than the
document's nesting.

Where mpyaml and PyYAML (YAML 1.1) disagree on a plain value, the test suite
records which behaviour is intended. Don't change one silently: a board's
config would parse differently after an upgrade. Tests are in Arrange / Act /
Assert style (`# Arrange`, `# Act`, `# Assert` blocks, merged as `# Act /
Assert` when they collapse) with `assertEqual(actual, expected)`.

A fixed bug's test in `KnownBugsTest` reports as an "unexpected success": take
off its `expectedFailure`, move it to the test file it belongs in, and update
`docs/todos/known-bugs.md`.

## Commands

```shell
python tests/run_tests.py        # discovers tests/**/*Test.py
python tests/run_tests.py -v
python src/main.py               # desktop demo
python tools/compare_pyyaml.py FILE [--diff]   # mpyaml vs PyYAML table
```

There is no deploy tool here. mpyaml reaches boards as a pip package that
the Outhouse Framework's deploy copies to `/lib/mpyaml`.

## Releasing

mpyaml is on PyPI so the Outhouse Framework can pin a version. The wheel
holds only `src/lib/mpyaml/` (installed as `mpyaml/`), and the sdist adds
`README.md`, `LICENSE`, `pyproject.toml` and hatchling's `.gitignore`;
`tests/PackageTest.py` builds both and fails on anything else. The version
lives in one place, `__version__` in `src/lib/mpyaml/__init__.py`.

To release: bump `__version__`, commit, then push a tag that is the version
number (`git tag 0.1.0 && git push origin 0.1.0`). `.github/workflows/publish.yml`
checks the tag against `__version__`, runs the tests, builds, and uploads
through PyPI's trusted publishing (no token; the PyPI project lists
`the-outhouse/mpyaml`, `publish.yml` and the `pypi` environment). A version
can't be uploaded twice, so a bad release needs a new number.
