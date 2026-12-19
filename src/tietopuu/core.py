"""Tietopuu: typed, human-readable tree format. Reference parser/writer (Python). Spec version 1."""
import re

VERSION = 1
MEDIA_TYPE = "application/vnd.tietopuu"
MAX_DEPTH = 64
MAX_BYTES = 8 * 1024 * 1024
MAX_NUM_CHARS = 64
BASE_TYPES = ("str", "int", "float", "bool", "any", "dict")


class TietopuuError(ValueError):
    pass


_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")
_NUM = re.compile(r"^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$")
_TYPE = re.compile(r"^(str|int|float|bool|any|dict)(\[\])?$")
_ESC = {"\\": "\\", "'": "'", "n": "\n", "r": "\r", "t": "\t"}


def _tokens(s, n):
    out, i, L = [], 0, len(s)
    while i < L:
        c = s[i]
        if c == " ":
            i += 1
        elif c == "#":
            break
        elif c == "'":
            j = i + 1
            while j < L and s[j] != "'":
                j += 2 if s[j] == "\\" else 1
            if j >= L:
                raise TietopuuError(f"line {n}: unterminated string")
            out.append(s[i:j + 1])
            i = j + 1
            if i < L and s[i] not in " #":
                raise TietopuuError(f"line {n}: space needed after string")
        else:
            j = i
            while j < L and s[j] not in " #":
                if s[j] == "'":
                    raise TietopuuError(f"line {n}: quote inside a word")
                j += 1
            out.append(s[i:j])
            i = j
    return out


def _string(tok, n):
    body, out, i = tok[1:-1], [], 0
    while i < len(body):
        c = body[i]
        if c == "\\":
            i += 1
            e = body[i] if i < len(body) else ""
            if e in _ESC:
                out.append(_ESC[e])
            elif e == "u" and re.fullmatch(r"[0-9a-fA-F]{4}", body[i + 1:i + 5]):
                cp = int(body[i + 1:i + 5], 16)
                if 0xD800 <= cp <= 0xDFFF:
                    raise TietopuuError(f"line {n}: surrogate escape not allowed")
                out.append(chr(cp))
                i += 4
            else:
                raise TietopuuError(f"line {n}: bad escape \\{e}")
        elif ord(c) < 0x20:
            raise TietopuuError(f"line {n}: control character in string")
        else:
            out.append(c)
        i += 1
    return "".join(out)


def _value(tok, typ, n, allow_null):
    if tok == "null":
        if allow_null or typ == "any":
            return None
        raise TietopuuError(f"line {n}: null is not allowed here for {typ}")
    if typ == "str":
        if tok.startswith("'"):
            return _string(tok, n)
    elif typ == "bool":
        if tok in ("true", "false"):
            return tok == "true"
    elif typ in ("int", "float"):
        if len(tok) <= MAX_NUM_CHARS and _NUM.match(tok):
            is_float = bool(re.search(r"[.eE]", tok))
            if typ == "int" and not is_float:
                return int(tok)
            if typ == "float":
                return float(tok)
    elif typ == "any":
        if tok.startswith("'"):
            return _string(tok, n)
        if tok in ("true", "false"):
            return tok == "true"
        if len(tok) <= MAX_NUM_CHARS and _NUM.match(tok):
            return float(tok) if re.search(r"[.eE]", tok) else int(tok)
    raise TietopuuError(f"line {n}: {tok!r} is not a valid {typ}")


def loads(text):
    if isinstance(text, bytes):
        text = text.decode("utf-8")
    if len(text) > MAX_BYTES:
        raise TietopuuError("document too large")
    lines = []
    for n, raw in enumerate(text.splitlines(), 1):
        if "\t" in raw:
            raise TietopuuError(f"line {n}: tabs not allowed")
        toks = _tokens(raw, n)
        if not toks:
            continue
        ind = len(raw) - len(raw.lstrip(" "))
        if ind % 2:
            raise TietopuuError(f"line {n}: indent must be a multiple of 2")
        lines.append((ind, toks, n))
    if not lines or lines[0][1] != ["tietopuu", str(VERSION)] or lines[0][0]:
        raise TietopuuError(f"first line must be 'tietopuu {VERSION}'")
    lines = lines[1:]
    if not lines:
        return {}
    if lines[0][0] != 0:
        raise TietopuuError(f"line {lines[0][2]}: unexpected indent")
    val, i = _group(lines, 0, 0, 1)
    if i != len(lines):
        raise TietopuuError(f"line {lines[i][2]}: unexpected indent")
    return val


def _has_block(lines, i, ind):
    if i < len(lines) and lines[i][0] > ind:
        if lines[i][0] != ind + 2:
            raise TietopuuError(f"line {lines[i][2]}: indent must grow by 2")
        return True
    return False


