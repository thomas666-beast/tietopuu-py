# Tietopuu

A typed, human-readable tree data format, with a Python parser and writer.
*Tietopuu* is Finnish for "data tree".

```
tietopuu 1

people  dict[]
  @
    name       str    'Mira'
    age        int    29
    active     bool   true
    interests  str[]  'research' 'maps'
    address    dict
      city     str    'Oslo'
      postal   str    '0150'
  @
    name       str    'Jon'
    age        int    34
    active     bool   false
    interests  str[]  'music'
    address    dict
      city     str    'Bergen'
      postal   str    '5003'
```

## Why

- **Readable:** no braces, brackets, commas or colons. Indentation shows the structure.
- **Typed:** every value says what it is, so `'0150'` stays text and `yes` is never a boolean.
- **Strict:** one way to write each thing. A bad file fails with a line number.
- **Simple to port:** the same data model as JSON, a one-page [spec](SPEC.md) and shared test files in [`spec/`](spec/).
- **No dependencies:** pure Python 3.9+.

## Install

```bash
pip install git+https://github.com/thomas666-beast/tietopuu-py
```

From a clone, for development:

```bash
git clone https://github.com/thomas666-beast/tietopuu-py
cd tietopuu-py
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest -q
```

## Use

```python
import tietopuu

text = """tietopuu 1

name  str    'Mira'
tags  str[]  'maps' 'research'
"""

data = tietopuu.loads(text)    # {'name': 'Mira', 'tags': ['maps', 'research']}
print(tietopuu.dumps(data))    # writes the canonical form, types included
```

`dumps()` works out the types from your Python data. `loads()` accepts `str` or UTF-8 `bytes`.
Errors raise `tietopuu.TietopuuError`, and the message starts with `line N:` when a line is known.

```python
try:
    tietopuu.loads("tietopuu 1\nage int 'x'\n")
except tietopuu.TietopuuError as e:
    print(e)   # line 2: "'x'" is not a valid int
```

## Format at a glance

Each line is `key type value`.

| Type | Value | Example |
|---|---|---|
| `str` | text in single quotes | `'Mira'` |
| `int` | whole number | `29` |
| `float` | decimal number | `1.5` |
| `bool` | `true` or `false` | `true` |
| `any` | one text, number, bool or null | `'x'` |
| `dict` | an indented block, `{}` or `null` | see example above |
| `str[]` `int[]` `float[]` `bool[]` `any[]` | a list on one line | `'a' 'b'` |
| `dict[]` | a list of groups, each item starts with `@` | see example above |

- The first line is `tietopuu 1`.
- Indent with 2 spaces. Tabs are an error.
- `#` starts a comment.
- `null` is allowed for single values.
- A text escape starts with `\`: `\\ \' \n \r \t \uXXXX`.

The full grammar is in [SPEC.md](SPEC.md).

## Over HTTP

| | |
|---|---|
| Media type | `application/vnd.tietopuu; version=1` |
| File extension | `.tietopuu` |

[`examples/server.py`](examples/server.py) is a small server with no dependencies. It returns JSON by default
and Tietopuu when the client sends `Accept: application/vnd.tietopuu`. It also reads Tietopuu request bodies.

```bash
python examples/server.py
curl -H "Accept: application/vnd.tietopuu" localhost:8000/people
```

It answers `406` for a format it can't serve, `415` for a body it can't read, and `400` with the
line number for a body that doesn't parse.

## Limits

- Lists can't contain other lists.
- A dict can't appear inside `any[]`.
- Nesting depth is 64, document size is 8 MB, and numbers are at most 64 characters.
- `NaN` and `Infinity` are not allowed.

## Tests

`tests/` has unit tests and a runner for the shared cases in `spec/`. Any other parser, such as a Rust one,
should pass the same `spec/valid` and `spec/invalid` files.

```bash
pytest -q
```

## License

MIT
