import pymupdf as fitz, re, json, sys

GREEK = {"α":"\\alpha","β":"\\beta","γ":"\\gamma","δ":"\\delta","Δ":"\\Delta","ε":"\\epsilon",
         "θ":"\\theta","λ":"\\lambda","μ":"\\mu","π":"\\pi","ρ":"\\rho","σ":"\\sigma","τ":"\\tau",
         "φ":"\\phi","ω":"\\omega","Σ":"\\Sigma","Φ":"\\Phi","Γ":"\\Gamma","Λ":"\\Lambda"}
SYM = {"∈":"\\in","∉":"\\notin","×":"\\times","÷":"\\div","≤":"\\le","≥":"\\ge","≠":"\\ne",
       "≈":"\\approx","−":"-","⊤":"\\top","⊥":"\\perp","∑":"\\sum","∏":"\\prod","∞":"\\infty",
       "→":"\\to","←":"\\leftarrow","↔":"\\leftrightarrow","⇒":"\\Rightarrow","‖":"\\|",
       "∼":"\\sim","·":"\\cdot","∪":"\\cup","∩":"\\cap","⊂":"\\subset","⊆":"\\subseteq",
       "ℝ":"\\mathbb{R}","ℕ":"\\mathbb{N}","ℤ":"\\mathbb{Z}","∅":"\\emptyset","∂":"\\partial",
       "√":"\\sqrt","∠":"\\angle","±":"\\pm","∘":"\\circ","∀":"\\forall","∃":"\\exists",
       "⌈":"\\lceil","⌉":"\\rceil","⌊":"\\lfloor","⌋":"\\rfloor"}

CTRL = {"\x12": "(", "\x13": ")", "\x14": "[", "\x15": "]", "\x00": "", "\x01": "",
        "\x02": "", "\x03": "", "\x04": "", "\x05": "", "\x06": "", "\x07": "",
        "\x0b": " ", "\x0c": " ", "\x0e": "", "\x0f": ""}

def to_ascii_math(t):
    out = []
    for ch in t:
        o = ord(ch)
        if 0x1D7CE <= o <= 0x1D7FF:            # maths digits
            out.append(chr(ord('0') + (o - 0x1D7CE) % 10))
        elif 0x1D400 <= o <= 0x1D7CD:          # maths letters, every style block
            off = (o - 0x1D400) % 52
            out.append(chr(ord('A') + off) if off < 26 else chr(ord('a') + off - 26))
        elif ch in CTRL: out.append(CTRL[ch])
        elif o == 0x210E: out.append("h")
        elif 0x0300 <= o <= 0x036F:            # combining marks: keep the bar, drop the rest
            out.append("\u0305" if o == 0x0305 else "")
        else: out.append(ch)
    return "".join(out)

def span_class(span, base_size, base_y):
    small = span["size"] < base_size * 0.92
    y = span["origin"][1]
    if small and y < base_y - 1.2: return "sup"
    if small and y > base_y + 1.2: return "sub"
    return "base"

def row_cells(spans):
    """split a row into cells at the wide gaps"""
    if not spans: return []
    spans = sorted(spans, key=lambda s: s["bbox"][0])
    cells, cur, prev_end = [], [], None
    for s in spans:
        if prev_end is not None and s["bbox"][0] - prev_end > 1.5 and cur:
            cells.append("".join(cur).strip()); cur = []
        cur.append(s["text"]); prev_end = s["bbox"][2]
    if cur: cells.append("".join(cur).strip())
    return [c for c in cells if c]

