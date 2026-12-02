from __future__ import annotations

from pathlib import Path
from typing import Any

import markdown
from docx import Document
from docx.shared import Inches, Pt
from jinja2 import Environment, PackageLoader, StrictUndefined, select_autoescape
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import ListFlowable, ListItem, Paragraph, SimpleDocTemplate, Spacer

from .selector import select_experiences, selected_skills


def _environment() -> Environment:
    return Environment(loader=PackageLoader("career_os", "templates"), autoescape=select_autoescape(default_for_string=False, default=False), undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


def _context(documents: dict[str, Any], profile_id: str | None) -> dict[str, Any]:
    selection = documents.get("_resume_selection", {})
    profile_id = profile_id or selection.get("profile_id")
    experiences = select_experiences(documents, profile_id)
    skills = selected_skills(documents, experiences, profile_id)
    matched = selection.get("matched_skills", [])
    skills = [s for s in matched if s in skills] + [s for s in skills if s not in matched]
    return {"profile": documents.get("profile", {}).get("profile", {}), "target": documents.get("target_profiles", {}).get(profile_id, {}) if profile_id else {}, "experiences": experiences, "education": documents.get("education", {}).get("education", []), "certifications": documents.get("certifications", {}).get("certifications", []), "languages": documents.get("languages", {}).get("languages", []), "skills": skills}


def render_resume_markdown(documents: dict[str, Any], profile_id: str | None = None) -> str:
    return _environment().get_template("resume-ats-en.md.j2").render(**_context(documents, profile_id)).strip() + "\n"


def render_resume_html(documents: dict[str, Any], profile_id: str | None = None) -> str:
    body = markdown.markdown(render_resume_markdown(documents, profile_id), extensions=["sane_lists"])
    return _environment().get_template("resume-en.html.j2").render(body=body)


def _write_pdf(documents: dict[str, Any], output: Path, profile_id: str | None) -> None:
    from .classic_pdf import write_classic_pdf
    ctx = _context(documents, profile_id)
    ctx["profile"] = dict(ctx["profile"])
    root = documents.get("_root")
    if root and not ctx["profile"].get("summary"):
        summary_path = Path(root) / "content" / "professional-summary.md"
        if summary_path.is_file():
            # Use only the summary body, excluding internal positioning/writing rules.
            lines = summary_path.read_text(encoding="utf-8").splitlines()
            body = []
            for line in lines:
                if line.startswith("## "):
                    break
                if not line.startswith("#"):
                    body.append(line)
            ctx["profile"]["summary"] = " ".join(line.strip() for line in body if line.strip())
    write_classic_pdf(ctx, output)


def _write_docx(documents: dict[str, Any], output: Path, profile_id: str | None) -> None:
    ctx=_context(documents, profile_id); doc=Document(); section=doc.sections[0]
    section.top_margin=section.bottom_margin=Inches(0.55); section.left_margin=section.right_margin=Inches(0.65)
    doc.styles["Normal"].font.name="Arial"; doc.styles["Normal"].font.size=Pt(10)
    doc.add_heading(ctx["profile"]["full_name"],0)
    if ctx["profile"].get("headline"): doc.add_paragraph(ctx["profile"]["headline"])
    doc.add_heading("Professional Experience",1)
    for item in ctx["experiences"]:
        doc.add_heading(f'{item["role"]} — {item["company"]}',2)
        end="Present" if item.get("current") else item["dates"].get("end","")
        doc.add_paragraph(f'{item["dates"]["start"]} – {end}')
        for value in item.get("highlights",[]): doc.add_paragraph(value,style="List Bullet")
    if ctx["skills"]: doc.add_heading("Core Skills",1); doc.add_paragraph(", ".join(ctx["skills"]))
    if ctx["education"]:
        doc.add_heading("Education",1)
        for item in ctx["education"]: doc.add_paragraph(f'{item["degree"]} — {item["institution"]}')
    output.parent.mkdir(parents=True, exist_ok=True); doc.save(output)


def write_resume(documents: dict[str, Any], output: str | Path, profile_id: str | None = None, format: str | None = None) -> Path:
    output=Path(output); fmt=(format or output.suffix.lstrip(".") or "md").lower(); output.parent.mkdir(parents=True,exist_ok=True)
    if fmt in {"md","markdown"}: output.write_text(render_resume_markdown(documents,profile_id),encoding="utf-8")
    elif fmt=="html": output.write_text(render_resume_html(documents,profile_id),encoding="utf-8")
    elif fmt=="pdf": _write_pdf(documents,output,profile_id)
    elif fmt=="docx": _write_docx(documents,output,profile_id)
    else: raise ValueError(f"Unsupported format: {fmt}")
    return output


def write_resume_markdown(documents: dict[str, Any], output: str | Path) -> Path:
    return write_resume(documents,output,format="md")
