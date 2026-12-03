#!/usr/bin/env python3
"""Compare mpyaml with PyYAML on YAML files, value by value.

    python tools/compare_pyyaml.py FILE [FILE ...] [--diff] [--width N]

For each file, prints a table of every value's path with what mpyaml and
PyYAML each make of it, marking the rows that differ with "!". If either
parser rejects the file, prints both errors instead. Exits 1 if any file
differs. Values are printed as they are, secrets included: --diff prints only
the rows that differ.

CPython only, and needs PyYAML (requirements.txt). It isn't part of the
package.
"""
import argparse
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "src", "lib"))

import mpyaml  # noqa: E402
import yaml  # noqa: E402

MISSING = object()


def load_both(text):
    """Return ((mpyaml result, error), (PyYAML result, error))."""
    results = []
    for load in (mpyaml.load, yaml.safe_load):
        try:
            results.append((load(text), None))
        except Exception as e:
            results.append((None, "%s: %s" % (type(e).__name__, " ".join(str(e).split()))))
    return results


def _key(key):
    # A non-string key is shown with its type: PyYAML makes "1: a" an int key
    return key if isinstance(key, str) else "%r (%s)" % (key, type(key).__name__)


def rows(ours, theirs, path=""):
    """Yield (path, ours, theirs) for every leaf, walking both trees together.
    A side without the path gets MISSING."""
    if isinstance(ours, dict) and isinstance(theirs, dict) and (ours or theirs):
        for key in list(ours) + [k for k in theirs if k not in ours]:
            yield from rows(ours.get(key, MISSING), theirs.get(key, MISSING),
                            path + "/" + _key(key) if path else _key(key))
    elif isinstance(ours, list) and isinstance(theirs, list) and (ours or theirs):
        for i in range(max(len(ours), len(theirs))):
            yield from rows(ours[i] if i < len(ours) else MISSING,
                            theirs[i] if i < len(theirs) else MISSING,
                            "%s[%d]" % (path, i))
    else:
        yield path or "(document)", ours, theirs


def same(ours, theirs):
    # type too: 1 == True in Python, but they're different config values
    return type(ours) is type(theirs) and ours == theirs


def _show(value, width):
    text = "(missing)" if value is MISSING else repr(value)
    return text if len(text) <= width else text[:width - 3] + "..."


def compare(name, text, only_diff=False, width=40, out=None):
    """Print the comparison for one document (to out, default stdout).
    Return True if they differ."""
    out = out or sys.stdout
    (ours, our_error), (theirs, their_error) = load_both(text)
    out.write(name + "\n")
    if our_error or their_error:
        if our_error and their_error:
            out.write("  both reject it\n")
        out.write("  mpyaml: %s\n" % (our_error or "loads"))
        out.write("  pyyaml: %s\n" % (their_error or "loads"))
        return not (our_error and their_error)

    table = [(path, _show(a, width), _show(b, width), same(a, b))
             for path, a, b in rows(ours, theirs)]
    differ = sum(1 for row in table if not row[3])
    shown = [row for row in table if not (only_diff and row[3])]
    if shown:
        path_w = max(len("path"), max(len(row[0]) for row in shown))
        ours_w = max(len("mpyaml"), max(len(row[1]) for row in shown))
        out.write("    %-*s  %-*s  %s\n" % (path_w, "path", ours_w, "mpyaml", "pyyaml"))
        for path, a, b, ok in shown:
            out.write("  %s %-*s  %-*s  %s\n" % (" " if ok else "!", path_w, path, ours_w, a, b))
    out.write("  %d values, %d differ\n" % (len(table), differ))
    return differ > 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare mpyaml with PyYAML, value by value.")
    parser.add_argument("files", nargs="+", metavar="FILE")
    parser.add_argument("--diff", action="store_true", help="only print the rows that differ")
    parser.add_argument("--width", type=int, default=40, help="truncate values to this many characters")
    args = parser.parse_args(argv)

    differs = False
    for i, path in enumerate(args.files):
        if i:
            sys.stdout.write("\n")
        with open(path, encoding="utf-8") as f:
            differs |= compare(path, f.read(), args.diff, args.width)
    return 1 if differs else 0


if __name__ == "__main__":
    sys.exit(main())
