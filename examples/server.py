"""Tietopuu HTTP example: plain WSGI, no dependencies.
Run:  python examples/server.py   then use the curl commands in the README.
"""
import json
import tietopuu as tp

JSON = "application/json"
TP = "application/vnd.tietopuu"
SERVER_PREFERENCE = [JSON, TP]
MAX_BODY = 1024 * 1024

PEOPLE = [
    {"name": "Mira", "age": 29, "active": True, "interests": ["research", "maps"],
     "address": {"city": "Oslo", "postal": "0150"}},
]


def parse_media(value):
    base, *params = [p.strip() for p in value.split(";")]
    out = {}
    for p in params:
        if "=" in p:
            k, v = p.split("=", 1)
            out[k.strip().lower()] = v.strip().strip('"')
    return base.lower(), out


def negotiate(accept):
    if not accept or not accept.strip():
        return JSON
    ranges = []
    for part in accept.split(","):
        if not part.strip():
            continue
        base, params = parse_media(part)
        try:
            q = float(params.get("q", "1"))
        except ValueError:
            q = 0.0
        ranges.append((base, q))
    best, best_key = None, None
    for rank, offer in enumerate(SERVER_PREFERENCE):
        for base, q in ranges:
            if base == offer:
                spec = 2
            elif base == "application/*":
                spec = 1
            elif base == "*/*":
                spec = 0
            else:
                continue
            if q <= 0:
                continue
            key = (q, spec, -rank)
            if best_key is None or key > best_key:
                best, best_key = offer, key
    return best


def encode(data, media):
    if media == TP:
        return tp.dumps(data).encode("utf-8"), f"{TP}; version={tp.VERSION}"
    return (json.dumps(data, ensure_ascii=False) + "\n").encode("utf-8"), JSON


def decode(body, content_type):
    base, params = parse_media(content_type or "")
    if base == JSON:
        data = json.loads(body.decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("top level must be an object")
        return data
    if base == TP and params.get("version", str(tp.VERSION)) == str(tp.VERSION):
        return tp.loads(body)
    raise LookupError


def app(environ, start_response):
    def reply(status, data, media, extra=()):
        body, ctype = encode(data, media)
        start_response(status, [("Content-Type", ctype), ("Content-Length", str(len(body))),
                                ("Vary", "Accept"), *extra])
        return [body]

    def plain(status, extra=()):
        start_response(status, [("Content-Length", "0"), *extra])
        return [b""]

    path, method = environ.get("PATH_INFO", "/"), environ.get("REQUEST_METHOD", "GET")
    if path != "/people":
        return plain("404 Not Found")
    if method not in ("GET", "POST"):
        return plain("405 Method Not Allowed", [("Allow", "GET, POST")])

    media = negotiate(environ.get("HTTP_ACCEPT"))
    if media is None:
        body = "Supported: " + ", ".join(SERVER_PREFERENCE) + "\n"
        start_response("406 Not Acceptable", [("Content-Type", "text/plain; charset=utf-8"),
                                              ("Content-Length", str(len(body.encode())))])
        return [body.encode()]

    if method == "GET":
        return reply("200 OK", {"people": PEOPLE}, media)

    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
    except ValueError:
        length = -1
    if length < 0 or length > MAX_BODY:
        return reply("413 Payload Too Large", {"error": "body too large"}, media)
    raw = environ["wsgi.input"].read(length)
    try:
        data = decode(raw, environ.get("CONTENT_TYPE"))
    except LookupError:
        return reply("415 Unsupported Media Type", {"error": f"use {JSON} or {TP}"}, media)
    except (tp.TietopuuError, ValueError) as e:
        return reply("400 Bad Request", {"error": str(e)}, media)
    PEOPLE.append(data)
    return reply("201 Created", {"created": data}, media)


if __name__ == "__main__":
    from wsgiref.simple_server import make_server
    print("http://127.0.0.1:8000/people")
    make_server("127.0.0.1", 8000, app).serve_forever()
