import io, json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "examples"))
import server
import tietopuu as tp


def call(method="GET", accept=None, ctype=None, body=b"", path="/people"):
    env = {"REQUEST_METHOD": method, "PATH_INFO": path, "wsgi.input": io.BytesIO(body),
           "CONTENT_LENGTH": str(len(body))}
    if accept is not None: env["HTTP_ACCEPT"] = accept
    if ctype: env["CONTENT_TYPE"] = ctype
    out = {}
    def sr(status, headers): out["status"], out["headers"] = status, dict(headers)
    out["body"] = b"".join(server.app(env, sr))
    return out


def test_default_is_json():
    r = call()
    assert r["status"].startswith("200") and r["headers"]["Content-Type"] == "application/json"
    assert json.loads(r["body"])["people"][0]["name"] == "Mira"

def test_tietopuu_on_request():
    r = call(accept="application/vnd.tietopuu")
    assert r["headers"]["Content-Type"] == "application/vnd.tietopuu; version=1"
    assert tp.loads(r["body"])["people"][0]["address"]["postal"] == "0150"

def test_q_values():
    assert server.negotiate("application/json;q=0.5, application/vnd.tietopuu") == server.TP
    assert server.negotiate("application/vnd.tietopuu;q=0, */*") == server.JSON
    assert server.negotiate("*/*") == server.JSON
    assert server.negotiate("text/html") is None
    assert server.negotiate("application/json;q=abc") is None

def test_406():
    assert call(accept="text/html")["status"].startswith("406")

def test_vary_header():
    assert call()["headers"]["Vary"] == "Accept"

def test_post_tietopuu_body_json_reply():
    body = b"tietopuu 1\nname str 'Jon'\nage int 34\n"
    r = call("POST", ctype="application/vnd.tietopuu; version=1", body=body)
    assert r["status"].startswith("201")
    assert json.loads(r["body"])["created"] == {"name": "Jon", "age": 34}

def test_post_json_body_tietopuu_reply():
    r = call("POST", accept="application/vnd.tietopuu", ctype="application/json", body=b'{"name":"Eli"}')
    assert r["status"].startswith("201")
    assert tp.loads(r["body"])["created"]["name"] == "Eli"

def test_415_wrong_type_and_version():
    assert call("POST", ctype="text/plain", body=b"x")["status"].startswith("415")
    assert call("POST", ctype="application/vnd.tietopuu; version=2", body=b"x")["status"].startswith("415")

def test_400_bad_tietopuu():
    r = call("POST", ctype="application/vnd.tietopuu", body=b"tietopuu 1\na str yes\n")
    assert r["status"].startswith("400") and "line 2" in json.loads(r["body"])["error"]

def test_400_bad_json():
    assert call("POST", ctype="application/json", body=b"{").get("status").startswith("400")

def test_404_405():
    assert call(path="/nope")["status"].startswith("404")
    assert call("DELETE")["status"].startswith("405")
