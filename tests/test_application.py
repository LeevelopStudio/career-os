import json
import pytest
from career_os.application import build_application


def test_application_package(tmp_path):
    docs = {
        "profile": {"profile": {"full_name": "Example Engineer"}},
        "skills": {"skills": [{"name": "Java"}]},
        "experience": {"experiences": [{"id": "one", "role": "Engineer", "company": "Example", "dates": {"start": "2020"}, "current": True, "skills": ["Java"], "highlights": ["Built Java services."]}]},
    }
    out = tmp_path / "application"
    build_application(docs, "Java required", "Example Co", "Engineer", out)
    assert (out / "resume.pdf").read_bytes().startswith(b"%PDF-")
    assert (out / "cover-letter.pdf").read_bytes().startswith(b"%PDF-")
    assert json.loads((out / "evidence.json").read_text())["resume"]["matched_skills"] == ["Java"]
    assert (out / "job-description.txt").read_text() == "Java required"
    with pytest.raises(ValueError, match="already exists"):
        build_application(docs, "Java", "Example Co", "Engineer", out)
