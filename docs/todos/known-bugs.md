# Known bugs

**Status:** open, found 2026-12-02 while writing the first test suite. 1 and 2 fixed 2026-12-02; 3–11, `{}`/`[]` and escapes fixed 2026-12-03, all before 0.1.0. Left: folded
long values, left to the dumper
**Area:** `src/lib/mpyaml/__init__.py`
**Tests:** `tests/lib/mpyaml/KnownBugsTest.py`, one `expectedFailure` per bug, each asserting the right answer

Each of these loses or mangles data **without an error**. That's the worst way
for a config parser to fail: the board boots with a wrong value. The right
answer is PyYAML's, or an error where PyYAML raises.

## Data silently lost or mangled

| # | Input | Today | Right | Cause |
|---|---|---|---|---|
| 1 | `password: abc#123` | **Fixed.** Was `"abc"` | `"abc#123"` | `_strip_comment` started a comment at any `#` outside quotes; YAML needs whitespace (or the line start) before it. It reached boards: an unquoted password or SSID with a `#` was truncated, and `safe_dump` writes `abc#123` unquoted. The fix also stopped a mid-word apostrophe (`it's`) opening a quote and hiding a comment after it, and made `''` inside single quotes an escaped quote (in `_strip_comment` and `_scalar`), without which `safe_dump`'s `'it''s # x'` lost everything after the `#`. |
| 2 | `items:` / `- a` / `- b` / `after: 1` (list at the key's indent) | **Fixed.** Was `{"items": None}`, with `after` lost | `{"items": ["a", "b"], "after": 1}` | `_parse_dict` only looked for a block value *deeper* than the key, then broke out at the `- `, ending the whole mapping. It now also takes a list at exactly the key's indent (not a shallower one, which belongs to an outer list). This is how `safe_dump` writes every list. |
| 3 | `- name:` / `    a: 1` / `  other: 2` | **Fixed.** Was `[{"name": {"a": 1}}]` | `[..., "other": 2]` | `_parse_list`'s "first key has no inline value" branch parsed the block but never went on to the item's other keys. A `- key: ...` item is now parsed as a mapping at the column after the `- ` (the dash is blanked out and `_parse_dict` takes over), which also fixed `- name:` / `  a: 1` (`a` is a sibling of `name`, not its value) and made `- - a` a nested list instead of the string `"- a"`. |
| 4 | `- http://example.org/a`, `- 06:00` | **Fixed.** Was `{"http": "//example.org/a"}`, `{"06": 0}` | the strings | `_is_mapping` was `':' in s`. `_split_key` now ends a key at the first `:` followed by whitespace or the line end, everywhere: `a:b` among mapping keys raises, as in PyYAML (it used to read as `{"a": "b"}`). |
| 5 | `"a:b": 1` | **Fixed.** Was `{'"a': 'b": 1'}` | `{"a:b": 1}` | Keys split at the first `:` with no regard for quotes, and were never unquoted. `_split_key` reads a quoted key to its closing quote. |
| 6 | `a:` / `  -5` | **Fixed.** Was `{"a": {}}` | `{"a": -5}` | `_parse_block` treated any non-`- ` line as a mapping. A block that is one line with no key is now a scalar, so `a:` / `  http://x` is `{"a": "http://x"}` too. |

## Malformed input accepted instead of rejected

PyYAML raises on all of these. mpyaml skipped the offending lines, so a typo
silently removed config. 7–10 now raise `ValueError("line N: ...")`, checked
against every config in the Outhouse Framework (all load as before):

| # | Input | Today |
|---|---|---|
| 7 | an over-indented line (`a: 1` / `   b: 2`) | **Fixed.** Was skipped. Also raises: a list item among mapping keys (`a: 1` / `- x`), a key after a top-level list, a line dedented past the document's first line, a plain value continued onto the next line (PyYAML joins them; mpyaml doesn't do multi-line scalars), and a second `---`. A leading `---` is skipped, and a whole document may be indented |
| 8 | a line with no colon (`oops`) | **Fixed.** Was skipped |
| 9 | tab indentation | **Fixed.** The tab wasn't counted, so the line moved to the outer level. A tab inside a value or before a whole-line comment is still accepted (PyYAML rejects both; `PyyamlParityTest`) |
| 10 | a block scalar (`a: \|` + indented lines) | **Fixed.** Was `{"a": "\|"}`, the lines skipped. Any plain value starting `\|` or `>` raises |
| 11 | a top-level scalar (`hello`) | **Fixed** (with 6). Was `{}`, now `"hello"` |

