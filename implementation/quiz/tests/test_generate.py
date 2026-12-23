"""Build-time checks a successful run on good banks would not reveal. Retire with the package."""
import pytest
import yaml

from ai_quiz import generate as gen


def _bank(tmp_path, monkeypatch, entry):
    config = tmp_path / "config"
    config.mkdir()
    bank = {"title": "T", "instructions": "I", "questions": [entry]}
    (config / "1_sample.yaml").write_text(yaml.safe_dump(bank), encoding="utf-8")
    monkeypatch.setattr(gen, "CONFIG_DIR", config)
    return tmp_path / "out"


@pytest.mark.parametrize("field", ["answer", "source"])
def test_missing_field_fails_and_writes_nothing(tmp_path, monkeypatch, field):
    entry = {"question": "q", "answer": "a", "source": "s"}
    del entry[field]
    out = _bank(tmp_path, monkeypatch, entry)
    with pytest.raises(gen.QuizError, match=f"1_sample.yaml: entry 1 is missing '{field}'"):
        gen.generate(out)
    assert not out.exists()


def test_bank_strings_are_escaped(tmp_path, monkeypatch):
    entry = {"question": "<b> & \"q\"", "answer": "a<b", "note": "x & y", "source": "s"}
    out = _bank(tmp_path, monkeypatch, entry)
    gen.generate(out)
    page = (out / "sample.html").read_text(encoding="utf-8")
    assert "&lt;b&gt; &amp; &quot;q&quot;" in page
    assert "a&lt;b" in page and "x &amp; y" in page
