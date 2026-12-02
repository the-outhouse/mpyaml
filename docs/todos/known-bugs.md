# Known bugs

**Status:** open, found 2026-12-02 while writing the first test suite. 1 and 2 fixed 2026-12-02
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
| 3 | `- name:` / `    a: 1` / `  other: 2` | `[{"name": {"a": 1}}]` | `[..., "other": 2]` | `_parse_list`'s "first key has no inline value" branch parses the block but never goes on to the item's other keys. |
| 4 | `- http://example.org/a`, `- 06:00` | `{"http": "//example.org/a"}`, `{"06": 0}` | the strings | `_is_mapping` is `':' in s`. A mapping needs `": "` or a trailing `":"`. |
| 5 | `"a:b": 1` | `{'"a': 'b": 1'}` | `{"a:b": 1}` | Keys split at the first `:` with no regard for quotes, and keys are never unquoted. |
| 6 | `a:` / `  -5` | `{"a": {}}` | `{"a": -5}` | `_parse_block` treats any non-`- ` line as a mapping, and a line without `: ` is skipped. |

## Malformed input accepted instead of rejected

PyYAML raises on all of these. mpyaml skips the offending lines, so a typo
silently removes config:

| # | Input | Today |
|---|---|---|
| 7 | an over-indented line (`a: 1` / `   b: 2`) | skipped (`_parse_dict`'s `d > ind` branch) |
| 8 | a line with no colon (`oops`) | skipped |
| 9 | tab indentation | the tab isn't counted as indentation, so the line moves to the outer level |
| 10 | a block scalar (`a: \|` + indented lines) | `{"a": "\|"}`, the lines skipped as over-indented |
| 11 | a top-level scalar (`hello`) | `{}`; it should be `"hello"` |

Fixing 7–10 means raising `ValueError` with the line number. Check the
Outhouse Framework's configs still load first: they shouldn't hit any of
these, but they've never been checked.

## `safe_dump` output mpyaml can't read back

The Outhouse Framework writes each board's `secrets.yaml` with
`yaml.safe_dump(data, default_flow_style=False)` and the board reads it with
mpyaml (`SafeDumpRoundTripTest`). These break it:

| Value | `safe_dump` writes | Fix here, or in the dumper call |
|---|---|---|
| `abc#123` | `abc#123` | **fixed** (bug 1) |
| `it's # x` | `'it''s # x'` | **fixed** (with bug 1) |
| a list | `hosts:` / `- a` | **fixed** (bug 2) |
| `ünïcödé` | `"\xFCn\xEFc\xF6d\xE9"` | dumper: `allow_unicode=True`. Or here: decode double-quoted escapes. |
| `tab\there` | `"tab\there"` | here: decode double-quoted escapes (`\t`, `\n`, `\\`, `\"`, `\xNN`, `\uNNNN`) |
| a value past ~80 columns | folded onto the next line | dumper: `width=float("inf")`. Or here: plain multi-line scalars. |
| `{}` (an empty section) | `{}` | here: read `{}` and `[]` as empty containers, the one bit of flow syntax worth having |

The dumper-side fixes are a one-line change in the Outhouse Framework's
`filter_secrets`, and they make the file it writes simpler. Do both: the
dumper change now, the parser fixes so hand-written YAML works too.

## Order

1 and 2 are done. 20,000 random printable-ASCII passwords now round-trip
through `safe_dump` (values short enough not to be folded). Next 3–6, then rejecting malformed input (7–11), which is a behaviour
change: release it as a minor version and say so. Escapes and `{}`/`[]` after
that. Keep the parser small (the D1 mini is the tight board): every fix
should be a few lines, with no regexes.
