"""Deterministic LaTeX + IEEE BibTeX -> Print HTML -> PDF renderer using headless Chrome."""

from __future__ import annotations

import base64
import datetime
import html
import re
import subprocess
from pathlib import Path
from typing import Any

REPORT_DIR = Path(__file__).resolve().parent
BUILD_DIR = REPORT_DIR / "build"
OUT_HTML = BUILD_DIR / "thesis1_report.html"
OUT_PDF = REPORT_DIR / "Thesis1_Final_Report.pdf"

CHROME_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]


def extract_braced(text: str, open_idx: int) -> tuple[str, int]:
    """Return (content_inside_braces, index_after_closing_brace) given index of '{'."""
    assert text[open_idx] == "{", f"Expected '{{' at {open_idx}"
    depth = 0
    i = open_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n and text[i + 1] in "{}":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i], i + 1
        i += 1
    raise ValueError(f"Unclosed brace starting at {open_idx}")


def clean_latex_accents(s: str) -> str:
    """Convert common LaTeX diacritics and protected braces to Unicode."""
    repls = {
        r'{\"O}': "Ö",
        r'{"O}': "Ö",
        r'{\"o}': "ö",
        r"{\'O}": "Ó",
        r"{\'o}": "ó",
        r"{\'a}": "á",
        r"{\'A}": "Á",
        r"{\'e}": "é",
        r"{\'E}": "É",
        r"{\'u}": "ú",
        r"{\'U}": "Ú",
        r"{\'i}": "í",
        r"{\'I}": "Í",
    }
    for k, v in repls.items():
        s = s.replace(k, v)
    s = re.sub(r"\\url\{([^}]*)\}", r"\1", s)
    # Remove outer grouping braces like {AI} or {ConvNet}
    while re.search(r"\{([^{}]+)\}", s):
        s = re.sub(r"\{([^{}]+)\}", r"\1", s)
    s = s.replace("---", "&mdash;").replace("--", "&ndash;")
    s = s.replace(r"\_", "_").replace(r"\%", "%").replace(r"\&", "&amp;")
    return s.strip()


