"""Build publication-grade academic PDFs for Zenodo archival upload using headless Chrome/Edge."""

from __future__ import annotations

import base64
import html
import re
import subprocess
import sys
from pathlib import Path

PAPER_DIR = Path(__file__).resolve().parent
ROOT = PAPER_DIR.parent

BROWSERS = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
]


def find_browser() -> Path:
    for b in BROWSERS:
        if b.exists():
            return b
    raise FileNotFoundError("Neither Google Chrome nor Microsoft Edge was found for headless PDF export.")


def render_inline(text: str) -> str:
    # Preserve inline code spans first using placeholders
    code_spans: list[str] = []

    def _stash_code(m: re.Match[str]) -> str:
        code_spans.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(code_spans) - 1}\x00"

    s = re.sub(r"`([^`]+)`", _stash_code, text)

    # Render inline LaTeX math spans cleanly into typographic HTML math
    math_spans: list[str] = []

    def _stash_math(m: re.Match[str]) -> str:
        expr = m.group(1)
        expr_html = _latex_to_html(expr)
        math_spans.append(f'<span class="math">{expr_html}</span>')
        return f"\x00MATH{len(math_spans) - 1}\x00"

    s = re.sub(r"(?<!\\)\$([^$]+)\$", _stash_math, s)

    # Escape remaining HTML
    s = html.escape(s)

    # Markdown links [label](url)
    def _link(m: re.Match[str]) -> str:
        label, url = m.group(1), m.group(2)
        return f'<a href="{url}">{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link, s)

    # Bare URLs (avoid double-linking inside href="...")
    s = re.sub(
        r'(?<!href=")(https?://[^\s<)]+)',
        lambda m: f'<a href="{m.group(1)}">{m.group(1)}</a>',
        s,
    )

    # Bold & Italic
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", s)

    # Superscripts like ^1, ^2
    s = re.sub(r"\^(\d+)", r"<sup>\1</sup>", s)

    # Restore math & code spans
    for i, mh in enumerate(math_spans):
        s = s.replace(f"\x00MATH{i}\x00", mh)
    for i, ch in enumerate(code_spans):
        s = s.replace(f"\x00CODE{i}\x00", ch)
    return s


def _latex_to_html(expr: str) -> str:
    # Handle known formulas in our manuscript cleanly
    mapping = {
        r"d": "<i>d</i>",
        r"r_{l,d} = T_{l,d} / \min_{l'} T_{l',d}": "<i>r</i><sub><i>l,d</i></sub> = <i>T</i><sub><i>l,d</i></sub> / min<sub><i>l</i>&prime;</sub> <i>T</i><sub><i>l</i>&prime;,<i>d</i></sub>",
        r"\text{GM}_l = (\prod_d r_{l,d})^{1/5}": "GM<sub><i>l</i></sub> = (&prod;<sub><i>d</i></sub> <i>r</i><sub><i>l,d</i></sub>)<sup>1/5</sup>",
        r"\max_d r_{l,d}": "max<sub><i>d</i></sub> <i>r</i><sub><i>l,d</i></sub>",
    }
    if expr.strip() in mapping:
        return mapping[expr.strip()]
    out = html.escape(expr)
    out = re.sub(r"\\text\{([^}]+)\}", r"\1", out)
    out = out.replace(r"\prod", "&prod;").replace(r"\min", "min").replace(r"\max", "max")
    out = re.sub(r"_\{([^}]+)\}", r"<sub>\1</sub>", out)
    out = re.sub(r"_([A-Za-z0-9])", r"<sub>\1</sub>", out)
    out = re.sub(r"\^\{([^}]+)\}", r"<sup>\1</sup>", out)
    out = re.sub(r"\^([A-Za-z0-9])", r"<sup>\1</sup>", out)
    return f"<i>{out}</i>"


