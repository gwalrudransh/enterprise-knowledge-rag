"""Generate a synthetic company corpus (PDF/DOCX/XLSX/HTML) with a manifest.

Each document has a knowledge base and access tags so retrieval, routing and
access control can be tested later. Facts are deterministic so the eval set
(step 3) can use exact ground-truth answers.
"""
import json
import sys
from pathlib import Path

from scripts.extra_docs import EXTRA

from docx import Document
from openpyxl import Workbook
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

# (filename, knowledge_base, access_tags, title, [(heading, text)])
DOCS = [
    ("hr_leave_policy.docx", "hr", ["all_employees"], "Leave Policy", [
        ("Annual Leave", "Full-time employees receive 24 days of paid annual leave per year. Unused leave up to 5 days may be carried over to the next calendar year."),
        ("Sick Leave", "Employees receive 10 days of paid sick leave per year. A medical certificate is required for absences longer than 3 consecutive days."),
        ("Parental Leave", "Primary caregivers receive 16 weeks of paid parental leave. Secondary caregivers receive 6 weeks."),
    ]),
    ("hr_remote_work.html", "hr", ["all_employees"], "Remote Work Policy", [
        ("Eligibility", "Employees may work remotely up to 3 days per week with manager approval. New hires must complete 90 days on site first."),
        ("Equipment", "The company provides a laptop and a monthly stipend of 50 USD for home internet costs."),
    ]),
    ("it_security_sop.pdf", "it", ["all_employees"], "Information Security SOP", [
        ("Passwords", "Passwords must be at least 14 characters and rotated every 180 days. Multi-factor authentication is mandatory for all systems."),
        ("Incident Response", "Security incidents must be reported to the security team within 1 hour of discovery. The severity 1 response target is 15 minutes."),
        ("Data Classification", "Data is classified as Public, Internal, Confidential or Restricted. Restricted data must be encrypted at rest with AES-256."),
    ]),
    ("legal_vendor_contract.pdf", "legal", ["legal", "executives"], "Acme Supplies Master Services Agreement", [
        ("Term", "This agreement with Acme Supplies Ltd runs for 36 months from 1 January 2025 and renews automatically for 12 months unless terminated with 90 days notice."),
        ("Payment", "Invoices are payable within 45 days. Late payments incur interest of 1.5 percent per month."),
        ("Liability", "Total liability of the supplier is capped at 2 million USD per contract year."),
    ]),
    ("finance_expense_policy.docx", "finance", ["all_employees"], "Expense Policy", [
        ("Travel", "Domestic flights must be economy class. Hotel stays are reimbursed up to 180 USD per night."),
        ("Approvals", "Expenses above 500 USD require manager approval. Expenses above 5000 USD require approval from the finance director."),
    ]),
]

SHEETS = {
    "finance_budget_2026.xlsx": ("finance", ["finance", "executives"], {
        "Budget": [["Department", "Annual Budget USD", "Headcount"],
                   ["Engineering", 4800000, 42], ["Sales", 2100000, 18],
                   ["HR", 650000, 6], ["Legal", 900000, 5]],
    }),
}


def make_pdf(path: Path, title: str, sections):
    c = canvas.Canvas(str(path), pagesize=letter)
    c.setTitle(title)
    for heading, text in sections:  # one section per page for page-level citations
        c.setFont("Helvetica-Bold", 14); c.drawString(72, 720, title)
        c.setFont("Helvetica-Bold", 12); c.drawString(72, 690, heading)
        c.setFont("Helvetica", 10)
        y, line = 665, ""
        for word in text.split():
            if len(line) + len(word) > 85:
                c.drawString(72, y, line); y -= 14; line = ""
            line += word + " "
        c.drawString(72, y, line)
        c.showPage()
    c.save()


def make_docx(path: Path, title: str, sections):
    d = Document(); d.core_properties.title = title
    d.add_heading(title, 0)
    for h, t in sections:
        d.add_heading(h, 1); d.add_paragraph(t)
    d.save(str(path))


def make_html(path: Path, title: str, sections):
    body = "".join(f"<h2>{h}</h2><p>{t}</p>" for h, t in sections)
    path.write_text(f"<html><head><title>{title}</title></head><body><h1>{title}</h1>{body}</body></html>")


def golden_from_extra() -> list[dict]:
    """Golden Q/A items with exact ground truth for the generated documents."""
    items = []
    for name, kb, tags, _title, secs in EXTRA:
        roles = [t for t in tags if t != "all_employees"][:1]
        items += [{"question": q, "facts": [fact], "docs": [Path(name).stem], "roles": roles}
                  for _h, _t, q, fact in secs]
    return items


def main(out: str = "data/corpus", with_extra: bool = True):
    out_dir = Path(out); out_dir.mkdir(parents=True, exist_ok=True)
    makers = {".pdf": make_pdf, ".docx": make_docx, ".html": make_html}
    manifest = []
    docs = DOCS + ([(n, k, t, ti, [(h, x) for h, x, _q, _f in secs]) for n, k, t, ti, secs in EXTRA] if with_extra else [])
    for name, kb, tags, title, sections in docs:
        makers[Path(name).suffix](out_dir / name, title, sections)
        manifest.append({"file": name, "knowledge_base": kb, "access_tags": tags, "title": title})
    for name, (kb, tags, sheets) in SHEETS.items():
        wb = Workbook(); wb.remove(wb.active)
        for sname, rows in sheets.items():
            ws = wb.create_sheet(sname)
            for r in rows:
                ws.append(r)
        wb.save(out_dir / name)
        manifest.append({"file": name, "knowledge_base": kb, "access_tags": tags, "title": name})
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(f"Wrote {len(manifest)} documents to {out_dir}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
