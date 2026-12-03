# mpyaml
## A minimal YAML parser for MicroPython

MicroPython has no YAML parser, and PyYAML is far too big for a
microcontroller. mpyaml parses the subset of YAML that config files actually
use, in one small pure-Python module. It runs on a board and on CPython, so a
config can be checked on the desktop with the same parser the board will use.

It belongs to Outhouse Framework, where every board's config is YAML. The Outhouse
Framework is a rapid development framework for a private network of things.  We
built this component for our own needs, it's minimal, quick and dirty, for us.
Feel free to use it, but we might not post any more updates unless we need them
for The Outhouse.

```python
import mpyaml

with open("config.yaml") as f:
    cfg = mpyaml.load(f)          # a str works too
```

## What it parses

- Block mappings and block lists, nested to any depth, including lists of
  mappings (`- name: tank` followed by more keys). A list can be indented
  under its key or sit at the key's own indent (`hosts:` then `- a`), which
  is how PyYAML writes lists. A list item can itself be a list (`- - a`)
- Keys end at the first `: ` (or a `:` ending the line), so
  `url: http://h:80/p` and list items like `- 06:00` hold their colons. A
  key can be quoted (`"a:b": 1`)
- Strings: unquoted, `"double"` or `'single'` quoted. Inside single quotes
  `''` is one `'`, as in YAML. Inside double quotes backslash escapes work as
  in YAML (`\t`, `\n`, `\"`, `\\`, `\xNN`, `\uNNNN`, `\UNNNNNNNN` and the
  rest), so `"C:\new"` holds a newline: write `"C:\\new"` or `'C:\new'`.
  An unterminated quote, or a bad escape, is an error
- Integers, including hex (`0x3e`)
- `true` / `false` / `null` / `~` (also capitalised or in capitals); an empty
  value is `null`
- `#` comments, whole-line or trailing; blank lines. As in YAML, a `#` only
  starts a comment at the line start or after a space or tab, and never inside
  quotes, so `password: abc#123` keeps its `#`

Anything else is a string: `192.168.1.1`, `1.2.3`, and also `1.5`, because
floats aren't parsed.

## What it doesn't

Floats (they come back as strings, above), flow collections (`[a, b]`,
`{k: v}`) other than an empty `{}` or `[]`, anchors and aliases (`&`, `*`),
tags (`!!str`), block scalars (`|`, `>`), multi-document streams, plain
values continued onto the next line, and tabs for indentation. Write configs
in block style.

Flow collections, anchors and tags come back as their literal text. The rest,
and malformed input (a line that doesn't line up with the ones above it, a
line with no `key:`), raise `ValueError` naming the line, so a typo stops the
load instead of silently dropping config. A leading `---` is fine.

## Where it differs from PyYAML

PyYAML follows YAML 1.1, so some plain values come out differently. A bare
`16:00`, for example, is the integer `960` (base-60) to PyYAML. Every known
difference is pinned down in the tests.

## Installing

`pip install mpyaml` (once published), then copy the installed `mpyaml/`
package to the board's `/lib` and `import mpyaml`. The Outhouse Framework's
deploy does that copy for you.

## Development

```shell
pip install -r requirements.txt
python tests/run_tests.py        # unittest suite, on CPython
python src/main.py               # the demo
python tools/compare_pyyaml.py config.yaml   # mpyaml vs PyYAML, value by value
```

`tools/compare_pyyaml.py` prints every value in a file with what mpyaml and
PyYAML each make of it, marking the ones that differ (`--diff` prints only
those). It exits 1 if anything differs, so it can check a config before it
goes on a board. Values are printed as they are, so mind secrets.

MIT licensed.
