# Where mpyaml came from

The Outhouse Framework configures every board from a YAML file
(`configs/<env>.yaml`), chosen at boot by matching the board's id. MicroPython
has no YAML parser, and PyYAML won't fit on a microcontroller. So on
2026-04-23 the framework grew a small one ("Quick and dirty yaml parser"),
first as `src/yaml.py` and then as `src/lib/yaml.py`, imported on the board as
`import yaml`. It parsed exactly the constructs those configs used, and it
hasn't changed since.

It had no tests of its own. The framework's CPython tests loaded configs
through PyYAML, so the parser every board actually ran was never exercised on
the desktop. Its limits were learnt by hand: the framework's configs carry the
comment "block lists, not [inline] — the on-device lib/yaml.py has no flow
syntax", and its `Cadence` code accepts both PyYAML's `360` and this parser's
`{6: 0}` for a bare `06:00`.

It moved here on 2026-12-02 so it can have a real test suite, a version that
the framework pins, and a life as a general MicroPython library.
