#!/usr/bin/env python3
"""
3GPP Spec Navigator — Structured Content Extractor v1.0

Extracts paragraphs, tables, equations, and figure references from a 3GPP docx file.
Returns structured content suitable for LLM synthesis and document generation.

Usage:
    python3 parser.py <docx_path> [--section "6.3.1"] [--format json|text]
    python3 parser.py <docx_path> --list-sections
    python3 parser.py <docx_path> --tables-only

Output modes:
    text  — human-readable structured dump (default)
    json  — machine-readable structured extraction

v1.0: Rewrote with structured table extraction, equation detection, figure references,
      and correct document-order traversal (paragraphs and tables interleaved).
"""

import argparse
import json
import re
import sys
from dataclasses import dataclass, field, asdict
from pathlib import Path

try:
    from docx import Document
    from docx.oxml.ns import qn
    from docx.text.paragraph import Paragraph as DocxPara
    from docx.table import Table as DocxTable
except ImportError:
    print("Error: python-docx not installed. Run: pip install python-docx", file=sys.stderr)
    sys.exit(1)


# ── Data structures ────────────────────────────────────────────────────────────

@dataclass
class Paragraph:
    clause: str       # e.g. "6.3.1" — enclosing clause number
    heading: str      # e.g. "6.3.1 PUSCH procedure" — empty for body text
    text: str
    level: int        # heading level depth (1–4), 0 = body paragraph
    is_heading: bool


@dataclass
class Table:
    clause: str       # enclosing clause
    caption: str      # e.g. "Table 5.1.3.1-2: MCS index table for PDSCH"
    headers: list
    rows: list
    raw_number: str   # e.g. "5.1.3.1-2"

    def to_markdown(self) -> str:
        lines = []
        if self.caption:
            lines.append(f"**{self.caption}**")
            lines.append("")
        if self.headers:
            lines.append("| " + " | ".join(str(h) for h in self.headers) + " |")
            lines.append("| " + " | ".join(["---"] * len(self.headers)) + " |")
            for row in self.rows:
                padded = list(row) + [""] * max(0, len(self.headers) - len(row))
                lines.append("| " + " | ".join(str(c) for c in padded[:len(self.headers)]) + " |")
        else:
            for row in self.rows:
                lines.append("| " + " | ".join(str(c) for c in row) + " |")
        return "\n".join(lines)


@dataclass
class Equation:
    clause: str
    raw_text: str     # Best-effort text extraction from OMML
    context: str      # Surrounding paragraph text for reference


@dataclass
class FigureRef:
    clause: str
    caption: str      # e.g. "Figure 6.3.1-1: PUSCH processing chain"
    raw_number: str   # e.g. "6.3.1-1"


@dataclass
class ExtractedContent:
    spec_id: str
    file_path: str
    paragraphs: list = field(default_factory=list)
    tables: list = field(default_factory=list)
    equations: list = field(default_factory=list)
    figures: list = field(default_factory=list)
    sections: list = field(default_factory=list)  # All found clause numbers in order


# ── Heading / clause detection ─────────────────────────────────────────────────

_CLAUSE_RE = re.compile(r"^(\d+(?:\.\d+){0,4})\s+(\S.*)")
_TABLE_CAPTION_RE = re.compile(r"^Table\s+([\d.]+(?:-\d+)?)\s*[:\-\u2013]\s*(.+)", re.IGNORECASE)
_FIGURE_CAPTION_RE = re.compile(r"^Figure\s+([\d.]+(?:-\d+)?)\s*[:\-\u2013]\s*(.+)", re.IGNORECASE)


def _is_heading_style(para) -> bool:
    style_name = (para.style.name or "").lower()
    if any(kw in style_name for kw in ("heading", "clause", "annex", "title")):
        return True
    pPr = para._element.find(qn("w:pPr"))
    if pPr is not None and pPr.find(qn("w:outlineLvl")) is not None:
        return True
    return False


def _parse_clause(text: str) -> tuple:
    """Return (clause_number, heading_text, level) or ("", text, 0)."""
    m = _CLAUSE_RE.match(text.strip())
    if m:
        clause = m.group(1)
        level = clause.count(".") + 1
        return clause, text.strip(), level
    return "", text.strip(), 0


def _has_equation(para) -> bool:
    return (para._element.find(qn("m:oMath")) is not None or
            para._element.find(qn("m:oMathPara")) is not None)


def _extract_equation_text(para) -> str:
    parts = []
    for elem in para._element.iter():
        if elem.tag in (qn("m:t"), qn("w:t")) and elem.text:
            parts.append(elem.text)
    return " ".join(parts).strip()


