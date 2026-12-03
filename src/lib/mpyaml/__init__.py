# mpyaml — minimal YAML parser for MicroPython
#
# Supports the subset used in config files:
#   dicts, lists (indented under their key or at its indent, as PyYAML
#   writes them), nested structures, quoted/unquoted strings ('' escapes a
#   quote inside single quotes; backslash escapes inside double quotes),
#   integers, hex integers (0x3e), booleans,
#   null, comments (a # at the line start or after whitespace)
#
# Does NOT support: floats, anchors, aliases, tags, block scalars, flow
# collections other than an empty {} or [].
# Malformed input (a line that doesn't line up, a line with no key, tab
# indentation, a block scalar) raises ValueError naming the line.
# Note: bare values with multiple dots (e.g. 192.168.1.1) are kept as strings

__version__ = "0.1.0"

# Double-quoted escapes: "\\" + _ESCAPE_FROM[k] is _ESCAPE_TO[k]. Plus \xNN,
# \uNNNN and \UNNNNNNNN, in _unescape.
_ESCAPE_FROM = '0abtnvfre "/\\N_LP\t'
_ESCAPE_TO = '\x00\x07\b\t\n\x0b\x0c\r\x1b "/\\\x85\xa0\u2028\u2029\t'


def _quote_end(text, i):
    # text[i] opens a quoted span: return the index of its closing quote, or
    # len(text) if it has none. Inside single quotes "''" is an escaped
    # quote; inside double quotes a backslash escapes the next character.
    quote_char = text[i]
    n = len(text)
    i += 1
    while i < n:
        char = text[i]
        if char == '\\' and quote_char == '"':
            i += 1
        elif char == quote_char:
            if quote_char == "'" and i + 1 < n and text[i + 1] == "'":
                i += 1
            else:
                return i
        i += 1
    return n


def _strip_comment(line):
    # A comment starts at a "#" at the line start or after whitespace, and
    # not inside quotes: "abc#123" keeps its "#". A quote only opens a
    # quoted span where a value can start (line start or after whitespace),
    # so the apostrophe in "it's" doesn't hide a comment after it.
    prev = ' '
    i = 0
    while i < len(line):
        char = line[i]
        if prev in ' \t':
            if char in ('"', "'"):
                i = _quote_end(line, i)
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


def _error(i, message):
    return ValueError('line %d: %s' % (i + 1, message))


def _next_nonempty(lines, i):
    while i < len(lines) and not lines[i].strip():
        i += 1
    return i


def _unescape(text, i):
    # Decode the backslash escapes in the inside of a double-quoted string
    # on line i.
    if '\\' not in text:
        return text
    out = []
    start = 0
    while True:
        k = text.find('\\', start)
        if k == -1:
            out.append(text[start:])
            return ''.join(out)
        out.append(text[start:k])
        code = text[k + 1:k + 2]
        found = _ESCAPE_FROM.find(code) if code else -1
        if found != -1:
            out.append(_ESCAPE_TO[found])
            start = k + 2
            continue
        width = 'xuU'.find(code) if code else -1
        size = 2 << width if width != -1 else 0    # \x: 2 digits, \u: 4, \U: 8
        digits = text[k + 2:k + 2 + size]
        if (not size or len(digits) != size
                or not all(d in '0123456789abcdefABCDEF' for d in digits)):
            raise _error(i, 'bad escape in a double-quoted string: \\' + code)
        out.append(chr(int(digits, 16)))
        start = k + 2 + len(digits)


def _scalar(text, i):
    # Type a value on line i.
    text = text.strip()
    if not text or text in ('null', '~', 'Null', 'NULL'):
        return None
    if text in ('true', 'True', 'TRUE'):
        return True
    if text in ('false', 'False', 'FALSE'):
        return False
    # empty flow collections, the only flow syntax read: safe_dump writes an
    # empty section this way. Anything else in brackets stays literal text.
    if text == '{}':
        return {}
    if text == '[]':
        return []
    if text[0] in ('"', "'"):
        if _quote_end(text, 0) != len(text) - 1:
            raise _error(i, 'unterminated quote, or text after the closing quote')
        if text[0] == "'":
            return text[1:-1].replace("''", "'")
        return _unescape(text[1:-1], i)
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