A bug here is fixed here, not kept because the Outhouse Framework might
depend on it: what it needs to change is noted below, for its side.

## `safe_dump` output mpyaml can't read back

The Outhouse Framework writes each board's `secrets.yaml` with
`yaml.safe_dump(data, default_flow_style=False)` and the board reads it with
mpyaml (`SafeDumpRoundTripTest`). These break it:

| Value | `safe_dump` writes | Fix here, or in the dumper call |
|---|---|---|
| `abc#123` | `abc#123` | **fixed** (bug 1) |
| `it's # x` | `'it''s # x'` | **fixed** (with bug 1) |
| a list | `hosts:` / `- a` | **fixed** (bug 2) |
| `ünïcödé` | `"\xFCn\xEFc\xF6d\xE9"` | **fixed**: double-quoted escapes are decoded |
| `tab\there` | `"tab\there"` | **fixed** (all of YAML's escapes, checked against PyYAML) |
| a value past ~80 columns | folded onto the next line | dumper: `width=float("inf")`. Or here: multi-line scalars. Raises today |
| a value holding a newline | a single-quoted string over several lines | here only, with multi-line scalars. Raises today |
| `{}` (an empty section) | `{}` | **fixed**: `{}` and `[]` read as an empty mapping and list, the one bit of flow syntax worth having (`{ }` with a space stays literal text) |

The dumper-side fixes are a one-line change in the Outhouse Framework's
`filter_secrets`, and they make the file it writes simpler. Do both: the
dumper change now, the parser fixes so hand-written YAML works too.

## Order

1–11 are done, and so are escapes and `{}`/`[]`. 50,000 random values over
a hostile alphabet (quotes, backslashes, `#`, control characters, non-ASCII,
emoji) round-trip through `safe_dump` with `width=float("inf")`, except the
2% holding a line break, which raise; none come back wrong. Fixing escapes
also made an unterminated quote an error: it used to be kept as literal text,
which let a `safe_dump`ed value with a newline load silently cut short. All of this lands in 0.1.0, the first release, so no board has
parsed with the old behaviour from a released version. A value long enough
for `safe_dump` to fold now raises at load instead of being silently cut
short, so the dumper's `width=float("inf")` matters more.

Left: multi-line scalars, the only way to read a value holding a newline.
Leave it unless a config needs one. Keep the parser small (the D1 mini is
the tight board): every fix should be a few lines, with no regexes.

## For the Outhouse Framework

Found while fixing these, for its side to tidy up (checked 2026-12-03 against
every YAML file in its repo, all of which load):

- Bug 4's fix changes `cron` `times` entries written as bare `- 03:00`: they
  were `{"03": 0}` and are now `"03:00"`, as in PyYAML.
  `CronSchedulerFactory._parse_time` already takes the string; its dict
  branch ("MicroPython yaml.py heuristic for bare HH:MM") is now dead.
- `filter_secrets` should dump with `width=float("inf")` (the `safe_dump`
  table above): a folded long value now raises at boot rather than loading
  cut short. `allow_unicode=True` is optional now that escapes are decoded,
  but makes the file smaller and readable.
- A secret holding a newline makes `safe_dump` write it over several lines,
  which mpyaml rejects at boot. `filter_secrets` could check for one and fail
  the deploy with a clear message instead.
- A double-quoted value with a backslash now means an escape:
  `"C:\new"` is a newline. None of its configs have one (checked).
- mpyaml is only needed during boot: `del sys.modules['mpyaml']` and
  `gc.collect()` after the config loads frees the module's code, which is
  worth more heap than any of these fixes cost.
