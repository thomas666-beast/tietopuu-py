import pytest
import tietopuu as tp

DOC = """tietopuu 1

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
"""

def test_parse():
    d = tp.loads(DOC)
    assert d["people"][0]["address"]["postal"] == "0150"
    assert d["people"][1]["interests"] == ["music"]

def test_roundtrip():
    d = tp.loads(DOC)
    assert tp.loads(tp.dumps(d)) == d

def test_roundtrip_edge():
    d = {"a": "it's\n\u00e9", "b": [1, 2.5, None, "x", True], "c": [], "d": {}, "e": [{}, {"x": [{"y": 1}]}],
         "f": None, "g": [1, 2], "h": 1.5, "i": [False]}
    assert tp.loads(tp.dumps(d)) == d

@pytest.mark.parametrize("bad", [
    "tietopuu 1\na str yes",
    "tietopuu 1\na int 'x'",
    "tietopuu 1\na int 1.5",
    "tietopuu 1\na bool 1",
    "tietopuu 1\na str 'x'\na str 'y'",
    "tietopuu 1\na 'x'",
    "tietopuu 1\na str 'x' 'y'",
    "tietopuu 1\na str[] 1",
    "tietopuu 1\na int[] null",
    "tietopuu 1\na dict",
    "tietopuu 1\na dict\n   b int 1",
    "tietopuu 1\na dict[] 'x'",
    "tietopuu 2\n",
    "askr 1\n",
])
def test_rejects(bad):
    with pytest.raises(tp.TietopuuError):
        tp.loads(bad)

def test_float_accepts_int_literal():
    assert tp.loads("tietopuu 1\na float 1")["a"] == 1.0
