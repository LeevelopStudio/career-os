from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
from .intelligence import analysis_as_dict, analyze_job
from .achievements import rank_achievements
from .composer import compose_targeted_resume
from .application import build_application
from .cover_letter import compose_cover_letter, write_cover_letter_pdf
from .loader import CareerLoadError, load_career
from .renderer import write_resume
from .validator import validate_career

def _print_issues(issues):
    print("CareerOS validation\n")
    for issue in issues: print(f"✗ {issue.path}: {issue.message}")
    print(f"\nValidation failed: {len(issues)} issue(s).")

def _load_validated(root: Path):
    documents=load_career(root)
    issues=validate_career(documents)
    return documents,issues

def validate_command(root: Path)->int:
    try: documents,issues=_load_validated(root)
    except CareerLoadError as exc: print(f"✗ {exc}",file=sys.stderr); return 2
    if issues: _print_issues(issues); return 1
    print("✓ Career data is valid."); return 0

def build_command(root:Path,output:Path,profile:str|None,format:str|None,job:Path|None=None,report:Path|None=None)->int:
    try: documents,issues=_load_validated(root)
    except CareerLoadError as exc: print(f"✗ {exc}",file=sys.stderr); return 2
    if issues: _print_issues(issues); return 1
    if report is not None and job is None:
        print('✗ --report requires --job',file=sys.stderr); return 2
    if job is not None:
        if not job.is_file():
            print(f'✗ Missing job description: {job}',file=sys.stderr); return 2
        if profile and profile not in documents.get('target_profiles', {}):
            print(f'✗ Unknown target profile: {profile}',file=sys.stderr); return 2
        documents,selection=compose_targeted_resume(documents,job.read_text(encoding='utf-8'),profile)
        if report and report.resolve() in {output.resolve(), job.resolve()}:
            print('✗ Report path must differ from output and job paths',file=sys.stderr); return 2
        if output.resolve() == job.resolve():
            print('✗ Output path must differ from job path',file=sys.stderr); return 2
        if report:
            report.parent.mkdir(parents=True,exist_ok=True)
            report.write_text(json.dumps(selection,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    try: generated=write_resume(documents,output,profile_id=profile,format=format)
    except ValueError as exc: print(f"✗ {exc}",file=sys.stderr); return 2
    print(f"✓ Generated {generated}"); return 0

def analyze_job_command(root:Path,job:Path,json_output:bool,profile:str|None=None,achievements:bool=False)->int:
    try: documents,issues=_load_validated(root)
    except CareerLoadError as exc: print(f"✗ {exc}",file=sys.stderr); return 2
    if issues: _print_issues(issues); return 1
    if not job.exists():
        print(f"✗ Missing job description: {job}",file=sys.stderr); return 2
    analysis=analyze_job(documents,job.read_text(encoding="utf-8"))
    if profile and profile not in documents.get('target_profiles', {}):
        print(f'✗ Unknown target profile: {profile}',file=sys.stderr); return 2
    ranked=rank_achievements(documents,analysis,profile) if achievements else []
    if json_output:
        payload=analysis_as_dict(analysis)
        if achievements:
            payload['achievements']=[{'experience_id':a.experience_id,'highlight_index':a.highlight_index,'text':a.text,'matched_requirements':list(a.matched_requirements),'score':a.score,'reasons':list(a.reasons)} for a in ranked]
        print(json.dumps(payload,indent=2,ensure_ascii=False))
        return 0
    print("CareerOS job analysis\n")
    if not analysis.requirements:
        print("No canonical skill requirements were detected.")
        return 0
    print(f"Evidence coverage: {analysis.coverage:.0%}\n")
    for item in analysis.requirements:
        if item.matched:
            print(f"✓ {item.skill}: {', '.join(item.evidence_experience_ids)}")
        else:
            print(f"○ {item.skill}: no verified career evidence")
    if achievements:
        print('\nRanked achievements (explicit evidence only)\n')
        if not ranked: print('No achievements explicitly mention detected requirements.')
        for position,item in enumerate(ranked,1):
            print(f'{position}. [{item.score:g}] {item.experience_id} / highlight #{item.highlight_index + 1}')
            print(f'   Requirements: {", ".join(item.matched_requirements)}')
            print(f'   {item.text}')
    return 0

def cover_letter_command(args):
    try:
        documents, issues = _load_validated(args.root)
        if issues:
            _print_issues(issues)
            return 1
        if args.profile and args.profile not in documents.get("target_profiles", {}):
            raise ValueError("Unknown target profile")
        if args.output.suffix.lower() != ".pdf":
            raise ValueError("Cover letter output must be a PDF")
        paths = [args.job.resolve(), args.output.resolve()]
        if args.report:
            paths.append(args.report.resolve())
        if len(set(paths)) != len(paths):
            raise ValueError("Job, output and report paths must be distinct")
        description = args.job.read_text(encoding="utf-8")
        _, selection = compose_targeted_resume(documents, description, args.profile)
        paragraphs, report = compose_cover_letter(documents, description, args.company, args.role, selection["profile_id"])
        write_cover_letter_pdf(paragraphs, args.output)
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"✓ Generated {args.output}")
        return 0
    except (CareerLoadError, ValueError, OSError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2


def apply_command(args):
    try:
        documents, issues = _load_validated(args.root)
        if issues:
            _print_issues(issues)
            return 1
        if args.profile and args.profile not in documents.get("target_profiles", {}):
            raise ValueError("Unknown target profile")
        report = build_application(documents, args.job.read_text(encoding="utf-8"), args.company, args.role, args.output, args.profile)
        print(f"✓ Generated application: {args.output}")
        for warning in report["warnings"]:
            print(f"Warning: {warning}")
        return 0
    except (CareerLoadError, ValueError, OSError) as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2


def _parser():
    parser=argparse.ArgumentParser(prog="career",description="CareerOS command-line interface"); sub=parser.add_subparsers(dest="command",required=True)
    v=sub.add_parser("validate",help="Validate CareerOS source data"); v.add_argument("--root",default=".",type=Path)
    b=sub.add_parser("build",help="Generate career artifacts"); b.add_argument("artifact",choices=["resume"]); b.add_argument("--root",default=".",type=Path); b.add_argument("--profile"); b.add_argument("--format",choices=["md","html","pdf","docx"]); b.add_argument("--output",default=Path("generated/resume-ats-en.md"),type=Path); b.add_argument("--job",type=Path,help="Tailor resume using verified evidence for this vacancy"); b.add_argument("--report",type=Path,help="Write a JSON selection and evidence report")
    apply = sub.add_parser("apply", help="Prepare a local application package; never submit it")
    apply.add_argument("--root", type=Path, default=Path("."))
    apply.add_argument("--job", type=Path, required=True)
    apply.add_argument("--company", required=True)
    apply.add_argument("--role", required=True)
    apply.add_argument("--output", type=Path, required=True)
    apply.add_argument("--profile")
    letter = sub.add_parser("cover-letter", help="Generate an evidence-grounded PDF cover letter")
    letter.add_argument("--root", type=Path, default=Path("."))
    letter.add_argument("--job", type=Path, required=True)
    letter.add_argument("--company", required=True)
    letter.add_argument("--role", required=True)
    letter.add_argument("--profile")
    letter.add_argument("--output", type=Path, default=Path("generated/cover-letter.pdf"))
    letter.add_argument("--report", type=Path)
    a=sub.add_parser("analyze",help="Analyze external inputs against verified career evidence")
    a_sub=a.add_subparsers(dest="analysis",required=True)
    job=a_sub.add_parser("job",help="Analyze a job description")
    job.add_argument("job",type=Path)
    job.add_argument("--root",default=".",type=Path)
    job.add_argument("--json",action="store_true",dest="json_output")
    job.add_argument("--profile",help="Target profile for achievement relevance weighting")
    job.add_argument("--achievements",action="store_true",help="Rank existing career highlights by explicit job relevance")
    return parser

def main():
    args=_parser().parse_args()
    if args.command=="apply": raise SystemExit(apply_command(args))
    if args.command=="cover-letter": raise SystemExit(cover_letter_command(args))
    if args.command=="validate": raise SystemExit(validate_command(args.root))
    if args.command=="build": raise SystemExit(build_command(args.root,args.output,args.profile,args.format,args.job,args.report))
    if args.command=="analyze" and args.analysis=="job": raise SystemExit(analyze_job_command(args.root,args.job,args.json_output,args.profile,args.achievements))
    raise SystemExit(2)

if __name__=="__main__": main()