def row_to_text(spans):
    """one visual row: spans sorted left to right, superscripts kept with their base"""
    if not spans: return "", 0
    spans = sorted(spans, key=lambda s: s["bbox"][0])
    base = max(spans, key=lambda s: s["size"])
    bs, by = base["size"], base["origin"][1]
    parts, mode, buf, prev_end = [], None, "", None

    def flush():
        nonlocal buf, mode
        if not buf: return
        txt = to_ascii_math(buf)
        if mode == "sup": parts.append("^{" + txt + "}")
        elif mode == "sub": parts.append("_{" + txt + "}")
        else: parts.append(txt)
        buf = ""

    for s in spans:
        t = s["text"]
        if prev_end is not None and s["bbox"][0] - prev_end > 1.5 and not t.startswith(" "):
            t = " " + t                     # a real gap between cells
        prev_end = s["bbox"][2]
        m = span_class(s, bs, by)
        if m != mode:
            flush(); mode = m
        buf += t
    flush()
    return "".join(parts), len(spans)

def page_rows(page):
    """merge every line object that sits on the same baseline into one visual row"""
    lines = []
    for blk in page.get_text("dict")["blocks"]:
        if blk.get("type") != 0: continue
        for line in blk["lines"]:
            spans = [s for s in line["spans"] if s["text"].strip()]
            if not spans: continue
            yc = (line["bbox"][1] + line["bbox"][3]) / 2
            lines.append((yc, spans))
    lines.sort(key=lambda t: t[0])
    rows = []
    for yc, spans in lines:
        if rows and abs(rows[-1]["y"] - yc) <= 4.5:
            rows[-1]["spans"].extend(spans)
        else:
            rows.append({"y": yc, "spans": list(spans)})
    out = []
    for r in rows:
        txt, ncells = row_to_text(r["spans"])
        txt = txt.strip()
        if txt:
            out.append({"text": txt, "cells": ncells, "y": r["y"], "c": row_cells(r["spans"])})
    return out

HEADER = re.compile(r"^(Data Science and Artificial Intelligence \(DA\)|GATE 202[4-6]|"
                    r"Data Science & Art[iﬁ]cial Intelligence - DA|Organizing Institute:.*|"
                    r"Page \d+ of \d+|Q\.\s*\d+\s*[–-]\s*Q\.\s*\d+.*|.*carry (one|two) marks? each.*)\s*$", re.I)

def paper(path):
    d = fitz.open(path)
    pages = []
    for pno, page in enumerate(d, 1):
        keep = []
        for r in page_rows(page):
            if not HEADER.match(r["text"]):
                keep.append(r)
        pages.append((pno, keep))
    full = "\n".join("\n".join(r["text"] for r in rs) for _, rs in pages)
    offs, pos = [], 0
    for pno, rs in pages:
        offs.append((pos, pno)); pos += len("\n".join(r["text"] for r in rs)) + 1
    def page_at(o):
        p = offs[0][1]
        for s, pn in offs:
            if s <= o: p = pn
            else: break
        return p
    marks = list(re.finditer(r"(?m)^[ \t]*Q\.\s?(\d+)(?=\s|$)", full))
    best = {}
    for i, m in enumerate(marks):
        num = int(m.group(1)); end = marks[i+1].start() if i+1 < len(marks) else len(full)
        body = full[m.end():end]
        if num not in best or len(body) > len(best[num]["text"]):
            best[num] = {"text": body, "page": page_at(m.start()), "rows": None}
    # attach the per-row cells, so tables can be rebuilt downstream
    allrows = [(pno, r) for pno, rs in pages for r in rs]
    texts, pos = [], 0
    for pno, r in allrows:
        texts.append((pos, pos + len(r["text"]), r))
        pos += len(r["text"]) + 1
    for num, q in best.items():
        start = full.find(q["text"][:40]) if q["text"] else -1
        if start < 0: continue
        q["rows"] = [r["c"] for a, b, r in texts if a >= start - 1 and b <= start + len(q["text"]) + 1]
    return best

if __name__ == "__main__":
    out = {}
    for y, f in [("2024","DA2024_1"),("2025","DA2025"),("2026","DA2026")]:
        out[y] = paper(f"/scratch/input/{f}.pdf")
        print(y, len(out[y]), "questions")
    json.dump(out, open("raw_spans.json","w"))
    print("\n=== 2025 Q.37 ===")
    print(out["2025"][37]["text"][:300])
