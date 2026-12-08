"""Evidence-grounded English cover letter composition."""
from xml.sax.saxutils import escape
from .intelligence import analyze_job
from .achievements import rank_achievements


def compose_cover_letter(documents, description, company, role, profile_id=None):
    if not company.strip() or not role.strip():
        raise ValueError("Company and role are required")
    analysis = analyze_job(documents, description)
    matched = [item.skill for item in analysis.matched]
    if not matched:
        raise ValueError("No matched career evidence; review the vacancy before generating a letter")
    ranked = rank_achievements(documents, analysis, profile_id)
    selected = [item for item in ranked if set(item.matched_requirements) <= set(matched)][:2]
    name = documents["profile"]["profile"]["full_name"]
    paragraphs = [
        "Dear Hiring Team,",
        f"I am writing to apply for the {role} position at {company}. My professional experience includes {', '.join(matched[:6])}, which aligns with requirements described in the vacancy.",
    ]
    if selected:
        paragraphs.append("Relevant examples from my professional experience include:")
        paragraphs.extend(item.text for item in selected)
    paragraphs.extend([
        "I would welcome the opportunity to discuss how my experience could contribute to your engineering team. Thank you for considering my application.",
        "Kind regards,",
        name,
    ])
    return paragraphs, {
        "matched_skills": matched[:6],
        "missing_evidence": [item.skill for item in analysis.missing],
        "achievements": [{"experience_id": item.experience_id, "highlight_index": item.highlight_index} for item in selected],
    }


def write_cover_letter_pdf(paragraphs, output):
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import Paragraph, SimpleDocTemplate
    style = ParagraphStyle("Letter", fontName="Helvetica", fontSize=11, leading=16, spaceAfter=12, textColor=HexColor("#20364D"))
    output.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(output), pagesize=A4, leftMargin=22*mm, rightMargin=22*mm, topMargin=22*mm, bottomMargin=22*mm).build([Paragraph(escape(p), style) for p in paragraphs])
