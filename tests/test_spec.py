import json, pathlib, re, pytest
import tietopuu as tp

SPEC = pathlib.Path(__file__).resolve().parent.parent / "spec"

@pytest.mark.parametrize("f", sorted((SPEC / "valid").glob("*.tietopuu")), ids=lambda p: p.stem)
def test_valid(f):
    expected = json.loads(f.with_suffix(".json").read_text(encoding="utf-8"))
    got = tp.loads(f.read_text(encoding="utf-8"))
    assert got == expected
    assert tp.loads(tp.dumps(got)) == expected

@pytest.mark.parametrize("f", sorted((SPEC / "invalid").glob("*.tietopuu")), ids=lambda p: p.stem)
def test_invalid(f):
    want = int(f.with_suffix(".err").read_text().strip())
    with pytest.raises(tp.TietopuuError) as e:
        tp.loads(f.read_text(encoding="utf-8"))
    m = re.match(r"line (\d+):", str(e.value))
    assert (int(m.group(1)) if m else 0) == want
