"""Single-column, text-first CareerOS Classic PDF."""
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, HRFlowable


def write_classic_pdf(ctx, output):
    navy = colors.HexColor("#20364D")
    gray = colors.HexColor("#465361")
    body = ParagraphStyle("Body", fontName="Helvetica", fontSize=10, leading=14, spaceAfter=4)
    name = ParagraphStyle("Name", parent=body, fontName="Helvetica-Bold", fontSize=24, leading=28, textColor=navy)
    headline = ParagraphStyle("Headline", parent=body, fontSize=11, leading=15, textColor=navy)
    section = ParagraphStyle("Section", parent=body, fontName="Helvetica-Bold", fontSize=12, leading=16, textColor=navy, spaceBefore=10, spaceAfter=5, keepWithNext=True)
    role = ParagraphStyle("Role", parent=body, fontName="Helvetica-Bold", spaceBefore=5, keepWithNext=True)
    meta = ParagraphStyle("Meta", parent=body, fontSize=9, leading=12, textColor=gray, keepWithNext=True)
    bullet = ParagraphStyle("Bullet", parent=body, leftIndent=10, firstLineIndent=0, bulletIndent=0)
    story = []
    def add(value, style=body, **kwargs):
        if value:
            story.append(Paragraph(escape(str(value)), style, **kwargs))
    p = ctx["profile"]
    add(p["full_name"], name)
    add(p.get("headline"), headline)
    location = p.get("location") or {}
    links = p.get("links") or {}
    add(" | ".join(str(v) for v in [location.get("country"), links.get("linkedin"), links.get("github")] if v))
    story.append(HRFlowable(width="100%", thickness=0.7, color=navy, spaceBefore=5, spaceAfter=5))
    summary = p.get("summary")
    if isinstance(summary, str) and summary.strip():
        add("Professional Summary", section)
        add(summary)
    if ctx["skills"]:
        add("Core Technical Skills", section)
        add(", ".join(ctx["skills"]))
    if ctx["experiences"]:
        add("Professional Experience", section)
        for item in sorted(ctx["experiences"], key=lambda x: (bool(x.get("current")), str(x.get("dates", {}).get("start", ""))), reverse=True):
            add(f'{item["role"]} — {item["company"]}', role)
            dates = item.get("dates", {})
            add(f'{dates.get("start", "")} – {"Present" if item.get("current") else dates.get("end", "")}', meta)
            for value in item.get("highlights", []):
                add(value, bullet, bulletText="•")
    if ctx["education"]:
        add("Education", section)
        for item in ctx["education"]:
            add(f'{item["degree"]} — {item["institution"]}')
    for label, types in [("Certifications", {"certification"}), ("Professional Training", {"training", "course"})]:
        entries = [x for x in ctx["certifications"] if x.get("type") in types]
        if entries:
            add(label, section)
            for item in entries:
                add(" — ".join(str(v) for v in [item.get("name"), item.get("issuer"), item.get("issued")] if v))
    if ctx["languages"]:
        add("Languages", section)
        for item in ctx["languages"]:
            add(f'{item["language"]} — {item["level"]}')
    output.parent.mkdir(parents=True, exist_ok=True)
    SimpleDocTemplate(str(output), pagesize=A4, leftMargin=18*mm, rightMargin=18*mm, topMargin=16*mm, bottomMargin=16*mm, title="Professional Resume", author=p["full_name"]).build(story)
