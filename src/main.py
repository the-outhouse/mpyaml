"""Demo: parse a small config with mpyaml and print the result.

    python src/main.py
"""
import sys

if sys.implementation.name != "micropython":
    import os
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))

import mpyaml

DOC = """\
id: e6614c311b7a3f2d    # board id
network:
  hostname: demo.example.lan
  static:
    ip: 192.0.2.10      # dotted values stay strings
sensors:
  - name: tank
    rom: 0x28ff
    active: true
  - name: flow
    active: false
log_level: null
"""

print(mpyaml.__version__)
print(mpyaml.load(DOC))
