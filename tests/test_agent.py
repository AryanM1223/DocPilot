from app.agent import build_answer
from app.tools import calculator

SEEN = {1: {"filename": "a.pdf", "page": 2}}


def test_real_citation_becomes_file_and_page():
    result = build_answer("Krish【chunk:1】.", SEEN, [])
    assert result["answer"] == "Krish."
    assert result["citations"][0]["page"] == 2


def test_invented_citation_is_refused():
    assert build_answer("Krish [chunk:99]", SEEN, [])["found"] is False


def test_calculator():
    assert calculator("(523 * 2) - 6") == 1040