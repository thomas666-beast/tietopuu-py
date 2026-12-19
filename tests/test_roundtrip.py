import pathlib, pytest
import tietopuu as tp

def test_example_roundtrip():
    text = pathlib.Path("examples/people.tietopuu").read_text()
    data = tp.loads(text)
    assert tp.loads(tp.dumps(data)) == data

def test_postal_stays_string():
    d = tp.loads("tietopuu 1\naddr\n  postal  '0150'\n")
    assert d["addr"]["postal"] == "0150"

@pytest.mark.parametrize("bad", ["tietopuu 1\na yes", "tietopuu 1\na 1\na 2", "askr 1\n"])
def test_rejects_bad(bad):
    with pytest.raises(tp.TietopuuError):
        tp.loads(bad)
