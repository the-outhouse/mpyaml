# mpyaml — minimal YAML parser for MicroPython
#
# Supports the subset used in config files:
#   dicts, lists (indented under their key or at its indent, as PyYAML
#   writes them), nested structures, quoted/unquoted strings ('' escapes a
#   quote inside single quotes), integers, hex integers (0x3e), booleans,
#   null, comments (a # at the line start or after whitespace)
#
# Does NOT support: floats, anchors, aliases, tags, block/flow scalars
# Note: bare values with multiple dots (e.g. 192.168.1.1) are kept as strings

__version__ = "0.1.0"


def _strip_comment(line):
    # A comment starts at a "#" at the line start or after whitespace, and
    # not inside quotes: "abc#123" keeps its "#". A quote only opens a
    # quoted span where a value can start (line start or after whitespace),
    # so the apostrophe in "it's" doesn't hide a comment after it. Inside
    # single quotes "''" is an escaped quote, not the end of the span.
    in_quote = False
    qc = None
    prev = ' '
    i = 0
    n = len(line)
    while i < n:
        c = line[i]
        if in_quote:
            if c == qc:
                if qc == "'" and i + 1 < n and line[i + 1] == "'":
                    i += 1
                else:
                    in_quote = False
        elif prev in ' \t':
            if c in ('"', "'"):
                in_quote = True
                qc = c
            elif c == '#':
                return line[:i].rstrip()
        prev = c
        i += 1
    return line.rstrip()


def _indent(line):
    n = 0
    for c in line:
        if c == ' ':
            n += 1
        else:
            break
    return n


def _next_nonempty(lines, i):
    while i < len(lines) and not lines[i].strip():
        i += 1
    return i


def _scalar(s):
    s = s.strip()
    if not s or s in ('null', '~', 'Null', 'NULL'):
        return None
    if s in ('true', 'True', 'TRUE'):
        return True
    if s in ('false', 'False', 'FALSE'):
        return False
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1].replace("''", "'")
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        return s[1:-1]
    if len(s) > 2 and s[0] == '0' and s[1] in ('x', 'X'):
        try:
            return int(s, 16)
        except (ValueError, TypeError):
            pass
    try:
        return int(s)
    except (ValueError, TypeError):
        pass
    return s


def _is_item(c):
    return c.startswith('- ') or c == '-'


def _is_mapping(s):
    return ':' in s and not (s and s[0] in ('"', "'"))


def _parse_block(lines, i, ind):
    i = _next_nonempty(lines, i)
    if i >= len(lines):
        return None, i
    if _is_item(lines[i].lstrip()):
        return _parse_list(lines, i, ind)
    return _parse_dict(lines, i, ind)


def _parse_dict(lines, i, ind):
    out = {}
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        d = _indent(line)
        if d < ind:
            break
        if d > ind:
            i += 1
            continue
        c = line.lstrip()
        if _is_item(c):
            break
        if ':' not in c:
            i += 1
            continue
        k, _, rest = c.partition(':')
        k = k.strip()
        v = rest.strip()
        i += 1
        if v:
            out[k] = _scalar(v)
        else:
            j = _next_nonempty(lines, i)
            if j < len(lines) and _indent(lines[j]) > ind:
                out[k], i = _parse_block(lines, i, _indent(lines[j]))
            elif (j < len(lines) and _indent(lines[j]) == ind
                  and _is_item(lines[j].lstrip())):
                # a list at the key's own indent ("key:" / "- a"): valid
                # YAML, and how PyYAML's safe_dump writes every list
                out[k], i = _parse_list(lines, i, ind)
            else:
                out[k] = None
    return out, i


def _parse_list(lines, i, ind):
    out = []
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        d = _indent(line)
        if d < ind:
            break
        if d != ind:
            i += 1
            continue
        c = line.lstrip()
        if not _is_item(c):
            break
        item_str = c[2:].strip() if len(c) > 2 else ''
        i += 1

        j = _next_nonempty(lines, i)
        cont = j < len(lines) and _indent(lines[j]) > ind

        if not item_str:
            # bare "-" with sub-block on next lines
            val, i = _parse_block(lines, i, _indent(lines[j])) if cont else (None, i)
            out.append(val)
        elif _is_mapping(item_str):
            # "- key: value" — dict item with first entry inline
            k, _, rest = item_str.partition(':')
            k = k.strip()
            v = rest.strip()
            if v:
                item = {k: _scalar(v)}
                if cont:
                    more, i = _parse_dict(lines, i, _indent(lines[j]))
                    item.update(more)
            else:
                # first key has no inline value — sub-block is its value
                if cont:
                    val, i = _parse_block(lines, i, _indent(lines[j]))
                    item = {k: val}
                else:
                    item = {k: None}
            out.append(item)
        else:
            out.append(_scalar(item_str))

    return out, i


def load(stream):
    text = stream.read() if hasattr(stream, 'read') else stream
    lines = [_strip_comment(ln) for ln in text.split('\n')]
    result, _ = _parse_block(lines, 0, 0)
    return result


safe_load = load