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
    quote_char = None
    prev = ' '
    i = 0
    n = len(line)
    while i < n:
        char = line[i]
        if in_quote:
            if char == quote_char:
                if quote_char == "'" and i + 1 < n and line[i + 1] == "'":
                    i += 1
                else:
                    in_quote = False
        elif prev in ' \t':
            if char in ('"', "'"):
                in_quote = True
                quote_char = char
            elif char == '#':
                return line[:i].rstrip()
        prev = char
        i += 1
    return line.rstrip()


def _indent(line):
    n = 0
    for char in line:
        if char == ' ':
            n += 1
        else:
            break
    return n


def _next_nonempty(lines, i):
    while i < len(lines) and not lines[i].strip():
        i += 1
    return i


def _scalar(text):
    text = text.strip()
    if not text or text in ('null', '~', 'Null', 'NULL'):
        return None
    if text in ('true', 'True', 'TRUE'):
        return True
    if text in ('false', 'False', 'FALSE'):
        return False
    if len(text) >= 2 and text[0] == "'" and text[-1] == "'":
        return text[1:-1].replace("''", "'")
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        return text[1:-1]
    if len(text) > 2 and text[0] == '0' and text[1] in ('x', 'X'):
        try:
            return int(text, 16)
        except (ValueError, TypeError):
            pass
    try:
        return int(text)
    except (ValueError, TypeError):
        pass
    return text


def _is_item(content):
    return content.startswith('- ') or content == '-'


def _is_mapping(text):
    return ':' in text and not (text and text[0] in ('"', "'"))


def _parse_block(lines, i, block_indent):
    i = _next_nonempty(lines, i)
    if i >= len(lines):
        return None, i
    if _is_item(lines[i].lstrip()):
        return _parse_list(lines, i, block_indent)
    return _parse_dict(lines, i, block_indent)


def _parse_dict(lines, i, block_indent):
    out = {}
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        line_indent = _indent(line)
        if line_indent < block_indent:
            break
        if line_indent > block_indent:
            i += 1
            continue
        content = line.lstrip()
        if _is_item(content):
            break
        if ':' not in content:
            i += 1
            continue
        key, _, rest = content.partition(':')
        key = key.strip()
        value = rest.strip()
        i += 1
        if value:
            out[key] = _scalar(value)
        else:
            next_i = _next_nonempty(lines, i)
            if next_i < len(lines) and _indent(lines[next_i]) > block_indent:
                out[key], i = _parse_block(lines, i, _indent(lines[next_i]))
            elif (next_i < len(lines) and _indent(lines[next_i]) == block_indent
                  and _is_item(lines[next_i].lstrip())):
                # a list at the key's own indent ("key:" / "- a"): valid
                # YAML, and how PyYAML's safe_dump writes every list
                out[key], i = _parse_list(lines, i, block_indent)
            else:
                out[key] = None
    return out, i


def _parse_list(lines, i, block_indent):
    out = []
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        line_indent = _indent(line)
        if line_indent < block_indent:
            break
        if line_indent != block_indent:
            i += 1
            continue
        content = line.lstrip()
        if not _is_item(content):
            break
        item_str = content[2:].strip() if len(content) > 2 else ''
        i += 1

        next_i = _next_nonempty(lines, i)
        has_child = next_i < len(lines) and _indent(lines[next_i]) > block_indent

        if not item_str:
            # bare "-" with sub-block on next lines
            child, i = _parse_block(lines, i, _indent(lines[next_i])) if has_child else (None, i)
            out.append(child)
        elif _is_mapping(item_str):
            # "- key: value" — dict item with first entry inline
            key, _, rest = item_str.partition(':')
            key = key.strip()
            value = rest.strip()
            if value:
                item = {key: _scalar(value)}
                if has_child:
                    more, i = _parse_dict(lines, i, _indent(lines[next_i]))
                    item.update(more)
            else:
                # first key has no inline value — sub-block is its value
                if has_child:
                    child, i = _parse_block(lines, i, _indent(lines[next_i]))
                    item = {key: child}
                else:
                    item = {key: None}
            out.append(item)
        else:
            out.append(_scalar(item_str))

    return out, i


def load(stream):
    text = stream.read() if hasattr(stream, 'read') else stream
    lines = [_strip_comment(line) for line in text.split('\n')]
    result, _ = _parse_block(lines, 0, 0)
    return result


safe_load = load