def _group(lines, i, ind, depth):
    if depth > MAX_DEPTH:
        raise TietopuuError("nesting too deep")
    d = {}
    while i < len(lines) and lines[i][0] == ind:
        _, toks, n = lines[i]
        key = toks[0]
        if not _IDENT.match(key):
            raise TietopuuError(f"line {n}: expected a key, got {key!r}")
        if key in d:
            raise TietopuuError(f"line {n}: duplicate key {key}")
        if len(toks) < 2 or not _TYPE.match(toks[1]):
            raise TietopuuError(f"line {n}: key {key} needs a type (str, int, float, bool, any, dict, or a list like str[])")
        typ, vals = toks[1], toks[2:]
        is_list = typ.endswith("[]")
        base = typ[:-2] if is_list else typ
        i += 1
        if base == "dict" and not is_list:
            if vals == ["{}"]:
                d[key] = {}
            elif vals == ["null"]:
                d[key] = None
            elif vals:
                raise TietopuuError(f"line {n}: dict takes an indented block, {{}} or null")
            else:
                if not _has_block(lines, i, ind):
                    raise TietopuuError(f"line {n}: dict {key} needs an indented block (or {{}})")
                d[key], i = _group(lines, i, ind + 2, depth + 1)
        elif base == "dict":
            if vals:
                raise TietopuuError(f"line {n}: dict[] items must start with '@' on their own lines")
            items = []
            if _has_block(lines, i, ind):
                items, i = _items(lines, i, ind + 2, depth + 1)
            d[key] = items
        elif is_list:
            d[key] = [_value(t, base, n, False) for t in vals]
        else:
            if len(vals) != 1:
                raise TietopuuError(f"line {n}: {typ} takes exactly one value (use {typ}[] for lists)")
            d[key] = _value(vals[0], base, n, True)
    if i < len(lines) and lines[i][0] > ind:
        raise TietopuuError(f"line {lines[i][2]}: unexpected indent")
    return d, i


def _items(lines, i, ind, depth):
    out = []
    while i < len(lines) and lines[i][0] == ind:
        _, toks, n = lines[i]
        if toks[0] != "@":
            raise TietopuuError(f"line {n}: expected '@'")
        i += 1
        if toks[1:] == ["{}"]:
            out.append({})
        elif len(toks) == 1:
            if not _has_block(lines, i, ind):
                raise TietopuuError(f"line {n}: '@' needs an indented block (or '@ {{}}')")
            g, i = _group(lines, i, ind + 2, depth + 1)
            out.append(g)
        else:
            raise TietopuuError(f"line {n}: bad item")
    return out, i


def _sc(v):
    if v is True: return "true"
    if v is False: return "false"
    if v is None: return "null"
    if isinstance(v, int): return str(v)
    if isinstance(v, float):
        if v != v or v in (float("inf"), float("-inf")):
            raise TietopuuError("NaN and Infinity are not allowed")
        return repr(v)
    if isinstance(v, str):
        out = []
        for c in v:
            if c in "\\'": out.append("\\" + c)
            elif c == "\n": out.append("\\n")
            elif c == "\r": out.append("\\r")
            elif c == "\t": out.append("\\t")
            elif ord(c) < 0x20 or 0xD800 <= ord(c) <= 0xDFFF: out.append("\\u%04x" % ord(c))
            else: out.append(c)
        return "'" + "".join(out) + "'"
    raise TietopuuError(f"unsupported type {type(v).__name__}")


def _t(v):
    if isinstance(v, bool): return "bool"
    if isinstance(v, int): return "int"
    if isinstance(v, float): return "float"
    if isinstance(v, str): return "str"
    if v is None: return "any"
    raise TietopuuError(f"unsupported type {type(v).__name__}")


def dumps(obj):
    if not isinstance(obj, dict):
        raise TietopuuError("top level must be a map")
    return f"tietopuu {VERSION}\n\n" + "".join(l + "\n" for l in _dump(obj, 0, 1))


def _dump(d, ind, depth):
    if depth > MAX_DEPTH:
        raise TietopuuError("nesting too deep")
    for k in d:
        if not isinstance(k, str) or not _IDENT.match(k):
            raise TietopuuError(f"invalid key {k!r}")
    rows = []
    for k, v in d.items():
        if isinstance(v, dict):
            rows.append((k, "dict", "{}" if not v else None, v))
        elif isinstance(v, list):
            if v and all(isinstance(x, dict) for x in v):
                rows.append((k, "dict[]", None, v))
            elif all(not isinstance(x, (dict, list)) for x in v):
                ts = {_t(x) for x in v}
                base = ts.pop() if len(ts) == 1 else "any"
                rows.append((k, base + "[]", " ".join(_sc(x) for x in v), None))
            else:
                raise TietopuuError("lists must hold only dicts or only plain values")
        else:
            t = _t(v)
            rows.append((k, t, _sc(v), None))
    kw = max([len(r[0]) for r in rows] or [0])
    tw = max([len(r[1]) for r in rows] or [0])
    pad, out = " " * ind, []
    for k, t, inline, sub in rows:
        head = f"{pad}{k.ljust(kw)}  {t}"
        if t == "dict":
            if inline:
                out.append(f"{head}  {inline}")
            else:
                out.append(head)
                out += _dump(sub, ind + 2, depth + 1)
        elif t == "dict[]":
            out.append(head)
            for x in sub:
                if x:
                    out.append(f"{pad}  @")
                    out += _dump(x, ind + 4, depth + 2)
                else:
                    out.append(f"{pad}  @ {{}}")
        else:
            out.append(f"{head.ljust(len(pad) + kw + 2 + tw)}  {inline}".rstrip())
    return out