def parse_bib(bib_path: Path) -> dict[str, dict[str, str]]:
    """Parse entries from references.bib into normalized dictionaries."""
    raw = bib_path.read_text(encoding="utf-8")
    entries: dict[str, dict[str, str]] = {}
    idx = 0
    while idx < len(raw):
        m = re.search(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", raw[idx:])
        if not m:
            break
        etype = m.group(1).lower()
        key = m.group(2).strip()
        brace_pos = raw.find("{", idx + m.start())
        body, next_idx = extract_braced(raw, brace_pos)
        idx = next_idx

        # Parse fields inside body after the first comma
        first_comma = body.find(",")
        fbody = body[first_comma + 1 :] if first_comma != -1 else ""
        fields: dict[str, str] = {"_type": etype}
        p = 0
        while p < len(fbody):
            fm = re.match(r"[\s,]*(\w+)\s*=\s*", fbody[p:])
            if not fm:
                break
            fname = fm.group(1).lower()
            p += fm.end()
            if p < len(fbody) and fbody[p] == "{":
                val, p = extract_braced(fbody, p)
            elif p < len(fbody) and fbody[p] == '"':
                endq = fbody.find('"', p + 1)
                val = fbody[p + 1 : endq]
                p = endq + 1
            else:
                endm = re.search(r"[,}]", fbody[p:])
                endpos = p + endm.start() if endm else len(fbody)
                val = fbody[p:endpos].strip()
                p = endpos
            fields[fname] = " ".join(val.split())
        entries[key] = fields
    return entries


def format_ieee_authors(raw_authors: str) -> str:
    """Format 'First Last and First2 M. Last2' into IEEE style 'F. Last and F. M. Last2'."""
    parts = [p.strip() for p in re.split(r"\s+and\s+", raw_authors) if p.strip()]
    formatted: list[str] = []
    for person in parts:
        person_clean = clean_latex_accents(person)
        if person_clean in ("ISO/IEC",):
            formatted.append(person_clean)
            continue
        if "," in person_clean:
            last, firsts = [x.strip() for x in person_clean.split(",", 1)]
            tokens = firsts.split() + [last]
        else:
            tokens = person_clean.split()
        if len(tokens) == 1:
            formatted.append(tokens[0])
            continue
        initials = []
        for t in tokens[:-1]:
            if len(t) == 2 and t.endswith("."):
                initials.append(t)
            elif "-" in t:
                initials.append("-".join(seg[0] + "." for seg in t.split("-") if seg))
            else:
                initials.append(t[0] + ".")
        formatted.append(" ".join(initials) + " " + tokens[-1])

    if not formatted:
        return ""
    if len(formatted) == 1:
        return formatted[0]
    if len(formatted) == 2:
        return f"{formatted[0]} and {formatted[1]}"
    return ", ".join(formatted[:-1]) + f", and {formatted[-1]}"


def format_ieee_reference(num: int, entry: dict[str, str]) -> str:
    """Format a BibTeX dict as an IEEE citation list item HTML."""
    authors = format_ieee_authors(entry.get("author", ""))
    title = clean_latex_accents(entry.get("title", ""))
    year = clean_latex_accents(entry.get("year", ""))
    etype = entry.get("_type", "misc")

    pieces = []
    if authors:
        pieces.append(f"{authors},")
    if title:
        pieces.append(f"&ldquo;{title},&rdquo;")

    if etype == "article":
        journal = clean_latex_accents(entry.get("journal", ""))
        if journal:
            pieces.append(f"<em>{journal}</em>,")
        if entry.get("volume"):
            pieces.append(f"vol.~{clean_latex_accents(entry['volume'])},")
        if entry.get("number"):
            pieces.append(f"no.~{clean_latex_accents(entry['number'])},")
        if entry.get("pages"):
            pp_word = "p." if "-" not in entry["pages"] else "pp."
            pieces.append(f"{pp_word}~{clean_latex_accents(entry['pages'])},")
        if year:
            pieces.append(f"{year}.")
    elif etype == "inproceedings":
        bt = clean_latex_accents(entry.get("booktitle", ""))
        if bt:
            pieces.append(f"in <em>{bt}</em>,")
        if entry.get("pages"):
            pieces.append(f"pp.~{clean_latex_accents(entry['pages'])},")
        if year:
            pieces.append(f"{year}.")
    elif etype == "techreport":
        inst = clean_latex_accents(entry.get("institution", ""))
        rnum = clean_latex_accents(entry.get("number", ""))
        if inst:
            pieces.append(f"{inst},")
        if rnum:
            pieces.append(f"Tech. Rep. {rnum},")
        if year:
            pieces.append(f"{year}.")
    elif etype == "standard":
        org = clean_latex_accents(entry.get("organization", ""))
        snum = clean_latex_accents(entry.get("number", ""))
        if org:
            pieces.append(f"{org},")
        if snum:
            pieces.append(f"Standard {snum},")
        if year:
            pieces.append(f"{year}.")
    else:
        hp = clean_latex_accents(entry.get("howpublished", ""))
        note = clean_latex_accents(entry.get("note", ""))
        if hp:
            pieces.append(f"{hp},")
        if year:
            pieces.append(f"{year}.")
        if note:
            pieces.append(f"{note}.")

    if entry.get("doi"):
        doi_clean = html.escape(entry["doi"])
        pieces.append(f"doi: {doi_clean}.")

    text = " ".join(pieces).replace("~", "&nbsp;")
    return f'<li id="ref-{num}"><span class="ref-num">[{num}]</span><span class="ref-body">{text}</span></li>'


def convert_math(expr: str) -> str:
    """Convert inline/display TeX math expression into clean serif HTML math."""
    m = expr.strip()
    m = m.replace(r"\%", "%")
    # First resolve \mathrm and \mathbb and \bar cleanly (repeating for nested cases)
    while re.search(r"\\(?:mathrm|mathbb)\{", m):
        m = re.sub(r"\\(?:mathrm|mathbb)\{([^{}]*)\}", r"\1", m)
    m = re.sub(r"\\bar\{([^{}]*)\}", r'<span style="text-decoration:overline;">\1</span>', m)
    m = re.sub(r"\_\{([^{}]*)\}", r"<sub>\1</sub>", m)
    m = re.sub(r"\^\{([^{}]*)\}", r"<sup>\1</sup>", m)
    m = re.sub(r"\_([A-Za-z0-9])", r"<sub>\1</sub>", m)
    m = re.sub(r"\^([A-Za-z0-9*])", r"<sup>\1</sup>", m)
    m = m.replace(r"\ge", "&ge;").replace(r"\le", "&le;")
    m = m.replace(r"\times", "&times;").replace(r"\rightarrow", "&rarr;")
    m = m.replace(r"\cdot", "&middot;").replace(r"\odot", "&odot;")
    m = m.replace(r"\in", "&isin;").replace(r"\sum", "&Sigma;")
    m = m.replace(r"\nabla", "&nabla;").replace(r"\Delta", "&Delta;")
    m = m.replace(r"\mu", "&mu;").replace(r"\sigma", "&sigma;")
    m = m.replace(r"\gamma", "&gamma;").replace(r"\epsilon", "&epsilon;")
    # Handle \frac{num}{den} reliably with balanced-brace extraction
    while r"\frac{" in m:
        fpos = m.find(r"\frac{")
        num_str, after_num = extract_braced(m, fpos + len(r"\frac"))
        if after_num < len(m) and m[after_num] == "{":
            den_str, after_den = extract_braced(m, after_num)
            m = (
                m[:fpos]
                + f'<span class="frac"><span class="num">{num_str}</span><span class="den">{den_str}</span></span>'
                + m[after_den:]
            )
        else:
            break
    return f'<span class="math">{m}</span>'


def replace_macro_with_arg(text: str, macro: str, wrapper_fn) -> str:
    r"""Replace all occurrences of \macro{...} handling nested braces."""
    token = "\\" + macro + "{"
    out = []
    i = 0
    while i < len(text):
        pos = text.find(token, i)
        if pos == -1:
            out.append(text[i:])
            break
        out.append(text[i:pos])
        brace_start = pos + len("\\" + macro)
        inner, end_pos = extract_braced(text, brace_start)
        out.append(wrapper_fn(inner))
        i = end_pos
    return "".join(out)


def convert_inline(text: str, cite_map: dict[str, int], cite_order: list[str], label_map: dict[str, str]) -> str:
    """Convert inline LaTeX text to HTML, registering citations in appearance order."""
    # Extract \begin{equation}...\end{equation} and $...$ math FIRST so \% inside math doesn't collide with placeholders
    math_slots: list[str] = []

    def _stash_eq(m: re.Match[str]) -> str:
        eq_html = f'<div class="eq-row"><div class="eq-body">{convert_math(m.group(1))}</div><div class="eq-num">(1)</div></div>'
        math_slots.append(eq_html)
        return f"@@MATH{len(math_slots)-1}@@"

    text = re.sub(r"\\begin\{equation\}(.*?)\\end\{equation\}", _stash_eq, text, flags=re.DOTALL)

    def _stash_math(m: re.Match[str]) -> str:
        math_slots.append(convert_math(m.group(1)))
        return f"@@MATH{len(math_slots)-1}@@"

    text = re.sub(r"\$([^$]+)\$", _stash_math, text)

    # Protect escaped %, _, &, # in non-math prose
    text = text.replace(r"\%", "__PCT__").replace(r"\_", "__UND__").replace(r"\&", "__AMP__").replace(r"\#", "#")
    text = text.replace(r'{\"O}', "Ö").replace(r'{"O}', "Ö").replace(r"{\'O}", "Ó")
    text = text.replace("``", "&ldquo;").replace("''", "&rdquo;")
    text = re.sub(r"`([^']+)'", r"&lsquo;\1&rsquo;", text)
    text = text.replace("---", "&mdash;").replace("--", "&ndash;")
    text = text.replace(r"\ ", " ").replace("~", "&nbsp;")

    # Handle \textsuperscript{...} before formatting
    text = replace_macro_with_arg(text, "textsuperscript", lambda a: f"<sup>{a}</sup>")

    # Handle \cite{k1,k2}
    def handle_cite(keys_str: str) -> str:
        nums = []
        for k in keys_str.split(","):
            k = k.strip()
            if k not in cite_map:
                cite_order.append(k)
                cite_map[k] = len(cite_order)
            nums.append(f"[{cite_map[k]}]")
        return ", ".join(nums)

    text = replace_macro_with_arg(text, "cite", handle_cite)

    # Handle \ref{lbl}
    def handle_ref(lbl: str) -> str:
        return label_map.get(lbl.strip(), "?")

    text = replace_macro_with_arg(text, "ref", handle_ref)

    # Format macros recursively
    def conv_nested(s: str) -> str:
        s = replace_macro_with_arg(s, "texttt", lambda a: f"<code>{conv_nested(a)}</code>")
        s = replace_macro_with_arg(s, "textbf", lambda a: f"<strong>{conv_nested(a)}</strong>")
        s = replace_macro_with_arg(s, "emph", lambda a: f"<em>{conv_nested(a)}</em>")
        s = replace_macro_with_arg(s, "textcolor", lambda a: a)  # shouldn't appear outside TikZ
        return s

    text = conv_nested(text)

    # Collapse multiple spaces and restore entities
    text = re.sub(r"\s+", " ", text)
    text = text.replace("&nbsp; ", "&nbsp;")
    # Escape stray < and > outside tags? Wait: we already generated <code>, <strong>, <em>, <sup>, @@MATH@@
    # Restore placeholders
    for idx, mhtml in enumerate(math_slots):
        text = text.replace(f"@@MATH{idx}@@", mhtml)

    text = text.replace("__PCT__", "%").replace("__UND__", "_").replace("__AMP__", "&amp;")
    # Fix stray ' ]' or spaces before punctuation caused by `~`
    text = text.replace(" ,", ",").replace(" .", ".")
    return text.strip()


def svg_figure_1() -> str:
    """Crisp print-friendly vector SVG for Figure 1: System Architecture Flowchart."""
    return """
    <svg viewBox="0 0 1080 510" class="diag-svg" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <marker id="pArrowB" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4ed8"/></marker>
        <marker id="pArrowR" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#b91c1c"/></marker>
        <marker id="pArrowG" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#15803d"/></marker>
        <marker id="pArrowO" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#b45309"/></marker>
      </defs>
      <!-- Three Zone Frames -->
      <rect x="8" y="10" width="256" height="394" rx="8" fill="#f8fafc" stroke="#64748b" stroke-dasharray="5 4" stroke-width="1.2"/>
      <text x="20" y="30" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#1d4ed8">1. INPUT GOVERNANCE ZONE</text>

      <rect x="280" y="10" width="490" height="394" rx="8" fill="#f8fafc" stroke="#64748b" stroke-dasharray="5 4" stroke-width="1.2"/>
      <text x="292" y="30" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f766e">2. MODEL &amp; EXPLAINABILITY ZONE</text>

      <rect x="786" y="10" width="286" height="394" rx="8" fill="#f8fafc" stroke="#64748b" stroke-dasharray="5 4" stroke-width="1.2"/>
      <text x="798" y="30" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#15803d">3. OUTPUT &amp; CLINICAL ZONE</text>

      <!-- Connectors -->
      <line x1="136" y1="130" x2="136" y2="168" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#pArrowB)"/>
      <line x1="136" y1="274" x2="136" y2="318" stroke="#b91c1c" stroke-width="1.8" marker-end="url(#pArrowR)"/>
      <rect x="142" y="286" width="54" height="15" fill="#f8fafc"/>
      <text x="145" y="298" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#b91c1c">Fail Gate</text>

      <path d="M 248 221 L 294 221 L 294 102 L 314 102" fill="none" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#pArrowB)"/>
      <text x="255" y="213" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#15803d">Pass</text>

      <line x1="518" y1="102" x2="554" y2="102" stroke="#b91c1c" stroke-width="1.8" marker-end="url(#pArrowR)"/>
      <text x="515" y="92" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#b91c1c">Tamper</text>

      <line x1="416" y1="152" x2="416" y2="188" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#pArrowB)"/>
      <text x="424" y="175" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#15803d">8/8 Signed</text>

      <line x1="518" y1="236" x2="554" y2="236" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#pArrowB)"/>
      <line x1="654" y1="280" x2="654" y2="316" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#pArrowB)"/>

      <path d="M 754 352 L 774 352 L 774 106 L 802 106" fill="none" stroke="#1d4ed8" stroke-width="1.8" marker-end="url(#pArrowB)"/>

      <line x1="924" y1="156" x2="924" y2="192" stroke="#15803d" stroke-width="2" marker-end="url(#pArrowG)"/>
      <text x="932" y="178" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#15803d">&ge;75% &amp; Clean</text>

      <path d="M 1044 106 L 1062 106 L 1062 352 L 1046 352" fill="none" stroke="#b45309" stroke-width="1.8" marker-end="url(#pArrowO)"/>
      <text x="1056" y="232" transform="rotate(-90 1056 232)" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#b45309" style="background:#f8fafc;">&lt;75% / Flag</text>

      <line x1="136" y1="404" x2="136" y2="424" stroke="#64748b" stroke-width="1.4" stroke-dasharray="4 3"/>
      <line x1="525" y1="404" x2="525" y2="424" stroke="#64748b" stroke-width="1.4" stroke-dasharray="4 3"/>
      <line x1="929" y1="404" x2="929" y2="424" stroke="#64748b" stroke-width="1.4" stroke-dasharray="4 3"/>

      <!-- Zone 1 Nodes -->
      <rect x="24" y="46" width="224" height="84" rx="7" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/>
      <text x="136" y="66" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">Farm Photo Upload</text>
      <text x="136" y="83" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">EXIF, SHA-256, Farm &amp; Animal ID</text>
      <text x="136" y="99" text-anchor="middle" font-family="Courier New, monospace" font-size="10.5" fill="#334155">metadata_logger.py</text>
      <text x="136" y="117" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#1d4ed8">NIST MAP 2.3 | ISO A.7.2</text>

      <rect x="24" y="168" width="224" height="106" rx="7" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/>
      <text x="136" y="188" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">D1 Quality &amp; Vision LLM Gate</text>
      <text x="136" y="206" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">&ge;224px, Blur &ge;100, Light 30–230</text>
      <text x="136" y="223" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Cow / Nose / Hoof / Person check</text>
      <text x="136" y="240" text-anchor="middle" font-family="Courier New, monospace" font-size="10" fill="#334155">quality_check.py + llm_detector</text>
      <text x="136" y="259" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#1d4ed8">MEASURE 2.7 | ISO A.6.2.4</text>

      <rect x="24" y="318" width="224" height="68" rx="7" fill="#fef2f2" stroke="#b91c1c" stroke-width="1.5"/>
      <text x="136" y="340" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#b91c1c">Blocked: Safe Retake Prompt</text>
      <text x="136" y="357" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">No CNN disease prediction run</text>
      <text x="136" y="373" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Logged as fail-safe rejection</text>

      <!-- Zone 2 Nodes -->
      <rect x="314" y="48" width="204" height="104" rx="7" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/>
      <text x="416" y="68" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">M4 Crypto &amp; DVC Boot Gate</text>
      <text x="416" y="86" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Ed25519 + SHA-256 (8/8 weights)</text>
      <text x="416" y="103" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">DVC .pth.dvc MD5 &amp; Lineage</text>
      <text x="416" y="120" text-anchor="middle" font-family="Courier New, monospace" font-size="10" fill="#334155">edge_m4.py + dvc_manager</text>
      <text x="416" y="139" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#0f766e">MANAGE 2.4 | ISO A.8.4</text>

      <rect x="554" y="54" width="200" height="92" rx="7" fill="#fef2f2" stroke="#b91c1c" stroke-width="1.5"/>
      <text x="654" y="76" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#b91c1c">HTTP 403 Fail-Closed</text>
      <text x="654" y="94" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Weight SHA / Sig mismatch</text>
      <text x="654" y="111" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Predictions strictly blocked</text>
      <text x="654" y="128" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Tamper Demo verified</text>

      <rect x="314" y="188" width="204" height="96" rx="7" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/>
      <text x="416" y="208" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">4-Model CNN Ensemble</text>
      <text x="416" y="226" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">EfficientNetV2-S &bull; ConvNeXt</text>
      <text x="416" y="243" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">DenseNet-121 &bull; ResNet-18</text>
      <text x="416" y="260" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Dataset v1 (FP32 / INT8 Edge)</text>
      <text x="416" y="275" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#0f766e">MEASURE 2.5 | ISO A.6.2.3</text>

      <rect x="554" y="188" width="200" height="92" rx="7" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/>
      <text x="654" y="208" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">LBFGS Temp Calibration</text>
      <text x="654" y="227" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Logits / T (ECE &amp; NLL drop)</text>
      <text x="654" y="245" text-anchor="middle" font-family="Courier New, monospace" font-size="10.5" fill="#334155">calibration.py</text>
      <text x="654" y="266" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#0f766e">MEASURE 2.9 | ISO A.6.2.5</text>

      <rect x="554" y="316" width="200" height="72" rx="7" fill="#ffffff" stroke="#1e293b" stroke-width="1.5"/>
      <text x="654" y="336" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">M1 Grad-CAM + GrabCut</text>
      <text x="654" y="354" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Foreground vs. bg focus check</text>
      <text x="654" y="372" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Flags background shortcuts</text>

      <!-- Zone 3 Nodes -->
      <rect x="802" y="54" width="242" height="102" rx="7" fill="#fffbeb" stroke="#b45309" stroke-width="1.6"/>
      <text x="923" y="76" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">75% Safety &amp; Consensus Gate</text>
      <text x="923" y="95" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Calibrated prob &ge; 75%, &ge; 3/4 agree,</text>
      <text x="923" y="112" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">and clean M1 lesion focus</text>
      <text x="923" y="138" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#b45309">GOVERN 1.3 | ISO A.9.3 HITL</text>

      <rect x="802" y="192" width="242" height="92" rx="7" fill="#f0fdf4" stroke="#15803d" stroke-width="1.6"/>
      <text x="923" y="213" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">Deterministic Triage &amp; PDF</text>
      <text x="923" y="231" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">FMD/LSD/Mastitis rules + Rx guard</text>
      <text x="923" y="248" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Withdrawal warning + OP-... key</text>
      <text x="923" y="270" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#15803d">MANAGE 4.1 | ISO Clause 8.4</text>

      <rect x="802" y="316" width="242" height="72" rx="7" fill="#fffbeb" stroke="#b45309" stroke-width="1.6"/>
      <text x="923" y="337" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f172a">CAIO &amp; Vet HITL Queue</text>
      <text x="923" y="355" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Stacked review + override reason</text>
      <text x="923" y="373" text-anchor="middle" font-family="Courier New, monospace" font-size="10" fill="#334155">Saved in hitl_decisions.jsonl</text>

      <!-- Bottom Audit Bar -->
      <rect x="8" y="424" width="1064" height="76" rx="8" fill="#ffffff" stroke="#1d4ed8" stroke-width="1.8"/>
      <text x="540" y="446" text-anchor="middle" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#1d4ed8">CROSS-CUTTING TRACEABILITY, PROVENANCE &amp; SIGNED AUDIT LAYER (ALL STAGES)</text>
      <text x="540" y="467" text-anchor="middle" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">
        Logs: inference_audit.jsonl &bull; triage_audit.jsonl &bull; m1_audit.jsonl &bull; hitl_decisions.jsonl &bull; model_lineage.json &bull; Ed25519 PubKey: 1a5005718e8ec911
      </text>
      <text x="540" y="486" text-anchor="middle" font-family="Arial, sans-serif" font-size="10" fill="#334155">
        NIST AI RMF 1.0: GOVERN 1.1–1.7, MAP 2.2–5.1, MEASURE 2.5–3.2, MANAGE 2.4–4.3 &bull; ISO/IEC 42001:2023: Clauses 6.1, 8.2–8.4, 9.1, 10.1 &amp; Annex A.6–A.9
      </text>
    </svg>
    """


def svg_figure_2() -> str:
    """Crisp print-friendly vector SVG for Figure 2: Model Architecture + Input/Model/Output Governance."""
    return """
    <svg viewBox="0 0 1080 390" class="diag-svg" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <marker id="mArrow2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="#1d4ed8"/></marker>
        <marker id="mBi" viewBox="0 0 10 10" refX="5" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse"><circle cx="5" cy="5" r="3" fill="#475569"/></marker>
      </defs>

      <!-- Top Row -->
      <rect x="8" y="14" width="278" height="196" rx="8" fill="#ffffff" stroke="#1e293b" stroke-width="1.6"/>
      <text x="22" y="36" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#1d4ed8">INPUT PIPELINE</text>
      <text x="22" y="59" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">1. Raw Farm Photo (EXIF + SHA-256)</text>
      <text x="22" y="79" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">2. Resize 224&times;224 + ImageNet Norm</text>
      <text x="22" y="99" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">3. Tensor Shape: <tspan font-family="Courier New, monospace">[1, 3, 224, 224]</tspan></text>
      <rect x="20" y="118" width="254" height="76" rx="6" fill="#f0fdf4" stroke="#86efac"/>
      <text x="30" y="138" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#15803d">Pre-Checks (Before CNN):</text>
      <text x="30" y="157" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">&bull; Resolution &ge; 224&times;224, Blur &ge; 100</text>
      <text x="30" y="176" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">&bull; Light 30–230, Vision LLM Cow = True</text>

      <line x1="286" y1="112" x2="318" y2="112" stroke="#1d4ed8" stroke-width="2.2" marker-end="url(#mArrow2)"/>

      <rect x="320" y="14" width="440" height="196" rx="8" fill="#ffffff" stroke="#0f766e" stroke-width="1.6"/>
      <text x="336" y="36" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f766e">CNN BACKBONE &amp; HOOKS (FP32 / INT8 EDGE)</text>
      <text x="336" y="60" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a"><tspan font-weight="700">Stem &amp; Conv Stages:</tspan> MBConv / ConvNeXt / Dense / Residual</text>
      <text x="336" y="81" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a"><tspan font-weight="700">Grad-CAM Hook:</tspan> Final spatial conv layer + GrabCut mask</text>
      <text x="336" y="102" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a"><tspan font-weight="700">GAP + Linear Head:</tspan> Maps feature map to 4 raw logits z &isin; R&#x2074;</text>
      <rect x="334" y="122" width="412" height="72" rx="6" fill="#f0fdfa" stroke="#5eead4"/>
      <text x="344" y="143" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#0f766e">Boot &amp; Supply-Chain Integrity:</text>
      <text x="344" y="162" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">&bull; Ed25519 + SHA-256 + DVC .pth.dvc MD5 verified at boot</text>
      <text x="344" y="180" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">&bull; Any tampered byte triggers fail-closed HTTP 403 blocking</text>

      <line x1="760" y1="112" x2="792" y2="112" stroke="#1d4ed8" stroke-width="2.2" marker-end="url(#mArrow2)"/>

      <rect x="794" y="14" width="278" height="196" rx="8" fill="#ffffff" stroke="#15803d" stroke-width="1.6"/>
      <text x="810" y="36" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#15803d">CALIBRATION &amp; OUTPUT</text>
      <text x="810" y="60" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a"><tspan font-weight="700">4. Temp Scaling:</tspan> p = Softmax(z / T)</text>
      <text x="810" y="81" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a"><tspan font-weight="700">5. Classes:</tspan> FMD, Healthy, LSD, Mastitis</text>
      <text x="810" y="102" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a"><tspan font-weight="700">6. Routing Gate (&ge;75%):</tspan></text>
      <rect x="808" y="118" width="250" height="76" rx="6" fill="#fffbeb" stroke="#fcd34d"/>
      <text x="818" y="139" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#15803d">&ge;75% + Agree + Clean M1:</text>
      <text x="818" y="157" font-family="Arial, sans-serif" font-size="10.5" fill="#334155">Deterministic Triage + Signed PDF</text>
      <text x="818" y="177" font-family="Arial, sans-serif" font-size="10.5" font-weight="700" fill="#b45309">&lt;75% / Shortcut &rarr; Vet HITL Queue</text>

      <!-- Vertical Governance Links -->
      <line x1="147" y1="210" x2="147" y2="238" stroke="#475569" stroke-width="1.5" stroke-dasharray="4 3" marker-start="url(#mBi)" marker-end="url(#mBi)"/>
      <line x1="540" y1="210" x2="540" y2="238" stroke="#475569" stroke-width="1.5" stroke-dasharray="4 3" marker-start="url(#mBi)" marker-end="url(#mBi)"/>
      <line x1="933" y1="210" x2="933" y2="238" stroke="#475569" stroke-width="1.5" stroke-dasharray="4 3" marker-start="url(#mBi)" marker-end="url(#mBi)"/>

      <!-- Bottom Row: 3 Governance Canopies -->
      <rect x="8" y="238" width="278" height="142" rx="8" fill="#eff6ff" stroke="#1d4ed8" stroke-width="1.5"/>
      <text x="22" y="260" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#1d4ed8">INPUT GOVERNANCE</text>
      <text x="22" y="282" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; D1 Quality Gate (Blur / Size / Light)</text>
      <text x="22" y="301" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; Vision LLM Cow &amp; Part Filter</text>
      <text x="22" y="320" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; EXIF + Image SHA-256 Digest</text>
      <text x="22" y="339" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; Dataset v1 Split Audit (850 / 214)</text>
      <text x="22" y="364" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#1e3a8a">NIST MAP 2.3, MEASURE 2.7 | ISO A.6.2.4</text>

      <rect x="320" y="238" width="440" height="142" rx="8" fill="#f0fdfa" stroke="#0f766e" stroke-width="1.5"/>
      <text x="336" y="260" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#0f766e">MODEL GOVERNANCE</text>
      <text x="336" y="282" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; Ed25519 Boot Signing + HTTP 403 Tamper Blocking</text>
      <text x="336" y="301" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; DVC Pointer Lock (.pth.dvc MD5) &amp; Parent-Hash Lineage</text>
      <text x="336" y="320" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; M4 INT8 Subgroup Recall/F1 Parity Gate (PASS across 4 classes)</text>
      <text x="336" y="339" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; M1 Grad-CAM + GrabCut Background-Shortcut Escalation</text>
      <text x="336" y="364" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#115e59">NIST MEASURE 2.5/2.9, MANAGE 2.4 | ISO A.6.2.3, A.8.2, A.8.4</text>

      <rect x="794" y="238" width="278" height="142" rx="8" fill="#f0fdf4" stroke="#15803d" stroke-width="1.5"/>
      <text x="810" y="260" font-family="Arial, sans-serif" font-size="11.5" font-weight="700" fill="#15803d">OUTPUT GOVERNANCE</text>
      <text x="810" y="282" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; LBFGS Temperature Calibration</text>
      <text x="810" y="301" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; 75% Gate + Deterministic Vet Triage</text>
      <text x="810" y="320" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; First-Aid vs. Rx + Withdrawal Alert</text>
      <text x="810" y="339" font-family="Arial, sans-serif" font-size="10.5" fill="#0f172a">&bull; Signed OP-... Key, PDF &amp; HITL Log</text>
      <text x="810" y="364" font-family="Arial, sans-serif" font-size="10" font-weight="700" fill="#14532d">NIST GOVERN 1.3, MANAGE 4.1 | ISO Clause 8.4</text>
    </svg>
    """


def parse_tabularx(block: str, caption_num: int, cite_map: dict[str, int], cite_order: list[str], label_map: dict[str, str]) -> str:
    """Convert a LaTeX table + tabularx block to semantic HTML table."""
    cap_match = re.search(r"\\caption\{", block)
    caption_txt = ""
    if cap_match:
        cap_raw, _ = extract_braced(block, cap_match.end() - 1)
        caption_txt = convert_inline(cap_raw, cite_map, cite_order, label_map)

    m_tab = re.search(r"\\begin\{tabularx\}\{[^}]+\}\{([^}]+)\}(.*)\\end\{tabularx\}", block, re.DOTALL)
    if not m_tab:
        return ""
    colspec = m_tab.group(1)
    tbody = m_tab.group(2)

    # Extract column alignment hints
    col_tokens = re.findall(r"(?:>\{[^}]*\})?(?:p\{[^}]+\}|[lcrX])", colspec)
    col_aligns = []
    for tok in col_tokens:
        if tok.endswith("r"):
            col_aligns.append("right")
        else:
            col_aligns.append("left")

    # Split at toprule/bottomrule + optional footnote row
    m_top = re.search(r"\\toprule(.*?)\\bottomrule(.*)", tbody, re.DOTALL)
    if not m_top:
        return ""
    rows_raw = [r.strip() for r in m_top.group(1).split(r"\\") if r.strip()]
    after_bot = m_top.group(2).strip()

    html_rows = []
    for r_idx, r in enumerate(rows_raw):
        r_clean = re.sub(r"^\\midrule\s*", "", r).strip()
        if not r_clean:
            continue
        r_prot = r_clean.replace(r"\&", "__AMP__")
        cells = [c.replace("__AMP__", r"\&").strip() for c in r_prot.split("&")]
        tag = "th" if r_idx == 0 else "td"
        row_cls = ' class="hdr-row"' if r_idx == 0 else ""
        tds = []
        for c_idx, cell in enumerate(cells):
            al = col_aligns[c_idx] if c_idx < len(col_aligns) else "left"
            cell_html = convert_inline(cell, cite_map, cite_order, label_map)
            tds.append(f'<{tag} style="text-align:{al};">{cell_html}</{tag}>')
        html_rows.append(f"<tr{row_cls}>{''.join(tds)}</tr>")

    foot_html = ""
    if r"\multicolumn" in after_bot:
        m_mc = re.search(r"\\multicolumn\{\d+\}\{[^}]+\}\{", after_bot)
        if m_mc:
            fraw, _ = extract_braced(after_bot, m_mc.end() - 1)
            fraw = re.sub(r"\\scriptsize\s*", "", fraw)
            foot_html = f'<div class="table-note">{convert_inline(fraw, cite_map, cite_order, label_map)}</div>'

    is_dense = (r"\scriptsize" in block) or len(col_aligns) >= 6
    cls_dense = " dense-table" if is_dense else ""
    return (
        f'<div class="table-wrap{cls_dense}">'
        f'<div class="table-caption"><strong>Table {caption_num}:</strong> {caption_txt}</div>'
        f"<table><thead>{html_rows[0]}</thead><tbody>{''.join(html_rows[1:])}</tbody></table>"
        f"{foot_html}</div>"
    )


def prepass_labels(section_texts: list[str]) -> tuple[dict[str, str], list[dict[str, Any]]]:
    """Scan all sections to assign deterministic numbers to sections, figures, and tables."""
    sec_num = 0
    sub_num = 0
    ssub_num = 0
    fig_num = 0
    tab_num = 0
    label_map: dict[str, str] = {}
    toc: list[dict[str, Any]] = []

    for txt in section_texts:
        pos = 0
        pattern = re.compile(r"\\(section|subsection|subsubsection|begin\{figure\}|begin\{table\}|label)\{?")
        for m in pattern.finditer(txt):
            kind = m.group(1)
            if kind == "section":
                title, _ = extract_braced(txt, txt.find("{", m.start()))
                sec_num += 1
                sub_num = 0
                ssub_num = 0
                toc.append({"level": 1, "num": f"{sec_num}", "title": title})
            elif kind == "subsection":
                title, _ = extract_braced(txt, txt.find("{", m.start()))
                sub_num += 1
                ssub_num = 0
                toc.append({"level": 2, "num": f"{sec_num}.{sub_num}", "title": title})
            elif kind == "subsubsection":
                title, _ = extract_braced(txt, txt.find("{", m.start()))
                ssub_num += 1
                toc.append({"level": 3, "num": f"{sec_num}.{sub_num}.{ssub_num}", "title": title})
            elif kind == "begin{figure}":
                fig_num += 1
                endf = txt.find(r"\end{figure}", m.start())
                chunk = txt[m.start() : endf]
                lm = re.search(r"\\label\{([^}]+)\}", chunk)
                if lm:
                    label_map[lm.group(1)] = str(fig_num)
            elif kind == "begin{table}":
                tab_num += 1
                endt = txt.find(r"\end{table}", m.start())
                chunk = txt[m.start() : endt]
                lm = re.search(r"\\label\{([^}]+)\}", chunk)
                if lm:
                    label_map[lm.group(1)] = str(tab_num)
    return label_map, toc


def render_section(
    raw_tex: str,
    state: dict[str, int],
    cite_map: dict[str, int],
    cite_order: list[str],
    label_map: dict[str, str],
) -> str:
    """Convert one .tex section file into clean semantic HTML blocks."""
    # Strip TeX comments
    lines = [re.sub(r"(?<!\\)%.*$", "", ln) for ln in raw_tex.splitlines()]
    tex = "\n".join(lines)

    out: list[str] = []
    i = 0
    n = len(tex)

    def flush_para(buf: str) -> None:
        s = buf.strip()
        if not s:
            return
        # Handle \paragraph{Title} body
        if s.startswith(r"\paragraph{"):
            ptitle, after_p = extract_braced(s, len(r"\paragraph"))
            rest = s[after_p:].strip()
            p_html = convert_inline(ptitle, cite_map, cite_order, label_map)
            r_html = convert_inline(rest, cite_map, cite_order, label_map)
            out.append(f'<p class="body-p"><strong class="para-lead">{p_html}</strong> {r_html}</p>')
        else:
            out.append(f'<p class="body-p">{convert_inline(s, cite_map, cite_order, label_map)}</p>')

    para_buf: list[str] = []
    while i < n:
        if tex.startswith(r"\section{", i):
            flush_para(" ".join(para_buf))
            para_buf.clear()
            title, i = extract_braced(tex, i + len(r"\section"))
            state["sec"] += 1
            state["sub"] = 0
            state["ssub"] = 0
            anchor = f"sec-{state['sec']}"
            out.append(f'<h2 id="{anchor}" class="sec-h">{state["sec"]}. {convert_inline(title, cite_map, cite_order, label_map)}</h2>')
        elif tex.startswith(r"\subsection{", i):
            flush_para(" ".join(para_buf))
            para_buf.clear()
            title, i = extract_braced(tex, i + len(r"\subsection"))
            state["sub"] += 1
            state["ssub"] = 0
            anchor = f"sec-{state['sec']}-{state['sub']}"
            out.append(f'<h3 id="{anchor}" class="sub-h">{state["sec"]}.{state["sub"]} {convert_inline(title, cite_map, cite_order, label_map)}</h3>')
        elif tex.startswith(r"\subsubsection{", i):
            flush_para(" ".join(para_buf))
            para_buf.clear()
            title, i = extract_braced(tex, i + len(r"\subsubsection"))
            state["ssub"] += 1
            anchor = f"sec-{state['sec']}-{state['sub']}-{state['ssub']}"
            out.append(f'<h4 id="{anchor}" class="ssub-h">{state["sec"]}.{state["sub"]}.{state["ssub"]} {convert_inline(title, cite_map, cite_order, label_map)}</h4>')
        elif tex.startswith(r"\begin{figure}", i):
            flush_para(" ".join(para_buf))
            para_buf.clear()
            end_f = tex.find(r"\end{figure}", i)
            block = tex[i : end_f + len(r"\end{figure}")]
            i = end_f + len(r"\end{figure}")
            state["fig"] += 1
            fnum = state["fig"]
            cap_m = re.search(r"\\caption\{", block)
            cap_html = ""
            if cap_m:
                craw, _ = extract_braced(block, cap_m.end() - 1)
                cap_html = convert_inline(craw, cite_map, cite_order, label_map)
            svg_html = svg_figure_1() if "fig:sys_arch" in block else svg_figure_2()
            out.append(
                f'<figure class="fig-wrap">{svg_html}'
                f'<figcaption><strong>Figure {fnum}:</strong> {cap_html}</figcaption></figure>'
            )
        elif tex.startswith(r"\begin{table}", i):
            flush_para(" ".join(para_buf))
            para_buf.clear()
            end_t = tex.find(r"\end{table}", i)
            block = tex[i : end_t + len(r"\end{table}")]
            i = end_t + len(r"\end{table}")
            state["tab"] += 1
            out.append(parse_tabularx(block, state["tab"], cite_map, cite_order, label_map))
        elif tex.startswith(r"\begin{itemize}", i) or tex.startswith(r"\begin{enumerate}", i):
            flush_para(" ".join(para_buf))
            para_buf.clear()
            is_enum = tex.startswith(r"\begin{enumerate}", i)
            tag = "ol" if is_enum else "ul"
            end_tok = r"\end{enumerate}" if is_enum else r"\end{itemize}"
            end_l = tex.find(end_tok, i)
            inner = tex[i + len(r"\begin{enumerate}" if is_enum else r"\begin{itemize}") : end_l]
            i = end_l + len(end_tok)
            items = [it.strip() for it in re.split(r"\\item\b", inner) if it.strip()]
            li_html = "".join(f"<li>{convert_inline(it, cite_map, cite_order, label_map)}</li>" for it in items)
            out.append(f"<{tag} class=\"tex-list\">{li_html}</{tag}>")
        elif tex.startswith(r"\begin{equation}", i):
            flush_para(" ".join(para_buf))
            para_buf.clear()
            end_e = tex.find(r"\end{equation}", i)
            inner = tex[i + len(r"\begin{equation}") : end_e].strip()
            i = end_e + len(r"\end{equation}")
            out.append(f'<div class="eq-row"><div class="eq-body">{convert_math(inner)}</div><div class="eq-num">(1)</div></div>')
        elif tex[i : i + 2] == "\n\n":
            flush_para(" ".join(para_buf))
            para_buf.clear()
            i += 2
        else:
            nl = tex.find("\n", i)
            if nl == -1:
                para_buf.append(tex[i:])
                i = n
            else:
                line = tex[i:nl].strip()
                if line == "":
                    flush_para(" ".join(para_buf))
                    para_buf.clear()
                else:
                    para_buf.append(line)
                i = nl + 1

    flush_para(" ".join(para_buf))
    return "\n".join(out)


def main() -> None:
    main_tex = (REPORT_DIR / "main.tex").read_text(encoding="utf-8")
    included = re.findall(r"\\input\{([^}]+)\}", main_tex)
    sec_texts = [(REPORT_DIR / f"{rel}.tex").read_text(encoding="utf-8") for rel in included]

    label_map, toc = prepass_labels(sec_texts)
    bib_entries = parse_bib(REPORT_DIR / "references.bib")

    cite_map: dict[str, int] = {}
    cite_order: list[str] = []
    state = {"sec": 0, "sub": 0, "ssub": 0, "fig": 0, "tab": 0}

    body_sections = [render_section(txt, state, cite_map, cite_order, label_map) for txt in sec_texts]

    # Build TOC rows (levels 1 and 2 for clean readability, plus level 3 indented)
    toc_rows = []
    for item in toc:
        lvl = item["level"]
        title_html = convert_inline(item["title"], cite_map, cite_order, label_map)
        cls = f"toc-l{lvl}"
        toc_rows.append(f'<div class="{cls}"><span class="toc-num">{item["num"]}</span><span>{title_html}</span></div>')

    # Build IEEE Reference list
    ref_items = []
    for idx, key in enumerate(cite_order, 1):
        assert key in bib_entries, f"Missing BibTeX entry for {key}"
        ref_items.append(format_ieee_reference(idx, bib_entries[key]))

    today_str = datetime.date.today().strftime("%B %d, %Y")

    full_html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Thesis 1 Report — Towards a Trustworthy AI Governance Framework for Livestock in Precision Livestock Farming</title>
  <style>
    @page {{
      size: A4;
      margin: 1in;
      @bottom-center {{
        content: counter(page);
        font-family: "Times New Roman", Times, serif;
        font-size: 11pt;
        color: #222;
      }}
    }}
    @page :first {{
      @bottom-center {{ content: none; }}
    }}
    * {{ box-sizing: border-box; }}
    body {{
      font-family: "Times New Roman", Times, serif;
      font-size: 12pt;
      line-height: 1.5;
      color: #111111;
      margin: 0;
      padding: 0;
      background: #ffffff;
    }}
    .title-page {{
      min-height: 9.4in;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      text-align: center;
      padding: 0.45in 0.2in 0.35in;
      page-break-after: always;
    }}
    .tp-univ {{
      font-size: 18pt;
      font-weight: 700;
      line-height: 1.25;
      margin-bottom: 14pt;
    }}
    .tp-campus {{
      font-size: 14pt;
      font-weight: 700;
      margin-bottom: 6pt;
    }}
    .tp-dept {{
      font-size: 14pt;
      font-weight: 700;
      margin-bottom: 36pt;
    }}
    .tp-logo {{
      width: 4cm;
      height: auto;
      display: block;
      margin: 0 auto 36pt;
    }}
    .tp-label {{
      font-size: 16pt;
      font-weight: 700;
      margin-bottom: 14pt;
    }}
    .tp-title {{
      font-size: 14pt;
      font-weight: 700;
      line-height: 1.35;
      margin: 0 auto 36pt;
      max-width: 92%;
    }}
    .tp-meta {{
      font-size: 12pt;
      line-height: 1.55;
      margin: 0 auto;
    }}
    .tp-meta-group {{
      margin-bottom: 22pt;
    }}
    .tp-date {{
      font-size: 12pt;
      line-height: 1.55;
      margin-top: auto;
    }}
    .toc-page {{
      page-break-after: always;
    }}
    .toc-title {{
      font-size: 14.5pt;
      font-weight: 700;
      margin: 0 0 10pt;
      border-bottom: 1pt solid #222;
      padding-bottom: 4pt;
    }}
    .toc-l1 {{
      font-weight: 700;
      font-size: 11.2pt;
      margin-top: 4.5pt;
      line-height: 1.3;
      display: flex;
      gap: 8pt;
    }}
    .toc-l2 {{
      margin-left: 18pt;
      margin-top: 1.5pt;
      font-size: 10.8pt;
      line-height: 1.28;
      display: flex;
      gap: 8pt;
    }}
    .toc-l3 {{
      margin-left: 36pt;
      margin-top: 1pt;
      font-size: 10.2pt;
      line-height: 1.25;
      color: #333;
      display: flex;
      gap: 8pt;
    }}
    .toc-num {{
      min-width: 28pt;
      display: inline-block;
    }}
    h2.sec-h {{
      font-size: 14pt;
      font-weight: 700;
      margin: 18pt 0 8pt;
      padding-bottom: 3pt;
      border-bottom: 0.75pt solid #444;
      page-break-after: avoid;
    }}
    h3.sub-h {{
      font-size: 12.5pt;
      font-weight: 700;
      margin: 14pt 0 6pt;
      page-break-after: avoid;
    }}
    h4.ssub-h {{
      font-size: 12pt;
      font-weight: 700;
      font-style: italic;
      margin: 11pt 0 4pt;
      page-break-after: avoid;
    }}
    p.body-p {{
      margin: 0 0 8pt;
      text-align: justify;
    }}
    .para-lead {{
      margin-right: 3pt;
    }}
    ul.tex-list, ol.tex-list {{
      margin: 4pt 0 10pt 22pt;
      padding: 0;
    }}
    ul.tex-list li, ol.tex-list li {{
      margin-bottom: 5pt;
      text-align: justify;
    }}
    code {{
      font-family: "Courier New", Courier, monospace;
      font-size: 10.2pt;
      background: #f5f5f5;
      padding: 0 2pt;
      border-radius: 2pt;
    }}
    .math {{
      font-family: "Times New Roman", Times, serif;
      font-style: italic;
    }}
    .frac {{
      display: inline-flex;
      flex-direction: column;
      vertical-align: middle;
      text-align: center;
      font-size: 10pt;
      line-height: 1.1;
      margin: 0 3pt;
    }}
    .frac .num {{
      border-bottom: 0.75pt solid #111;
      padding: 0 3pt 1pt;
    }}
    .frac .den {{
      padding: 1pt 3pt 0;
    }}
    .eq-row {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin: 10pt 0;
    }}
    .eq-body {{
      flex: 1;
      text-align: center;
    }}
    .eq-num {{
      font-size: 12pt;
      min-width: 28pt;
      text-align: right;
    }}
    figure.fig-wrap {{
      margin: 12pt 0;
      text-align: center;
      break-inside: avoid;
    }}
    .diag-svg {{
      width: 100%;
      height: auto;
      display: block;
    }}
    figcaption {{
      margin-top: 6pt;
      font-size: 10.5pt;
      line-height: 1.35;
      text-align: justify;
    }}
    .table-wrap {{
      margin: 12pt 0;
      break-inside: avoid;
    }}
    .table-caption {{
      font-size: 10.5pt;
      line-height: 1.3;
      margin-bottom: 5pt;
      text-align: left;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 9.8pt;
      line-height: 1.3;
    }}
    .dense-table table {{
      font-size: 8.6pt;
      line-height: 1.25;
    }}
    .dense-table td:first-child {{
      white-space: nowrap;
    }}
    thead tr {{
      border-top: 1.5pt solid #111;
      border-bottom: 0.85pt solid #111;
    }}
    tbody tr {{
      border-bottom: 0.45pt solid #cbd5e1;
      break-inside: avoid;
    }}
    tbody tr:last-child {{
      border-bottom: 1.5pt solid #111;
    }}
    th, td {{
      padding: 4.5pt 5pt;
      vertical-align: top;
    }}
    .table-note {{
      font-size: 8.8pt;
      margin-top: 4pt;
      color: #333;
      text-align: left;
    }}
    ol.ref-list {{
      list-style: none;
      margin: 8pt 0 0;
      padding: 0;
      font-size: 10.5pt;
      line-height: 1.38;
    }}
    ol.ref-list li {{
      display: flex;
      gap: 8pt;
      margin-bottom: 6pt;
      text-align: justify;
      break-inside: avoid;
    }}
    .ref-num {{
      min-width: 24pt;
      font-weight: 600;
    }}
    .ref-body {{
      flex: 1;
    }}
  </style>