# ── Table extraction ───────────────────────────────────────────────────────────

def _cell_is_bold(cell) -> bool:
    for para in cell.paragraphs:
        for run in para.runs:
            if run.bold:
                return True
    return False


def _extract_table(docx_table, current_clause: str, caption: str) -> Table:
    all_rows = []
    for row in docx_table.rows:
        cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
        all_rows.append(cells)

    if not all_rows:
        return Table(clause=current_clause, caption=caption,
                     headers=[], rows=[], raw_number=_table_number(caption))

    # Header detection: bold in first cell, or shading, or header row style
    first_is_header = False
    try:
        first_cell = docx_table.rows[0].cells[0]
        if _cell_is_bold(first_cell):
            first_is_header = True
        tc_pr = first_cell._tc.find(qn("w:tcPr"))
        if tc_pr is not None and tc_pr.find(qn("w:shd")) is not None:
            first_is_header = True
    except (IndexError, AttributeError):
        pass

    if first_is_header and len(all_rows) > 1:
        return Table(clause=current_clause, caption=caption,
                     headers=all_rows[0], rows=all_rows[1:],
                     raw_number=_table_number(caption))
    return Table(clause=current_clause, caption=caption,
                 headers=[], rows=all_rows, raw_number=_table_number(caption))


def _table_number(caption: str) -> str:
    m = _TABLE_CAPTION_RE.match(caption)
    return m.group(1) if m else ""


# ── Main extraction ────────────────────────────────────────────────────────────

def extract_all(docx_path: Path) -> ExtractedContent:
    """
    Traverse document body in document order, preserving paragraph/table interleaving.
    Extracts: headings, body paragraphs, tables (with headers), equations, figure refs.
    """
    doc = Document(str(docx_path))
    result = ExtractedContent(spec_id=docx_path.stem, file_path=str(docx_path))

    current_clause = ""
    pending_caption = ""  # Caption from paragraph immediately before a table

    for child in doc.element.body:
        tag = child.tag

        if tag == qn("w:p"):
            para = DocxPara(child, doc)
            text = para.text.strip()
            if not text:
                pending_caption = ""
                continue

            # Table / figure captions (precede the element)
            if _TABLE_CAPTION_RE.match(text):
                pending_caption = text
                continue

            if _FIGURE_CAPTION_RE.match(text):
                m = _FIGURE_CAPTION_RE.match(text)
                result.figures.append(FigureRef(
                    clause=current_clause, caption=text, raw_number=m.group(1)
                ))
                pending_caption = ""
                continue

            # Heading
            if _is_heading_style(para):
                clause, heading_text, level = _parse_clause(text)
                if clause:
                    current_clause = clause
                    if clause not in result.sections:
                        result.sections.append(clause)
                result.paragraphs.append(Paragraph(
                    clause=current_clause, heading=heading_text,
                    text=text, level=level, is_heading=True
                ))
                pending_caption = ""
                continue

            # Equation
            if _has_equation(para):
                eq_text = _extract_equation_text(para)
                result.equations.append(Equation(
                    clause=current_clause, raw_text=eq_text, context=text
                ))
                display = f"[EQUATION] {eq_text}" if eq_text else "[EQUATION — complex OMML]"
                result.paragraphs.append(Paragraph(
                    clause=current_clause, heading="",
                    text=display, level=0, is_heading=False
                ))
                pending_caption = ""
                continue

            # Body paragraph
            result.paragraphs.append(Paragraph(
                clause=current_clause, heading="",
                text=text, level=0, is_heading=False
            ))
            pending_caption = ""

        elif tag == qn("w:tbl"):
            tbl = DocxTable(child, doc)
            extracted = _extract_table(tbl, current_clause, pending_caption)
            result.tables.append(extracted)
            pending_caption = ""

    return result


# ── Clause filtering ───────────────────────────────────────────────────────────

def filter_by_clause(content: ExtractedContent, prefix: str) -> ExtractedContent:
    def match(c: str) -> bool:
        return bool(c) and (c == prefix or c.startswith(prefix + "."))

    f = ExtractedContent(spec_id=content.spec_id, file_path=content.file_path)
    f.paragraphs = [p for p in content.paragraphs if match(p.clause)]
    f.tables     = [t for t in content.tables if match(t.clause)]
    f.equations  = [e for e in content.equations if match(e.clause)]
    f.figures    = [fig for fig in content.figures if match(fig.clause)]
    f.sections   = [s for s in content.sections if match(s)]
    return f