def img_to_data_uri(md_path: Path, rel_img: str) -> str:
    img_path = (md_path.parent / rel_img).resolve()
    if not img_path.exists():
        raise FileNotFoundError(f"Embedded image not found: {img_path}")
    mime = "image/png" if img_path.suffix.lower() == ".png" else "image/svg+xml"
    b64 = base64.b64encode(img_path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def markdown_to_academic_html(md_path: Path, lang: str = "en", running_title: str = "") -> str:
    lines = md_path.read_text(encoding="utf-8").splitlines()
    out: list[str] = []
    i = 0
    fig_counter = 0
    in_references = False
    title_emitted = False

    def flush_meta_header(start_idx: int) -> tuple[str, int]:
        """Collect lines after H1 up to the first '---' separator into a styled title block."""
        meta_lines: list[str] = []
        j = start_idx
        while j < len(lines) and lines[j].strip() != "---":
            if lines[j].strip():
                meta_lines.append(lines[j].strip())
            j += 1
        if j < len(lines) and lines[j].strip() == "---":
            j += 1
        blocks = []
        for ml in meta_lines:
            if ml.startswith("> "):
                blocks.append(f'<div class="disclosure-box">{render_inline(ml[2:])}</div>')
            elif ml.startswith("- "):
                blocks.append(f'<div class="meta-bullet">{render_inline(ml[2:])}</div>')
            else:
                blocks.append(f'<div class="meta-line">{render_inline(ml)}</div>')
        return '<div class="title-meta">' + "\n".join(blocks) + "</div>", j

    while i < len(lines):
        raw = lines[i]
        stripped = raw.strip()

        if not stripped:
            i += 1
            continue

        if stripped == "---":
            out.append("<hr/>")
            i += 1
            continue

        # Headings
        m_h = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if m_h:
            lvl = len(m_h.group(1))
            text = m_h.group(2).strip()
            if lvl == 1 and not title_emitted:
                title_emitted = True
                out.append(f'<h1 class="paper-title">{render_inline(text)}</h1>')
                meta_html, i = flush_meta_header(i + 1)
                out.append(meta_html)
                continue
            if lvl == 2 and text.lower().startswith("references"):
                in_references = True
            elif lvl == 2:
                in_references = False
            cls = ' class="abstract-heading"' if text.lower() == "abstract" else ""
            out.append(f"<h{lvl}{cls}>{render_inline(text)}</h{lvl}>")
            i += 1
            continue

        # Image block ![alt](path)
        m_img = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", stripped)
        if m_img:
            fig_counter += 1
            alt, rel = m_img.group(1), m_img.group(2)
            uri = img_to_data_uri(md_path, rel)
            cap_prefix = f"Figure {fig_counter}." if lang == "en" else f"그림 {fig_counter}."
            out.append(
                f'<figure><img src="{uri}" alt="{html.escape(alt)}" />'
                f"<figcaption><strong>{cap_prefix}</strong> {html.escape(alt)}</figcaption></figure>"
            )
            i += 1
            continue

        # Blockquote
        if stripped.startswith("> "):
            bq_lines: list[str] = []
            while i < len(lines) and lines[i].strip().startswith("> "):
                bq_lines.append(lines[i].strip()[2:])
                i += 1
            out.append(f'<blockquote class="callout">{render_inline(" ".join(bq_lines))}</blockquote>')
            continue

        # GFM Table
        if stripped.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|$", lines[i + 1].strip()):
            header_cells = [c.strip() for c in stripped.strip("|").split("|")]
            align_cells = [c.strip() for c in lines[i + 1].strip().strip("|").split("|")]
            aligns = []
            for a in align_cells:
                if a.startswith(":") and a.endswith(":"):
                    aligns.append("center")
                elif a.endswith(":"):
                    aligns.append("right")
                else:
                    aligns.append("left")
            i += 2
            rows: list[list[str]] = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            ncols = len(header_cells)
            tbl_cls = "wide-table" if ncols >= 9 else ("med-table" if ncols >= 6 else "std-table")
            ths = "".join(
                f'<th style="text-align:{aligns[c] if c < len(aligns) else "left"}">{render_inline(header_cells[c])}</th>'
                for c in range(ncols)
            )
            trs = []
            for r in rows:
                tds = "".join(
                    f'<td style="text-align:{aligns[c] if c < len(aligns) else "left"}">{render_inline(r[c] if c < len(r) else "")}</td>'
                    for c in range(ncols)
                )
                trs.append(f"<tr>{tds}</tr>")
            out.append(f'<table class="{tbl_cls}"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table>')
            continue

        # Unordered list (- or *)
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < len(lines) and (re.match(r"^[-*]\s+", lines[i].strip()) or (lines[i].startswith("  ") and items)):
                cur = lines[i].strip()
                if re.match(r"^[-*]\s+", cur):
                    items.append(re.sub(r"^[-*]\s+", "", cur))
                else:
                    items[-1] += " " + cur
                i += 1
            if in_references:
                lis = "".join(f'<li class="ref-item">{render_inline(it)}</li>' for it in items)
                out.append(f'<ul class="references-list">{lis}</ul>')
            else:
                lis = "".join(f"<li>{render_inline(it)}</li>" for it in items)
                out.append(f"<ul>{lis}</ul>")
            continue

        # Ordered list (1. 2. ...)
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < len(lines) and (re.match(r"^\d+\.\s+", lines[i].strip()) or (lines[i].startswith("  ") and items)):
                cur = lines[i].strip()
                if re.match(r"^\d+\.\s+", cur):
                    items.append(re.sub(r"^\d+\.\s+", "", cur))
                else:
                    items[-1] += " " + cur
                i += 1
            lis = "".join(f"<li>{render_inline(it)}</li>" for it in items)
            out.append(f"<ol>{lis}</ol>")
            continue

        # Paragraph
        p_lines: list[str] = []
        while i < len(lines):
            cur = lines[i].strip()
            if not cur or cur == "---" or cur.startswith("#") or cur.startswith("|") or cur.startswith("> ") or re.match(r"^[-*]\s+", cur) or re.match(r"^\d+\.\s+", cur) or re.match(r"^!\[", cur):
                break
            p_lines.append(cur)
            i += 1
        out.append(f"<p>{render_inline(' '.join(p_lines))}</p>")

    font_body = (
        '"Georgia", "Times New Roman", "Malgun Gothic", serif'
        if lang == "en"
        else '"Malgun Gothic", "Apple SD Gothic Neo", "Segoe UI", sans-serif'
    )
    font_size = "9.5pt" if lang == "en" else "9.3pt"
    line_height = "1.43" if lang == "en" else "1.55"
    html_doc = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="utf-8" />
<title>{html.escape(running_title)}</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 18mm 15mm 19mm 15mm;
    @top-left {{
      content: "{html.escape(running_title)}";
      font-family: "Segoe UI", "Malgun Gothic", sans-serif;
      font-size: 7.5pt;
      color: #6B7280;
    }}
    @bottom-center {{
      content: counter(page) " / " counter(pages);
      font-family: "Segoe UI", "Malgun Gothic", sans-serif;
      font-size: 8pt;
      color: #4B5563;
    }}
  }}
  @page :first {{
    @top-left {{ content: none; }}
  }}
  * {{ box-sizing: border-box; }}
  body {{
    font-family: {font_body};
    font-size: {font_size};
    line-height: {line_height};
    color: #111827;
    margin: 0;
    padding: 0;
    text-align: {"justify" if lang == "en" else "left"};
    hyphens: auto;
  }}
  h1.paper-title {{
    font-family: "Segoe UI", "Malgun Gothic", Arial, sans-serif;
    font-size: 16.5pt;
    line-height: 1.24;
    font-weight: 800;
    text-align: center;
    color: #0F172A;
    margin: 0 0 10pt 0;
    letter-spacing: -0.2pt;
  }}
  .title-meta {{
    text-align: center;
    font-family: "Segoe UI", "Malgun Gothic", sans-serif;
    font-size: 8.6pt;
    line-height: 1.45;
    color: #374151;
    border-top: 1.2pt solid #1E293B;
    border-bottom: 1.2pt solid #CBD5E1;
    padding: 8pt 10pt;
    margin-bottom: 12pt;
  }}
  .title-meta .meta-line {{ margin: 2pt 0; }}
  .title-meta .meta-bullet {{ margin: 1.5pt 0; }}
  .disclosure-box, blockquote.callout {{
    text-align: left;
    background: #F8FAFC;
    border-left: 3pt solid #6D28D9;
    padding: 7pt 10pt;
    margin: 8pt 0 10pt 0;
    font-family: "Segoe UI", "Malgun Gothic", sans-serif;
    font-size: 8.5pt;
    color: #1F2937;
    break-inside: avoid;
  }}
  h2 {{
    font-family: "Segoe UI", "Malgun Gothic", Arial, sans-serif;
    font-size: 12pt;
    font-weight: 700;
    color: #0F172A;
    border-bottom: 0.8pt solid #CBD5E1;
    padding-bottom: 2.5pt;
    margin: 14pt 0 6pt 0;
    break-after: avoid;
  }}
  h2.abstract-heading {{
    text-align: center;
    border-bottom: none;
    text-transform: uppercase;
    font-size: 10.2pt;
    letter-spacing: 0.8pt;
    margin-top: 4pt;
  }}
  h3 {{
    font-family: "Segoe UI", "Malgun Gothic", Arial, sans-serif;
    font-size: 10.2pt;
    font-weight: 700;
    color: #1E293B;
    margin: 10pt 0 4pt 0;
    break-after: avoid;
  }}
  p {{ margin: 0 0 6.5pt 0; orphans: 3; widows: 3; }}
  ul, ol {{ margin: 4pt 0 7pt 0; padding-left: 16pt; }}
  li {{ margin-bottom: 3pt; }}
  hr {{ border: none; border-top: 0.6pt solid #E2E8F0; margin: 10pt 0; }}
  code {{
    font-family: "Consolas", "Cascadia Mono", monospace;
    font-size: 0.86em;
    background: #F1F5F9;
    padding: 0.6pt 2.5pt;
    border-radius: 2pt;
    color: #0F172A;
  }}
  a {{ color: #2563EB; text-decoration: none; word-break: break-word; }}
  .math {{ font-family: "Cambria Math", "Times New Roman", serif; white-space: nowrap; }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 8pt 0 10pt 0;
    font-family: "Segoe UI", "Malgun Gothic", Arial, sans-serif;
    break-inside: avoid;
  }}
  table.std-table {{ font-size: 8.2pt; }}
  table.med-table {{ font-size: 7.7pt; }}
  table.wide-table {{ font-size: 6.7pt; table-layout: auto; }}
  th, td {{
    border-top: 0.5pt solid #CBD5E1;
    border-bottom: 0.5pt solid #CBD5E1;
    padding: 3.2pt 3pt;
    vertical-align: top;
    line-height: 1.28;
  }}
  table.wide-table th, table.wide-table td {{ padding: 2.8pt 2.2pt; }}
  table.wide-table td:first-child, table.med-table td:first-child {{ white-space: nowrap; }}
  table.wide-table td:nth-child(2) {{ white-space: nowrap; }}
  thead th {{
    background: #F1F5F9;
    border-top: 1.2pt solid #1E293B;
    border-bottom: 1pt solid #475569;
    font-weight: 700;
    color: #0F172A;
  }}
  tbody tr:nth-child(even) {{ background: #FAFAFC; }}
  table code {{ background: transparent; padding: 0; font-size: 0.92em; }}
  figure {{
    margin: 10pt 0 11pt 0;
    text-align: center;
    break-inside: avoid;
  }}
  figure img {{
    max-width: 100%;
    max-height: 98mm;
    width: auto;
    height: auto;
    border: 0.5pt solid #E2E8F0;
    border-radius: 3pt;
  }}
  figcaption {{
    font-family: "Segoe UI", "Malgun Gothic", sans-serif;
    font-size: 8.2pt;
    color: #374151;
    margin-top: 4pt;
    text-align: center;
  }}
  ul.references-list {{
    list-style: none;
    padding-left: 0;
    font-size: 8.3pt;
    line-height: 1.42;
    text-align: left;
  }}
  li.ref-item {{
    padding-left: 18pt;
    text-indent: -18pt;
    margin-bottom: 4pt;
    break-inside: avoid;
  }}
</style>
</head>
<body>
{"".join(out)}
</body>
</html>
"""
    return html_doc


def render_pdf(md_path: Path, pdf_path: Path, lang: str, running_title: str) -> None:
    browser = find_browser()
    tmp_html = pdf_path.with_suffix(".print.html")
    tmp_html.write_text(markdown_to_academic_html(md_path, lang=lang, running_title=running_title), encoding="utf-8")
    try:
        cmd = [
            str(browser),
            "--headless=new",
            "--disable-gpu",
            "--allow-file-access-from-files",
            "--no-pdf-header-footer",
            f"--print-to-pdf={pdf_path}",
            tmp_html.as_uri(),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if res.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(f"PDF export failed ({res.returncode}): {res.stderr}")
        print(f"Built {pdf_path.relative_to(ROOT)} ({pdf_path.stat().st_size:,} bytes)")
    finally:
        tmp_html.unlink(missing_ok=True)


def main() -> int:
    render_pdf(
        PAPER_DIR / "manuscript_en.md",
        PAPER_DIR / "manuscript_en.pdf",
        lang="en",
        running_title="Co-Designing Programming Languages for Humans, AI Agents, and Machines (Zenodo Preprint, 2026)",
    )
    render_pdf(
        PAPER_DIR / "executive_summary_ko.md",
        PAPER_DIR / "executive_summary_ko.pdf",
        lang="ko",
        running_title="인간·AI 에이전트·기계를 위한 프로그래밍 언어 공동 설계 — 국문 요약본 (2026)",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