def _value(text, i):
    # A plain value on line i. "|" and ">" start block scalars, which aren't
    # supported: say so rather than return the indicator as a string.
    if text[0] in ('|', '>'):
        raise _error(i, 'block scalars (| and >) are not supported')
    return _scalar(text, i)


def _is_item(content):
    return content.startswith('- ') or content == '-'


def _split_key(text, line_i):
    # Split "key: value" or "key:" on line line_i into (key, rest), or
    # return None if text isn't a mapping entry. A key ends at the first ":"
    # followed by whitespace or the end, so "http://h", "06:00" and "a:b"
    # aren't keys. A quoted key runs to its closing quote and is unquoted.
    n = len(text)
    if text and text[0] in ('"', "'"):
        i = _quote_end(text, 0)
        after = text[i + 1:].lstrip()
        if i < n and after[:1] == ':' and (len(after) == 1 or after[1] in ' \t'):
            return _scalar(text[:i + 1], line_i), after[1:]
        return None
    i = text.find(':')
    while i != -1:
        if i + 1 == n or text[i + 1] in ' \t':
            return text[:i].strip(), text[i + 1:]
        i = text.find(':', i + 1)
    return None


def _parse_block(lines, i, block_indent):
    i = _next_nonempty(lines, i)
    if i >= len(lines):
        return None, i
    content = lines[i].lstrip()
    if _is_item(content):
        return _parse_list(lines, i, block_indent)
    next_i = _next_nonempty(lines, i + 1)
    if (_split_key(content, i) is None
            and (next_i >= len(lines) or _indent(lines[next_i]) < block_indent)):
        # a block that's one plain value ("a:" / "  -5", or a whole
        # document that's just "hello")
        return _value(content, i), i + 1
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
            raise _error(i, "doesn't line up with the lines above it")
        content = line.lstrip()
        if _is_item(content):
            raise _error(i, 'a list item among mapping keys')
        pair = _split_key(content, i)
        if pair is None:
            raise _error(i, 'expected "key: value"')
        key, rest = pair
        value = rest.strip()
        if value:
            out[key] = _value(value, i)
            i += 1
        else:
            i += 1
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
        if line_indent > block_indent:
            raise _error(i, "doesn't line up with the lines above it")
        content = line.lstrip()
        if not _is_item(content):
            break
        item_str = content[2:].strip() if len(content) > 2 else ''

        if item_str and (_is_item(item_str) or _split_key(item_str, i) is not None):
            # "- key: value" is a mapping whose keys line up after the "- "
            # (and "- - a" a list): blank out the dash and parse it there
            key_indent = line_indent + len(content) - len(content[1:].lstrip())
            lines[i] = ' ' * key_indent + item_str
            item, i = _parse_block(lines, i, key_indent)
            out.append(item)
            continue

        if item_str:
            out.append(_value(item_str, i))
            i += 1
            continue
        i += 1
        # bare "-" with sub-block on next lines
        next_i = _next_nonempty(lines, i)
        if next_i < len(lines) and _indent(lines[next_i]) > block_indent:
            child, i = _parse_block(lines, i, _indent(lines[next_i]))
        else:
            child = None
        out.append(child)

    return out, i


def load(stream):
    text = stream.read() if hasattr(stream, 'read') else stream
    lines = text.split('\n')
    for i in range(len(lines)):
        line = lines[i] = _strip_comment(lines[i])
        line_indent = _indent(line)
        if line_indent < len(line) and line[line_indent] == '\t':
            raise _error(i, 'tab in indentation (use spaces)')
    i = _next_nonempty(lines, 0)
    if i < len(lines) and lines[i] == '---':
        # a document start marker: skip it
        i = _next_nonempty(lines, i + 1)
    if i >= len(lines):
        return None
    result, i = _parse_block(lines, i, _indent(lines[i]))
    i = _next_nonempty(lines, i)
    if i < len(lines):
        raise _error(i, "doesn't line up with the lines above it")
    return result


safe_load = load
