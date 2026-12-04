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

def to_ascii_math(t):
    out = []
    for ch in t:
        o = ord(ch)
        if 0x1D7CE <= o <= 0x1D7FF:            # maths digits
            out.append(chr(ord('0') + (o - 0x1D7CE) % 10))
        elif 0x1D400 <= o <= 0x1D7CD:          # maths letters, every style block
            off = (o - 0x1D400) % 52
            out.append(chr(ord('A') + off) if off < 26 else chr(ord('a') + off - 26))
        elif o == 0x210E: out.append("h")
        elif 0x0300 <= o <= 0x036F:            # combining marks: keep the bar, drop the rest
            out.append("\u0305" if o == 0x0305 else "")
        else: out.append(ch)
    return "".join(out)

def line_to_text(line):
    spans = line["spans"]
    if not spans: return ""
    base = max(spans, key=lambda s: s["size"])
    bs, by = base["size"], base["origin"][1]
    parts, mode, buf = [], None, ""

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
        if not t.strip() and len(t.strip()) == 0 and t == " ": pass
        small = s["size"] < bs * 0.92
        y = s["origin"][1]
        m = "sup" if (small and y < by - 1.2) else ("sub" if (small and y > by + 1.2) else "base")
        if m != mode:
            flush(); mode = m
        buf += t
    flush()
    return "".join(parts)

HEADER = re.compile(r"^(Data Science and Artificial Intelligence \(DA\)|GATE 202[4-6]|"
                    r"Data Science & Art[iﬁ]cial Intelligence - DA|Organizing Institute:.*|"
                    r"Page \d+ of \d+|Q\.\s*\d+\s*[–-]\s*Q\.\s*\d+.*|.*carry (one|two) marks? each.*)\s*$", re.I)

def paper(path):
    d = fitz.open(path)
    pages = []
    for pno, page in enumerate(d, 1):
        lines = []
        for blk in page.get_text("dict")["blocks"]:
            if blk.get("type") != 0: continue
            for line in blk["lines"]:
                txt = line_to_text(line).strip()
                if txt and not HEADER.match(txt):
                    lines.append(txt)
        pages.append((pno, "\n".join(lines)))
    full = "\n".join(b for _, b in pages)
    offs, pos = [], 0
    for pno, b in pages:
        offs.append((pos, pno)); pos += len(b) + 1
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
            best[num] = {"text": body, "page": page_at(m.start())}
    return best

if __name__ == "__main__":
    out = {}
    for y, f in [("2024","DA2024_1"),("2025","DA2025"),("2026","DA2026")]:
        out[y] = paper(f"/scratch/input/{f}.pdf")
        print(y, len(out[y]), "questions")
    json.dump(out, open("raw_spans.json","w"))
    print("\n=== 2025 Q.37 ===")
    print(out["2025"][37]["text"][:300])
