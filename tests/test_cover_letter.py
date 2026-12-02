import pytest
from career_os.cover_letter import compose_cover_letter, write_cover_letter_pdf


def source():
    return {
        "profile": {"profile": {"full_name": "Example Engineer"}},
        "skills": {"skills": [{"name": "Java"}, {"name": "Kubernetes"}]},
        "experience": {"experiences": [{"id": "one", "skills": ["Java"], "highlights": ["Built Java services."]}]},
    }


def test_cover_letter_uses_evidence_and_company():
    paragraphs, report = compose_cover_letter(source(), "Java and Kubernetes.", "Example & Co", "Software Engineer")
    assert "Example & Co" in paragraphs[1]
    assert "Built Java services." in paragraphs
    assert "Kubernetes" not in " ".join(paragraphs)
    assert report["missing_evidence"] == ["Kubernetes"]
    assert report["achievements"] == [{"experience_id": "one", "highlight_index": 0}]


def test_cover_letter_requires_matched_evidence():
    with pytest.raises(ValueError, match="No matched"):
        compose_cover_letter(source(), "Kubernetes", "Example", "Engineer")


def test_cover_letter_pdf(tmp_path):
    paragraphs, _ = compose_cover_letter(source(), "Java", "Example & Co", "Engineer")
    output = tmp_path / "letter.pdf"
    write_cover_letter_pdf(paragraphs, output)
    assert output.read_bytes().startswith(b"%PDF-")