# ── Output ─────────────────────────────────────────────────────────────────────

def format_text(content: ExtractedContent, max_chars: int = 8000) -> str:
    lines = []
    lines.append(f"Spec: {content.spec_id}  |  Clauses: {len(content.sections)}"
                 f"  |  Tables: {len(content.tables)}  |  Equations: {len(content.equations)}"
                 f"  |  Figures: {len(content.figures)}")
    lines.append("─" * 60)

    # Group by clause for readable output
    para_by = {}
    for p in content.paragraphs:
        para_by.setdefault(p.clause, []).append(p)

    tbl_by = {}
    for t in content.tables:
        tbl_by.setdefault(t.clause, []).append(t)

    eq_by = {}
    for e in content.equations:
        eq_by.setdefault(e.clause, []).append(e)

    total = 0
    for clause in (content.sections or sorted(set(list(para_by) + list(tbl_by)))):
        for p in para_by.get(clause, []):
            if p.is_heading:
                lines.append(f"\n{'#' * max(1, p.level)} {p.text}")
            else:
                lines.append(p.text)
            total += len(p.text)
        for eq in eq_by.get(clause, []):
            lines.append(f"  ⟨eq⟩ {eq.raw_text}")
            total += len(eq.raw_text)
        for t in tbl_by.get(clause, []):
            if t.caption:
                lines.append(f"\n{t.caption}")
            lines.append(t.to_markdown())
            total += sum(len(r) for row in t.rows for r in row)
        if total > max_chars:
            lines.append(f"\n[… truncated at {max_chars} chars — use --section to narrow scope …]")
            break

    if content.figures:
        lines.append("\n── Figure References ──")
        for fig in content.figures:
            lines.append(f"  {fig.caption}")

    return "\n".join(lines)


def format_json(content: ExtractedContent) -> str:
    return json.dumps({
        "spec_id": content.spec_id,
        "file_path": content.file_path,
        "summary": {
            "clauses": len(content.sections),
            "paragraphs": len(content.paragraphs),
            "tables": len(content.tables),
            "equations": len(content.equations),
            "figures": len(content.figures),
        },
        "sections": content.sections,
        "paragraphs": [
            {"clause": p.clause, "is_heading": p.is_heading, "level": p.level, "text": p.text}
            for p in content.paragraphs
        ],
        "tables": [
            {"clause": t.clause, "caption": t.caption, "raw_number": t.raw_number,
             "headers": t.headers, "rows": t.rows, "markdown": t.to_markdown()}
            for t in content.tables
        ],
        "equations": [
            {"clause": e.clause, "raw_text": e.raw_text, "context": e.context}
            for e in content.equations
        ],
        "figures": [
            {"clause": f.clause, "caption": f.caption, "raw_number": f.raw_number}
            for f in content.figures
        ],
    }, indent=2, ensure_ascii=False)


# ── CLI ────────────────────────────────────────────────────────────────────────

def main() -> None:
    ap = argparse.ArgumentParser(description="Extract structured content from 3GPP docx files.")
    ap.add_argument("docx_path", type=Path, help="Path to .docx file")
    ap.add_argument("--section", "-s", type=str, default=None,
                    help="Filter to clause prefix, e.g. '6.3.1'")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    ap.add_argument("--list-sections", action="store_true",
                    help="List all detected clauses and exit")
    ap.add_argument("--tables-only", action="store_true",
                    help="Print only tables as markdown")
    ap.add_argument("--max-chars", type=int, default=8000,
                    help="Max chars for text output (default 8000)")
    args = ap.parse_args()

    if not args.docx_path.exists():
        print(f"❌ File not found: {args.docx_path}", file=sys.stderr)
        sys.exit(1)

    content = extract_all(args.docx_path)

    if args.list_sections:
        for sec in content.sections:
            pc = sum(1 for p in content.paragraphs if p.clause == sec and not p.is_heading)
            tc = sum(1 for t in content.tables if t.clause == sec)
            print(f"{sec:20s}  paragraphs: {pc:3d}  tables: {tc:2d}")
        sys.exit(0)

    if args.section:
        content = filter_by_clause(content, args.section)

    if args.tables_only:
        for t in content.tables:
            if t.caption:
                print(f"\n{t.caption}")
            print(t.to_markdown())
            print()
        sys.exit(0)

    if args.format == "json":
        print(format_json(content))
    else:
        print(format_text(content, max_chars=args.max_chars))


if __name__ == "__main__":
    main()