</head>
<body>
  <section class="title-page">
    <div>
      <div class="tp-univ">NATIONAL UNIVERSITY OF COMPUTER<br />AND EMERGING SCIENCES</div>
      <div class="tp-campus">Karachi Campus</div>
      <div class="tp-dept">Department of Data Science</div>
      <img class="tp-logo" src="data:image/png;base64,{base64.b64encode((REPORT_DIR / 'logo.png').read_bytes()).decode('ascii')}" alt="FAST-NUCES Logo" />
      <div class="tp-label">Thesis 1 Report</div>
      <div class="tp-title">Towards a Trustworthy AI Governance Framework for Livestock in Precision Livestock Farming</div>
      <div class="tp-meta">
        <div class="tp-meta-group">
          <strong>Submitted by:</strong><br />
          Ammad Sohail Karar<br />
          24K-8066
        </div>
        <div class="tp-meta-group">
          <strong>Supervisor:</strong><br />
          Muhammad Ali Fatim
        </div>
      </div>
    </div>
    <div class="tp-date">
      <strong>Masters of Data Science</strong><br />
      December, 2026
    </div>
  </section>

  <section class="toc-page">
    <div class="toc-title">Table of Contents</div>
    {''.join(toc_rows)}
    <div class="toc-l1"><span class="toc-num"></span><span>References ({len(ref_items)})</span></div>
  </section>

  <main>
    {''.join(body_sections)}

    <h2 class="sec-h">References</h2>
    <ol class="ref-list">
      {''.join(ref_items)}
    </ol>
  </main>
</body>
</html>
"""

    BUILD_DIR.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(full_html, encoding="utf-8")

    # Sanity check: ensure zero leaked LaTeX commands outside CSS
    body_part = full_html.split("<body>", 1)[1]
    leaked = re.findall(r"\\[a-zA-Z]+", body_part)
    assert not leaked, f"Leaked LaTeX commands found in HTML: {leaked[:10]}"

    browser = next((c for c in CHROME_CANDIDATES if Path(c).is_file()), None)
    assert browser, "Neither Chrome nor Edge executable found"

    uri = OUT_HTML.resolve().as_uri()
    cmd = [
        browser,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={OUT_PDF}",
        uri,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"Browser print failed: {res.stderr}"
    assert OUT_PDF.is_file() and OUT_PDF.stat().st_size > 10000, "Output PDF missing or too small"
    print(f"PDF rendered successfully: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")
    print(f"Sections: {state['sec']} | Figures: {state['fig']} | Tables: {state['tab']} | References: {len(ref_items)}")


if __name__ == "__main__":
    main()
