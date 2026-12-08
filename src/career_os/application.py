"""Build a local application package without overwriting previous applications."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from .composer import compose_targeted_resume
from .cover_letter import compose_cover_letter, write_cover_letter_pdf
from .renderer import write_resume


def build_application(documents, description, company, role, output, profile_id=None):
    output = Path(output)
    if not description.strip() or not company.strip() or not role.strip():
        raise ValueError("Job description, company and role must not be empty")
    if output.exists():
        raise ValueError("Application directory already exists")
    tailored, evidence = compose_targeted_resume(documents, description, profile_id)
    selected = evidence["profile_id"]
    letter = None
    letter_evidence = None
    if evidence["matched_skills"]:
        letter, letter_evidence = compose_cover_letter(documents, description, company, role, selected)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temp:
        stage = Path(temp) / "application"
        stage.mkdir()
        write_resume(tailored, stage / "resume.pdf", profile_id=selected, format="pdf")
        if letter:
            write_cover_letter_pdf(letter, stage / "cover-letter.pdf")
        (stage / "job-description.txt").write_text(description, encoding="utf-8")
        report = {"company": company, "role": role, "profile_id": selected,
                  "resume": evidence, "cover_letter": letter_evidence,
                  "warnings": [] if letter else ["No matched catalog skills; cover letter omitted."]}
        (stage / "evidence.json").write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        # Reserve the destination exclusively, then move the completed files.
        output.mkdir(exist_ok=False)
        for file in stage.iterdir():
            file.rename(output / file.name)
    return report
